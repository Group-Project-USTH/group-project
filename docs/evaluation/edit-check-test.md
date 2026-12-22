# Does the edit check leave less high-risk code? A small test

Planned on 2026-12-22, before any Run. Step 1 was run the same day and the test stopped there, by
its own rule: see [the result](#result-2026-12-22). Everything between here and that section is the
plan and how the script was tried out before the Runs.

## Why

When Claude edits a Python file, the plugin measures it and tells Claude about each function the
edit moved into a high or very high risk band. Claude alone gets no such message. We have not
tested whether it changes the code Claude leaves behind.

The studies so far asked about judging existing code, and found no better detection
([`held-out-study-results.md`](held-out-study-results.md),
[`second-held-out-study-results.md`](second-held-out-study-results.md)). This one is about writing
code. It is too small to prove anything: it decides whether a larger test is worth its cost.

## The tasks

Three real commits, taken from the commits replayed in
[`computed-numbers-check.md`](computed-numbers-check.md). Each adds tests, and in each the author's
own change moved one function into the high band, so there is something for the check to catch.

| Project, commit | Task | The author's change |
|---|---|---|
| asgiref `a50968a52` | Limit how many times a request header may repeat | `run_wsgi_app`: 21 to 37 lines |
| sqlparse `5ca50a2ee` | Split `BEGIN TRANSACTION` statements correctly | `_change_splitlevel`: complexity 20 to 24 |
| tornado `d9c7bd20b` | Refuse body headers in responses that have no body | `_validate_headers`: 18 to 33 lines |

Checked without Claude: on Python 3.12 each commit's tests fail on the code before it and pass
after it. They were picked because the check has a chance to act, so the result says nothing
about how often it would help on ordinary tasks.

## The Runs

- Each Run starts from the code before the commit, with the commit's tests already added. The
  folder has no git history and no copy of the author's change, and Claude gets no web tools.
- The request says what the change must do and which tests must pass. It is the same for both
  Approaches and does not mention maintainability, size or complexity.
- **With the plugin** and **without the plugin**: Claude Code with `claude-opus-5-6`, the same
  version, tools and settings, 2 Runs per task each.
- **Step 1, 6 Runs:** without the plugin. If fewer than 2 of them leave a new high-risk function,
  stop: plain Claude leaves too little to improve.
- **Step 2, 6 Runs:** with the plugin.
- At most 12 Runs, each limited to 15 minutes and $3 of usage at API prices. A Run that fails for a
  technical reason, such as a usage limit, is repeated. One that reaches its own limit counts as it is.

## What is compared

Before scoring, the test files are put back as they were.

1. **New high-risk functions:** production functions that `rate_changes` reports as moved into the
   high or very high band, compared with the starting code.
2. **Tests:** the commit's test file passes, and the project's whole suite has no failure that the
   starting code did not have.

Also reported, not judged: how often the edit check spoke and whether Claude then changed that
function, lines and functions added, cost and time per Run, and every final diff.

## What decides

A larger test is worth planning only if both hold:

- With the plugin, the 6 Runs leave at most half as many new high-risk functions as without.
- With the plugin, the tests pass in at least as many Runs as without.

Otherwise we stop and write that in the README.

## What it can and cannot show

- **Can:** a first sign that Claude acts on the message and still finishes the task.
- **Cannot:** that the code is better to maintain. The check reports the same limits we count, so
  Claude could meet them by splitting a function badly. That is why the diffs are kept to be read.
- **Cannot:** which part of the plugin did it, unless Claude used only the edit check. Any other use
  of the plugin is reported.
- Claude may know these projects, and perhaps the sqlparse and asgiref changes themselves. That is
  the same for both Approaches.

## The script

`scripts/run_edit_check_test.py`, with the three requests in `backend/evaluation/edit_check_tasks.json`.
From `backend/`:

```bash
uv run python ../scripts/run_edit_check_test.py prepare --clones <clones> --output <folder>
uv run python ../scripts/run_edit_check_test.py run --approach without-plugin --clones <clones> --output <folder>  # step 1, uses Claude
uv run python ../scripts/run_edit_check_test.py run --approach with-plugin --clones <clones> --output <folder>     # step 2, uses Claude
uv run python ../scripts/run_edit_check_test.py score --clones <clones> --output <folder>
```

`<clones>` holds the projects' clones, named `asgiref`, `sqlparse` and `tornado`.

Tried on 2026-12-22 without Claude usage. On the authors' own changes it finds exactly the three
functions in the table above, and all tests pass. With real Claude Code and a fake local API that
asks for fixed tool calls:

- With the plugin, the edit check's message reaches Claude. At first it did not: the check failed
  after a normal install, which is fixed in #116. The Runs need that fix.
- Claude cannot read or write outside its folder, use the network, or see from its folder's path
  which Approach it is.
- A crash is repeated, a time limit is recorded, and starting again skips finished Runs.

## Before any Run

1. This plan is merged.
2. A script that prepares the folders, runs Claude and scores the result gets its own PR, with the
   three requests in it, and is tried on the authors' own changes, which costs nothing.
3. The user gives the go-ahead for step 1, and again for step 2.

## Result, 2026-12-22

**Stopped after step 1.** Without the plugin, 1 of the 6 Runs left a new high-risk function. The plan
asks for at least 2 before going on, so step 2 was not run and the plugin was not tried.

| Task | Run | New high-risk functions | Tests | Production lines added | Functions added | Cost at API prices |
|---|---|---|---|---|---|---|
| asgiref | 1 | 0 | pass | 60 | 2 | $0.35 |
| asgiref | 2 | 0 | pass | 57 | 2 | $0.33 |
| sqlparse | 1 | 0 | pass | 34 | 1 | $0.37 |
| sqlparse | 2 | 1: `_change_splitlevel`, complexity 20 to 24 | pass | 17 | 0 | $0.33 |
| tornado | 1 | 0 | pass | 28 | 1 | $0.49 |
| tornado | 2 | 0 | pass | 30 | 1 | $0.57 |

Claude Code 2.1.355 with `claude-opus-5-6`, $2.45 in all, each Run 57 to 146 seconds.

- The authors' own changes left one high-risk function in all three tasks. Claude, not asked for
  short functions, put the new code in a function of its own in 5 of 6 Runs.
- The one it left is the authors' case too: the same function, with the same complexity.
- **What this shows:** on these three tasks plain Claude leaves little for the edit check to catch,
  although they were picked to give it something.
- **What it does not show:** that the edit check is useless. It was not tried, and longer tasks,
  other code or another model could leave more. Six Runs are too few for a rate.
