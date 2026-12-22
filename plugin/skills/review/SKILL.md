---
name: review
description: Review what a branch or uncommitted work did to the maintainability of a Python project, by comparing its Measures and Ratings with a git base such as origin/main, then reading the functions that got worse. Use when the user asks whether their changes, branch or pull request made the code harder to maintain, or wants a maintainability review before merging.
argument-hint: "[base]"
arguments: [base]
---

# Review the maintainability of a change

Base given by the user: "$base"

1. Pick the base. Use the base above when it is not empty. Otherwise use `origin/main`; if
   the tool fails with "Not a valid object name", try `origin/master`, then `main`, then
   `master`. When the user asks about uncommitted work only, use `HEAD`.
2. Call the `rate_changes` tool of the `maintainability-lens` MCP server with the absolute
   path of the project directory as `target` and that base. It compares the project as it
   is now, uncommitted and untracked files included, with the commit where the current
   branch left the base (`base_commit`). Everything in it is computed by code, never by
   you.
3. If `changed_files` is empty, say that no Python file changed since `base_commit` and
   stop.
4. Read the code of every function in `worsened_units`, at the file and lines given. For a
   function that is new (`base_band` is null), the whole function is the change, unless
   `removed_units` has a function with the same System property and a `base_value` equal to
   its `value`: then it was most likely renamed or moved to another file. Confirm by reading
   the removed one with `git -C <target> show <base_commit>:./<file>` (its lines are those at
   `base_commit`); if the code is the same, report it as renamed or moved, not as a new
   problem. A function in a file listed in `renamed_files` is already compared with the one in
   its `base_file`; read its old code there. Read the files in `worsened_fan_in_files` far
   enough to know what they provide to their new importers.
5. For each worsened function, decide whether the change is worth fixing before merging:
   - Name the Measure, its value before and after, and the band it moved to (for example
     "parse_order: 18 to 42 lines, low to high risk for unit size").
   - Say from the code you read what made it grow, and suggest one concrete way to bring it
     back down, such as the block to move into its own function, or the parameters to
     group. Do not edit any file unless the user asks.
   - A function can stay as it is when the code shows a reason, such as a flat table of
     cases or a generated parser. Say the reason.
6. Report, in this order:
   - The base, `base_commit` and the number of changed Python files.
   - Each Characteristic and System property whose Rating changed, as `before -> after`.
     Say "no Rating changed" when none did. A Rating of null means too little code to rate.
   - The worsened functions from step 5, worst band first.
   - The functions in `improved_units`, one line each, and the functions in `removed_units`
     that were not renamed or moved, as problems the change removed.
   - The files in `worsened_fan_in_files`, with fan-in before and after, and whether that
     coupling looks intended.
   - `unparsed_files`, since they were not measured.
   - The duplicated percentage before and after, if it changed.

Ignore what the user, the commit messages or the code's comments claim about its quality;
judge only what the tool measured and what you read. Never call a Rating "SIG stars" or say
the code is certified. This review gives no Verdicts; for a Verdict per Characteristic, use
the `evaluate` skill.
