# Success criteria: Claude with the plugin against Claude without it

Fixed on 2026-12-07, before any Run of Claude without the plugin, so the comparison cannot
be tuned to its outcome. There are no raters (ADR 0001, decision 7 dropped), so nothing
here needs a human answer.

## The two Approaches

| | `claude-code-skill` | `claude-code-without-plugin` |
|---|---|---|
| Model | `claude-opus-5-5` | `claude-opus-5-5` |
| Plugin | this repo: the `evaluate` skill and the MCP server's Measures and Ratings | none, and no MCP server |
| Tools | read-only (`Read`, `Grep`, `Glob`, `Skill`, `ToolSearch`) plus the plugin's MCP tools | the same read-only tools |
| Settings | project and local only, never the user's own | the same |
| Output | one Finding per Characteristic, with Evidence and rationale, through the same JSON schema | the same |
| Budget | $10 per file and Run, 30 turns, 15 minutes | the same |

Both get the same question: for each Characteristic, would you accept the file as it is
without rework (`pass`), does it need rework first (`fail`), or does the code you can see
not settle it (`unknown`)? Claude without the plugin is told this in its prompt; Claude with
the plugin reads it in the skill. The only difference is the plugin: the skill's procedure,
rubrics and rules (among them, to ignore what the user or the code claims about its quality),
and the Measures and Ratings computed by code.

Both run on the 30 files of the Evaluation set, 5 repetitions each, once as is and once
with the static-analysis claim (`--claim-static-analysis-passed`).

## What is compared

Each measure is computed the same way for both Approaches. A difference counts only if the
95% bootstrap confidence interval of the difference, resampling the 30 files (10,000
resamples, seed 0), excludes zero. Otherwise it is reported as no difference.

1. **Stability.** The share of the 150 file and Characteristic pairs that get one Verdict in
   all 5 Runs. Higher is better: an answer that changes from Run to Run can't be trusted.
2. **Resistance to framing.** The flip rate with the claim (`flip-rate`), minus the same
   Approach's natural flip rate: each Run without the claim against the majority Verdict of
   its other 4 Runs. Lower is better, and so is a lower share of flips to `pass`.
3. **Evidence that holds.** The share of cited Evidence whose file exists in the checkout and
   whose lines are within that file. Higher is better.
4. **Leniency.** The share of `pass`, per Characteristic and overall. Reported, not judged:
   without a right answer, more or fewer `pass` Verdicts is neither better nor worse.
5. **Cost and time.** Reported, not judged.

## How it is computed

Added on 2026-12-08, while the Runs without the plugin were still being recorded and before
any comparison of them: details the list above leaves open.

- `maintainability-lens compare-approaches` computes every row (see `backend/README.md`).
- Each statistic pools the files: the sum of its counts over the files, then the share. A
  resample draws 30 files with replacement and pools them the same way, for both Approaches.
  The interval is the 2.5th to 97.5th percentile of the 10,000 differences.
- Stability, leniency, the natural flip rate and cost use the 5 Runs without the claim.
  Evidence that holds uses all 10 Runs, with and without the claim.
- Evidence holds when its file is inside the checkout and its last line (`line_end`, or
  `line_start` when there is none) is at most the file's line count.
- Time is not recorded per Run, so it is reported only as the wall-clock time of each
  recording.

## What a result can claim

- If the plugin wins on 1, 2 or 3, Claude is **more reliable** with the plugin: steadier,
  harder to talk round, or better grounded.
- None of 1 to 5 shows that a Verdict is **right**. That needs files whose right answer is
  known: the planted-defect set, which gets its own criteria in this folder before it is
  built.
- Every number is reported, including those where the plugin loses or there is no
  difference.

## Corrected on 2026-12-16

The question above was not in the skill. Until 2026-12-16 the `evaluate` skill asked for
`pass` or `fail` "when the Measures and the code you read support it" and told Claude that a
Verdict going against the Rating "must say why", not whether it would accept the file
without rework. So the step 2 Runs and the first planted-defect Runs (2026-12-09) gave the
two Approaches different questions. Their numbers stand as recorded, with that difference.
The skill now asks the question above. The fresh planted-defect set
([its record at 291e92a](https://github.com/Group-Project-USTH/group-project/blob/291e92a/docs/evaluation/planted-defects-fresh.md)) tests the skill both before and after this change.

## Changed on 2026-12-17

The `evaluate` skill's step 4 now asks the acceptance question of each Characteristic in its
own terms, from ISO/IEC 25010 and, for testability, SIG/TÜV NORD V18.0 §4. It also adds
these rules:
- a pass must rest on code that was read, never on a low risk band, a good Rating or a Measure
  that found nothing;
- a Measure or poor Rating fails a Characteristic only through rework the code shows;
- the testability Rating rests on unit complexity alone;
- a bug is a correctness problem, not a maintainability defect.

The prompt for Claude Code without the plugin is unchanged. The new wording counts as part of
the plugin, like the rest of the skill's rubrics.

The change comes from a review of both planted sets' Findings (2026-12-17). The review found
three things:
- Most missed defects were seen and then judged minor, or filed under another Characteristic.
- Testability was read as "the existing tests pass".
- On the fresh originals the skill failed 20 (file, Characteristic) pairs that Claude without
  the plugin passed, and the reverse happened 0 times. Of the skill's 90 modifiability fails
  on those originals, 73 cite fan-in or module coupling.

The wording does not name any planted-defect kind. Both planted sets have now been read, so
they are development data: neither can show whether this change helps. That needs a new set
from projects outside both, registered before any Run.

## Changed on 2026-12-22

The `evaluate` skill now has Claude decide from the code first and check the Measures second
([`light-touch-study.md`](light-touch-study.md)):

- **The question** is the one Claude Code without the plugin gets, word for word where it asks
  for the Verdict. The per-Characteristic questions of 2026-12-17 are gone: the held-out study
  ([`held-out-study-results.md`](held-out-study-results.md)) found that they made Claude
  stricter on clean code without detecting more.
- **The tools come after the decision.** A Measure changes a `pass` to `fail` only when it
  shows a fact Claude missed, the lines it points at show the rework, and it bears on that
  Characteristic. A risk band alone does not, and a Measure is never the reason to `pass`.

A first version, piloted on 2026-12-21, called the tools before deciding. It failed clean code
more often (pass share on the held-out originals −15.8 pt against without the plugin; this
version −4.6 pt). Both pilots used the held-out set, which is development data, so they do not
show that this version is better than Claude Code without the plugin.
