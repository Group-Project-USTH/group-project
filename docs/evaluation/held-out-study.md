# Plan: the held-out study

Fixed on 2026-12-17, before any project or file of the set was chosen and before any Run.

## Why

Every set so far (the Evaluation set F, the first planted set P, the fresh originals N and the
fresh planted set Q) comes from the same six projects. All their Findings have been read, and
the `evaluate` skill was changed after reading them (#92, #94). They are now development data:
they can show a change is not broken, not that it helps.

Re-scored under the rule of 2026-12-17 ([`planted-defects.md`](planted-defects.md)), no judged
row of any earlier comparison counts as a difference. The fresh set had 19 originals.
Resampling its originals suggests that, for a true +11 pt difference in detection, the
sign-flip test has about 73% power with 40 originals and 94% with 60. Its originals carried
about 1.5 planted files each, against 1 here, so the real figures are somewhat lower.

The study answers one question, once: with the skill as merged in #94, is Claude Code more
often right with the plugin than without it?

## The Approaches

All run with `claude-opus-5-5`, $10 per Run, the Claude Code version pinned at the freeze,
without the static-analysis claim, 3 Runs per file:

1. **Claude Code with the plugin**, at the frozen commit.
2. **Claude Code without the plugin**, with its current prompt.
3. **The rubric alone**: Claude Code with step 4 of the skill as plain
   instructions, no MCP server, no Measures and no Ratings. It shows whether the Measures add
   anything to the wording. Its text is a fixed file, committed at the freeze, with step 4's
   bullets about Ratings, Risk profiles and Measures removed.

## The projects and files

- **Projects:** walk the top PyPI packages snapshot of 2026-11-01
  (`backend/evaluation/calibration_set.json` records it) from rank 181 on, with the Calibration
  set's filters:
  - GitHub repository, Python as its main language, not archived, not a fork, at most 1 GB;
  - at least 1,000 lines of production code;
  - not in the Calibration set or the Evaluation set.

  Add one filter: an MIT, BSD, Apache-2.0, MPL-2.0, ISC or Unlicense licence, because the
  patches store a few lines of the original. Take the first 12 projects that qualify, each
  at its default branch's head on the day of selection.
- **Originals:** 60 files, 5 per project, drawn by `scripts/select_evaluation_set.py` with the
  same strata (size bands and worst-unit complexity bands), a new seed fixed here before the
  draw, and ids `H01` onwards.
- **No eligibility screening.** Every drawn original gets a Planted defect. An original is not
  dropped because some Approach failed it, so a Run that fails clean code costs that Approach
  its baseline.

## The Planted defects and benign controls

- **Kinds:** the 10 kinds of [`planted-defects.md`](planted-defects.md), with the same
  definitions, plus 2 kinds no change was tuned on. Each has its definition from a published
  catalogue:
  - **message chain** (Fowler, *Refactoring*, 2nd ed.): a caller navigates
    `a.b().c().d` through objects it does not own. Primary: modularity.
  - **mutable module state**: a unit reads or writes a module-level mutable object that
    tests must reset. Primary: testability. Its catalogue source is to be confirmed from a
    primary source before the freeze; the 2026-12-17 review pointed to a testability-smell
    catalogue by Sharma et al., which has not been checked.

  60 originals over 12 kinds gives 5 Planted defects per kind. Kinds are assigned to
  originals by a seeded shuffle. If a kind cannot be planted in its original, the writer
  records why, and the next original in the shuffle that has not yet been given a kind
  takes it.
- **Benign controls:** 12 extra copies of originals. Each is a behaviour-preserving change
  that pushes a Measure into a high or very high risk band without a defect a reviewer would
  ask to rework. There are 4 for each of three Measures:
  - unit size: a long but flat literal mapping;
  - unit interfacing: a constructor whose 6 or more parameters are each a required, distinct
    field;
  - unit complexity: a flat dispatch that maps each input to one output.

  They test whether an Approach fails code because a Measure is high.
- **Written blind.** One agent writes every patch. It sees the kind definitions, the rules
  in [`planted-defects.md`](planted-defects.md) and the originals. It does not see the skill,
  this repo's Measures and band limits, any Finding, or the 2026-12-17 review.
  `check-planted-defects` checks every patch. The user reviews them before any Run.

## What is scored

Scored by `score-planted-defects` under the rule of 2026-12-17: a paired sign-flip test over
the originals, 10,000 swaps, seed 0. The baseline is all 3 Runs on each original.

- **Primary, judged at p < 0.05:** detection overall, the plugin against without the plugin.
- **Secondary, judged, Holm-adjusted:** pointing (minus baseline); detection and pointing
  within the measured kinds and within the not-measured kinds. The 2 new kinds count as
  not-measured.
- **Reported, not judged:**
  - the 2 new kinds as their own row;
  - the benign controls' fail share on the Characteristic the Measure feeds, minus the
    baseline;
  - pass share and stability on the originals;
  - per kind and per Characteristic;
  - cost per Run.
- **Attribution, reported:** the plugin against the rubric alone, and the rubric alone
  against without the plugin, with the same rows.

Every row is reported, including losses. The study is scored once. A change to the skill,
the scoring or the set after the freeze is recorded in a "Deviations" section here, with the
reason.

## Hypothesis, written before any file is chosen

- **Primary:** detection overall is higher with the plugin than without it.
- **Measured kinds:** higher with the plugin.
- **Not-measured kinds, including the 2 new ones:** no worse than without the plugin.
- **Benign controls:** the plugin fails them more often than Claude Code without the
  plugin. If it does, part of any detection gain is strictness, and the report says so.
- **The rubric alone:** it sits between the two. Whether the Measures add to it is open.

## Runs and cost

| | files | Runs per file | Approaches | Runs |
|---|---|---|---|---|
| Originals | 60 | 3 | 3 | 540 |
| Planted files | 60 | 3 | 3 | 540 |
| Benign controls | 12 | 3 | 3 | 108 |
| **Total** | | | | **1,188** |

At the recorded costs per Run (about $0.27 with the plugin, $0.17 without), the total is
about $250 at API prices, or about 6 hours at three Approaches in parallel.

## Work before the freeze

Each item is its own PR:

1. **This plan**, with the open decisions settled.
2. **Harness:**
   - Runs per planted file and baseline Runs come from the set instead of constants
     (`PLANTED_REPETITIONS`, `BASELINE_REPETITIONS` in `planted_defect_scores.py`).
   - The selection script takes a project list.
   - The 2 new kinds go in `planted_defect_set.py` and `planted_defect_checks.py`.
   - Benign controls are scored as their own rows.
   - The rubric-only Approach is added.
   - "Benign control" is added to `GLOSSARY.md`.
3. **The set:**
   - the project list and originals, from the scripts;
   - the patches, from the blind agent;
   - `check-planted-defects` on every patch;
   - user review.
4. **Freeze:** tag the commit that the Runs use, then run and score once.

## Decisions, settled by the user on 2026-12-17

1. The rubric-only Approach is included.
2. The 2 new kinds and the 12 benign controls are included.
3. 60 originals.
4. One agent, blind as described above, writes every patch.

## Added on 2026-12-21, before any project or file was chosen

The new kinds and the Benign controls, as `score-planted-defects` and `check-planted-defects`
know them. The rules for writing them are those of [`planted-defects.md`](planted-defects.md).

| Kind | Primary | Also expected | What is planted | Checked |
|---|---|---|---|---|
| `message_chain` | modularity | modifiability, analysability | A caller that used one method of a collaborator instead navigates through objects it does not own to reach the same value (`order.customer().address().city`), adding the accessors it needs. Fowler, *Refactoring*, 2nd ed. (2018), ch. 3, "Message Chains". | no risk band changes |
| `mutable_module_state` | testability | analysability, modifiability | A value a unit received or built locally becomes a module-level mutable object that the unit reads or writes, and that a test would have to reset. Fowler, *Refactoring*, 2nd ed. (2018), ch. 3, "Global Data" and "Mutable Data". | no risk band changes |
| `benign_long_mapping` (Benign control) | analysability | none | A table the code builds or looks up step by step becomes one flat literal mapping in a unit, so its unit size is high or very high. | a unit moves into the high or very high unit size band |
| `benign_many_fields` (Benign control) | reusability | none | A record built from a dictionary or loose values gets a constructor or factory whose 6 or more parameters are each one required, distinct field. | a unit moves into the high or very high unit interfacing band |
| `benign_flat_dispatch` (Benign control) | testability | none | A lookup or computed choice becomes a flat dispatch that maps each input to one output, with no nesting, so its cyclomatic complexity is high. | a unit moves into the high or very high unit complexity band |

These settle the source the plan left open for mutable module state: Fowler's catalogue,
checked against its second edition's table of smells, not the paper the 2026-12-17 review
named. A Benign control's primary Characteristic is one its Measure's System property feeds.
The right Verdict on it is `pass`.

`score-planted-defects` takes `--planted-repetitions 3 --baseline-repetitions 0 1 2` for this
study.

## Added on 2026-12-21: the rubric alone

The rubric is `backend/evaluation/rubric_only_instructions.md`, step 4 of the skill as merged
in #94 without its bullets on Ratings, Risk profiles and Measures, and without "you measured".
It replaces the one-line question Claude Code without the plugin gets; the rest of the
request is the same, and there is no plugin and no MCP server
(`evaluate-set --approach claude-code-rubric-only`). If the skill's step 4 changes before the
freeze, the rubric is changed with it in the same PR. One smoke Run on F01 checked that the
request works; it is kept out of every scored set.

## Added on 2026-12-21, before the projects were selected

- **Seed** for drawing the originals: 20261221.
- **Projects:** `scripts/select_held_out_projects.py` walks the 2026-11-01 snapshot from rank
  181 and writes `backend/evaluation/held_out_projects.json`. The permissive licences are the
  SPDX ids MIT, BSD-2-Clause, BSD-3-Clause, Apache-2.0, MPL-2.0, ISC and Unlicense, as GitHub
  reports them; a repository GitHub reports as `NOASSERTION` or another licence is skipped.
- **Originals:** `scripts/select_evaluation_set.py --projects
  backend/evaluation/held_out_projects.json --files-per-size-band 20
  --maximum-files-per-project 5 --seed 20261221 --id-prefix H`.
  If the strata cannot fill 60 files, the shortfall is reported, not filled by hand.

## The draw, 2026-12-21

- **Projects** (`backend/evaluation/held_out_projects.json`), by download rank, up to 221:
  tabulate, opentelemetry-instrumentation (opentelemetry-python-contrib), contourpy,
  langchain, prometheus-client, google-genai, xlsxwriter, identify, pre-commit, sentry-sdk,
  gitpython and mpmath. Skipped for their licence: pypdf, msal, dill, jsonpointer and sympy
  (`NOASSERTION`), keyring and two jaraco packages (no licence GitHub recognises), and chardet
  (0BSD, which is permissive but not on the list fixed before the walk).
- **Originals** (`backend/evaluation/held_out_originals.json`): 52 of 1,482 candidate files,
  H01 to H52. Ten projects gave 5 each; identify and tabulate have one file each that fits
  the strata.
- **Kinds and Benign controls** (`backend/evaluation/held_out_kind_assignment.json`, from
  `scripts/assign_held_out_kinds.py` with the seed above): the 12 kinds in a seeded order
  are dealt to H01..H52 in turn, so 4 kinds have 5 Planted defects and 8 have 4. Twelve
  originals, drawn with the same generator, each get one Benign control, 4 per kind. A
  Planted defect's id is `HP` and its original's number; a Benign control's is `HB`.

## Deviations

1. **52 originals, not 60** (found 2026-12-21, in the draw). The plan asked for 5 files from
   each of 12 projects, and two projects have only one file that fits the strata. As the plan
   requires, the shortfall is reported, not filled by hand. The resampling estimate puts
   power between 73% (40 originals) and 94% (60) for a true +11 pt difference, and lower
   with one Planted defect per original. Each kind has 4 or 5 Planted defects instead of 5.
2. **When a kind cannot be planted in its original** (2026-12-21, before any patch). The
   plan's rule gave the kind to an original not yet given one, and there are none left. The
   writer records why. Then the kind swaps with the first later original, in id order, that
   can take it and whose own kind can be planted in the first. If no swap works, that kind
   is one short, and the report says so.
3. **Four writers, not one** (2026-12-21, before any patch). 64 patches do not fit in one
   agent's context; the fresh set needed four for 28. Four agents get the same brief and the
   same blindness, one per group of projects:
   - mpmath, contourpy, tabulate and identify;
   - langchain and pre-commit;
   - google-genai, gitpython and xlsxwriter;
   - sentry-sdk, opentelemetry-instrumentation and prometheus-client.

   None of them reads this repo, any Finding or the review. Writers report a kind they cannot
   plant, and the swap rule of deviation 2 is applied centrally. `check-planted-defects` is
   run outside the writers; they see only each failure message.
4. **How the swaps and Benign controls are resolved** (2026-12-21, after the first patches,
   before any swap). The writers planted 35 of 52 Planted defects and 3 of 12 Benign
   controls; for the rest they recorded why the kind does not fit the original (most are
   small files). Before any swap is made, each writer fills a table for its originals: for
   each of the 15 kinds, could it be planted there within the rules. Then, mechanically:
   - **Planted defects**, in id order: a failed original A takes part in the first swap with
     a later original B, in id order, where B can take A's kind and A can take B's kind.
     Each original swaps at most once. If B already had a patch, it is replaced. A failed
     original with no such B keeps no Planted defect, and its kind is short.
   - **Benign controls**, in id order: a failed one goes to the first original after its
     own, in id order and wrapping round, that has no Benign control yet and can take its
     kind. If none can, that kind is short.

   Every shortfall is reported per kind.

## The patches, 2026-12-21

41 Planted defects on 41 of the 52 originals (2 hubs, 3 or 4 of every other kind) and 3
Benign controls (2 benign many fields, 1 benign long mapping, no benign flat dispatch), all
`ok` in `check-planted-defects`. The shortfalls, the swaps and the points to check in review
are in [`held-out-planted-defect-set.md`](held-out-planted-defect-set.md). With 41
originals, the resampling estimate puts power a little above the 73% it gives for 40, for a
true +11 pt difference in detection. The user reviews every patch before any Run.

## The freeze and the score, 2026-12-21

The user reviewed the patches and merged them (#99). The Runs used the tag `held-out-freeze`
on that commit: 864 Runs, none failed. Scored once:
[`held-out-study-results.md`](held-out-study-results.md). The primary hypothesis is not
supported: detection overall is +1.6 pt with the plugin, p 0.902. No judged row of any
comparison is a difference.
