# What the plugin adds: a check of its computed numbers

Written on 2026-12-22, before any check below was run. No check uses Claude.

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
