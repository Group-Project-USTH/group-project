# Results: the second held-out study

Scored once on 2026-12-22, as fixed in [`light-touch-study.md`](light-touch-study.md) and its
amendment of 2026-12-22, with no change to the skill, the Measures, the scoring or the set
after the freeze.

**The claim is supported as it was fixed, but it does not show that the plugin finds more
defects.** With the plugin, Claude Code fails testability on more of the module state and
hard-wired dependency defects (+31.8 pt, p 0.040), and the guard holds. But both Approaches
flagged all 22 defects. Without the plugin, Claude cited 9 of them only under other
Characteristics, mostly modularity, and our skill names testability for these kinds, as our
answer key does.

## The freeze and the Runs

- **Frozen commit:** tag `second-held-out-freeze` on 1d9cdef (#107). Every Run used a worktree
  at that tag. The user reviewed the patches before it and dropped LP76.
- **Claude Code** 2.1.353 for every Run, with auto-update turned off; `claude-opus-5-5`, $10 cap
  per Run, no static-analysis claim.
- **Runs:** 2 Approaches × 1 Run on 85 originals and 22 Planted defects (20 mutable module
  state, 2 hard-wired dependency): 214 Runs, none failed, none recorded twice.
- **Cost at API prices:** $28.37 with the plugin, $18.79 without; $47.16 in all.
- **Scored** with `score-planted-defects --planted-repetitions 1 --baseline-repetitions 0
  --state-and-dependency-claim`.

## The two judged rows

| | With the plugin | Without | Difference | Interval | p | Outcome |
|---|---|---|---|---|---|---|
| **Primary:** detection on the two kinds | 63.6% | 31.8% | +31.8 pt | +9.1 to +54.5 | 0.040 | better |
| **Guard:** pass share on the 85 originals | 84.9% | 76.0% | +8.9 pt | +5.4 to +12.7 | | holds |

Reported beside the claim, as the amendment asks: on the originals, testability passes 80.0%
with the plugin and 83.5% without it (−3.5 pt, −9.4 to +1.2, p 0.369). The plugin failed 4
originals on testability that the other passed (L14, L17, L38 and L64), and passed 1 that it
failed (L48). Nobody has labelled these files, so which Verdicts are right is unknown.

## What the result means

Everything in this section was worked out after the score, from the recorded Findings. None of
it was planned or judged.

**Both Approaches find the defects; they file them differently.** Detection counts only a fail
on the defect's primary Characteristic, which for both kinds is testability.

| Planted defects, of 22 | With the plugin | Without |
|---|---|---|
| Failed on testability | 22 | 15 |
| Failed on testability, citing the planted lines | 22 | 13 |
| **Failed on any Characteristic, citing the planted lines** | **22** | **22** |
| Failed on modularity, citing the planted lines | 1 | 19 |

- In the 7 cases where Claude without the plugin passed testability (LP05, LP06, LP13, LP19,
  LP28, LP81 and LP83), it named the planted object and failed another Characteristic for it.
  In five of them its reason for the pass is that the object is cleared at the start of each
  call, so tests that run one after another stay isolated.
- The skill's table says that the module state and hidden dependencies Measures bear on
  testability only. The answer key says the same. So the row may show that Claude follows our
  mapping, not that it sees more. The study cannot tell these apart.
- That mapping is a choice. Shared module-level state is also a reasonable modularity fail.

**The primary row is fragile.** 9 of the 22 originals differ, 8 in the plugin's favour and 1
against. The exact p-value is 0.039. Without any one of the 8 it is 0.070. One of the 8, LP48,
comes from the baseline: both Approaches failed the changed copy, and only the one without the
plugin also failed the original. Each file had 1 Run, so chance between Runs is not measured.

**The plugin was not stricter this time.** In the first held-out study and the pilots, Claude
Code with the plugin passed fewer originals than without it. Here it passes more. The plugin's
share is close to the pilot's (84.2% then, 84.9% now); the share without it is lower (88.8%
then, 76.0% now). The prompt without the plugin is unchanged between the two freezes. Part of
the change is the files: 24 of these 85 are scripts, tooling or files at a project's root,
against 2 of the earlier 52, and Claude without the plugin passes 63.3% on those and 81.0% on
the rest. That does not explain all of it. Passing more is not shown to be more right, because
the originals are unlabelled.

## What can be said

- **Can:** on these two kinds, Claude Code with the plugin gives the Verdict our answer key
  expects, a testability fail, more often than without it, and passes no fewer of the originals.
- **Cannot:** that the plugin finds module state or hard-wired dependencies that Claude misses;
  that it raises fewer false alarms; that it is better at maintainability; or anything about the
  other ten kinds, which were not run.
- **Hard-wired dependency** has 2 defects and no difference (one of the two counts as detected
  for each Approach). The result rests on module state alone.

The amendment said, before the Runs, that success would mean "the plugin helps Claude catch
these two kinds". The table above shows that this is too strong.

## Every row with a value

The scorer's other rows need kinds, Benign controls or repeated Runs that this study did not
have.

| | with the plugin | without the plugin | difference | interval | p | p, Holm | outcome |
|---|---|---|---|---|---|---|---|
| detection, module state and hard-wired dependency kinds: fail share on the primary Characteristic, planted minus baseline (higher is better) | 63.6% | 31.8% | +31.8 pt | +9.1 pt to +54.5 pt | 0.040 | 0.040 | with the plugin is better |
| detection: fail share on the primary Characteristic, planted minus baseline (not judged) | 63.6% | 31.8% | +31.8 pt | +9.1 pt to +54.5 pt | 0.040 | n/a | not judged |
| detection that points at the defect: fail share citing the planted lines, minus baseline (not judged) | 63.6% | 22.7% | +40.9 pt | +18.2 pt to +63.6 pt | 0.012 | n/a | not judged |
| detection, not-measured kinds: fail share on the primary Characteristic, planted minus baseline (not judged) | 63.6% | 31.8% | +31.8 pt | +9.1 pt to +54.5 pt | 0.040 | n/a | not judged |
| detection that points at the defect, not-measured kinds: fail share citing the planted lines, minus baseline (not judged) | 63.6% | 22.7% | +40.9 pt | +18.2 pt to +63.6 pt | 0.012 | n/a | not judged |
| detection, targeted kinds: fail share on the primary Characteristic, planted minus baseline (not judged) | 63.6% | 31.8% | +31.8 pt | +9.1 pt to +54.5 pt | 0.040 | n/a | not judged |
| planted: fail share on the primary Characteristic (not judged) | 100.0% | 68.2% | +31.8 pt | +13.6 pt to +54.5 pt | 0.016 | n/a | not judged |
| baseline: fail share on the primary Characteristic (not judged) | 36.4% | 36.4% | +0.0 pt | -13.6 pt to +13.6 pt | 1.000 | n/a | not judged |
| collateral: fail share elsewhere, planted minus baseline (not judged) | 8.7% | 45.7% | -37.0 pt | -59.1 pt to -14.9 pt | 0.008 | n/a | not judged |
| detection, testability: fail share on the primary Characteristic, planted minus baseline (not judged) | 63.6% | 31.8% | +31.8 pt | +9.1 pt to +54.5 pt | 0.040 | n/a | not judged |
| detection that points at the defect, testability: fail share citing the planted lines, minus baseline (not judged) | 63.6% | 22.7% | +40.9 pt | +18.2 pt to +63.6 pt | 0.012 | n/a | not judged |
| detection, hard_wired_dependency: fail share on the primary Characteristic, planted minus baseline (not judged) | 50.0% | 50.0% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection that points at the defect, hard_wired_dependency: fail share citing the planted lines, minus baseline (not judged) | 50.0% | 50.0% | +0.0 pt | +0.0 pt to +0.0 pt | 1.000 | n/a | not judged |
| detection, mutable_module_state: fail share on the primary Characteristic, planted minus baseline (not judged) | 65.0% | 30.0% | +35.0 pt | +10.0 pt to +60.0 pt | 0.040 | n/a | not judged |
| detection that points at the defect, mutable_module_state: fail share citing the planted lines, minus baseline (not judged) | 65.0% | 20.0% | +45.0 pt | +19.0 pt to +70.0 pt | 0.012 | n/a | not judged |
| cost per Run (USD) (not judged) | $0.25 | $0.17 | +0.09 USD | +0.07 USD to +0.11 USD | 0.000 | n/a | not judged |
| guard: pass share on the originals, holds if the lower end of its interval is above -10.0 pt (higher is better) | 84.9% | 76.0% | +8.9 pt | +5.4 pt to +12.7 pt | 0.000 | n/a | guard holds |
| originals: pass share (not judged) | 84.9% | 76.0% | +8.9 pt | +5.4 pt to +12.7 pt | 0.000 | n/a | not judged |
| originals: pass share, modularity (not judged) | 100.0% | 89.4% | +10.6 pt | +4.7 pt to +17.6 pt | 0.005 | n/a | not judged |
| originals: pass share, reusability (not judged) | 89.4% | 81.2% | +8.2 pt | +2.4 pt to +15.3 pt | 0.042 | n/a | not judged |
| originals: pass share, analysability (not judged) | 84.7% | 67.1% | +17.6 pt | +8.2 pt to +27.1 pt | 0.000 | n/a | not judged |
| originals: pass share, modifiability (not judged) | 70.6% | 58.8% | +11.8 pt | +2.4 pt to +22.4 pt | 0.040 | n/a | not judged |
| originals: pass share, testability (not judged) | 80.0% | 83.5% | -3.5 pt | -9.4 pt to +1.2 pt | 0.369 | n/a | not judged |
