from maintainability_lens.evaluation.approach_comparison import (
    CONFIDENCE,
    RESAMPLES,
    SEED,
    ComparedRow,
    ComparisonOutcome,
)
from maintainability_lens.evaluation.recorded_findings import Approach

APPROACH_LABELS = {
    Approach.CLAUDE_CODE_SKILL: "with the plugin",
    Approach.CLAUDE_CODE_WITHOUT_PLUGIN: "without the plugin",
    Approach.CLAUDE_CODE_SONARQUBE: "with SonarQube",
}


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


def describe_outcome(outcome: ComparisonOutcome, compared: str, against: str) -> str:
    if outcome is ComparisonOutcome.COMPARED_BETTER:
        return f"{compared} is better"
    if outcome is ComparisonOutcome.AGAINST_BETTER:
        return f"{against} is better"
    return str(outcome)


def format_comparison_report(rows: list[ComparedRow], file_count: int) -> str:
    return format_report(
        rows,
        f"Claude Code with the plugin against without it, on {file_count} files",
        "the files",
        (Approach.CLAUDE_CODE_SKILL, Approach.CLAUDE_CODE_WITHOUT_PLUGIN),
    )


def format_planted_defect_report(
    rows: list[ComparedRow],
    planted_count: int,
    original_count: int,
    approaches: tuple[Approach, Approach],
) -> str:
    compared, against = (APPROACH_LABELS[approach] for approach in approaches)
    return format_report(
        rows,
        f"Claude Code {compared} against {against}, on {planted_count} planted files from "
        f"{original_count} originals",
        "the originals",
        approaches,
    )


def format_report(
    rows: list[ComparedRow],
    title: str,
    resampled: str,
    approaches: tuple[Approach, Approach],
) -> str:
    compared, against = (APPROACH_LABELS[approach] for approach in approaches)
    lines = [
        f"{title}. Difference: {compared} minus {against}; {100 * CONFIDENCE:.0f}% bootstrap "
        f"interval over {RESAMPLES:,} resamples of {resampled}, seed {SEED}.",
        "",
        f"| | {compared} | {against} | difference | interval | outcome |",
        "|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| {row.name} ({row.direction}) "
            f"| {format_value(row.compared, row.is_usd)} "
            f"| {format_value(row.against, row.is_usd)} "
            f"| {format_difference(row.difference, row.is_usd)} "
            f"| {format_interval(row.interval, row.is_usd)} "
            f"| {describe_outcome(row.outcome, compared, against)} |"
        )
    return "\n".join(lines)
