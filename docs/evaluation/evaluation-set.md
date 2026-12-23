# The Evaluation set

The Evaluation set is 30 Python files from six open-source projects, each at a pinned commit,
listed in [`backend/evaluation/evaluation_set.json`](../../backend/evaluation/evaluation_set.json).
Every Approach gives a Verdict for each file and each of the five Characteristics: 150
pairs. `backend/README.md` has the commands that record and score them.

It was first meant to be rated by hand as well; there are no raters, so the Approaches are
compared with each other.

## How the files were chosen

[`scripts/select_evaluation_set.py`](../../scripts/select_evaluation_set.py) checks out each
project at its commit, computes our Measures, and keeps production files that have 30 to 600
lines of code and at least two units. It then draws 10 files from each size band (30-149,
150-349, 350-600 lines of code), spread over the SIG 2007 complexity bands of each file's
worst unit (up to 10, 11-20, over 20), with at most six files per project, a fixed random
seed, and the order shuffled. Rerunning it gives the same 30 files:

```bash
uv run --project backend python scripts/select_evaluation_set.py <checkout-folder> backend/evaluation/evaluation_set.json
```

The same script drew the originals of the fresh planted-defect set
([its record at 291e92a](https://github.com/Group-Project-USTH/group-project/blob/291e92a/docs/evaluation/planted-defects-fresh.md)) with `--seed 20261216 --id-prefix N
--exclude backend/evaluation/evaluation_set.json`.

Only references (repository, commit and path) are stored, never copies. The projects are
under MIT, BSD-3-Clause, Apache-2.0, MPL-2.0 and the Unlicense.
