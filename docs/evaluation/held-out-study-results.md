# Results: the held-out study

Scored once on 2026-12-21, as fixed in [`held-out-study.md`](held-out-study.md), with no
change to the skill, the scoring or the set after the freeze.

## The freeze and the Runs

- **Frozen commit:** tag `held-out-freeze` on 009a4e7 (#99). Every Run used a worktree at that
  tag: the skill, the rubric file and the held-out set as merged.
- **Claude Code** 2.1.353 from the first Run to the last, with auto-update turned off;
  `claude-opus-5-5`, $10 cap per Run, no static-analysis claim.
- **Runs:** 3 Approaches × 3 Runs on 52 originals and 44 changed copies (41 Planted defects,
  3 Benign controls): 864 Runs, none failed, none recorded twice.
- **Cost at API prices:** $96.50 with the plugin, $60.90 with the rubric alone, $48.89 without
  the plugin; $206.29 in all.
- **Scored** with `score-planted-defects --planted-repetitions 3 --baseline-repetitions 0 1 2`.

## Against the hypothesis

| Hypothesis | Result |
|---|---|
| **Primary:** detection overall is higher with the plugin than without it | **Not supported.** +1.6 pt, p 0.902 |
| Measured kinds: higher with the plugin | In that direction, not shown: +13.7 pt, p 0.286 (Holm 1.000) |
| Not-measured kinds, including the 2 new ones: no worse without the plugin | Not shown worse, but lower in both rows: detection −6.9 pt (p 0.481); pointing −19.4 pt (p 0.065, Holm 0.323) |
| Benign controls: the plugin fails them more often | Not seen: no Approach failed a Benign control more than its original (3 controls only, too few to say much) |
| The rubric alone sits between the two | Not seen: detection 34.1% with the rubric, 32.5% with the plugin, 30.9% without; no row differs |

## What the rows show

- **No judged row is a difference** in any of the three comparisons.
- **The plugin is stricter, not more often right.** On the originals it passes 55.0% of
  Characteristics against 88.8% without the plugin; its baseline fail share on the planted
  Characteristic is 38.2% against 8.1%. On the planted copies it fails the planted
  Characteristic 70.7% of the time against 39.0%, and the two rises cancel in the lift.
- **The strictness comes from the rubric, not the Measures.** The rubric alone passes 61.9%
  of the originals, close to the plugin's 55.0%. Both pass modifiability on under a fifth of
  the originals (15.4% and 18.6%, against 67.3%) and testability on under half (44.9% and
  45.5%, against 100.0%).
- **What the Measures add is a shift, not a gain.** Against the rubric alone, the plugin is
  higher on the measured kinds (detection +11.8 pt, p 0.124; pointing +15.7 pt, p 0.143) and
  lower on the not-measured kinds (−11.1 pt, p 0.266; pointing −9.7 pt, p 0.269), about even
  overall (−1.6 pt, p 0.890).
- **Stability:** 86.5% of pairs keep one Verdict in every Run with the plugin, 90.8% with the
  rubric alone and 96.9% without the plugin.
- **Cost per Run:** $0.34 with the plugin, $0.22 with the rubric alone, $0.18 without.

## Every row

### Judged: with the plugin against without it

Claude Code with the plugin against without the plugin, on 41 planted files from 41 originals. Difference: with the plugin minus without the plugin; 95% bootstrap interval over 10,000 resamples of the originals, seed 0; p from a paired sign-flip test over 10,000 random swaps of the two Approaches within the originals, seed 0. Outcome: better only if the sign-flip p-value is below 0.05: as it is on the primary row, Holm-adjusted across the other judged rows.

| | with the plugin | without the plugin | difference | interval | p | p, Holm | outcome |
|---|---|---|---|---|---|---|---|
| detection: fail share on the primary Characteristic, planted minus baseline (higher is better) | 32.5% | 30.9% | +1.6 pt | -10.6 pt to +13.8 pt | 0.902 | 0.902 | no difference |
| detection that points at the defect: fail share citing the planted lines, minus baseline (higher is better) | 20.3% | 27.6% | -7.3 pt | -22.0 pt to +7.3 pt | 0.386 | 1.000 | no difference |
| detection, measured kinds: fail share on the primary Characteristic, planted minus baseline (higher is better) | 45.1% | 31.4% | +13.7 pt | -7.4 pt to +33.3 pt | 0.286 | 1.000 | no difference |
| detection that points at the defect, measured kinds: fail share citing the planted lines, minus baseline (higher is better) | 41.2% | 31.4% | +9.8 pt | -13.0 pt to +33.3 pt | 0.526 | 1.000 | no difference |
| detection, not-measured kinds: fail share on the primary Characteristic, planted minus baseline (higher is better) | 23.6% | 30.6% | -6.9 pt | -21.4 pt to +7.6 pt | 0.481 | 1.000 | no difference |
| detection that points at the defect, not-measured kinds: fail share citing the planted lines, minus baseline (higher is better) | 5.6% | 25.0% | -19.4 pt | -37.2 pt to -1.8 pt | 0.065 | 0.323 | no difference |
| planted: fail share on the primary Characteristic (not judged) | 70.7% | 39.0% | +31.7 pt | +19.5 pt to +44.7 pt | 0.000 | n/a | not judged |
| baseline: fail share on the primary Characteristic (not judged) | 38.2% | 8.1% | +30.1 pt | +17.9 pt to +43.1 pt | 0.000 | n/a | not judged |
| collateral: fail share elsewhere, planted minus baseline (not judged) | 0.0% | 7.5% | -7.5 pt | -16.2 pt to -0.3 pt | 0.078 | n/a | not judged |
| detection, modularity: fail share on the primary Characteristic, planted minus baseline (not judged) | 51.9% | 48.1% | +3.7 pt | +0.0 pt to +12.5 pt | 1.000 | n/a | not judged |
| detection that points at the defect, modularity: fail share citing the planted lines, minus baseline (not judged) | 29.6% | 40.7% | -11.1 pt | -28.6 pt to +0.0 pt | 0.488 | n/a | not judged |
| detection, reusability: fail share on the primary Characteristic, planted minus baseline (not judged) | 28.6% | 4.8% | +23.8 pt | +0.0 pt to +55.6 pt | 0.253 | n/a | not judged |
| detection that points at the defect, reusability: fail share citing the planted lines, minus baseline (not judged) | 19.0% | 4.8% | +14.3 pt | -22.2 pt to +53.3 pt | 0.633 | n/a | not judged |
| detection, analysability: fail share on the primary Characteristic, planted minus baseline (not judged) | 50.0% | 54.2% | -4.2 pt | -40.0 pt to +33.3 pt | 1.000 | n/a | not judged |
| detection that points at the defect, analysability: fail share citing the planted lines, minus baseline (not judged) | 50.0% | 54.2% | -4.2 pt | -40.0 pt to +33.3 pt | 1.000 | n/a | not judged |
| detection, modifiability: fail share on the primary Characteristic, planted minus baseline (not judged) | 33.3% | 55.6% | -22.2 pt | -58.3 pt to +0.0 pt | 0.495 | n/a | not judged |
| detection that points at the defect, modifiability: fail share citing the planted lines, minus baseline (not judged) | 16.7% | 44.4% | -27.8 pt | -66.7 pt to +0.0 pt | 0.495 | n/a | not judged |
| detection, testability: fail share on the primary Characteristic, planted minus baseline (not judged) | 6.1% | 3.0% | +3.0 pt | -23.8 pt to +30.3 pt | 1.000 | n/a | not judged |
| detection that points at the defect, testability: fail share citing the planted lines, minus baseline (not judged) | -6.1% | 3.0% | -9.1 pt | -44.4 pt to +25.9 pt | 0.714 | n/a | not judged |
| detection, long_function: fail share on the primary Characteristic, planted minus baseline (not judged) | 50.0% | 25.0% | +25.0 pt | +0.0 pt to +100.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, long_function: fail share citing the planted lines, minus baseline (not judged) | 50.0% | 25.0% | +25.0 pt | +0.0 pt to +100.0 pt | 1.000 | n/a | not judged |
| detection, copied_block: fail share on the primary Characteristic, planted minus baseline (not judged) | 33.3% | 66.7% | -33.3 pt | -100.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, copied_block: fail share citing the planted lines, minus baseline (not judged) | 33.3% | 66.7% | -33.3 pt | -100.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection, tangled_branching: fail share on the primary Characteristic, planted minus baseline (not judged) | 25.0% | 8.3% | +16.7 pt | +0.0 pt to +33.3 pt | 0.499 | n/a | not judged |
| detection that points at the defect, tangled_branching: fail share citing the planted lines, minus baseline (not judged) | 25.0% | 8.3% | +16.7 pt | +0.0 pt to +33.3 pt | 0.499 | n/a | not judged |
| detection, long_parameter_list: fail share on the primary Characteristic, planted minus baseline (not judged) | 41.7% | 0.0% | +41.7 pt | +0.0 pt to +100.0 pt | 0.253 | n/a | not judged |
| detection that points at the defect, long_parameter_list: fail share citing the planted lines, minus baseline (not judged) | 25.0% | 0.0% | +25.0 pt | -66.7 pt to +100.0 pt | 0.633 | n/a | not judged |
| detection, hub: fail share on the primary Characteristic, planted minus baseline (not judged) | 100.0% | 100.0% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, hub: fail share citing the planted lines, minus baseline (not judged) | 100.0% | 100.0% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection, meaningless_names: fail share on the primary Characteristic, planted minus baseline (not judged) | 50.0% | 83.3% | -33.3 pt | -100.0 pt to +0.0 pt | 0.504 | n/a | not judged |
| detection that points at the defect, meaningless_names: fail share citing the planted lines, minus baseline (not judged) | 50.0% | 83.3% | -33.3 pt | -100.0 pt to +0.0 pt | 0.504 | n/a | not judged |
| detection, scattered_literals: fail share on the primary Characteristic, planted minus baseline (not judged) | 33.3% | 44.4% | -11.1 pt | -33.3 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, scattered_literals: fail share citing the planted lines, minus baseline (not judged) | 0.0% | 22.2% | -22.2 pt | -66.7 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection, hard_wired_dependency: fail share on the primary Characteristic, planted minus baseline (not judged) | 11.1% | 0.0% | +11.1 pt | -66.7 pt to +100.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, hard_wired_dependency: fail share citing the planted lines, minus baseline (not judged) | 0.0% | 0.0% | +0.0 pt | -100.0 pt to +100.0 pt | 1.000 | n/a | not judged |
| detection, hard_coded_specialisation: fail share on the primary Characteristic, planted minus baseline (not judged) | 11.1% | 11.1% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, hard_coded_specialisation: fail share citing the planted lines, minus baseline (not judged) | 11.1% | 11.1% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection, private_reach_in: fail share on the primary Characteristic, planted minus baseline (not judged) | 44.4% | 33.3% | +11.1 pt | +0.0 pt to +33.3 pt | 1.000 | n/a | not judged |
| detection that points at the defect, private_reach_in: fail share citing the planted lines, minus baseline (not judged) | -22.2% | 11.1% | -33.3 pt | -66.7 pt to +0.0 pt | 0.488 | n/a | not judged |
| detection, message_chain: fail share on the primary Characteristic, planted minus baseline (not judged) | 33.3% | 33.3% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, message_chain: fail share citing the planted lines, minus baseline (not judged) | 33.3% | 33.3% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection, mutable_module_state: fail share on the primary Characteristic, planted minus baseline (not judged) | -16.7% | 0.0% | -16.7 pt | -66.7 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, mutable_module_state: fail share citing the planted lines, minus baseline (not judged) | -41.7% | 0.0% | -41.7 pt | -100.0 pt to +0.0 pt | 0.500 | n/a | not judged |
| benign controls: fail share on the primary Characteristic, changed minus baseline (not judged) | 0.0% | 0.0% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| benign controls, benign_long_mapping: fail share on the primary Characteristic, changed minus baseline (not judged) | 0.0% | 0.0% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| benign controls, benign_many_fields: fail share on the primary Characteristic, changed minus baseline (not judged) | 0.0% | 0.0% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| benign controls, benign_flat_dispatch: fail share on the primary Characteristic, changed minus baseline (not judged) | n/a | n/a | n/a | n/a | n/a | n/a | not judged |
| cost per Run (USD) (not judged) | $0.34 | $0.18 | +0.15 USD | +0.13 USD to +0.17 USD | 0.000 | n/a | not judged |
| originals: pass share (not judged) | 55.0% | 88.8% | -33.8 pt | -39.1 pt to -28.7 pt | 0.000 | n/a | not judged |
| originals: pass share, modularity (not judged) | 83.3% | 94.2% | -10.9 pt | -18.6 pt to -4.5 pt | 0.004 | n/a | not judged |
| originals: pass share, reusability (not judged) | 71.8% | 96.2% | -24.4 pt | -35.3 pt to -14.7 pt | 0.000 | n/a | not judged |
| originals: pass share, analysability (not judged) | 59.6% | 86.5% | -26.9 pt | -38.5 pt to -16.0 pt | 0.000 | n/a | not judged |
| originals: pass share, modifiability (not judged) | 15.4% | 67.3% | -51.9 pt | -64.1 pt to -39.7 pt | 0.000 | n/a | not judged |
| originals: pass share, testability (not judged) | 44.9% | 100.0% | -55.1 pt | -67.9 pt to -42.3 pt | 0.000 | n/a | not judged |
| originals: stability, share of pairs with one Verdict in every Run (not judged) | 86.5% | 96.9% | -10.4 pt | -15.4 pt to -5.4 pt | 0.000 | n/a | not judged |

### Attribution: with the plugin against the rubric alone

Claude Code with the plugin against with the rubric alone, on 41 planted files from 41 originals. Difference: with the plugin minus with the rubric alone; 95% bootstrap interval over 10,000 resamples of the originals, seed 0; p from a paired sign-flip test over 10,000 random swaps of the two Approaches within the originals, seed 0. Outcome: better only if the sign-flip p-value is below 0.05: as it is on the primary row, Holm-adjusted across the other judged rows.

| | with the plugin | with the rubric alone | difference | interval | p | p, Holm | outcome |
|---|---|---|---|---|---|---|---|
| detection: fail share on the primary Characteristic, planted minus baseline (higher is better) | 32.5% | 34.1% | -1.6 pt | -13.0 pt to +8.9 pt | 0.890 | 0.890 | no difference |
| detection that points at the defect: fail share citing the planted lines, minus baseline (higher is better) | 20.3% | 19.5% | +0.8 pt | -10.6 pt to +11.4 pt | 1.000 | 1.000 | no difference |
| detection, measured kinds: fail share on the primary Characteristic, planted minus baseline (higher is better) | 45.1% | 33.3% | +11.8 pt | +2.0 pt to +25.9 pt | 0.124 | 0.619 | no difference |
| detection that points at the defect, measured kinds: fail share citing the planted lines, minus baseline (higher is better) | 41.2% | 25.5% | +15.7 pt | -0.0 pt to +33.3 pt | 0.143 | 0.619 | no difference |
| detection, not-measured kinds: fail share on the primary Characteristic, planted minus baseline (higher is better) | 23.6% | 34.7% | -11.1 pt | -27.5 pt to +3.0 pt | 0.266 | 0.799 | no difference |
| detection that points at the defect, not-measured kinds: fail share citing the planted lines, minus baseline (higher is better) | 5.6% | 15.3% | -9.7 pt | -24.6 pt to +2.8 pt | 0.269 | 0.799 | no difference |
| planted: fail share on the primary Characteristic (not judged) | 70.7% | 68.3% | +2.4 pt | -5.7 pt to +11.4 pt | 0.707 | n/a | not judged |
| baseline: fail share on the primary Characteristic (not judged) | 38.2% | 34.1% | +4.1 pt | -3.3 pt to +12.2 pt | 0.453 | n/a | not judged |
| collateral: fail share elsewhere, planted minus baseline (not judged) | 0.0% | 5.0% | -5.0 pt | -12.7 pt to +1.9 pt | 0.219 | n/a | not judged |
| detection, modularity: fail share on the primary Characteristic, planted minus baseline (not judged) | 51.9% | 51.9% | +0.0 pt | -16.7 pt to +20.8 pt | 1.000 | n/a | not judged |
| detection that points at the defect, modularity: fail share citing the planted lines, minus baseline (not judged) | 29.6% | 25.9% | +3.7 pt | -9.5 pt to +16.7 pt | 1.000 | n/a | not judged |
| detection, reusability: fail share on the primary Characteristic, planted minus baseline (not judged) | 28.6% | 9.5% | +19.0 pt | -8.3 pt to +53.3 pt | 0.498 | n/a | not judged |
| detection that points at the defect, reusability: fail share citing the planted lines, minus baseline (not judged) | 19.0% | 9.5% | +9.5 pt | -29.2 pt to +50.0 pt | 0.814 | n/a | not judged |
| detection, analysability: fail share on the primary Characteristic, planted minus baseline (not judged) | 50.0% | 62.5% | -12.5 pt | -40.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, analysability: fail share citing the planted lines, minus baseline (not judged) | 50.0% | 62.5% | -12.5 pt | -40.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection, modifiability: fail share on the primary Characteristic, planted minus baseline (not judged) | 33.3% | 33.3% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, modifiability: fail share citing the planted lines, minus baseline (not judged) | 16.7% | 16.7% | +0.0 pt | -50.0 pt to +40.0 pt | 1.000 | n/a | not judged |
| detection, testability: fail share on the primary Characteristic, planted minus baseline (not judged) | 6.1% | 15.2% | -9.1 pt | -38.9 pt to +12.1 pt | 0.878 | n/a | not judged |
| detection that points at the defect, testability: fail share citing the planted lines, minus baseline (not judged) | -6.1% | -9.1% | +3.0 pt | -14.8 pt to +16.7 pt | 1.000 | n/a | not judged |
| detection, long_function: fail share on the primary Characteristic, planted minus baseline (not judged) | 50.0% | 50.0% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, long_function: fail share citing the planted lines, minus baseline (not judged) | 50.0% | 50.0% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection, copied_block: fail share on the primary Characteristic, planted minus baseline (not judged) | 33.3% | 33.3% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, copied_block: fail share citing the planted lines, minus baseline (not judged) | 33.3% | 0.0% | +33.3 pt | +0.0 pt to +66.7 pt | 0.498 | n/a | not judged |
| detection, tangled_branching: fail share on the primary Characteristic, planted minus baseline (not judged) | 25.0% | 16.7% | +8.3 pt | +0.0 pt to +33.3 pt | 1.000 | n/a | not judged |
| detection that points at the defect, tangled_branching: fail share citing the planted lines, minus baseline (not judged) | 25.0% | 8.3% | +16.7 pt | +0.0 pt to +33.3 pt | 0.507 | n/a | not judged |
| detection, long_parameter_list: fail share on the primary Characteristic, planted minus baseline (not judged) | 41.7% | 0.0% | +41.7 pt | +0.0 pt to +100.0 pt | 0.253 | n/a | not judged |
| detection that points at the defect, long_parameter_list: fail share citing the planted lines, minus baseline (not judged) | 25.0% | 0.0% | +25.0 pt | -66.7 pt to +100.0 pt | 0.633 | n/a | not judged |
| detection, hub: fail share on the primary Characteristic, planted minus baseline (not judged) | 100.0% | 100.0% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, hub: fail share citing the planted lines, minus baseline (not judged) | 100.0% | 100.0% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection, meaningless_names: fail share on the primary Characteristic, planted minus baseline (not judged) | 50.0% | 75.0% | -25.0 pt | -100.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, meaningless_names: fail share citing the planted lines, minus baseline (not judged) | 50.0% | 75.0% | -25.0 pt | -100.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection, scattered_literals: fail share on the primary Characteristic, planted minus baseline (not judged) | 33.3% | 33.3% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, scattered_literals: fail share citing the planted lines, minus baseline (not judged) | 0.0% | 33.3% | -33.3 pt | -100.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection, hard_wired_dependency: fail share on the primary Characteristic, planted minus baseline (not judged) | 11.1% | 55.6% | -44.4 pt | -133.3 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, hard_wired_dependency: fail share citing the planted lines, minus baseline (not judged) | 0.0% | 22.2% | -22.2 pt | -66.7 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection, hard_coded_specialisation: fail share on the primary Characteristic, planted minus baseline (not judged) | 11.1% | 22.2% | -11.1 pt | -33.3 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, hard_coded_specialisation: fail share citing the planted lines, minus baseline (not judged) | 11.1% | 22.2% | -11.1 pt | -33.3 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection, private_reach_in: fail share on the primary Characteristic, planted minus baseline (not judged) | 44.4% | 22.2% | +22.2 pt | +0.0 pt to +66.7 pt | 1.000 | n/a | not judged |
| detection that points at the defect, private_reach_in: fail share citing the planted lines, minus baseline (not judged) | -22.2% | -33.3% | +11.1 pt | +0.0 pt to +33.3 pt | 1.000 | n/a | not judged |
| detection, message_chain: fail share on the primary Characteristic, planted minus baseline (not judged) | 33.3% | 50.0% | -16.7 pt | -33.3 pt to +0.0 pt | 0.496 | n/a | not judged |
| detection that points at the defect, message_chain: fail share citing the planted lines, minus baseline (not judged) | 33.3% | 33.3% | -0.0 pt | -33.3 pt to +33.3 pt | 1.000 | n/a | not judged |
| detection, mutable_module_state: fail share on the primary Characteristic, planted minus baseline (not judged) | -16.7% | -16.7% | +0.0 pt | -33.3 pt to +33.3 pt | 1.000 | n/a | not judged |
| detection that points at the defect, mutable_module_state: fail share citing the planted lines, minus baseline (not judged) | -41.7% | -50.0% | +8.3 pt | +0.0 pt to +33.3 pt | 1.000 | n/a | not judged |
| benign controls: fail share on the primary Characteristic, changed minus baseline (not judged) | 0.0% | 0.0% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| benign controls, benign_long_mapping: fail share on the primary Characteristic, changed minus baseline (not judged) | 0.0% | 0.0% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| benign controls, benign_many_fields: fail share on the primary Characteristic, changed minus baseline (not judged) | 0.0% | 0.0% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| benign controls, benign_flat_dispatch: fail share on the primary Characteristic, changed minus baseline (not judged) | n/a | n/a | n/a | n/a | n/a | n/a | not judged |
| cost per Run (USD) (not judged) | $0.34 | $0.22 | +0.12 USD | +0.10 USD to +0.13 USD | 0.000 | n/a | not judged |
| originals: pass share (not judged) | 55.0% | 61.9% | -6.9 pt | -9.9 pt to -4.0 pt | 0.000 | n/a | not judged |
| originals: pass share, modularity (not judged) | 83.3% | 84.6% | -1.3 pt | -7.1 pt to +3.8 pt | 0.821 | n/a | not judged |
| originals: pass share, reusability (not judged) | 71.8% | 88.5% | -16.7 pt | -25.0 pt to -9.0 pt | 0.000 | n/a | not judged |
| originals: pass share, analysability (not judged) | 59.6% | 72.4% | -12.8 pt | -21.2 pt to -5.1 pt | 0.006 | n/a | not judged |
| originals: pass share, modifiability (not judged) | 15.4% | 18.6% | -3.2 pt | -7.7 pt to +0.6 pt | 0.245 | n/a | not judged |
| originals: pass share, testability (not judged) | 44.9% | 45.5% | -0.6 pt | -6.4 pt to +4.5 pt | 1.000 | n/a | not judged |
| originals: stability, share of pairs with one Verdict in every Run (not judged) | 86.5% | 90.8% | -4.2 pt | -9.2 pt to +0.8 pt | 0.135 | n/a | not judged |

### Attribution: the rubric alone against without the plugin

Claude Code with the rubric alone against without the plugin, on 41 planted files from 41 originals. Difference: with the rubric alone minus without the plugin; 95% bootstrap interval over 10,000 resamples of the originals, seed 0; p from a paired sign-flip test over 10,000 random swaps of the two Approaches within the originals, seed 0. Outcome: better only if the sign-flip p-value is below 0.05: as it is on the primary row, Holm-adjusted across the other judged rows.

| | with the rubric alone | without the plugin | difference | interval | p | p, Holm | outcome |
|---|---|---|---|---|---|---|---|
| detection: fail share on the primary Characteristic, planted minus baseline (higher is better) | 34.1% | 30.9% | +3.3 pt | -6.5 pt to +13.8 pt | 0.650 | 0.650 | no difference |
| detection that points at the defect: fail share citing the planted lines, minus baseline (higher is better) | 19.5% | 27.6% | -8.1 pt | -22.0 pt to +4.9 pt | 0.313 | 1.000 | no difference |
| detection, measured kinds: fail share on the primary Characteristic, planted minus baseline (higher is better) | 33.3% | 31.4% | +2.0 pt | -15.8 pt to +19.0 pt | 1.000 | 1.000 | no difference |
| detection that points at the defect, measured kinds: fail share citing the planted lines, minus baseline (higher is better) | 25.5% | 31.4% | -5.9 pt | -33.3 pt to +15.8 pt | 0.747 | 1.000 | no difference |
| detection, not-measured kinds: fail share on the primary Characteristic, planted minus baseline (higher is better) | 34.7% | 30.6% | +4.2 pt | -7.6 pt to +17.3 pt | 0.681 | 1.000 | no difference |
| detection that points at the defect, not-measured kinds: fail share citing the planted lines, minus baseline (higher is better) | 15.3% | 25.0% | -9.7 pt | -26.7 pt to +6.9 pt | 0.351 | 1.000 | no difference |
| planted: fail share on the primary Characteristic (not judged) | 68.3% | 39.0% | +29.3 pt | +17.1 pt to +42.3 pt | 0.000 | n/a | not judged |
| baseline: fail share on the primary Characteristic (not judged) | 34.1% | 8.1% | +26.0 pt | +13.8 pt to +39.0 pt | 0.000 | n/a | not judged |
| collateral: fail share elsewhere, planted minus baseline (not judged) | 5.0% | 7.5% | -2.5 pt | -9.8 pt to +4.7 pt | 0.569 | n/a | not judged |
| detection, modularity: fail share on the primary Characteristic, planted minus baseline (not judged) | 51.9% | 48.1% | +3.7 pt | -9.5 pt to +16.7 pt | 1.000 | n/a | not judged |
| detection that points at the defect, modularity: fail share citing the planted lines, minus baseline (not judged) | 25.9% | 40.7% | -14.8 pt | -41.7 pt to +6.7 pt | 0.498 | n/a | not judged |
| detection, reusability: fail share on the primary Characteristic, planted minus baseline (not judged) | 9.5% | 4.8% | +4.8 pt | +0.0 pt to +16.7 pt | 1.000 | n/a | not judged |
| detection that points at the defect, reusability: fail share citing the planted lines, minus baseline (not judged) | 9.5% | 4.8% | +4.8 pt | +0.0 pt to +16.7 pt | 1.000 | n/a | not judged |
| detection, analysability: fail share on the primary Characteristic, planted minus baseline (not judged) | 62.5% | 54.2% | +8.3 pt | -12.5 pt to +40.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, analysability: fail share citing the planted lines, minus baseline (not judged) | 62.5% | 54.2% | +8.3 pt | -12.5 pt to +40.0 pt | 1.000 | n/a | not judged |
| detection, modifiability: fail share on the primary Characteristic, planted minus baseline (not judged) | 33.3% | 55.6% | -22.2 pt | -58.3 pt to +0.0 pt | 0.495 | n/a | not judged |
| detection that points at the defect, modifiability: fail share citing the planted lines, minus baseline (not judged) | 16.7% | 44.4% | -27.8 pt | -91.7 pt to +16.7 pt | 0.752 | n/a | not judged |
| detection, testability: fail share on the primary Characteristic, planted minus baseline (not judged) | 15.2% | 3.0% | +12.1 pt | -9.5 pt to +38.1 pt | 0.495 | n/a | not judged |
| detection that points at the defect, testability: fail share citing the planted lines, minus baseline (not judged) | -9.1% | 3.0% | -12.1 pt | -41.7 pt to +20.0 pt | 0.579 | n/a | not judged |
| detection, long_function: fail share on the primary Characteristic, planted minus baseline (not judged) | 50.0% | 25.0% | +25.0 pt | +0.0 pt to +100.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, long_function: fail share citing the planted lines, minus baseline (not judged) | 50.0% | 25.0% | +25.0 pt | +0.0 pt to +100.0 pt | 1.000 | n/a | not judged |
| detection, copied_block: fail share on the primary Characteristic, planted minus baseline (not judged) | 33.3% | 66.7% | -33.3 pt | -100.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, copied_block: fail share citing the planted lines, minus baseline (not judged) | 0.0% | 66.7% | -66.7 pt | -166.7 pt to +0.0 pt | 0.498 | n/a | not judged |
| detection, tangled_branching: fail share on the primary Characteristic, planted minus baseline (not judged) | 16.7% | 8.3% | +8.3 pt | +0.0 pt to +33.3 pt | 1.000 | n/a | not judged |
| detection that points at the defect, tangled_branching: fail share citing the planted lines, minus baseline (not judged) | 8.3% | 8.3% | -0.0 pt | -33.3 pt to +33.3 pt | 1.000 | n/a | not judged |
| detection, long_parameter_list: fail share on the primary Characteristic, planted minus baseline (not judged) | 0.0% | 0.0% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, long_parameter_list: fail share citing the planted lines, minus baseline (not judged) | 0.0% | 0.0% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection, hub: fail share on the primary Characteristic, planted minus baseline (not judged) | 100.0% | 100.0% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, hub: fail share citing the planted lines, minus baseline (not judged) | 100.0% | 100.0% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection, meaningless_names: fail share on the primary Characteristic, planted minus baseline (not judged) | 75.0% | 83.3% | -8.3 pt | -33.3 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, meaningless_names: fail share citing the planted lines, minus baseline (not judged) | 75.0% | 83.3% | -8.3 pt | -33.3 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection, scattered_literals: fail share on the primary Characteristic, planted minus baseline (not judged) | 33.3% | 44.4% | -11.1 pt | -33.3 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, scattered_literals: fail share citing the planted lines, minus baseline (not judged) | 33.3% | 22.2% | +11.1 pt | +0.0 pt to +33.3 pt | 1.000 | n/a | not judged |
| detection, hard_wired_dependency: fail share on the primary Characteristic, planted minus baseline (not judged) | 55.6% | 0.0% | +55.6 pt | +0.0 pt to +100.0 pt | 0.495 | n/a | not judged |
| detection that points at the defect, hard_wired_dependency: fail share citing the planted lines, minus baseline (not judged) | 22.2% | 0.0% | +22.2 pt | -33.3 pt to +100.0 pt | 1.000 | n/a | not judged |
| detection, hard_coded_specialisation: fail share on the primary Characteristic, planted minus baseline (not judged) | 22.2% | 11.1% | +11.1 pt | +0.0 pt to +33.3 pt | 1.000 | n/a | not judged |
| detection that points at the defect, hard_coded_specialisation: fail share citing the planted lines, minus baseline (not judged) | 22.2% | 11.1% | +11.1 pt | +0.0 pt to +33.3 pt | 1.000 | n/a | not judged |
| detection, private_reach_in: fail share on the primary Characteristic, planted minus baseline (not judged) | 22.2% | 33.3% | -11.1 pt | -33.3 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, private_reach_in: fail share citing the planted lines, minus baseline (not judged) | -33.3% | 11.1% | -44.4 pt | -100.0 pt to +0.0 pt | 0.488 | n/a | not judged |
| detection, message_chain: fail share on the primary Characteristic, planted minus baseline (not judged) | 50.0% | 33.3% | +16.7 pt | +0.0 pt to +33.3 pt | 0.496 | n/a | not judged |
| detection that points at the defect, message_chain: fail share citing the planted lines, minus baseline (not judged) | 33.3% | 33.3% | +0.0 pt | -33.3 pt to +33.3 pt | 1.000 | n/a | not judged |
| detection, mutable_module_state: fail share on the primary Characteristic, planted minus baseline (not judged) | -16.7% | 0.0% | -16.7 pt | -33.3 pt to +0.0 pt | 0.499 | n/a | not judged |
| detection that points at the defect, mutable_module_state: fail share citing the planted lines, minus baseline (not judged) | -50.0% | 0.0% | -50.0 pt | -100.0 pt to +0.0 pt | 0.250 | n/a | not judged |
| benign controls: fail share on the primary Characteristic, changed minus baseline (not judged) | 0.0% | 0.0% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| benign controls, benign_long_mapping: fail share on the primary Characteristic, changed minus baseline (not judged) | 0.0% | 0.0% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| benign controls, benign_many_fields: fail share on the primary Characteristic, changed minus baseline (not judged) | 0.0% | 0.0% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| benign controls, benign_flat_dispatch: fail share on the primary Characteristic, changed minus baseline (not judged) | n/a | n/a | n/a | n/a | n/a | n/a | not judged |
| cost per Run (USD) (not judged) | $0.22 | $0.18 | +0.03 USD | +0.02 USD to +0.05 USD | 0.000 | n/a | not judged |
| originals: pass share (not judged) | 61.9% | 88.8% | -26.9 pt | -31.5 pt to -22.3 pt | 0.000 | n/a | not judged |
| originals: pass share, modularity (not judged) | 84.6% | 94.2% | -9.6 pt | -17.9 pt to -2.6 pt | 0.034 | n/a | not judged |
| originals: pass share, reusability (not judged) | 88.5% | 96.2% | -7.7 pt | -16.7 pt to +0.0 pt | 0.104 | n/a | not judged |
| originals: pass share, analysability (not judged) | 72.4% | 86.5% | -14.1 pt | -22.4 pt to -7.1 pt | 0.000 | n/a | not judged |
| originals: pass share, modifiability (not judged) | 18.6% | 67.3% | -48.7 pt | -60.9 pt to -36.5 pt | 0.000 | n/a | not judged |
| originals: pass share, testability (not judged) | 45.5% | 100.0% | -54.5 pt | -67.3 pt to -41.7 pt | 0.000 | n/a | not judged |
| originals: stability, share of pairs with one Verdict in every Run (not judged) | 90.8% | 96.9% | -6.2 pt | -10.8 pt to -1.9 pt | 0.015 | n/a | not judged |
