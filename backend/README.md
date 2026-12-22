# Backend

The Python side of the plugin: the Measures, the Ratings, the MCP server that serves them to
Claude Code, the `maintainability-lens` CLI and the evaluation harness. What the project is
and how we work: [root README](../README.md).

## Prerequisites

- [uv](https://docs.astral.sh/uv/) ≥ 0.12 (it installs Python 3.12 for you)
- For the `claude-code-skill` and `claude-code-without-plugin` Approaches only: Claude Code
  (`claude` on your `PATH`), logged in

## Setup

Run every command in this file from `backend/`.

```bash
uv sync                     # creates .venv with Python 3.12 and all dependencies
uv run pre-commit install   # optional: run ruff on every commit
```

The CLI also runs without the repo:

```bash
uvx --from "git+https://github.com/Group-Project-USTH/group-project#subdirectory=backend" \
  maintainability-lens measure --target path/to/project
```

## Measure a project

```bash
uv run maintainability-lens measure --target tests/fixtures/sample_project
```

It prints the project's Measures as JSON, plus any `unparsed_files`. It needs no LLM.

- **Per function** (with its file, line range and qualified name such as `Cart.add` or
  `outer.inner`): cyclomatic complexity (lizard's definition), cognitive complexity
  (complexipy), lines of code, and parameter count without `self`/`cls`. Lines of code skip
  docstrings, comments, blank lines and the bodies of nested functions, which are units of their
  own. The units come from Python's `ast`, so both tools' numbers land on the same unit.
  `@typing.overload` stubs are type signatures, not units, and get no Measures.
- **Per file** (`function` is `null`, lines 1 to the last): lines of code, skipping
  docstrings, comments and blank lines; and duplicated lines, the lines in any block of 6 or
  more lines that appears again anywhere in the project, ignoring indentation (SIG's
  definition); and fan-in, the number of production files that import it. Imports resolve
  the way Python does: a file's name is the chain of package folders (with `__init__.py`)
  above it plus its stem, so src layouts, scripts and a target that is itself a package
  all work.
- **Every Measure** has `is_test_code`: true for `test_*.py`, `*_test.py`, `conftest.py`,
  anything under a `test/` or `tests/` folder, and a `test.py` or `tests.py` at the target's root
  (inside a package that name can be production code, such as `jinja2/tests.py`).

## Lint, type-check, test

These are exactly the commands CI runs:

```bash
uv sync --locked
uv run ruff check
uv run ruff format --check     # `uv run ruff format` to fix
uv run mypy                    # strict, on src/
uv run pytest                  # unit tests + coverage
```

## Serve the Measures and Ratings over MCP

```bash
uv run maintainability-lens mcp
```

Starts an MCP server over stdio with four tools. Claude Code starts it through the plugin.

- `rate_project(target)`: a Rating (`++` to `--`) per Characteristic, averaged from its
  System properties, with `is_partial` and `missing` naming those not measured (component
  independence and entanglement). Also each System property's Rating with its threshold
  source, the Risk profiles, production and test lines of code, the duplicated percentage,
  and the production files with the most duplicated lines and the highest fan-in. Test code is
  left out of every Rating. Unit complexity and duplication use the Heitlager et al. 2007
  tables; unit size, unit interfacing and module coupling use limits calibrated on 99 Python
  projects (`docs/evaluation/rating-calibration.md`; ADR 0001, decision 8).
- `profile_file(target, file)`: one file, relative to `target`. A single file has too few
  functions for a Rating of its own (`docs/evaluation/rating-calibration.md`, "Limits of these
  tables"), so this returns its Risk profiles, each function outside the low risk band with
  its Measure and band, its lines of code, duplicated lines, and fan-in with its band, plus the
  whole project's Ratings as context.
- `rate_changes(target, base="HEAD")`: what the work since `base` changed, for a `target`
  inside a git repository. `base` is any git revision; changes count from where the current
  `HEAD` left it (`git merge-base`), so `HEAD` gives the uncommitted work and `origin/main`
  the whole branch. Both sides hold the Python files git sees: the current side includes
  uncommitted and untracked files but not files git ignores. Returns each Characteristic's
  and System property's Rating before and after, the duplicated percentage before and after,
  the changed Python files, those git detects as renamed (`renamed_files`; their functions are
  compared with those of the old file), every production function whose risk band for unit
  size, unit complexity or unit interfacing got worse (`worsened_units`, new functions with no
  base) or better (`improved_units`), with both values and bands, the functions outside the low
  band at the base that are gone (`removed_units`: removed, renamed or moved to another file,
  with their lines at the base), and the files whose fan-in moved to a worse band. The base is read with
  `git ls-tree` and `git cat-file` into a temporary folder, so `export-ignore` and
  `export-subst` attributes don't change it; the server keeps the Measures of the last 4
  base commits, and of the current side until one of its Python files changes.
- `measure_project(target, function_limit=20, file=None)`: every Measure of the
  `function_limit` functions with the highest cyclomatic complexity, the number of functions
  measured, and `unparsed_files`.

With `file`, `measure_project` covers that one file. For both `file` tools, duplication and
fan-in are still counted against the whole project.

The server keeps the Measures of the 4 projects it measured last, and measures a project
again only when one of its Python files is added, removed or changed (by modification time
and size). On youtube-dl, the first call takes about 14 s and later ones about 0.15 s.

## Check each edit (Claude Code hook)

```bash
uv run maintainability-lens edit-hook < hook_input.json
```

The plugin runs this as a `PostToolUse` hook on `Edit` and `Write` (`plugin/hooks/hooks.json`).
It reads the hook input on stdin and measures only the edited file, so it takes about 0.5 s.
It ignores files that are not Python production code, and edits it cannot parse before or
after. It compares the file with the file as it was before the edit, which Claude Code sends
as `tool_response.originalFile`, and reports only functions the edit moved into a worse band
that is high or very high: for unit size, unit complexity or unit interfacing, with the band
limits of `ratings/risk_profiles.py`. A problem a function already had is not repeated, and
functions that share a name keep their own bands. A file the `Write` created has nothing
before it, so all its functions in those bands are reported. Without `originalFile`, an
`Edit` is undone by putting `old_string` back, and a `Write` is skipped. The report goes to
Claude as `additionalContext` next to the tool result, for example:

```text
maintainability-lens measured shop.py after this edit:
- checkout (lines 1-37): 37 lines of code, high risk for unit size (high is above 30)
- checkout (lines 1-37): 7 parameters, very high risk for unit interfacing (very high is above 6)
```

Claude Code passes the plugin's `check_edits` option as the environment variable
`CLAUDE_PLUGIN_OPTION_CHECK_EDITS`; only `false` turns the check off. Input it cannot read exits
with 1 and a message on stderr.

## Record Findings on the Evaluation set

```bash
uv run maintainability-lens evaluate-set --approach size-only --checkouts ../.checkouts --output path/to/findings
```

Checks out each file's project at its pinned commit (reused on later runs), applies one
Approach to every file of `evaluation/evaluation_set.json`, and appends one line per file to
`<output>/<approach>.jsonl`: its Finding for each Characteristic, and the cost in USD when an
LLM gave them. Files already recorded are skipped, so an
interrupted run resumes; a last line cut off by a crash is ignored and replaced on the next
append. `--repetitions N` records each file N times, for stability. If one file and
repetition is recorded twice, the later line counts.

- `size-only`: `pass` on every Characteristic when the file has at most 275 lines of code
  (Borg, Ezzouhri and Tornhill, ICSME 2024), otherwise `fail`.
- `ratings-only`: `pass` when the file's Characteristic Rating is `+` or `++`, `fail` below,
  `unknown` with no Rating.
- `claude-code-skill`: runs `claude -p` in the checkout with the plugin's evaluate skill and
  its MCP server, and nothing else from your setup: no user settings, plugins or claude.ai
  connectors, read-only tools only, structured output through `--json-schema`. Needs
  `--model`; `--max-budget-usd` (default 2) caps each file, `--plugin-dir` (default `..`)
  points at the repo root. Each line records the model and `total_cost_usd`.
- `claude-code-without-plugin`: the same Run without the plugin and without any MCP server.
  Claude gets the same question in its prompt instead of through the skill, so the plugin is
  the only difference (`docs/evaluation/success-criteria.md`). Needs `--model`.
- `deepagents-agent`: the DeepAgents agent this project started as. It was removed in phase 6
  of ADR 0001 after its Findings were recorded; those Findings are still scored, but the
  Approach can no longer run.

A file whose Approach fails (an error, a timeout, an invalid answer) is reported and left
unrecorded, so the next run retries it; the command then exits with 1.

## Score the Approaches

```bash
uv run maintainability-lens score-evaluation --findings path/to/findings [--json-output scores.json]
```

For each Approach whose `<approach>.jsonl` is in the folder, the command prints:

- Leniency: the share of `pass`, per Characteristic and overall, every repetition pooled.
- Stability, when an Approach has several repetitions: the share of file and Characteristic
  pairs with one Verdict in every repetition, and Krippendorff's alpha across repetitions.
- Total cost, when recorded.

## Measure the framing flip rate

ADR 0001 asks how often the Claude Code skill changes its Verdict when the prompt claims the
code passed static analysis. Record the skill again with the claim, into a separate folder,
then compare (`--approach claude-code-without-plugin` does the same for Claude without the
plugin):

```bash
uv run maintainability-lens evaluate-set --approach claude-code-skill --model MODEL --claim-static-analysis-passed --checkouts DIR --output path/to/claimed-findings
uv run maintainability-lens flip-rate --findings path/to/findings --claimed-findings path/to/claimed-findings
```

Each claimed Verdict is compared with the Verdict the skill gave most often without the claim,
for the same file and Characteristic; pairs without a single most common Verdict are left out.
The command prints the share of Verdicts that flipped, and the share that flipped to `pass`.

## Compare Claude with the plugin against without it

`docs/evaluation/success-criteria.md` fixes how the two Claude Code Approaches are compared.
Record both, with and without the claim, into four folders, then:

```bash
uv run maintainability-lens compare-approaches --with-plugin DIR --with-plugin-claimed DIR --without-plugin DIR --without-plugin-claimed DIR --checkouts DIR
```

For each row (stability, flip rate beyond the natural one, Evidence that holds, leniency,
cost per Run) it prints both values, their difference, the 95% bootstrap interval of the
difference over 10,000 resamples of the files, and the outcome: better with or without the
plugin when the interval excludes zero, otherwise no difference. Leniency and cost are not
judged. `--json-output FILE` also writes the rows as JSON.

## Run the Approaches on planted defects

The planted-defect set (`docs/evaluation/planted-defects.md`) lists copies of Evaluation set
files with one deliberate defect each, as patches in `evaluation/planted_defects/`. Each
planted file gets its own checkout: a git worktree of its project at the pinned commit with
the patch applied, next to the project's checkout.

```bash
uv run maintainability-lens check-planted-defects --planted-defect-set evaluation/planted_defect_set.json --checkouts DIR
uv run maintainability-lens evaluate-set --planted-defect-set evaluation/planted_defect_set.json --approach claude-code-skill --model claude-opus-5-5 --max-budget-usd 10 --repetitions 5 --checkouts DIR --output DIR
```

`check-planted-defects` prints `ok` or the problems for each planted file: the patch does
not apply, a changed file does not parse, the planted lines are not recorded or not in the
file, or the Measures do not move as the kind requires (a measured kind must take a unit or
the file into the high or very high risk band, or add a duplicated block; any other kind
must change no risk band). It exits 1 on any problem. `evaluate-set` records the planted
files under their `planted_id`. The originals were drawn with
`../scripts/select_planted_defect_originals.py` from the Runs of both Approaches.

```bash
uv run maintainability-lens score-planted-defects --planted-defect-set evaluation/planted_defect_set.json --approach claude-code-skill --against claude-code-without-plugin --findings DIR --against-findings DIR --originals DIR --against-originals DIR
```

`score-planted-defects` prints the rows of the planted-defect criteria: detection (the fail
share on each planted file's primary Characteristic, minus that of its original's Runs 3 and
4) and detection that cites the planted lines, judged overall and per group of kinds, then
the rest (collateral fails, per Characteristic, per kind, cost) reported only. Intervals
resample the originals. The `--…originals` folders are the Runs without the claim on the
Evaluation set. `--approach` and `--against` pick the two Approaches (by default the skill
against Claude Code without the plugin); the old `--with-plugin…` flags still work.

## Run Claude Code with the SonarQube plugin

`claude-code-sonarqube` gives Claude the same question as Claude Code without the plugin,
plus the official SonarQube plugin for Claude Code (`sonarqube@claude-plugins-official`) and
the SonarQube MCP Server in read-only mode, connected to a local SonarQube Community Build in
Docker where each checkout was scanned first. No code leaves the machine.

```bash
docker run -d --name maintainability-lens-sonarqube -p 127.0.0.1:9100:9000 -e SONAR_TELEMETRY_ENABLE=false sonarqube:26.12.0.136340-community
# set the admin password, create a user token and save it to a file only you can read, then:
uv run maintainability-lens scan-with-sonarqube --checkouts DIR --scanner-cache DIR --sonarqube-token-file FILE
uv run maintainability-lens scan-with-sonarqube --planted-defect-set evaluation/planted_defect_set.json --checkouts DIR --scanner-cache DIR --sonarqube-token-file FILE
git clone https://github.com/SonarSource/sonarqube-agent-plugins.git && git -C sonarqube-agent-plugins checkout 5a9356d957db063e4d2cf87511b44cc1ba88dc99
uv run maintainability-lens evaluate-set --planted-defect-set evaluation/planted_defect_set.json --approach claude-code-sonarqube --sonarqube-plugin-dir sonarqube-agent-plugins --sonarqube-token-file FILE --model claude-opus-5-5 --max-budget-usd 10 --repetitions 5 --checkouts DIR --output DIR
```

Each checkout becomes the SonarQube project named after its folder, and each Run's MCP server
gets that project as its default. `--file-ids` limits `evaluate-set` to some files, such as
the originals of the planted files.

## Layout

```
src/maintainability_lens/
  schemas.py            Characteristic, Verdict, Evidence, Finding, Measure, Rating
  cli.py                `maintainability-lens` entry point
  mcp_server.py         MCP server over stdio: `rate_project`, `profile_file`, `rate_changes`,
                        `measure_project`
  config.py             the one setting read from the environment: the edit check's switch
  edit_hook.py          Claude Code PostToolUse hook: functions an edit moved into a high band
  measures/             per-function and per-file Measures, no LLM
  ratings/              Risk profiles and Ratings from the Measures, no LLM
  evaluation/           harness: Evaluation set checkouts, Approaches, recorded Findings, scores,
                        the comparison with and without the plugin, planted defects,
                        Rating calibration
evaluation/             the Evaluation set, the planted-defect set with its patches, and the
                        Calibration set with its Risk profiles
tests/                  unit tests; fixtures/sample_project is a small, deliberately messy target
```
