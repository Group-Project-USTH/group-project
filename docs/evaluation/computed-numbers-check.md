# What the plugin adds: a check of its computed numbers

Planned on 2026-12-22, before any check below was run, and run the same day. No check uses
Claude. The results are [at the end](#results-2026-12-22); everything above them is the plan as
it was fixed.

## Why

Two held-out studies asked whether Claude finds more defects with the plugin. The first did not
support it ([`held-out-study-results.md`](held-out-study-results.md)). The second met its
criterion, but both Approaches had flagged every Planted defect, so it does not show better
finding ([`second-held-out-study-results.md`](second-held-out-study-results.md)). We stop
detection studies here.

What is left is what Claude alone does not give: Measures and Ratings computed by code. A rough
text search of the recorded Findings, made before this plan (413 Runs of each Approach), found a
complexity value quoted 939 times with the plugin and once without. The skill asks Claude to use
the Measures, so this shows that the numbers reach the Findings, not that the Verdicts are better.

Numbers are worth adding only if they are repeatable, right, and not noisy. This checks that.

## The checks

On the 20 projects behind the second held-out study's originals, at their pinned commits. None is
in the Calibration set or the Evaluation set.

| | Check | Holds when |
|---|---|---|
| 1 | **Repeatable.** Measure and rate each project three times, in separate processes with different hash seeds. | Every output is identical, for all 20 projects. |
| 2 | **Right.** Compare each production function's cyclomatic complexity with radon, its parameter count with ruff (`PLR0913`), and its lines of code with a count from Python's own tokenizer. | For each of the three, of the functions that either side puts in the high or very high risk band, at least 80% are put there by both. |
| 3 | **Not noisy.** Replay up to 20 recent commits per project through the comparison behind `rate_changes`: the newest non-merge commits, up to the pinned one, that change a production Python file. | At most 10% of the functions reported as moved into the high or very high band are false alarms: the same function, unchanged, only moved or renamed. |
| 4 | **Lengths Claude states.** In the recorded Findings of both Approaches, take each function length stated for a named function and compare it with the computed one. | Not judged. The median error and the share within 10% are reported. |

Also reported, not judged: the share of functions with exactly equal values in check 2, with the
reasons for the disagreements in the high bands; and in check 3 the share of commits with at least
one report, and the reports per commit.

- ruff leaves out `*args` and `**kwargs`, which our Measure counts, so parameters are compared on
  functions without them, and ruff's exemption for names starting with `_` is turned off.
- radon runs through `uvx`, outside the project: no new dependency.
- Check 4 uses the Findings on original files only, from the Evaluation set and both held-out
  sets, where the name matches exactly one function of the evaluated file.
- In check 4 a stated length counts as right if it is within 10% of either the lines of code or
  the first-to-last line span, because a Finding does not say which it means.
- In check 3, "unchanged" means the same syntax tree, leaving out the function's own name, and
  that the commit did not add a copy: a copied function is a real new one.
- A check that fails is reported as failed. If the cause is a bug in our code, the fix gets its
  own PR and the check is run again, with both results shown.

## What the result can claim

- If checks 1 to 3 hold: the plugin gives Claude repeatable, independently confirmed numbers, and
  its change reports are rarely false alarms.
- **Not** that Claude's Verdicts are more often right with the plugin.
- **Not** that its Verdicts are steadier. In the first held-out study, 86.5% of pairs kept one
  Verdict in every Run with the plugin, against 96.9% without. The skill has changed since and
  this has not been measured again.
- Duplication, fan-in, module state and hidden dependencies are covered by check 1 only.

## After it

1. The results go in this file, and README's "Is it any good?" section states what both held-out
   studies and this check found, including what did not hold.
2. A possible next step, with its own plan and go-ahead because it uses Claude: whether the edit
   check leaves fewer high-risk functions after coding tasks, with all tests still passing.

## Results, 2026-12-22

| | Check | Result | Outcome |
|---|---|---|---|
| 1 | Repeatable | identical output for 20 of 20 projects | holds |
| 2 | Right: cyclomatic complexity, against radon 6.0.1 | 140 of 145 high or very high on both sides, 96.6% | holds |
| 2 | Right: parameters, against ruff | 779 of 784, 99.4% | holds |
| 2 | Right: lines of code, against the tokenizer | 837 of 2,005, 41.7% | **fails as written** |
| 3 | Not noisy | 6 false alarms in 61 reported functions, 9.8% | holds, barely |
| 4 | Lengths Claude states, without the plugin | 89 lengths, median error 1.2%, all within 10% | not judged |
| 4 | Lengths Claude states, with the plugin | 415 lengths, all exactly the Measure | not judged |

Everything below was worked out after the results were seen.

**Check 2, lines of code.** Our Measure leaves out docstrings and the plan did not say so, so the
tokenizer count included them. Without docstrings the two agree on 837 of 915, 91.5%, which would
hold. All 78 left are functions with a function inside: we count the inner function's body only
for the inner function. The per-function rule was not written down; `backend/README.md` now has it.

**Check 2, exactly equal values.**

| | Functions compared | Equal | Why the rest differ |
|---|---|---|---|
| Complexity | 18,795 | 96.1% | in 526 of 727, radon's extra count is exactly the number of `assert`s |
| Parameters | 18,774 | 96.6% | all 638 are `@overload` stubs, which ruff skips |
| Lines of code, without docstrings | 18,867 | 95.8% | 767 of 784 have a function inside |

**Check 3.** 41 of the 400 commits (10.3%) had a report, with 1 to 8 functions each.

- With 61 functions the share is uncertain, and the outcome hangs on one of them. babel's
  `_tokenize` was renamed with small edits, so the rule for "unchanged" does not catch it. Counting
  it gives 7 of 61, 11.5%, over the limit.
- One of the 6 false alarms was only reformatted: it went from 30 to 32 lines with the same syntax
  tree. The other 5 were moved or renamed.
- Of the rest, 39 functions grew into a worse band and 16, `_tokenize` among them, were new. Some
  crossed a limit by a line or two, such as 30 to 31 lines. Whether a reviewer would want those
  reports was not checked.

**Check 4 does not favour the plugin.** Claude alone states lengths less often (89 against 415, in
391 Runs each), but when it does, they are right. The plugin's numbers are not a correction of
wrong ones.

**Two flaws found in our code**, each for its own PR:

- A `tests.py` at a project's root counts as production code (jsonpatch).
- `@overload` stubs count as functions, though they are only type signatures. 5 of the 638 are in
  the high band for unit interfacing.

Fixing either can move the calibrated Rating limits, so the calibration has to be run again.

**After both fixes** (#110 and #111, the same day), the calibration was run again
([`rating-calibration.md`](rating-calibration.md)) and so was check 3. Its result is the same: 41
of 400 commits with a report, 6 false alarms in 61 functions. The fixes removed no false alarm.

4 of the 6 have one cause, a third flaw. aiofiles defines the same function twice, in an
`if`/`else` on the Python version. When a commit adds the new definition above the old one,
`rate_changes` paired same-named functions in file order, so it took the old, unchanged one for a
new function.

**After the third fix**, same-named functions whose lines of code, complexity and parameter count
are all unchanged are matched first, and only the rest are paired in file order. The flaw was found
on these 400 commits, so check 3 was also run on commits not used before: the next 20 of each
project, just older than the first 20.

| Commits | Code | Commits with a report | False alarms |
|---|---|---|---|
| The first 400 | before the fix | 41 | 6 of 61, 9.8% |
| The first 400 | after it | 41 | 3 of 60, 5.0% |
| The next 400 | before the fix | 41 | 192 of 513, 37.4% |
| The next 400 | after it | 41 | 192 of 513, 37.4% |

- **On the new commits check 3 fails.** The fix changes nothing there: every report is the same
  with and without it.
- 188 of the 192 are in files the commit renamed: 181 in one playwright commit that moved a whole
  package, 7 in one aiofiles commit. `rate_changes` did not follow renamed files, so every function
  in one counted as new. This is a fourth flaw.
- In files that were not renamed it is 4 of 322, 1.2%. That split was made after the result, and
  262 of the 322 come from two playwright commits that added generated or ported code.
- One of aiofiles' 4 false alarms is left on the first 400: the old definition was also
  reformatted, so its lines of code changed.

**After the fourth fix**, a function in a file that git detects as renamed is compared with the one
in the old file. The flaw was found on the second 400 commits, so check 3 was run on a third 400,
again the next 20 of each project. No report there is in a renamed file, so 30 older commits were
added, all that rename a production file: up to 20 per project, older than the first 60.

| Commits | Commits with a report, after | False alarms before the fix | After it |
|---|---|---|---|
| The first 400 | 41 | 3 of 60, 5.0% | 3 of 60, 5.0% |
| The second 400 | 39 | 192 of 513, 37.4% | 4 of 322, 1.2% |
| The third 400, not used before | 40 | 4 of 102, 3.9% | 4 of 102, 3.9% |
| 30 that rename files, not used before | 10 | 39 of 54, 72.2% | 8 of 21, 38.1% |

- **On the third 400 check 3 holds**, with or without the fix.
- The 30 commits were picked for their renames, so their share says nothing about commits in
  general. All 8 false alarms left are functions moved into another file, as when a file is split.
  `rate_changes` still counts those as new.
- A file moved without telling git (`mv`, not yet added) is not detected as renamed either.
- For both, `removed_units` lists the old function, and the review skill tells Claude to compare
  the two before reporting a problem. How well Claude does that was not checked.

**With lizard 1.26.2** (2026-12-23), checks 1 and 2 and two of the check 3 replays were run again
on the same projects:

| Check | Result |
|---|---|
| 1, repeatable | identical output for 20 of 20 projects |
| 2, complexity against radon | 140 of 145, 96.6% |
| 2, parameters against ruff | 779 of 779, 100%, since `@overload` stubs are no longer units |
| 2, lines of code without docstrings | 830 of 905, 91.7%; 830 of 1,994, 41.6%, with them |
| 3, the first 400 commits | 3 false alarms in 60 |
| 3, the third 400 commits | 4 false alarms in 102 |

Version 1.26.1 gave no numbers for 487 of the 18,659 production functions, 458 of them in narwhals;
1.26.2 gives them for all.

### What can be said

- **Can:** the plugin gives Claude numbers that come out the same every time, and whose complexity
  and parameter counts other tools confirm. Lines of code are confirmed only with docstrings left
  out, which was settled after the result. Claude alone almost never states complexity or parameter
  counts.
- **Can:** its change reports are infrequent, about one commit in ten.
- **Can:** on ordinary commits, few of those reports are false alarms: 4 of 102 on commits not used
  to find or fix a flaw.
- **Cannot:** the same for commits that move functions between files.
- **Cannot:** that Claude alone gets lengths wrong, or anything the plan already ruled out.

### Reproduce

From `backend/`, with each project cloned at its pinned commit and about 400 commits of history:

```bash
uv run python ../scripts/check_measure_repeatability.py <projects...>                   # check 1, 1 minute
uv run python ../scripts/compare_measures_with_other_tools.py <output.json> <projects...>  # check 2, 1 minute
uv run python ../scripts/replay_commit_changes.py <output.json> <projects...>           # check 3, 30 seconds
uv run python ../scripts/replay_commit_changes.py <output.json> <projects...> --skip-newest-commits 20  # the second 400; 40 for the third
uv run python ../scripts/replay_commit_changes.py <output.json> <projects...> --skip-newest-commits 60 --only-renaming-commits  # the 30
uv run python ../scripts/compare_stated_function_lengths.py <settings.json>             # check 4
```
