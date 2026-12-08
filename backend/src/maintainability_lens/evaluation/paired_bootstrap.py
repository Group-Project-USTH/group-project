import random
from collections.abc import Iterator, Sequence


def draw_resamples(file_ids: Sequence[str], resamples: int, seed: int) -> Iterator[list[str]]:
    generator = random.Random(seed)
    for _ in range(resamples):
        yield generator.choices(file_ids, k=len(file_ids))


def find_percentile_interval(values: Sequence[float], confidence: float) -> tuple[float, float]:
    ordered = sorted(values)
    last_position = len(ordered) - 1
    tail = (1 - confidence) / 2
    return ordered[round(tail * last_position)], ordered[round((1 - tail) * last_position)]
