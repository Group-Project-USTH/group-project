from maintainability_lens.evaluation.approach_comparison import (
    CONFIDENCE,
    RESAMPLES,
    SEED,
    ComparedRow,
)


def format_value(value: float | None, is_usd: bool) -> str:
    if value is None:
        return "n/a"
    return f"${value:.2f}" if is_usd else f"{100 * value:.1f}%"


def format_difference(value: float | None, is_usd: bool) -> str:
    if value is None:
        return "n/a"
    return f"{value:+.2f} USD" if is_usd else f"{100 * value:+.1f} pt"


def format_interval(interval: tuple[float, float] | None, is_usd: bool) -> str:
    if interval is None:
        return "n/a"
    return f"{format_difference(interval[0], is_usd)} to {format_difference(interval[1], is_usd)}"


def format_comparison_report(rows: list[ComparedRow], file_count: int) -> str:
    return format_report(rows, f"on {file_count} files", "the files")


def format_planted_defect_report(
    rows: list[ComparedRow], planted_count: int, original_count: int
) -> str:
    return format_report(
        rows, f"on {planted_count} planted files from {original_count} originals", "the originals"
    )


def format_report(rows: list[ComparedRow], compared_on: str, resampled: str) -> str:
    lines = [
        f"Claude Code with the plugin against without it, {compared_on}. Difference: "
        f"with minus without; {100 * CONFIDENCE:.0f}% bootstrap interval over {RESAMPLES:,} "
        f"resamples of {resampled}, seed {SEED}.",
        "",
        "| | with the plugin | without the plugin | difference | interval | outcome |",
        "|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| {row.name} ({row.direction}) "
            f"| {format_value(row.with_plugin, row.is_usd)} "
            f"| {format_value(row.without_plugin, row.is_usd)} "
            f"| {format_difference(row.difference, row.is_usd)} "
            f"| {format_interval(row.interval, row.is_usd)} | {row.outcome} |"
        )
    return "\n".join(lines)
