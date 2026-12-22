# maintainability-lens

A Claude Code plugin that evaluates the **maintainability** of Python code (ISO/IEC 25010).
For each of the five Characteristics (modularity, reusability, analysability, modifiability,
testability) Claude gives a `pass`, `fail` or `unknown` Verdict, citing the files and lines
behind it. It decides with a Rating in hand that our code computes from the code's Measures
and fixed, cited thresholds, never the LLM.

## Use it in Claude Code

### Install

Needs Claude Code and [uv](https://docs.astral.sh/uv/) on your `PATH`; uv fetches Python 3.12
itself if you don't have it. In your shell:

```bash
claude plugin marketplace add Group-Project-USTH/group-project
claude plugin install maintainability-lens@maintainability-lens
```

Restart Claude Code. The first time the plugin starts its MCP server, uv builds the server's
environment, which can take a minute; later starts reuse it. `/mcp` lists the
`maintainability-lens` server once it is up.

### Use

Ask Claude about a Python project's maintainability, or run
`/maintainability-lens:evaluate`, optionally naming one file or Characteristic. Before
merging a branch, run `/maintainability-lens:review`, optionally naming a git base (default
`origin/main`).

### Turn off the edit check

The plugin checks each Python file Claude edits (see How it works). To turn that off, install
with `--config check_edits=false`, or change it later:

```bash
echo '{"check_edits": "false"}' | claude plugin configure maintainability-lens@maintainability-lens --values-stdin
```

### Update or remove

```bash
claude plugin marketplace update maintainability-lens
claude plugin update maintainability-lens@maintainability-lens
claude plugin uninstall maintainability-lens@maintainability-lens
```

Restart Claude Code after an update.

### Try a local checkout

From the repo root, `claude --plugin-dir .` loads the plugin from your checkout for that
session, without installing it.

New to the project? Download `docs/maintainability-lens-explained.html` (or the Vietnamese
`docs/maintainability-lens-explained-vi.html`) and open it in a browser.

## How it works

- **MCP server** (`maintainability-lens mcp`, started by the plugin): `rate_project` returns a
  Rating (`++` to `--`) per Characteristic and per System property of a project, with the
  Risk profiles and the files with the most duplicated lines and the highest fan-in;
  `profile_file` returns one file's Risk profiles and its riskiest functions, since a single
  file is too small to rate; `rate_changes` compares the project now with a git base such as
  `origin/main` and lists the functions and files that got worse or better;
  `measure_project` returns the Measures of the most complex functions, and the functions
  that use mutable module state or obtain hidden dependencies instead of receiving them.
- **Edit check** (`plugin/hooks/hooks.json`): after Claude edits or writes a Python file, a
  hook measures that file and tells Claude about any function the edit moved into a high or
  very high risk band for unit size, unit complexity or unit interfacing. It runs no LLM,
  stays silent otherwise, and never blocks the edit. Turn it off with the plugin's
  `check_edits` option (see above).
- **Skills** (`plugin/skills/`): `evaluate` tells Claude to read the code and decide each
  Characteristic first, then check the decisions against the Measures, and give one Finding
  per Characteristic with its Evidence; `review`
  tells Claude to call `rate_changes`, read each function the change moved to a worse risk
  band, and say whether to fix it before merging.
- **Thresholds:** unit complexity and duplication use the published tables of Heitlager,
  Kuipers and Visser (2007); unit size, unit interfacing and module coupling use limits
  calibrated on 99 Python projects (`docs/evaluation/rating-calibration.md`). Modularity and
  testability are partial Ratings until components are measured. Ratings never claim SIG or
  TÜV NORD certification. The decisions: `docs/adr/0001-deliver-as-claude-code-plugin.md`.

## Is it any good?

It gives Claude computed numbers it would otherwise almost never state. It has not been shown to
make Claude's Verdicts better. There are no human raters: the studies compare Claude Code with
the plugin and without it on the same files, some with a Planted defect.

**What held up** (`docs/evaluation/computed-numbers-check.md`):

- The Measures and Ratings came out identical every time on 20 projects.
- Of the functions either side puts in a high risk band, both do for 96.6% on complexity (against
  radon) and 99.4% on parameters (against ruff). For lines of code it is 91.5% once docstrings
  are left out of both counts, and 41.7% as that check was first written.
- Replaying 1,200 real commits, the change comparison reported something on 10% of them. On the
  400 commits used only as a last test, 4 of the 102 functions reported were false alarms.

**What did not:**

- **Change reports when code moves between files.** A function moved into another file counts as
  new. Files that git sees as renamed are followed only since a check gave 192 false alarms in
  513 functions, 188 of them in renamed files. On 30 commits picked because they rename files, 8 of 21 are still false alarms.
- **Finding more defects.** On 41 Planted defects, detection was no better with the plugin: +1.6
  points, p 0.90 (`docs/evaluation/held-out-study-results.md`). A second study, on two kinds of
  defect, met its criterion, but Claude had flagged all 22 defects without the plugin too, often
  under another Characteristic (`docs/evaluation/second-held-out-study-results.md`).
- **Cleaner code while Claude writes it.** Not shown. In three tasks where the authors' own change
  made a function high-risk, Claude without the plugin did so in only 1 of 6 Runs, too few to test
  whether the edit check helps (`docs/evaluation/edit-check-test.md`).
- **Steadier Verdicts.** In the first study 86.5% stayed the same in every Run with the plugin,
  against 96.9% without. The skill has changed since; this has not been measured again.
- **Correcting Claude's own numbers.** When Claude states a function's length without the plugin,
  it is right to within 10%.

The harness behind this is in `backend/` (commands in `backend/README.md`). The first criteria are
in `docs/evaluation/success-criteria.md`, and how the first 30 files were chosen in
`docs/evaluation/evaluation-set.md`.

## Layout

```
.claude-plugin/  the marketplace and plugin manifests and the icon; the repo root is the plugin
plugin/          the plugin's skills and hooks
backend/         Python 3.12 (uv): Measures, Ratings, the MCP server, the `maintainability-lens`
                 CLI and the evaluation harness. Setup and commands: backend/README.md
docs/            newcomer's guide (English and Vietnamese), ADRs, the Evaluation set and the
                 Rating calibration, research notes
scripts/         select_evaluation_set.py, select_calibration_set.py,
                 calibrate_rating_thresholds.py, the computed-numbers checks, run_edit_check_test.py,
                 apply_branch_protection.sh (repo admins)
.github/         CI, Dependabot, PR template, CODEOWNERS, main-branch ruleset
.claude/         shared Claude Code settings, rules and third-party skills (see CLAUDE.md)
GLOSSARY.md      domain terms (Characteristic, Verdict, Finding, ...); use exactly these
```

## Contribution workflow

1. Branch from `main`: `feat/<topic>`, `fix/<topic>`, `chore/<topic>` (also `docs/`, `test/`, `ci/`).
2. Commit with [Conventional Commits](https://www.conventionalcommits.org/): `feat: ...`,
   `fix: ...`, `chore: ...`, `docs: ...`, `test: ...`, `ci: ...`.
3. Push and open a PR; fill in the template.
4. CI (`lint-typecheck-test`) must pass and the branch must be up to date with `main`.
5. At least one teammate approves; resolve all review conversations.
6. **Squash merge** (the only method allowed). Nobody pushes to `main` directly.

The repo owner can bypass these checks inside a PR (e.g. to merge without an approval), but
cannot push to `main` directly; everyone else, Claude included, goes through them.

Never commit secrets: `.env` files are git-ignored.

### Using Claude Code

`CLAUDE.md`, `.claude/rules/` and `.claude/settings.json` are shared team setup; the skills in
`.claude/skills/` are third-party (see its README). Open the repo in Claude Code interactively
once and accept the trust prompt, otherwise the shared `allow` rules are ignored (the `deny`
rules always apply). Personal tweaks go in `.claude/settings.local.json` or `CLAUDE.local.md`,
both git-ignored.

## License

MIT, see [`LICENSE`](LICENSE). The third-party skills in `.claude/skills/` keep their own MIT
license ([`.claude/skills/LICENSE`](.claude/skills/LICENSE)).
