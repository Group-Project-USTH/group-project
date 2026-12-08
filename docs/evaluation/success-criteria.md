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

## What a result can claim

- If the plugin wins on 1, 2 or 3, Claude is **more reliable** with the plugin: steadier,
  harder to talk round, or better grounded.
- None of 1 to 5 shows that a Verdict is **right**. That needs files whose right answer is
  known: the planted-defect set, which gets its own criteria in this folder before it is
  built.
- Every number is reported, including those where the plugin loses or there is no
  difference.
