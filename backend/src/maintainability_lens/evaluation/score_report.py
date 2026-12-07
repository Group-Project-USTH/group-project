from maintainability_lens.evaluation.evaluation_scores import EvaluationScores
from maintainability_lens.schemas import Characteristic


def format_number(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.2f}"


def format_score_report(scores: EvaluationScores) -> str:
    approach_names = [str(approach.approach) for approach in scores.approaches]
    lines = [
        "Share of pass Verdicts",
        "",
        "| Characteristic | " + " | ".join(approach_names) + " |",
        "|---|" + "---|" * len(approach_names),
    ]
    for characteristic in Characteristic:
        pass_shares = [
            format_number(approach.pass_share_per_characteristic[characteristic])
            for approach in scores.approaches
        ]
        lines.append(f"| {characteristic} | " + " | ".join(pass_shares) + " |")
    overall = [format_number(approach.pass_share) for approach in scores.approaches]
    lines.append("| all | " + " | ".join(overall) + " |")
    lines += [
        "",
        "| Approach | models | repetitions | pairs | unanimous share "
        "| alpha across repetitions | cost USD |",
        "|---|---|---|---|---|---|---|",
    ]
    for approach in scores.approaches:
        lines.append(
            f"| {approach.approach} | {', '.join(approach.models) or '-'} | "
            f"{approach.repetitions} | {approach.pairs} | "
            f"{format_number(approach.unanimous_share)} | "
            f"{format_number(approach.alpha_across_repetitions)} | "
            f"{format_number(approach.total_cost_usd)} |"
        )
    return "\n".join(lines)
