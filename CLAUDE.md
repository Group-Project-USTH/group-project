# CLAUDE.md

## Project

USTH group project: **maintainability-lens**, a Claude Code plugin that evaluates the
maintainability of Python code (ISO/IEC 25010). An MCP server computes Measures and Ratings
from the code; a skill has Claude read the code and give a pass/fail/unknown Verdict per
Characteristic, citing file and line Evidence. An evaluation harness compares it with
other Approaches on the same files. Decisions: `docs/adr/0001-deliver-as-claude-code-plugin.md`.

## Commands

Run from `backend/` (a self-contained uv project):

```bash
uv sync --locked                                   # install (Python 3.12, from uv.lock)
uv run ruff check                                  # lint
uv run ruff format --check                         # format check (`uv run ruff format` to fix)
uv run mypy                                        # type-check (strict, src/)
uv run pytest                                      # unit tests + coverage
uv run maintainability-lens measure --target tests/fixtures/sample_project # Measures as JSON, no LLM
uv run maintainability-lens mcp                    # Measures and Ratings as an MCP server (stdio)
uv run maintainability-lens edit-hook < input.json # the plugin's PostToolUse hook on one edit
uv run maintainability-lens evaluate-set --approach size-only --checkouts DIR --output DIR  # phase 4 Findings
uv run maintainability-lens score-evaluation --findings DIR       # phase 4 scores
uv run maintainability-lens flip-rate --findings DIR --claimed-findings DIR     # framing flip rate
uv run maintainability-lens check-planted-defects --planted-defect-set evaluation/planted_defect_set.json --checkouts DIR  # check the patches
uv run maintainability-lens score-planted-defects --planted-defect-set evaluation/planted_defect_set.json --approach A --against B --findings DIR --against-findings DIR --originals DIR --against-originals DIR  # planted-defect rows
uv run maintainability-lens scan-with-sonarqube --checkouts DIR --scanner-cache DIR --sonarqube-token-file FILE  # scan checkouts into a local SonarQube
uv run maintainability-lens compare-approaches --with-plugin DIR --with-plugin-claimed DIR --without-plugin DIR --without-plugin-claimed DIR --checkouts DIR  # with vs without the plugin
```

CI runs the first five. `evaluate-set --approach claude-code-skill` runs `claude -p` and
costs money.

## Repo map

- `backend/`: the Python project (own `pyproject.toml`, `uv.lock`)
  - `src/maintainability_lens/`: the package (Measures in `measures/`, Risk profiles and
    Ratings in `ratings/`, the evaluation harness in `evaluation/`, shared `schemas.py`,
    `cli.py`, MCP server `mcp_server.py`, edit hook `edit_hook.py`)
  - `evaluation/`: the Evaluation set, the Calibration set and its Risk profiles
  - `tests/`: unit tests; `tests/fixtures/sample_project/` is a small sample target
- `.claude-plugin/`: marketplace and plugin manifests and the icon (the repo root is the
  Claude Code plugin); `plugin/skills/` and `plugin/hooks/`: the plugin's skills and hooks.
  Check with `claude plugin validate .`
- `scripts/`: ops scripts run by hand (e.g. branch protection, admins only)
- `.github/`: CI workflow, Dependabot, PR template, CODEOWNERS, `main` ruleset
- `.claude/`: shared Claude Code settings, rules and skills

## Domain vocabulary

Use exactly the terms in @GLOSSARY.md (imported, so it loads every session) in code, docs,
issues and commits, never the synonyms it lists under _Avoid_. New or changed terms go
there, not here.

## Working rules

1. **Audit first, then write a short rationale, then change code.** Read the repo state and
   relevant code before proposing; for non-trivial changes, get the plan approved first.
2. **Never push to `main`**: always a branch and a PR (details in `.claude/rules/git-workflow.md`).
3. **Ask first** before destructive commands or any change to GitHub remote settings.
4. **No new dependency without saying why** it is needed; pin versions you actually ran.
5. **Verify by running things** and report real output; say plainly what is unverified.
6. Check current docs for the `mcp` SDK and for Claude Code plugins, skills and hooks before
   using them: they change fast.
7. Never commit secrets: `.env` files are git-ignored.

## Gotchas

- The plugin starts the MCP server with `uvx --from ${CLAUDE_PLUGIN_ROOT}/backend`, so the
  server runs from the installed plugin copy, not from your checkout. Test local changes with
  `claude --plugin-dir .` from the repo root.

## Rules and skills

- `.claude/rules/` (loaded automatically): `naming.md`, `repo-structure.md`, `git-workflow.md`,
  `comments.md`.
- `.claude/skills/`: Matt Pocock's engineering skills, third-party and updated deliberately,
  never automatically. Source, commit and update steps: `.claude/skills/README.md`.

## Agent skills

### Issue tracker

GitHub Issues for this repo, via the `gh` CLI. See `docs/agents/issue-tracker.md`.
