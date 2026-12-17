import random
from collections.abc import Iterator, Sequence

# Why: permuted differences equal to the observed one can differ from it by rounding.
ROUNDING_TOLERANCE = 1e-12


def draw_swaps(file_ids: Sequence[str], permutations: int, seed: int) -> Iterator[set[str]]:
    generator = random.Random(seed)
    for _ in range(permutations):
        yield {file_id for file_id in file_ids if generator.random() < 0.5}


def find_permutation_p_value(observed: float, permuted: Sequence[float]) -> float:
    at_least_as_extreme = sum(
        abs(difference) >= abs(observed) - ROUNDING_TOLERANCE for difference in permuted
    )
    return (1 + at_least_as_extreme) / (1 + len(permuted))


def adjust_by_holm(p_values: Sequence[float]) -> list[float]:
    order = sorted(range(len(p_values)), key=lambda position: p_values[position])
    adjusted = [0.0] * len(p_values)
    running_maximum = 0.0
    for rank, position in enumerate(order):
        running_maximum = max(
            running_maximum, min(1.0, (len(p_values) - rank) * p_values[position])
        )
        adjusted[position] = running_maximum
    return adjusted
