# Plan: the light-touch skill and a second held-out study

Drafted on 2026-12-21, after the held-out study was scored and before any change it proposes
is made. The decisions at the end were settled by the user on 2026-12-21, before any of it was
built.

## Amended on 2026-12-22, before any Run on the second set

The user narrowed the study's claim after the pilots on H, which is development data. Nothing
has been run on the second held-out set. Where this section and the rest of the plan
disagree, this section holds; the rest is kept as first settled.

### What the pilots found

One Run on each of H's 52 originals and 44 changed copies, against the first of the held-out
study's Runs without the plugin. The light-touch skill is the one this plan describes. The
decide-first skill has Claude decide from the code before it calls the tools, and lets a
Measure change a `pass` only by showing a fact Claude missed.

| | Light-touch | Decide-first | Without the plugin |
|---|---|---|---|
| Pass share on the originals | 73.1% | 84.2% | 88.8% |
| Guard | −15.8 pt (−21.3 to −10.5), does not hold | −4.6 pt (−8.1 to −1.3), holds | |
| Detection overall | 34.1% | 29.3% | 31.7% |
| Detection, targeted kinds | 50.0% | 29.2% | 20.8% |
| Mutable module state caught | 4 of 4 | 3 of 4 | 0 of 4 |
| Hard-wired dependency caught | 0 of 3 | 0 of 3 | 0 of 3 |
| Pass share on the originals, testability | 84.6% | 92.3% | 100.0% |

The decide-first skill holds the guard, but detects no more than Claude Code without the
plugin except on mutable module state. Detection overall is not expected to differ on the
second set, so the claim is narrowed to where a difference was seen.

### What changes

- **The skill** is the decide-first skill.
- **Primary, judged at p < 0.05:** detection on two kinds together, **mutable module state and
  hard-wired dependency**, the plugin against without the plugin. These are the kinds the two
  new Measures cover. Tangled branching also has testability as its primary Characteristic and
  is not in the claim, so the claim is not about testability as a whole.
- **Guard, judged:** unchanged. The plugin is called better, on these two kinds, only if the
  primary row is a difference in its favour **and** the guard holds.
- **Files run:** the 85 originals and the Planted defects of these two kinds only, **1 Run
  each**. The set's other Planted defects and its Benign controls are not run.
- **Reported, not judged:** every other row these Runs can fill. No Holm adjustment is needed,
  because only one row is tested.
- **Approaches:** the plugin and without the plugin. The Measures alone are not run on the
  second set, so the study cannot say whether the skill adds to the Measures.
- **Scored with** `score-planted-defects --planted-repetitions 1 --baseline-repetitions 0
  --state-and-dependency-claim`, once, on a planted-defect set file holding only these two
  kinds.

### What the claim can and cannot say

- It would say that the plugin helps Claude catch these two kinds, not that it makes Claude
  better at maintainability.
- It would not say "without extra false alarms". The guard allows a pass share up to 10 pt
  lower, and in the pilot it was lower. The testability pass share on the originals is always
  reported beside the claim: in the pilot the plugin failed 4 of 52 originals on testability
  that Claude Code without the plugin passed in all 3 Runs. Nobody has labelled those files, so
  whether the 4 are wrong is unknown.
- It says nothing about the other ten kinds: on them, neither gains nor losses are measured on
  this set. With 1 Run per file, stability is not measured either.
- The module state Measure counts what these patches plant. The study tests whether serving
  that Measure changes Claude's Verdicts, not how often such defects occur in real code.

### Decisions, settled by the user on 2026-12-22

1. **More mutable module state defects.** The set in PR #104 has 7, and 2 hard-wired
   dependencies. The sign-flip test cannot reach p < 0.05 with fewer than 6 originals that
   differ, all in the plugin's favour. The chance that it succeeds, with 1 Run per file, if no
   hard-wired dependency is caught, 8% of the originals already fail testability with the
   plugin (as in the pilot) and none do without it:

   | Share of module state defects the plugin catches | 7 defects | 21 defects |
   |---|---|---|
   | 50% | 4% | 79% |
   | 60% | 10% | 93% |
   | 75%, as in the pilot | 29% | above 99% |

   Decided: plant one in each of the 14 kept originals that have no Planted defect and that
   the blind writers' tables, filled before any patch, say can take it: L05, L29, L35, L45,
   L64, L65, L70, L76, L79, L81, L83, L88, L89 and L91. All 14 are used, so nothing is picked.
   The patches are written blind, checked and reviewed like the others. A patch that proves
   impossible is left out and not replaced. In review, before any Run, the user dropped the one
   on L76, because it is not the defect the brief defines. That leaves 20 module state defects,
   so the chances are slightly lower than in the last column.
2. **The Runs.** Decided: only what settles the claim, to save usage: up to 214 Runs, which is
   85 originals and 22 Planted defects under two Approaches, 1 Run each. The user first chose
   every file with 3 Runs each (up to 990), and changed it the same day, before any Run.
   All 85 originals are kept for the guard: on 52, one Run each gave an interval 7 pt wide.

### The freeze and the score, 2026-12-22

The user reviewed the patches and merged them (#104). The Runs used the tag
`second-held-out-freeze`: 214 Runs, none failed. Scored once:
[`second-held-out-study-results.md`](second-held-out-study-results.md). The claim is supported
as fixed: detection on the two kinds is +31.8 pt with the plugin, p 0.040, and the guard holds.
It does not show that the plugin finds more: both Approaches flagged all 22 defects, and Claude
Code without the plugin cited 9 of them only under other Characteristics.

## Why

The held-out study ([`held-out-study-results.md`](held-out-study-results.md)) found no
difference in detection between Claude Code with the plugin and without it (+1.6 pt,
p 0.902). Its rows suggest why:

- **The skill's wording makes Claude stricter, not more often right.** On the originals, the
  plugin passes 55.0% of Characteristics, the rubric alone 61.9%, and Claude Code without the
  plugin 88.8%. Modifiability is passed on 15.4% and 18.6% of the originals under the two
  rubrics against 67.3% without; testability on 44.9% and 45.5% against 100.0%. Failing clean
  code raises the baseline, and detection is the planted fail share minus the baseline.
- **The Measures help only where they reach.** Against the rubric alone, the plugin is
  higher on the measured kinds (+11.8 pt) and lower on the not-measured kinds (−11.1 pt).
- **By kind (3 or 4 Planted defects each, not judged):**

  | Without the plugin, Claude… | Kinds (detection without → with the plugin) |
  |---|---|
  | is already good | meaningless names 83% → 50%, copied block 67% → 33%, hub 100% → 100%, scattered literals 44% → 33% |
  | is weak, and a Measure covers it | long parameter list 0% → 42%, tangled branching 8% → 25%, long function 25% → 50% |
  | is weak, and nothing covers it | hard-wired dependency 0% → 11%, mutable module state 0% → −17%, hard-coded specialisation 11% → 11% |

These per-kind rows are too small to decide anything. They are where this plan's hypothesis
comes from, so they cannot also test it: the held-out set is now development data, and the
test is a second held-out set.

## The idea

Let Claude judge as it does without the plugin, and add only what it lacks: Measures for the
properties it misses, used only for those properties.

1. **A light-touch skill.** The question is the one Claude Code without the plugin gets
   (`QUESTION_WITHOUT_PLUGIN`), unchanged. The skill adds the tool calls and the rules
   below, and drops the per-Characteristic acceptance questions and the testability reading
   of SIG V18 §4 that the rubric added:
   - A Measure supports a `fail` only for the property it measures: unit size, unit
     complexity, unit interfacing, duplication, fan-in, or one of the new testability
     Measures. It is never the reason to fail another Characteristic.
   - A Measure is never the reason to `pass`.
   - A high Measure fails a Characteristic only when the code you read shows the rework it
     needs (kept from #94).
   - When a Measure supports a `fail`, name it, its value and its threshold source (kept).
2. **New testability Measures**, for the kinds no Approach detected. Each is computed from
   `ast` by our code, gives a number per unit with its lines, and is served by
   `measure_project` and `profile_file`:
   - **Module state:** the distinct module-level mutable objects a unit reads or writes. An
     object counts if, at the module's top level, it is bound to a list, dict or set display
     or comprehension, or to a call of `list`, `dict`, `set`, `bytearray`, `defaultdict`,
     `OrderedDict`, `deque` or `Counter`, or is declared `global` in a unit; and if some unit
     of the module mutates it (a mutating method call, a subscript assignment or `del`, an
     augmented assignment, or a `global` rebinding), directly or through a local alias
     (`x = NAME`, then a mutation of `x`). A module-level collection no unit mutates is a
     lookup table and does not count. Catalogue: Fowler, *Refactoring*, 2nd ed., "Global
     Data" and "Mutable Data".
   - **Hidden dependencies:** the distinct dependencies a unit obtains itself instead of
     receiving them:
     - a class of another production module of the project that the unit instantiates,
       except inside a `raise`, an exception class (its bases reach `Exception` or
       `BaseException`, directly or through project classes), or a value type (a
       `dataclass`, or a subclass of `NamedTuple`, an enum, `TypedDict` or pydantic
       `BaseModel`);
     - a network or process client of the standard library (`socket.socket`,
       `socket.create_connection`, `http.client.HTTPConnection` and `HTTPSConnection`,
       `urllib.request.urlopen`, `smtplib.SMTP`, `ftplib.FTP`, `sqlite3.connect`, and
       `subprocess.Popen`, `run`, `call` and `check_output`), but not `open`, because file
       I/O is often the unit's own job;
     - an ambient read: the clock (`datetime.datetime.now`, `utcnow` and `today`,
       `datetime.date.today`, `time.time`, `time.time_ns`), the environment (`os.environ`,
       `os.getenv`), or a module-level object of another production module of the project
       (a name that module binds at its top level to a call result, not to a class, a
       function, a constant literal or a module). The clock and the environment count once
       each.

     `__init__` and factories named as such (`create_`, `make_`, `build_`, `_factory`, or a
     `from_` classmethod) are listed, and marked. Catalogue: Feathers, *Working Effectively
     with Legacy Code* (2004), ch. 9, "I Can't Get This Class into a Test Harness", "The Case
     of the Hidden Dependency", checked against the book before the Measure's PR; and, for
     the ambient reads, Fowler, *Refactoring*, 2nd ed., "Global Data".

   Neither gets a risk band or a Rating: no published table exists, and calibrating one is
   out of scope. They are listed per unit, like the units above the low risk band, for
   production code only, with the highest count first.

   Both definitions were revised on 2026-12-21, on development data only (P, Q, N, H) and
   before the freeze: "constructed collaborators" became hidden dependencies, and module
   state gained `bytearray` and local aliases. Planted defects whose Measure rose on the
   planted unit: mutable module state 3 → 4 of 4, hard-wired dependency 1 → 3 of 9. Flagged
   production units on the originals, hidden dependencies before → after: N 31 → 25 units,
   14 → 14 of 26 originals; H 54 → 50 units, 18 → 14 of 52 originals. Module state did not
   change on the originals (N 1 unit, H 5 units).
3. **The Measures alone, as an Approach.** Claude Code without the plugin, with its question
   unchanged, plus the `maintainability-lens` MCP server and one sentence saying its tools
   give Measures of the project, as the SonarQube Approach is told about its server. No
   skill and no rules. It is the cell of the 2 × 2 (rubric or not, Measures or not) that no
   study has run.

## The Approaches

All with `claude-opus-5-5`, $10 per Run, the Claude Code version pinned at the freeze,
without the static-analysis claim, 3 Runs per file:

1. **Claude Code with the light-touch plugin**, at the frozen commit.
2. **Claude Code with the Measures alone**, the same MCP server, no skill.
3. **Claude Code without the plugin**, unchanged.

The skill as merged in #94 and the rubric alone are not run again: the held-out study scored
them, and the skill is being replaced.

## The set

A second held-out set, chosen and planted as the first
([`held-out-study.md`](held-out-study.md)), with these changes:

- **Projects:** the 2026-11-01 snapshot from rank 222 on, after the first held-out set's last
  project, with the same filters and licences. No project of any earlier set:
  `scripts/select_held_out_projects.py --first-rank 222 --exclude-projects
  backend/evaluation/held_out_projects.json`.
- **Originals:** drawn with seed 20261222, fixed here before the draw, 5 per project, ids
  `L01` onwards; a later draw on added projects continues the ids with
  `scripts/select_evaluation_set.py --first-id-number`.
  Projects are taken in rank order **until 60 originals carry a Planted defect**, instead of
  a fixed 12 projects. The first set lost 11 of 52 to files too small for their kind, and
  ended with 41. The stopping rule depends only on whether a patch can be written, never on
  any Run.
- **Kinds:** the same 12, dealt in a seeded order; the same swap rule (deviation 4 of the
  first study). The kinds and Benign controls are dealt by
  `scripts/assign_held_out_kinds.py --seed 20261222`, the same seed as the draw, as the first
  study used one seed for both.
- **Benign controls:** 12, 4 per kind, as planned for the first study. They go to originals
  that can take them, found from the writers' feasibility tables before any control is
  written; the first set got 3, because it assigned them first and checked after.
- **Writers:** blind as before, in groups of projects. They do not see the skill, the
  Measures, any Finding, this plan or the held-out results.

## What is scored

`score-planted-defects` under the rule of 2026-12-17, with `--planted-repetitions 3
--baseline-repetitions 0 1 2 --targeted-kinds-and-guard`: a paired sign-flip test over the
originals, 10,000 swaps, seed 0. The baseline is all 3 Runs on each original.

- **Primary, judged at p < 0.05:** detection overall, the light-touch plugin against without
  the plugin.
- **Guard, judged:** pass share on the originals, the light-touch plugin against without the
  plugin. It holds if the lower end of its 95% bootstrap interval is above −10 pt. The plugin
  is called better only if the primary row is a difference **and** the guard holds.
- **Secondary, judged, Holm-adjusted:**
  - detection on the **targeted kinds**: the kinds a Measure covers, old or new (long
    function, tangled branching, long parameter list, copied block, hub, mutable module
    state, hard-wired dependency);
  - pointing (minus baseline), and detection and pointing within the measured and
    not-measured kinds, as in the first study.
- **Reported, not judged:**
  - detection on the kinds Claude was good at without the plugin in the first study
    (meaningless names, copied block, hub, scattered literals);
  - the Benign controls' fail share, changed minus baseline;
  - per kind, per Characteristic, stability and cost per Run.
- **Attribution, reported:** the light-touch plugin against the Measures alone, and the
  Measures alone against without the plugin, with the same rows.

Every row is reported, including losses. The study is scored once.

## Hypothesis, written before any file is chosen

- **Primary:** detection overall is higher with the light-touch plugin than without it.
- **Guard:** its pass share on the originals is within 10 pt of Claude Code without the
  plugin.
- **Targeted kinds:** higher with the light-touch plugin.
- **The kinds Claude was good at:** no worse than without the plugin.
- **Benign controls:** the light-touch plugin fails them no more often than without the
  plugin.
- **The Measures alone:** higher than without the plugin on the targeted kinds, and below
  the light-touch plugin on them. Whether the rules add to the Measures is open.

## Runs and cost

| | files | Runs per file | Approaches | Runs |
|---|---|---|---|---|
| Originals | 60 or more | 3 | 3 | 540 or more |
| Planted files | 60 | 3 | 3 | 540 |
| Benign controls | 12 | 3 | 3 | 108 |
| **Total** | | | | **about 1,200** |

At the first study's costs per Run ($0.34 with the plugin, $0.18 without; the Measures alone
are expected in between), about $300 at API prices and about 4 hours with three Approaches in
parallel.

## Development, before the freeze

The skill and the Measures may be changed freely before the freeze, using only development
data: the Evaluation set F, the planted sets P and Q, the fresh originals N, and now the
first held-out set H.

- **The new Measures** are checked on the Planted defects of their kinds in P, Q and H (how
  many they flag) and on the originals of N and H (how many units they flag in clean code),
  and the counts are reported in their PR.
- **The light-touch skill** gets one pilot Run on H's 52 originals and 44 changed copies,
  with the three Approaches, to check it calls the tools, follows the rules and does not
  fail clean code wholesale. The pilot's Findings may be read; they are never scored as a
  result.

## Work before the freeze

Each item is its own PR:

1. **This plan**, with the decisions settled.
2. **Measures:** module state and hidden dependencies, in `measures/`, served by the
   MCP server, with tests and the development counts above.
3. **Harness:**
   - the Measures-alone Approach (`claude-code-measures-only`), and its line in the
     `GLOSSARY.md` Approach list;
   - the targeted-kinds row and the pass-share guard in `score-planted-defects`;
   - the selection script's project walk from a given rank until a number of originals is
     reached.
4. **The light-touch skill**, with the pilot on H.
5. **The set:** projects, originals, feasibility tables, patches, `check-planted-defects`,
   user review.
6. **Freeze:** tag, run, score once, report.

## Decisions, settled by the user on 2026-12-21: every recommended option

1. **The primary row.** Recommended: detection overall, with the guard, because it is the
   claim the project makes and the first study's primary. The alternative, detection on the
   targeted kinds, is where the effect should be largest, but on fewer originals, and it
   would be a narrower claim.
2. **The guard's margin.** Recommended: 10 pt. Without the plugin, Claude passes 88.8% of
   the originals; a plugin that passes under 79% of them is still mostly strictness.
3. **The Approaches.** Recommended: the three above. Adding the #94 skill again (+396 Runs)
   would show whether the light-touch skill improves on it, but the first study already shows
   its strictness.
4. **The new Measures.** Recommended: both. Leaving out constructed collaborators would
   halve the Measure work, but hard-wired dependency was detected 0–11% of the time.
5. **The stopping rule for originals.** Recommended: until 60 originals carry a Planted
   defect. The alternative is a fixed 12 projects, as before, and accepting a shortfall.

## Deviations

1. **The set's steps before any patch** (2026-12-21, before any patch). The plan fixed the
   stopping rule and placed the Benign controls from feasibility tables; it did not say when
   the swaps and the cut-off are computed. Both were computed from the writers' tables before
   any patch was written, so that no patch was written for an original that would be dropped:
   the swaps over all drawn originals in id order, then projects in rank order until 60
   originals hold a feasible Planted defect. A patch that later proves impossible leaves its
   original without a Planted defect; a project would have been added only if that took the
   count below 60. Three patches failed, leaving 59, so tornado was added with the kinds the
   resolution gives its originals, without computing the swaps again; one of its 5 fits.
2. **Whole projects.** The cut-off keeps every original of the last project, so the set has
   60 Planted defects on 85 originals.
3. **Kinds of added originals.** The 30 originals drawn from the 6 added projects got their
   kinds by dealing over all 95 with the same seed, which leaves the first 65 unchanged; the 12
   Benign controls stay as dealt over the first 65.
4. **6 Benign controls, not 12.** No original of the 95 can take a benign long mapping, and only
   2 a benign flat dispatch.

The set and its shortfalls are in
[`second-held-out-planted-defect-set.md`](second-held-out-planted-defect-set.md).
