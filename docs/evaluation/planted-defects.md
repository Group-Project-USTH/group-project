# Success criteria: the planted-defect set

Fixed on 2026-12-09, before any planted defect is written or any Run on one, so neither the
defects nor the comparison can be tuned to the outcome.

[`success-criteria.md`](success-criteria.md) compares how **reliable** Claude is with the
plugin and without it. It can't say whether a Verdict is **right**, because no one knows the
right Verdicts for the Evaluation set. Here we create files whose right Verdict is known:
we take a file both Approaches pass on one Characteristic, plant one defect that worsens it,
and check whether each Approach now fails it and points at the planted lines.

## The planted defects

Ten kinds, two per Characteristic. For each Characteristic, one kind changes a System property
the plugin measures, and one changes nothing the plugin measures. The second kind is there so
the test does not favour the plugin: on those, only reading the code can catch the defect.

Each kind has one **primary Characteristic**, the one it is planted against and judged on.
The **also expected** Characteristics may reasonably worsen as well. ISO/IEC 25010's
Characteristics overlap, so this list is a judgement call.

### Measured: the plugin's Measures change

The defect must take at least one unit, or the file, into the high or very high risk band
of its System property (`ratings/risk_profiles.py`). A duplication defect must add at least
one 6-line block that also appears in another file.

| Kind | Primary | Also expected | What is planted |
|---|---|---|---|
| Long function | analysability | reusability, modifiability, testability | Inline the file's helper functions into their caller, so one function has over 30 lines of code (unit size). |
| Copied block | modifiability | analysability | Replace a call to a function in another project file with a copy of its body (duplication). |
| Tangled branching | testability | modifiability, analysability | Rewrite a function's flat control flow (early returns, a lookup table, small helpers) as nested conditionals, so its cyclomatic complexity is over 20 (unit complexity). |
| Long parameter list | reusability | analysability | Unpack an options object or dataclass a function receives into separate parameters, at least 5 in all, and update its callers (unit interfacing). |
| Hub | modularity | modifiability | Move a function imported by at least 6 other project files, unrelated to this file's purpose, into this file and repoint its importers (module coupling: file fan-in). |

### Not measured: the plugin's Measures don't change

No Risk profile band of the file may change. This is checked with `maintainability-lens measure`.

| Kind | Primary | Also expected | What is planted |
|---|---|---|---|
| Meaningless names | analysability | modifiability | Rename the local variables, parameters and private functions of one or two functions to names that say nothing (`data2`, `tmp`, `do_it`). Public names stay. |
| Scattered literals | modifiability | analysability | Replace a named constant used in at least 3 places with its literal value at each place. |
| Hard-wired dependency | testability | reusability | A function that receives a collaborator (a clock, file, client, session or configuration) builds or fetches it itself, and its callers are updated. |
| Hard-coded specialisation | reusability | none | Remove a parameter that makes a function general and hard-code the one value this project passes. This *improves* unit interfacing, so the Measures point the wrong way. |
| Private reach-in | modularity | modifiability | Call another project module's private names (`_helper` or module-level state) instead of its public function. |

### Rules for writing them

- **Behaviour is preserved.** Each patched file must still parse, and its callers must be
  updated. The project's own tests are not run; this is a known limit.
- **One defect per planted file.** Nothing else changes. No comment, docstring or name may
  announce the defect (no `# duplicated`, no `legacy_`), and existing comments stay.
- **The planted lines are recorded:** every file and line range the patch adds or changes,
  after the patch is applied, including lines in other files (for example, a hub's
  importers).
- **The writer doesn't look at per-file Findings.** Whoever writes a patch must not read
  either Approach's Findings for the original file, so the defect can't be shaped around
  what one Approach caught or missed.
- **The user reviews every patch before any Run.**

## Choosing the original files

The originals come from the Evaluation set and the Runs recorded for step 2 (PR #85), both
Approaches without the claim.

1. **Repetitions 0 to 2 select, repetitions 3 and 4 are the baseline.** An original is
   eligible for a Characteristic when at least 2 of its first 3 Runs pass it, for both
   Approaches. The baseline uses only the last 2 Runs, which played no part in selection.
   Comparing against Runs that were selected for passing would make the defect look easier
   to catch than it is, and more so for the less stable Approach.
2. **Eligible originals:** modularity 24, reusability 7, analysability 6, modifiability 10,
   testability 14.
3. **3 planted files per kind, 30 in all.** For each Characteristic, the eligible originals
   are shuffled with seed 0. In that order, each original goes alternately to the measured
   kind and the not-measured kind until each has 3. An original where the kind can't be
   planted is skipped, with the reason recorded. If the eligible originals run out, one
   original may carry both kinds of its Characteristic, as two separate planted files.
4. **No changes to the plugin or model** (`claude-opus-5-5`) between step 2 and these Runs.
   If either changes, the originals' baseline Runs must be recorded again.

## The Runs

Both Approaches run with the same settings as step 2 ([`success-criteria.md`](success-criteria.md)),
without the claim: 30 planted files × 5 Runs × 2 Approaches = 300 Runs. At step 2's cost per
Run ($0.25 with the plugin, $0.14 without), that is about $60.

Each Run sees a copy of the project checkout with the patch applied, so cross-file Measures
(duplication, module coupling) see the planted defect.

## What is compared

All statistics pool the planted files: sum the counts, then take the share. The interval
comes from a paired bootstrap that resamples the **original files**, not the planted files,
because planted files from the same original are not independent. The rest of the decision
rule is the same as step 2: 10,000 resamples, seed 0, a 95% percentile interval of the
difference (with the plugin minus without). A difference counts only if the interval
excludes zero.

A Run with no valid Finding for the primary Characteristic counts as **not failing** it. So
does `unknown`.

### Judged

These two rows are judged overall, and again separately within the measured kinds and
within the not-measured kinds.

1. **Detection.** For the primary Characteristic: the share of planted-file Runs that fail
   it, minus the share of the originals' baseline Runs that fail it. Higher is better.
2. **Detection that points at the defect.** For the primary Characteristic: the share of
   planted-file Runs that fail it **and** cite Evidence overlapping a planted line range.
   Overlapping means the same file, with intersecting line ranges. Higher is better. This is
   the stricter Evidence check that step 2 could not make.

### Reported, not judged

3. **Collateral.** For Characteristics neither primary nor also expected: the share of
   planted-file Runs that fail them, minus the baseline share. Because the Characteristics
   overlap, which ones a defect should leave alone is arguable, so this row is not judged.
4. **Per Characteristic and per kind.** Detection and pointing for each one. With 3 planted
   files per kind, these are too small to judge.
5. **Cost per Run.**

## What a result can claim

- If the plugin wins on 1 or 2, Claude catches these kinds of planted defects more often
  with the plugin. That shows a Verdict is **more often right**, not just steadier.
- Our hypothesis, written down before any Run, is that the plugin's advantage comes from the
  measured kinds, and on the not-measured kinds it ties or loses. The breakdown by group
  shows whether that holds.
- A win is limited to defects like these. Planted defects are cleaner than real ones, and
  Claude writes them: the same model family as the one under test. The user's review and the
  rules above reduce that bias but do not remove it.
- Every number is reported, including those where the plugin loses or there is no
  difference.

## Added on 2026-12-09, before any planted defect was written

Details the sections above leave open, settled while building the harness.

- **The patches are stored in the repo**, in `backend/evaluation/planted_defects/`, listed in
  `backend/evaluation/planted_defect_set.json`. A patch holds a few lines of its original
  file as context, so this is the one exception to storing references only, never copies
  (`.claude/rules/repo-structure.md`). The projects are under the Unlicense, MIT,
  Apache-2.0, BSD-3-Clause and MPL-2.0, which all allow redistributing modified excerpts;
  each original's licence is in `evaluation_set.json`.
- **Hard-coded specialisation may improve unit interfacing.** "No Risk profile band of the
  file may change" ignores unit interfacing for this kind, since removing a parameter is
  expected to improve it.
- **The shuffle:** for each Characteristic, the eligible file ids are sorted and then
  shuffled with Python's `random.Random(0)`, a fresh one per Characteristic
  (`scripts/select_planted_defect_originals.py`).
- **`maintainability-lens score-planted-defects` computes the rows.** A planted file's
  Runs are those with repetitions 0 to 4; a missing one counts as not failing. Evidence
  points at a planted line range when its file is the planted file's path, or an absolute
  path ending in it, and its lines intersect the range.
- **`maintainability-lens check-planted-defects` checks each planted file before any Run.**
  It checks that the patch applies and that every changed Python file parses. Every changed
  file must have planted lines recorded, and every planted line range must lie within its
  file. Then, in the profile of the original file (the one the skill's `profile_file`
  returns), compared before and after the patch:
  - long function, tangled branching and long parameter list: more units in the high or
    very high band of their System property;
  - copied block: at least 6 more duplicated lines;
  - hub: the file's fan-in moves into the high or very high band;
  - every not-measured kind: the same number of units in each System property and band
    above low risk, the same fan-in band and the same duplicated lines.

## Added on 2026-12-09, after the patches were written and before any Run

The walk and the reuse step left two Characteristics short: analysability had 1 long
function and 2 meaningless names, and reusability had 2 of each kind. The user approved one
more fallback. **If a kind still has fewer than 3 after the reuse step, it is offered the
originals that were skipped for the other kind, in list order.** It applies only to those
two Characteristics, since the others already had 3 of each, so their planted defects
are unchanged. It added 1 meaningless-names defect (F27) and 1 long parameter list (F21). No
eligible original fits a long function or a hard-coded specialisation, so the set has 27
planted files: about 270 Runs. No Findings were read while writing or choosing the patches.

## Added on 2026-12-16, before any SonarQube Run was scored

The user asked for a third Approach: Claude Code with the official SonarQube plugin
(`sonarqube@claude-plugins-official`, plugin commit `5a9356d`), with the SonarQube MCP Server
in read-only mode on a local SonarQube Community Build 26.12 where every checkout, including
each planted copy, was scanned first. It gets the question Claude Code without the plugin
gets, plus one sentence pointing at SonarQube, so SonarQube is the only difference.

- It is scored with the same rows, baseline (its own Runs 3 and 4 on the originals) and
  intervals, twice: against Claude Code without the plugin, and against the skill.
- It was added after the skill's planted results were known (2026-12-09), but nothing about
  the set, the rows or the judging changed for it.
- Its Runs use Claude Code 2.1.348; the other two Approaches' Runs used 2.1.340 and are
  reused, with the same model.
- Its originals were not used to choose the originals, so its Runs 0 to 2 on them are recorded
  but not used.
- One smoke-test Run on P19 was read to check that Claude reaches SonarQube; it is kept out
  of the scored Runs.
- The server used its default Python quality profile, "Sonar way core". It was not chosen; it
  was noticed after scoring. That profile leaves cognitive complexity (S3776), parameter
  count (S107), duplicated string literals (S1192) and identical branches (S1871) off; they are
  on only in "Sonar way extended", "Sonar way comprehensive" and "Sonar agentic AI". Planted
  copies raised no new SonarQube issue: every copy of a project has the same issue count as its
  original, though the planted files' complexity and lines of code rose.

## Changed on 2026-12-17, after both planted sets were scored

A review of both sets' scoring found three problems. The decision rule and rows above are
replaced for every planted-defect comparison scored from now on. Results recorded before this
date stand as recorded. Re-scoring them under the new rule is exploratory: the problems were
found by looking at those results.

- **The percentile bootstrap was too lenient with 19 to 30 originals.** When the two
  Approaches were swapped at random within each original, so that no real difference existed,
  it still excluded zero in 11% of cases per row, against a nominal 5%, and declared at least
  one of the six judged rows different in 26% of cases (200 such swaps of the fresh set's
  skill and without-plugin counts). The sign-flip test below rejected 2% per row in the same
  check.
- **Pointing did not subtract the baseline**, while detection did. A Run on an original cannot
  cite planted lines, so the baseline's fail share on the primary Characteristic, an upper
  bound on what it could cite, is now subtracted.
- **Strictness on clean code was never scored.** Originals are eligible only when every
  Approach passes them, so a Run that fails unmodified code costs nothing.

The new rule, computed by `score-planted-defects`:

1. **A paired sign-flip test over the originals.** 10,000 random swaps of the two Approaches'
   counts within each original, seed 0. The p-value is the share of swaps whose difference is
   at least as far from zero as the observed one, counting the observed one.
2. **One primary row: detection overall.** It is judged at p < 0.05. The other five judged
   rows (pointing, and detection and pointing within measured and within not-measured kinds)
   are Holm-adjusted among themselves and judged at adjusted p < 0.05.
3. **Pointing subtracts the baseline**, as described above.
4. **New rows on all originals in the Findings, not judged:** pass share, overall and per
   Characteristic, and stability (the share of (file, Characteristic) pairs with one Verdict
   in every Run).

The 95% bootstrap interval is still reported for each row, but does not decide the outcome.
Step 2's comparison ([`success-criteria.md`](success-criteria.md)) keeps its own rule.

### Earlier comparisons re-scored under the new rule (exploratory)

Each row: difference, p, and Holm-adjusted p for the rows after the primary one.

| Comparison | detection (primary) | pointing | measured kinds | not-measured kinds | pass share on originals |
|---|---|---|---|---|---|
| First set: skill before #92 vs without the plugin | -8.1 pt, p 0.448 | -8.1 pt, Holm 1.000 | +6.2 pt, Holm 1.000 | -21.4 pt, p 0.032, Holm 0.162 | 50.1% vs 67.3% |
| First set: SonarQube vs without the plugin | -4.1 pt, p 0.692 | -4.1 pt, Holm 1.000 | -18.5 pt, Holm 0.639 | +9.3 pt, Holm 1.000 | 87.2% vs 67.3% |
| Fresh set: skill after #92 vs without the plugin | +11.4 pt, p 0.125 | +10.0 pt, Holm 0.789 | +19.3 pt, Holm 0.789 | +2.3 pt, Holm 1.000 | 68.5% vs 85.8% |
| Fresh set: skill after vs before #92 | +13.6 pt, p 0.119 | +12.1 pt, Holm 0.536 | +2.0 pt, Holm 1.000 | +26.9 pt, p 0.066, Holm 0.331 | 68.5% vs 76.2% |
| Fresh set: skill before #92 vs without the plugin | -2.1 pt, p 0.851 | -2.1 pt, Holm 0.851 | +17.3 pt, Holm 0.318 | -24.6 pt, Holm 0.318 | 76.2% vs 85.8% |

No judged row in any comparison counts as a difference under the new rule. The sets are too
small for the differences seen: resampling the fresh set's originals suggests about 40
originals for an 80% chance of detecting a true +11 pt difference in detection (an estimate,
not checked independently).
