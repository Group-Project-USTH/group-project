# Repo structure

Goal: a layout that is easy to navigate, scale and maintain.

## Layout

| Path | Holds |
|---|---|
| `backend/` | the Python project (own `pyproject.toml`, `uv.lock`) |
| `backend/src/maintainability_lens/` | the only Python package (src layout) |
| `backend/tests/` | mirrors `backend/src/maintainability_lens/` |
| `backend/evaluation/` | evaluation data: the Evaluation set and the Calibration set (references only, never copies) with the Calibration set's Risk profiles, the planted-defect set, the rubric-only Approach's instructions, the two held-out studies' projects, originals, kind assignments and feasibility tables, and the coding tasks of the edit-check test. Its patches in `planted_defects/`, `fresh_planted_defects/`, `held_out_planted_defects/` and `second_held_out_planted_defects/` are the one exception to "never copies": each holds a few lines of a permissively licensed original as context |
| `.claude-plugin/` | `marketplace.json`, `plugin.json` and `icon.png`: the repo root is the Claude Code plugin, so its MCP server runs from the installed copy's `backend/` |
| `plugin/` | the plugin's own skills and hooks (later agents); `.claude/skills/` stays for third-party skills |
| `scripts/` | one-off or ops scripts for the repo; never imported by the package |
| `docs/` | the newcomer's guide (`maintainability-lens-explained.html`, Vietnamese `-vi.html`); skill config in `docs/agents/`; later `architecture.md`, ADRs in `docs/adr/`, research notes in `docs/research/`, the Evaluation set, the success criteria and the Rating calibration in `docs/evaluation/` |
| `.github/` | CI, Dependabot, PR template, rulesets |

Domain terms live in `GLOSSARY.md` at the root. Create a doc file or folder only when it
gets real content: an ADR only when a decision costly to reverse is actually made, a
research note (from the `research` skill) as `docs/research/<topic>.md`. Don't
pre-create empty folders.

Backend paths below are relative to `backend/src/maintainability_lens/`. Repo-wide things
(docs, scripts, CI, the glossary) stay at the root; the plugin's skills, agents and hooks go
in `plugin/`; Python goes in `backend/`.

## Organise by domain, not by technical layer

- `measures/`: Measures computed from the code, never by the LLM. `measure_project()` in
  `project_measures.py` is the entry point; `python_units.py` lists the units (functions and
  methods) from `ast`; one module per tool (`function_measures.py` for lizard,
  `cognitive_complexity.py` for complexipy) attaches its numbers to those units;
  `unit_interfacing.py` turns each unit's parameter count into a Measure;
  `unit_scope.py` finds which names a unit binds and which it takes from its module;
  `module_state.py` counts the module-level mutable objects each unit reads or writes;
  `hidden_dependencies.py` counts what each unit obtains itself instead of receiving
  (project classes it instantiates, standard-library clients, the clock, the environment,
  other modules' module-level objects); `project_definitions.py` indexes the project's
  top-level classes and objects, and `import_bindings.py` resolves the names imports bind;
  `parsed_file.py` parses each file once and finds its code lines; `file_volume.py` counts
  them; `duplication.py` finds 6-line blocks repeated across files; `module_coupling.py`
  resolves imports to project files and counts each file's fan-in;
  `production_test_split.py` decides which files are test code; `file_scope.py` narrows a
  project's Measures to one file; `measure_cache.py` keeps a project's Measures until one of
  its Python files changes; `commit_measures.py` measures a project at a git commit and lists
  the Python files changed since (the only module that reads git history).
- `ratings/`: Risk profiles and Ratings computed from the Measures, never by the LLM.
  `risk_profiles.py` holds the risk bands, `system_property_ratings.py` the Rating tables
  (published and calibrated), `characteristic_ratings.py` the mapping onto Characteristics,
  `file_profile.py` one file's Risk profiles and banded functions without a Rating,
  `rating_changes.py` compares two sets of Measures (Ratings, bands, fan-in); every
  threshold is a constant citing its source.
- `evaluation/`: the evaluation harness. `evaluation_set.py` loads the Evaluation set and
  checks out each project at its pinned commit, or a planted file as a patched worktree;
  `planted_defect_set.py` loads the planted-defect set and its kinds,
  `planted_defect_checks.py` checks that a patch did what its kind requires;
  `planted_defect_scores.py` scores one Approach against another on them by the planted-defect
  criteria, with the rows, the pass-share guard and the claim they make in
  `planted_defect_rows.py`; one module per runnable Approach (`size_only.py`, `ratings_only.py`,
  `claude_code_skill.py`, which also runs Claude Code without the plugin, with the
  SonarQube plugin, with the skill's rubric alone and with the Measures alone) turns a file
  into Findings;
  `sonarqube_server.py` scans checkouts into a local SonarQube server and configures its MCP
  server;
  `recorded_findings.py` appends them to JSONL and loads them back, including the removed
  DeepAgents agent's;
  `approach_runs.py` runs an Approach over the set and skips what is already recorded;
  `agreement.py` holds Krippendorff's alpha, `evaluation_scores.py` scores every Approach
  (leniency, stability, cost), `score_report.py` prints it,
  `framing_flips.py` counts Verdicts that flip when the prompt claims the code passed static
  analysis, and the natural flips between Runs without the claim;
  `evidence_checks.py` checks that cited Evidence exists in the checkout;
  `approach_comparison.py` compares Claude Code with the plugin against without it by the
  success criteria; `paired_comparison.py` compares two Approaches' counts row by row, with
  intervals from `paired_bootstrap.py` and p-values from `paired_permutation.py`; and
  `comparison_report.py` prints it.
  `rating_calibration.py` derives five-level Rating limits from the Calibration set's Risk
  profiles.
- `mcp_server.py`: the MCP server (`maintainability-lens mcp`, stdio) that serves the
  Measures and Ratings to Claude Code. MCP only: the work happens in `measures/` and
  `ratings/`.
- `edit_hook.py`: the Claude Code `PostToolUse` hook (`maintainability-lens edit-hook`) that
  tells Claude about functions an edit moved into a high or very high risk band. Hook input
  and output only: the work happens in `measures/` and `ratings/`.
- `schemas.py`: the shared core types.
- A new capability gets its own package or module; never grow a catch-all.

## Dependency direction

```
cli, mcp_server, edit_hook ──> evaluation ──> measures, ratings ──> schemas
```

- Imports only point down; no cycles. If two packages need the same code, move it down
  (usually into `schemas`), never import sideways.

## Boundaries

- Each package exposes its public API in `__init__.py` (`__all__`); the rest is internal.
  `__init__.py` re-exports, it doesn't hold the implementation.
- One thin adapter per external system: `claude` in `evaluation/claude_code_skill.py`; git in
  `measures/commit_measures.py` (history) and `evaluation/evaluation_set.py` (checkouts of
  the Evaluation set and of planted files); SonarQube (its scanner and MCP server, through
  Docker) in `evaluation/sonarqube_server.py`. Nothing else talks to these systems directly.
- `config.py` is the only module in `backend/src/` that reads settings from `os.environ`; today
  that is the edit check's switch. Everything else comes as CLI flags or MCP tool arguments.

## Size and focus

One responsibility per file. Review any file over ~300 lines or function over ~50 lines.

## Known deviations

Existing code that predates these rules. Don't copy these patterns, and don't fix them as a
side effect of other work: each gets its own PR. Delete the line once it is fixed.

None right now.

## Before adding something

1. Which package owns it? If none fits, does it deserve a new one?
2. Do its imports follow the direction above?
3. Is its name greppable and unique (see `naming.md`)?
4. Is there a test file mirroring it?
5. Does it need a new setting? Prefer a CLI flag or tool argument; see Boundaries.
