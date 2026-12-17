import pytest

from maintainability_lens.evaluation.paired_permutation import (
    adjust_by_holm,
    draw_swaps,
    find_permutation_p_value,
)


def test_swaps_pick_a_subset_of_the_originals_and_vary() -> None:
    file_ids = ["F01", "F02", "F03", "F04"]

    swaps = list(draw_swaps(file_ids, permutations=50, seed=0))

    assert len(swaps) == 50
    assert all(swapped <= set(file_ids) for swapped in swaps)
    assert len({frozenset(swapped) for swapped in swaps}) > 1


def test_the_same_seed_draws_the_same_swaps() -> None:
    file_ids = ["F01", "F02", "F03"]

    assert list(draw_swaps(file_ids, 20, seed=0)) == list(draw_swaps(file_ids, 20, seed=0))


def test_the_p_value_counts_swaps_at_least_as_extreme_in_either_direction_plus_one() -> None:
    assert find_permutation_p_value(0.5, [0.1, -0.6, 0.5, 0.2]) == 3 / 5


def test_a_difference_no_swap_reaches_still_has_a_p_value_above_zero() -> None:
    assert find_permutation_p_value(0.9, [0.1, -0.2, 0.0]) == 1 / 4


def test_holm_multiplies_the_smallest_p_value_by_the_number_of_rows_and_keeps_the_order() -> None:
    assert adjust_by_holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])


def test_holm_never_adjusts_a_p_value_above_one() -> None:
    assert adjust_by_holm([0.6, 0.7]) == [1.0, 1.0]
