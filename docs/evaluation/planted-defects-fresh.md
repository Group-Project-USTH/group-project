# Success criteria: the fresh planted-defect set

Fixed on 2026-12-16, before any Run on the fresh originals and before any fresh planted
defect is written.

The first planted-defect set ([`planted-defects.md`](planted-defects.md)) found no overall
difference between Claude Code with the plugin and without it, and found the plugin worse on
the not-measured kinds. Its Findings showed Claude with the plugin naming a defect and then
passing the Characteristic because its Rating was good. The `evaluate` skill was changed on
2026-12-16 to ask the question Claude without the plugin is asked (would you accept the code
without rework?) and to say that a good Rating never outweighs a defect read in the code
([`success-criteria.md`](success-criteria.md), "Corrected on 2026-12-16").

That change was made after reading the first set's results, so the first set can't test it.
This set uses new original files and new planted defects.

## The Approaches

All three run with the settings of [`success-criteria.md`](success-criteria.md), without the
claim, with the same Claude Code version and `claude-opus-5-5`:

- **the skill after the change**: this repo with the 2026-12-16 `evaluate` skill;
- **the skill before the change**: this repo at commit `827e25b`;
- **Claude Code without the plugin**.

## The original files

1. **Drawn like the Evaluation set.** `scripts/select_evaluation_set.py` with seed 20261216,
   the 30 Evaluation set files excluded, ids `N01` onwards, from the same six projects at the
   same commits. The strata and per-project limit are the Evaluation set's. It found 26
   files, because requests, httpx and tqdm have few files left once the Evaluation set's
   are excluded. They are listed in `backend/evaluation/fresh_originals.json`.
2. **Each Approach runs 5 times on each original.** Runs 0 to 2 select, Runs 3 and 4 are the
   baseline, as in the first set. An original is eligible for a Characteristic when at least
   2 of its first 3 Runs pass it, for all three Approaches
   (`scripts/select_planted_defect_originals.py`, seed 0).
3. **The same ten kinds, rules and walk** as [`planted-defects.md`](planted-defects.md):
   3 planted files per kind, alternating measured and not-measured kinds, an original
   carrying both kinds of its Characteristic only when the eligible originals run out, and
   then the other kind's skipped originals. If a kind still has fewer than 3, it has fewer;
   the count is reported.

## The planted defects

- **Written by an agent that has not seen the skill change**, its diff, this document's
  hypothesis, or any Finding. It gets the kind table and the rules of
  [`planted-defects.md`](planted-defects.md), and the list of eligible originals per
  Characteristic.
- Stored as `backend/evaluation/fresh_planted_defect_set.json` and
  `backend/evaluation/fresh_planted_defects/`, checked with `check-planted-defects`.
- **The user reviews every patch before any planted Run.**

## What is compared

The rows, pooling, bootstrap (10,000 resamples of the originals, seed 0, 95% percentile
interval) and decision rule of [`planted-defects.md`](planted-defects.md), computed by
`score-planted-defects`. A difference counts only if the interval excludes zero.

Judged, in this order:

1. **The skill after the change against Claude Code without the plugin.** This is the claim
   the project needs: Claude is more often right with the plugin.
2. **The skill after the change against the skill before it.** This shows whether the change,
   rather than the new set, made any difference.

Reported, not judged: the skill before the change against Claude Code without the plugin,
which checks whether the first set's result repeats on new files.

## Hypothesis, written before any Run

- On the measured kinds, the skill after the change is better than without the plugin, as
  the skill before it was on the first set.
- On the not-measured kinds, the skill after the change ties with Claude Code without the
  plugin and is better than the skill before it.
- Its baseline fail share on the originals is higher than the skill before the change,
  because it no longer leans on good Ratings. Detection subtracts the baseline, so this
  costs it nothing it hasn't earned.

## What a result can claim

The limits in [`planted-defects.md`](planted-defects.md) apply: planted defects are cleaner
than real ones, and Claude writes them. The skill change was shaped by the first set's
Findings, but neither its wording nor any example names a planted kind. Every number is
reported, including those where the plugin loses or there is no difference.

## Added on 2026-12-16, after the patches were written and before any planted Run

- **The walk:** a skipped original keeps the turn; the turn passes to the other kind only
  after a defect is planted. This is how the first set's walk went (its modifiability order
  offered F28 and then F08 to scattered literals). Two agents first read it as strict
  alternation by position and redid their walks.
- **28 planted files, not 30.** Scattered literals has 1: no other eligible original has a
  named constant used in 3 places. The other nine kinds have 3 each. That is about 420 planted
  Runs for the three Approaches.
- No Findings were read while writing or choosing the patches.

## Results, 2026-12-17

All 420 planted Runs recorded a Finding for every Characteristic (140 per Approach, 5 Runs
each on the 28 planted files). The 28 planted files come from 19 originals. Rows are computed
by `score-planted-defects`. The skill after the change against the skill before it needs
`--approach` and `--against` (PR #91), because both record as `claude-code-skill`. In the
tables below, "after" is the skill after the change, "before" the skill before it and
"without" Claude Code without the plugin.

### 1. The skill after the change against Claude Code without the plugin (judged)

| Row | after | without | difference | 95% interval | outcome |
|---|---|---|---|---|---|
| detection | 70.7% | 59.3% | +11.4 pt | -0.5 to +23.0 | no difference |
| pointing | 72.9% | 59.3% | +13.6 pt | +3.2 to +24.1 | after is better |
| detection, measured kinds | 75.3% | 56.0% | +19.3 pt | -2.3 to +36.4 | no difference |
| pointing, measured kinds | 78.7% | 56.0% | +22.7 pt | +4.6 to +37.8 | after is better |
| detection, not-measured kinds | 65.4% | 63.1% | +2.3 pt | -5.6 to +9.6 | no difference |
| pointing, not-measured kinds | 66.2% | 63.1% | +3.1 pt | -4.0 to +10.0 | no difference |

### 2. The skill after the change against the skill before it (judged)

| Row | after | before | difference | 95% interval | outcome |
|---|---|---|---|---|---|
| detection | 70.7% | 57.1% | +13.6 pt | -1.2 to +26.2 | no difference |
| pointing | 72.9% | 60.7% | +12.1 pt | -0.9 to +23.4 | no difference |
| detection, measured kinds | 75.3% | 73.3% | +2.0 pt | -20.0 to +20.0 | no difference |
| pointing, measured kinds | 78.7% | 73.3% | +5.3 pt | -15.4 to +21.3 | no difference |
| detection, not-measured kinds | 65.4% | 38.5% | +26.9 pt | +10.0 to +45.7 | after is better |
| pointing, not-measured kinds | 66.2% | 46.2% | +20.0 pt | +4.4 to +38.7 | after is better |

### 3. The skill before the change against Claude Code without the plugin (reported)

| Row | before | without | difference | 95% interval |
|---|---|---|---|---|
| detection | 57.1% | 59.3% | -2.1 pt | -16.6 to +12.3 |
| detection, measured kinds | 73.3% | 56.0% | +17.3 pt | +5.0 to +32.9 |
| detection, not-measured kinds | 38.5% | 63.1% | -24.6 pt | -43.7 to -9.1 |

This repeats the first set's result on new files: the skill before the change helps on the
measured kinds and hurts on the rest.

### Reported, not judged

| Row | after | before | without |
|---|---|---|---|
| baseline: fail share on the primary Characteristic | 3.6% | 3.6% | 0.0% |
| collateral, planted minus baseline | -8.2% | 2.8% | 4.5% |
| cost per Run | $0.27 | $0.26 | $0.17 |

Detection per kind, after / before / without (3 planted files each, scattered literals 1):

| Kind | after | before | without |
|---|---|---|---|
| hub | 100% | 100% | 100% |
| private reach-in | 80% | 33% | 87% |
| long parameter list | 67% | 80% | 13% |
| hard-coded specialisation | 60% | 27% | 47% |
| long function | 83% | 67% | 67% |
| meaningless names | 100% | 60% | 100% |
| copied block | 100% | 100% | 100% |
| scattered literals | 40% | 40% | 20% |
| tangled branching | 27% | 20% | 0% |
| hard-wired dependency | 30% | 33% | 33% |

### Against the hypothesis

- **Measured kinds, after better than without:** partly. Pointing is better; detection is
  +19.3 pt, but its interval reaches -2.3 pt.
- **Not-measured kinds, after ties with without and beats before:** as written.
- **After has a higher baseline fail share than before:** not borne out. Both are 3.6% on
  the eligible originals, which were chosen because most of their Runs pass.

### What the result can claim

- Of the six judged rows, the skill after the change beats Claude Code without the plugin on
  two and loses none. It is the first planted-defect result where the plugin is better on a
  judged row.
- The change made the difference on the not-measured kinds, where the skill before it lost.
- The set is small: 19 originals and one scattered-literals defect. Per-kind intervals are
  wide, and testability is weak for all three Approaches.
- **The skill after the change is stricter on the originals.** On all 26 fresh originals it
  passes 68% of Characteristics, against 76% for the skill before and 86% without the
  plugin; on modifiability it passes 31%, against 72% and 69%. Detection subtracts each
  Approach's own baseline, so this does not inflate it. But no Run here shows whether those
  extra fails are right or false alarms.

### Re-scored on 2026-12-17 (exploratory)

The decision rule for planted-defect comparisons changed on 2026-12-17
([`planted-defects.md`](planted-defects.md), "Changed on 2026-12-17"). Under it, none of the
judged rows above counts as a difference: detection, the primary row, is +11.4 pt with p 0.125
for the skill after the change against Claude Code without the plugin. Pointing with the
baseline subtracted is +10.0 pt (Holm-adjusted p 0.789). The re-scored rows are in that
section. The results above stand as recorded under the rule this set was registered with.
