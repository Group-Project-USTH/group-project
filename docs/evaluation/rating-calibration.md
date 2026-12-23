# Rating calibration on Python code

[ADR 0001](../adr/0001-deliver-as-claude-code-plugin.md), decision 8, rates unit size, unit
interfacing and module coupling only against a 4-star limit, because no public source gives
their five-level tables. Phase 4 calibrates those tables on Python code. This page records how,
and the tables that came out; the Ratings use them (`ratings/system_property_ratings.py`).

## The Calibration set

99 open-source Python projects, each at a pinned commit, listed in
[`backend/evaluation/calibration_set.json`](../../backend/evaluation/calibration_set.json).
[`scripts/select_calibration_set.py`](../../scripts/select_calibration_set.py) walks the
[top PyPI packages by downloads](https://hugovk.github.io/top-pypi-packages/) (snapshot of
2026-11-01) in rank order. It keeps a package when:

- PyPI links it to a GitHub repository not already taken by a higher-ranked package;
- GitHub reports Python as the repository's main language, and the repository is not
  archived, not a fork, and at most 1 GB (this leaves out the Azure and Google Cloud SDK
  monorepos, which are mostly generated code);
- it is not one of the Evaluation set's six projects;
- it has at least 1,000 lines of production code by our Measures.

The last project is at download rank 180. Production code ranges from 1,043 to 171,131 lines
(median 7,781; 2.45 million in all). Only references are stored, never copies. The Risk
profiles of every project are in
[`backend/evaluation/calibration_risk_profiles.json`](../../backend/evaluation/calibration_risk_profiles.json),
with the lines of code at each file fan-in value.

They were measured with lizard 1.26.2, and the plugin installs exactly that version, so the
limits and the Measures they are applied to come from the same tool. lizard 1.26.0 under-counted the lines of code of some
functions, for example ones ending in a multi-line f-string; measuring with it moved four
limits below by 0.1 percentage point and no project's Rating. Rerun the calibration whenever
a Measure tool changes.

File fan-in follows imports through folders without `__init__.py` (namespace packages) since
2026-12. That raised the fan-in of 11 projects, most of all opentelemetry-api, whose files
had almost all counted fan-in 0. It moved three module coupling limits (`+` high or worse
16.4 to 16.5, very high 2.8 to 3.5; `o` high or worse 29.9 to 30.3) and left the bands
3 / 5 / 10 as they were. The per-file shares under "Limits of these tables" predate it.

Recalibrated on 2026-12-22 after two fixes to what is measured: a `test.py` or `tests.py` at a
project's root counts as test code, and `@typing.overload` stubs are not units.

- The selection first gave 100 projects. **defusedxml was dropped:** without its root `tests.py`
  it has 840 lines of production code, under the minimum. It was not replaced, because the next
  download ranks are where the held-out projects were drawn from.
- The Risk profiles of 22 of the other 99 projects changed, 21 through stubs and lxml through its
  root `test.py`. The other 77 came out identical.
- Most of the change in the limits comes from dropping one project, not from the fixes: with
  the old Measures, 99 projects already give `+` 56.2 / 32.3 / 10.5 for unit size, against
  54.8 / 27.8 / 9.3 with 100. One project more or less can move a limit by several points.
- Five Ratings changed, each one step better: unit size for setuptools and pandas, unit
  interfacing for mcp, module coupling for numpy and oauthlib.

Recalibrated on 2026-12-23 with lizard 1.26.2. Version 1.26.1 gave no lines of code or complexity
for a function written on one line, such as `def f(): ...`, when another function follows it.

- The Risk profiles of 51 of the 99 projects changed. Module coupling does not use lizard and did
  not change.
- Four limits moved, by at most 0.4 percentage point: unit size `+` and `o`, unit interfacing `++`
  and `o`.
- Eight Ratings changed, each by one step. The new Measures alone change three, all for the worse:
  unit size for setuptools and pandas, unit interfacing for referencing. The new limits add five,
  all for the better: unit size for fonttools, python-discovery and pytest-xdist, unit interfacing
  for pytest-xdist and hpack.
- Until then the plugin accepted any lizard from 1.26.0 up to 2, so an install could rate with a
  version the limits were not calibrated on.

## Method

**Risk bands.**

- Unit size and unit interfacing keep the bands of the SIG/TÜV NORD *Guidance for Producers*
  V18.1 (2026), because our Measures match its definitions (lines of code per unit, parameters
  per unit).
- Module coupling does not. V18.1's bands, 10/20/50, count incoming dependencies "such as
  invocations"; our `file_fan_in` counts the files that import a file, which is far lower. On
  those bands, 39 of the 99 projects have no code at all above fan-in 10, so 39 projects tie
  at the best Rating and no limit can separate them.
- So module coupling gets bands derived from the Calibration set with the method of Alves,
  Ypma and Visser (ICSM 2010): each band ends where 70, 80 and 90 % of the code lies at or
  below the fan-in value, each project weighing the same whatever its size. This gives
  **3 / 5 / 10**. Alves et al. got 10 / 22 / 56 for file fan-in on 100 Java and C# systems.

**Rating limits.**

- V18.0 (2026), section 5, calibrates so that benchmark systems fall 5/30/30/30/5 % into the
  five Ratings. We use the same split: 5 % at `++`, 35 % at `+` or better, 65 % at `o` or
  better, 95 % at `-` or better.
- SIG's own search for the limits (Alves, Correia and Visser, IWSM-MENSURA 2011) is not openly
  available, so ours is our own, in
  [`rating_calibration.py`](../../backend/src/maintainability_lens/evaluation/rating_calibration.py):
  1. For each Rating, take the limit for each of the three cumulative shares (moderate or
     worse, high or worse, very high) at the same quantile across the projects, starting at
     the target share.
  2. Raise that quantile until enough projects fall within all three limits at once.
  3. Round each limit up to 0.1 %.
- A project is rated with the first Rating whose three limits it meets, and `--` if none.

## Results

Each cell is the most code (%) allowed above that band, cumulative. The last column is how
many of the 99 projects get that Rating.

**Unit size** (lines of code per unit; bands 15 / 30 / 60):

| Rating | > 15 | > 30 | > 60 | projects |
|---|---|---|---|---|
| `++` | 31.4 | 9.3 | 0.0 | 5 |
| `+` | 56.2 | 32.5 | 10.7 | 31 |
| `o` | 66.7 | 44.5 | 21.4 | 29 |
| `-` | 78.7 | 63.2 | 37.8 | 30 |
| `--` | above | above | above | 4 |

**Unit interfacing** (parameters per unit, without `self` and `cls`; bands 2 / 4 / 6):

| Rating | > 2 | > 4 | > 6 | projects |
|---|---|---|---|---|
| `++` | 16.8 | 2.3 | 0.0 | 6 |
| `+` | 31.7 | 12.5 | 6.4 | 30 |
| `o` | 40.5 | 22.1 | 11.8 | 29 |
| `-` | 62.1 | 38.5 | 30.7 | 30 |
| `--` | above | above | above | 4 |

**Module coupling** (files importing the file; bands 3 / 5 / 10, derived above):

| Rating | > 3 | > 5 | > 10 | projects |
|---|---|---|---|---|
| `++` | 0.0 | 0.0 | 0.0 | 12 |
| `+` | 23.9 | 17.3 | 3.7 | 23 |
| `o` | 40.1 | 31.5 | 15.0 | 30 |
| `-` | 62.1 | 52.1 | 29.7 | 30 |
| `--` | above | above | above | 4 |

12 projects, not 5, get `++` for module coupling: none of their code is in a file with
fan-in above 3, and no limit can split a tie at zero.

**Against V18.1's 4-star limits** (`+` above, same bands):

| | > low | > moderate | > high |
|---|---|---|---|
| Unit size, Python `+` | 56.2 | 32.5 | 10.7 |
| Unit size, V18.1 4 stars | 48.0 | 24.2 | 9.1 |
| Unit interfacing, Python `+` | 31.7 | 12.5 | 6.4 |
| Unit interfacing, V18.1 4 stars | 15.4 | 3.4 | 0.9 |

Unit size comes out more lenient than SIG's limit, by up to 8 points. Unit interfacing comes out
at least twice as lenient: popular Python libraries take more parameters per unit than SIG's
benchmark.

## Limits of these tables

- **Libraries, not applications.** Top PyPI packages are mostly libraries and developer tools;
  SIG's benchmark is mostly industrial systems.
- **Projects only, not single files.** Rated one at a time with these limits, the 9,162
  production files with at least one function in the Calibration set mostly land at the ends:

  | System property | `++` | `+` | `o` | `-` | `--` |
  |---|---|---|---|---|---|
  | unit complexity | 78% | 2% | 3% | 3% | 14% |
  | unit size | 44% | 11% | 9% | 11% | 26% |
  | unit interfacing | 51% | 9% | 6% | 11% | 24% |
  | duplication | 58% | 4% | 8% | 8% | 22% |
  | module coupling | 82% | | | | 18% |

  Limits calibrated on files would not fix this. A file has one fan-in, so its module
  coupling profile is 100% in one band. And 30% of files have one or two functions, so their
  profiles tie at a few values that no limit can split. The MCP server therefore gives a
  single file no Rating: `profile_file` returns its Risk profiles and its functions outside
  the low band, with the project's Ratings as context. Only the Ratings-only Approach still
  rates single files, so that it stays the Approach that was recorded. These shares predate
  2026-12, when duplication stopped counting blocks repeated only in test code (the stored
  `duplicated_lines` of 56 projects fell, cffi's most, from 1,871 to 907 lines).
- **A snapshot.** SIG recalibrates yearly. Rerunning the selection later picks newer commits;
  the pinned set reproduces these numbers.
- **Not SIG's numbers.** These are our own limits on our own Measures. They are not SIG or
  TÜV NORD Ratings and must not be called "SIG stars".

## Reproduce

From `backend/`:

```bash
# re-measure the pinned set (about 40 minutes; fetches only the .py files of each project)
uv run python ../scripts/select_calibration_set.py <checkout-folder> evaluation
# or select it anew from a top-PyPI snapshot (needs an authenticated `gh` for GitHub metadata)
uv run python ../scripts/select_calibration_set.py <checkout-folder> evaluation <top-pypi-packages.json>
# print the tables from the recorded Risk profiles
uv run python ../scripts/calibrate_rating_thresholds.py evaluation/calibration_risk_profiles.json
```
