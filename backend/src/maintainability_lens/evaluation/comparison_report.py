from maintainability_lens.evaluation.paired_comparison import (
    CONFIDENCE,
    RESAMPLES,
    SEED,
    ComparedRow,
    ComparisonOutcome,
    DecisionRule,
)
from maintainability_lens.evaluation.planted_defect_rows import (
    PASS_SHARE_GUARD_MARGIN,
    STATE_AND_DEPENDENCY,
    BetterClaim,
    find_better_claim,
)
from maintainability_lens.evaluation.recorded_findings import Approach

APPROACH_LABELS = {
    Approach.CLAUDE_CODE_SKILL: "with the plugin",
    Approach.CLAUDE_CODE_WITHOUT_PLUGIN: "without the plugin",
    Approach.CLAUDE_CODE_SONARQUBE: "with SonarQube",
    Approach.CLAUDE_CODE_RUBRIC_ONLY: "with the rubric alone",
    Approach.CLAUDE_CODE_MEASURES_ONLY: "with the Measures alone",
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


def format_p_value(p_value: float | None) -> str:
    return "n/a" if p_value is None else f"{p_value:.3f}"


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
        DecisionRule.BOOTSTRAP_INTERVAL,
    )


def format_planted_defect_report(
    rows: list[ComparedRow],
    planted_count: int,
    original_count: int,
    approaches: tuple[Approach, Approach],
) -> str:
    compared, against = (APPROACH_LABELS[approach] for approach in approaches)
    report = format_report(
        rows,
        f"Claude Code {compared} against {against}, on {planted_count} planted files from "
        f"{original_count} originals",
        "the originals",
        approaches,
        DecisionRule.SIGN_FLIP_HOLM,
    )
    claim = find_better_claim(rows)
    if claim is None:
        return report
    return "\n".join([report, "", *describe_better_claim(claim, compared, against)])


def describe_better_claim(claim: BetterClaim, compared: str, against: str) -> list[str]:
    guard, primary = claim.guard, claim.primary
    margin = format_difference(-PASS_SHARE_GUARD_MARGIN, False)
    verdict_on_compared = "is better" if claim.is_better else "is not shown better"
    scope = f", on the {STATE_AND_DEPENDENCY} only" if claim.is_narrow else ""
    return [
        f"Guard: pass share on the originals, {compared} minus {against}: "
        f"{format_difference(guard.difference, False)}, interval "
        f"{format_interval(guard.interval, False)}; it holds if the lower end is above {margin}: "
        f"{guard.outcome}.",
        f"Claim{scope}: {compared} is better only if the primary row is a difference in its "
        "favour and the guard holds. Primary row: "
        f"{describe_outcome(primary.outcome, compared, against)}; "
        f"guard: {guard.outcome}. So {compared} {verdict_on_compared}.",
    ]


def format_report(
    rows: list[ComparedRow],
    title: str,
    resampled: str,
    approaches: tuple[Approach, Approach],
    decision_rule: DecisionRule,
) -> str:
    compared, against = (APPROACH_LABELS[approach] for approach in approaches)
    method = (
        f"{100 * CONFIDENCE:.0f}% bootstrap interval over {RESAMPLES:,} resamples of {resampled}, "
        f"seed {SEED}"
    )
    if decision_rule is DecisionRule.SIGN_FLIP_HOLM:
        method += (
            f"; p from a paired sign-flip test over {RESAMPLES:,} random swaps of the two "
            f"Approaches within {resampled}, seed {SEED}"
        )
    lines = [
        f"{title}. Difference: {compared} minus {against}; {method}. "
        f"Outcome: better only if {decision_rule}.",
        "",
    ]
    if decision_rule is DecisionRule.SIGN_FLIP_HOLM:
        lines += [
            f"| | {compared} | {against} | difference | interval | p | p, Holm | outcome |",
            "|---|---|---|---|---|---|---|---|",
        ]
    else:
        lines += [
            f"| | {compared} | {against} | difference | interval | outcome |",
            "|---|---|---|---|---|---|",
        ]
    for row in rows:
        p_values = (
            f"| {format_p_value(row.p_value)} | {format_p_value(row.adjusted_p_value)} "
            if decision_rule is DecisionRule.SIGN_FLIP_HOLM
            else ""
        )
        lines.append(
            f"| {row.name} ({row.direction}) "
            f"| {format_value(row.compared, row.is_usd)} "
            f"| {format_value(row.against, row.is_usd)} "
            f"| {format_difference(row.difference, row.is_usd)} "
            f"| {format_interval(row.interval, row.is_usd)} "
            f"{p_values}"
            f"| {describe_outcome(row.outcome, compared, against)} |"
        )
    return "\n".join(lines)
