from maintainability_lens.evaluation.paired_bootstrap import (
    draw_resamples,
    find_percentile_interval,
)


def test_resamples_draw_as_many_files_as_there_are_with_replacement() -> None:
    file_ids = ["F01", "F02", "F03"]

    resamples = list(draw_resamples(file_ids, resamples=50, seed=0))

    assert len(resamples) == 50
    assert all(len(resample) == 3 and set(resample) <= set(file_ids) for resample in resamples)
    assert any(len(set(resample)) < 3 for resample in resamples)


def test_the_same_seed_draws_the_same_resamples() -> None:
    file_ids = ["F01", "F02", "F03"]

    assert list(draw_resamples(file_ids, 20, seed=0)) == list(draw_resamples(file_ids, 20, seed=0))


def test_the_percentile_interval_cuts_both_tails() -> None:
    assert find_percentile_interval([float(value) for value in range(101)], 0.9) == (5.0, 95.0)
