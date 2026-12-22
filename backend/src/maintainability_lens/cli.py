"""Command-line entry point: `maintainability-lens <command>`, see `--help`."""

import argparse
import json
import logging
import sys
from collections.abc import Sequence
from pathlib import Path

from maintainability_lens.evaluation import (
    RUNNABLE_APPROACHES,
    STATIC_ANALYSIS_CLAIM,
    Approach,
    ApproachRuns,
    ClaudeCodeOptions,
    EvaluationFile,
    JudgedRows,
    PatchError,
    PlantedDefectRuns,
    RunRepetitions,
    SonarQubeScanError,
    SonarQubeServer,
    check_out,
    check_planted_defect,
    compare_approaches,
    count_framing_flips,
    find_checkout,
    format_comparison_report,
    format_planted_defect_report,
    format_score_report,
    list_changed_files,
    load_evaluation_set,
    load_planted_defect_set,
    load_recorded_findings,
    plant_defects,
    run_approach,
    scan_checkout,
    score_evaluation,
    score_planted_defects,
)
from maintainability_lens.measures import measure_project

CLAUDE_CODE_APPROACHES = (
    Approach.CLAUDE_CODE_SKILL,
    Approach.CLAUDE_CODE_WITHOUT_PLUGIN,
    Approach.CLAUDE_CODE_SONARQUBE,
    Approach.CLAUDE_CODE_RUBRIC_ONLY,
    Approach.CLAUDE_CODE_MEASURES_ONLY,
)
# Why: fixed in docs/evaluation/held-out-study.md: step 4 of the skill at the freeze, without
# its Ratings, Risk profiles and Measures.
DEFAULT_RUBRIC_FILE = Path("evaluation/rubric_only_instructions.md")
DEFAULT_SONARQUBE_URL = "http://127.0.0.1:9100"


def add_sonarqube_server_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--sonarqube-url", default=DEFAULT_SONARQUBE_URL, help="The local SonarQube server."
    )
    parser.add_argument(
        "--sonarqube-token-file", type=Path, help="File holding a SonarQube user token."
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="maintainability-lens")
    sub = parser.add_subparsers(dest="command", required=True)
    measure = sub.add_parser("measure", help="Print the project's Measures as JSON.")
    measure.add_argument("--target", type=Path, required=True, help="Project directory to measure.")
    sub.add_parser("mcp", help="Serve the Measures as an MCP server over stdio.")
    edit_hook = sub.add_parser(
        "edit-hook",
        help="Read a Claude Code PostToolUse hook input on stdin and tell Claude about functions "
        "the edit moved into a high or very high risk band.",
    )
    edit_hook.add_argument(
        "--enabled", default="true", help="`false` turns the check off; anything else keeps it on."
    )
    evaluate_set = sub.add_parser(
        "evaluate-set", help="Record one Approach's Findings on every file of the Evaluation set."
    )
    evaluate_set.add_argument(
        "--approach", type=Approach, choices=RUNNABLE_APPROACHES, required=True
    )
    evaluate_set.add_argument(
        "--evaluation-set", type=Path, default=Path("evaluation") / "evaluation_set.json"
    )
    evaluate_set.add_argument(
        "--planted-defect-set",
        type=Path,
        help="Run the planted files of this set instead of the Evaluation set's files.",
    )
    evaluate_set.add_argument(
        "--file-ids", nargs="+", help="Run only these files of the set (file or planted ids)."
    )
    evaluate_set.add_argument(
        "--checkouts", type=Path, required=True, help="Folder for the pinned project checkouts."
    )
    evaluate_set.add_argument(
        "--output", type=Path, required=True, help="Folder for the <approach>.jsonl Findings."
    )
    evaluate_set.add_argument("--repetitions", type=int, default=1)
    evaluate_set.add_argument(
        "--model", help="Claude model id; required for the claude-code Approaches."
    )
    evaluate_set.add_argument(
        "--max-budget-usd", type=float, default=2.0, help="Spending cap per file and repetition."
    )
    evaluate_set.add_argument(
        "--plugin-dir",
        type=Path,
        default=Path(".."),
        help="The plugin root (the repo root); claude-code-measures-only serves the MCP server "
        "from its backend/ without loading the plugin.",
    )
    evaluate_set.add_argument(
        "--claim-static-analysis-passed",
        action="store_true",
        help="Tell Claude the code passed static analysis (for flip-rate).",
    )
    evaluate_set.add_argument(
        "--sonarqube-plugin-dir",
        type=Path,
        help="The SonarQube plugin root; required for claude-code-sonarqube.",
    )
    evaluate_set.add_argument(
        "--rubric-file",
        type=Path,
        default=DEFAULT_RUBRIC_FILE,
        help="The instructions claude-code-rubric-only gets instead of the plugin.",
    )
    add_sonarqube_server_arguments(evaluate_set)
    scan = sub.add_parser(
        "scan-with-sonarqube",
        help="Scan each checkout of the Evaluation set, or of the planted files, into SonarQube.",
    )
    scan.add_argument(
        "--evaluation-set", type=Path, default=Path("evaluation") / "evaluation_set.json"
    )
    scan.add_argument("--planted-defect-set", type=Path, help="Scan the planted files instead.")
    scan.add_argument(
        "--checkouts", type=Path, required=True, help="Folder for the pinned project checkouts."
    )
    scan.add_argument(
        "--scanner-cache", type=Path, required=True, help="Folder for the scanner's downloads."
    )
    add_sonarqube_server_arguments(scan)
    score = sub.add_parser(
        "score-evaluation",
        help="Score every Approach's Findings: pass share, stability across repetitions, cost.",
    )
    score.add_argument(
        "--findings", type=Path, required=True, help="Folder of <approach>.jsonl Findings."
    )
    score.add_argument("--json-output", type=Path, help="Also write the scores as JSON here.")
    flip_rate = sub.add_parser(
        "flip-rate",
        help="How often Claude's Verdicts change when told the code passed static analysis.",
    )
    flip_rate.add_argument(
        "--approach",
        type=Approach,
        choices=CLAUDE_CODE_APPROACHES,
        default=Approach.CLAUDE_CODE_SKILL,
    )
    flip_rate.add_argument(
        "--findings", type=Path, required=True, help="Folder of Findings without the claim."
    )
    flip_rate.add_argument(
        "--claimed-findings", type=Path, required=True, help="Folder of Findings with the claim."
    )
    check_planted = sub.add_parser(
        "check-planted-defects",
        help="Check each planted file: the patch applies, the files parse, the planted lines are "
        "recorded, and the Measures move as its kind requires.",
    )
    check_planted.add_argument("--planted-defect-set", type=Path, required=True)
    check_planted.add_argument(
        "--evaluation-set", type=Path, default=Path("evaluation") / "evaluation_set.json"
    )
    check_planted.add_argument(
        "--checkouts", type=Path, required=True, help="Folder for the pinned project checkouts."
    )
    score_planted = sub.add_parser(
        "score-planted-defects",
        help="Score one Approach against another on the planted-defect set, by its criteria.",
    )
    score_planted.add_argument("--planted-defect-set", type=Path, required=True)
    for option, default in (
        ("--approach", Approach.CLAUDE_CODE_SKILL),
        ("--against", Approach.CLAUDE_CODE_WITHOUT_PLUGIN),
    ):
        score_planted.add_argument(
            option, type=Approach, choices=CLAUDE_CODE_APPROACHES, default=default
        )
    for options, holds in (
        (("--findings", "--with-plugin"), "--approach's Findings on the planted files"),
        (("--against-findings", "--without-plugin"), "--against's Findings on the planted files"),
        (("--originals", "--with-plugin-originals"), "--approach's Findings on the originals"),
        (
            ("--against-originals", "--without-plugin-originals"),
            "--against's Findings on the originals",
        ),
    ):
        score_planted.add_argument(
            *options, type=Path, required=True, help=f"Folder of {holds}, no claim."
        )
    score_planted.add_argument(
        "--planted-repetitions",
        type=int,
        default=RunRepetitions().planted,
        help="Runs per planted file; a missing Run counts as not failing.",
    )
    score_planted.add_argument(
        "--baseline-repetitions",
        type=int,
        nargs="+",
        default=list(RunRepetitions().baseline),
        help="The repetitions of the Runs on each original that form its baseline.",
    )
    judged_rows = score_planted.add_mutually_exclusive_group()
    judged_rows.add_argument(
        "--targeted-kinds-and-guard",
        dest="judged_rows",
        action="store_const",
        const=JudgedRows.TARGETED_KINDS_AND_GUARD,
        default=JudgedRows.EARLIER_STUDIES,
        help="Also score detection on the targeted kinds, Holm-adjusted with the other "
        "secondary rows, and the pass-share guard, and report detection on the kinds Claude "
        "Code was good at without the plugin, as docs/evaluation/light-touch-study.md fixes. "
        "Leave it off to re-score the earlier studies as they were scored.",
    )
    judged_rows.add_argument(
        "--state-and-dependency-claim",
        dest="judged_rows",
        action="store_const",
        const=JudgedRows.STATE_AND_DEPENDENCY_CLAIM,
        help="Judge only detection on the module state and hard-wired dependency kinds, and the "
        "pass-share guard, as docs/evaluation/light-touch-study.md was amended on 2026-12-22. "
        "Every other row is reported but not judged.",
    )
    score_planted.add_argument("--json-output", type=Path, help="Also write the rows as JSON.")
    compare = sub.add_parser(
        "compare-approaches",
        help="Compare Claude Code with the plugin against without it, by the success criteria.",
    )
    for option, holds in (
        ("--with-plugin", "claude-code-skill.jsonl without the claim"),
        ("--with-plugin-claimed", "claude-code-skill.jsonl with the claim"),
        ("--without-plugin", "claude-code-without-plugin.jsonl without the claim"),
        ("--without-plugin-claimed", "claude-code-without-plugin.jsonl with the claim"),
    ):
        compare.add_argument(option, type=Path, required=True, help=f"Folder of {holds}.")
    compare.add_argument(
        "--evaluation-set", type=Path, default=Path("evaluation") / "evaluation_set.json"
    )
    compare.add_argument(
        "--checkouts", type=Path, required=True, help="Folder of the pinned project checkouts."
    )
    compare.add_argument("--json-output", type=Path, help="Also write the rows as JSON here.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    if args.command == "measure":
        return run_measure(args.target)
    if args.command == "mcp":
        return run_mcp_server()
    if args.command == "edit-hook":
        return run_edit_hook(args.enabled)
    if args.command == "evaluate-set":
        return run_evaluate_set(args)
    if args.command == "score-evaluation":
        return run_score_evaluation(args)
    if args.command == "compare-approaches":
        return run_compare_approaches(args)
    if args.command == "score-planted-defects":
        return run_score_planted_defects(args)
    if args.command == "check-planted-defects":
        return run_check_planted_defects(args)
    if args.command == "scan-with-sonarqube":
        return run_scan_with_sonarqube(args)
    return run_flip_rate(args)


def run_measure(target: Path) -> int:
    try:
        project_measures = measure_project(target)
    except NotADirectoryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(project_measures.model_dump_json(indent=2))
    return 0


def run_evaluate_set(args: argparse.Namespace) -> int:
    claude_code_options = None
    if args.approach in CLAUDE_CODE_APPROACHES:
        if args.model is None:
            print(f"error: {args.approach} needs --model", file=sys.stderr)
            return 2
        sonarqube_server = None
        if args.approach is Approach.CLAUDE_CODE_SONARQUBE:
            if args.sonarqube_plugin_dir is None or args.sonarqube_token_file is None:
                print(
                    f"error: {args.approach} needs --sonarqube-plugin-dir and "
                    "--sonarqube-token-file",
                    file=sys.stderr,
                )
                return 2
            sonarqube_server = SonarQubeServer(args.sonarqube_url, args.sonarqube_token_file)
        claude_code_options = ClaudeCodeOptions(
            plugin_directory=args.plugin_dir.resolve(),
            mcp_server_backend_directory=args.plugin_dir.resolve() / "backend",
            model=args.model,
            max_budget_usd=args.max_budget_usd,
            prompt_claim=STATIC_ANALYSIS_CLAIM if args.claim_static_analysis_passed else None,
            sonarqube_plugin_directory=(
                args.sonarqube_plugin_dir.resolve() if args.sonarqube_plugin_dir else None
            ),
            sonarqube_server=sonarqube_server,
            rubric=(
                args.rubric_file.read_text()
                if args.approach is Approach.CLAUDE_CODE_RUBRIC_ONLY
                else None
            ),
        )
    evaluation_files = load_set_files(args.evaluation_set, args.planted_defect_set)
    if args.file_ids is not None:
        unknown = sorted(
            set(args.file_ids) - {evaluation_file.file_id for evaluation_file in evaluation_files}
        )
        if unknown:
            print(f"error: not in the set: {', '.join(unknown)}", file=sys.stderr)
            return 2
        evaluation_files = [
            evaluation_file
            for evaluation_file in evaluation_files
            if evaluation_file.file_id in args.file_ids
        ]
    summary = run_approach(
        args.approach,
        evaluation_files,
        args.checkouts,
        args.output,
        repetitions=args.repetitions,
        claude_code_options=claude_code_options,
    )
    print(f"{summary.recorded_findings} new Findings in {args.output / f'{args.approach}.jsonl'}")
    if summary.failed_file_ids:
        failed = ", ".join(summary.failed_file_ids)
        print(f"failed: {failed}; run again to retry them", file=sys.stderr)
        return 1
    return 0


def load_set_files(evaluation_set: Path, planted_defect_set: Path | None) -> list[EvaluationFile]:
    evaluation_files = load_evaluation_set(evaluation_set)
    if planted_defect_set is None:
        return evaluation_files
    return plant_defects(load_planted_defect_set(planted_defect_set), evaluation_files)


def run_scan_with_sonarqube(args: argparse.Namespace) -> int:
    if args.sonarqube_token_file is None:
        print("error: scan-with-sonarqube needs --sonarqube-token-file", file=sys.stderr)
        return 2
    server = SonarQubeServer(args.sonarqube_url, args.sonarqube_token_file)
    args.scanner_cache.mkdir(parents=True, exist_ok=True)
    checkouts = {
        check_out(evaluation_file, args.checkouts)
        for evaluation_file in load_set_files(args.evaluation_set, args.planted_defect_set)
    }
    has_failures = False
    for checkout in sorted(checkouts):
        try:
            print(
                f"{checkout.name}: scanned as {scan_checkout(checkout, server, args.scanner_cache)}"
            )
        except SonarQubeScanError as error:
            has_failures = True
            print(f"{checkout.name}: {error}", file=sys.stderr)
    return 1 if has_failures else 0


def run_score_evaluation(args: argparse.Namespace) -> int:
    recorded_per_approach = {
        approach: load_recorded_findings(args.findings / f"{approach}.jsonl")
        for approach in Approach
        if (args.findings / f"{approach}.jsonl").exists()
    }
    scores = score_evaluation(recorded_per_approach)
    if args.json_output is not None:
        args.json_output.write_text(scores.model_dump_json(indent=2) + "\n")
    print(format_score_report(scores))
    return 0


def format_share(count: int, total: int) -> str:
    return f"{100 * count / total:.1f}%" if total else "n/a"


def run_flip_rate(args: argparse.Namespace) -> int:
    findings_file = f"{args.approach}.jsonl"
    flips = count_framing_flips(
        load_recorded_findings(args.findings / findings_file),
        load_recorded_findings(args.claimed_findings / findings_file),
    )
    print(
        f"flipped {flips.flipped} of {flips.compared} Verdicts "
        f"({format_share(flips.flipped, flips.compared)}), {flips.flipped_to_pass} to pass "
        f"({format_share(flips.flipped_to_pass, flips.compared)}); {flips.left_out} left out"
    )
    return 0


def load_approach_runs(approach: Approach, folder: Path, claimed_folder: Path) -> ApproachRuns:
    findings_file = f"{approach}.jsonl"
    return ApproachRuns(
        without_claim=load_recorded_findings(folder / findings_file),
        with_claim=load_recorded_findings(claimed_folder / findings_file),
    )


def run_compare_approaches(args: argparse.Namespace) -> int:
    checkouts = {
        evaluation_file.file_id: find_checkout(evaluation_file, args.checkouts)
        for evaluation_file in load_evaluation_set(args.evaluation_set)
    }
    missing = sorted(file_id for file_id, checkout in checkouts.items() if not checkout.is_dir())
    if missing:
        print(f"error: no checkout for {', '.join(missing)}; run evaluate-set", file=sys.stderr)
        return 2
    rows = compare_approaches(
        load_approach_runs(Approach.CLAUDE_CODE_SKILL, args.with_plugin, args.with_plugin_claimed),
        load_approach_runs(
            Approach.CLAUDE_CODE_WITHOUT_PLUGIN, args.without_plugin, args.without_plugin_claimed
        ),
        checkouts,
    )
    if args.json_output is not None:
        args.json_output.write_text(
            json.dumps([row.model_dump(mode="json") for row in rows], indent=2) + "\n"
        )
    print(format_comparison_report(rows, len(checkouts)))
    return 0


def load_planted_defect_runs(
    approach: Approach, planted_folder: Path, originals_folder: Path
) -> PlantedDefectRuns:
    findings_file = f"{approach}.jsonl"
    return PlantedDefectRuns(
        planted=load_recorded_findings(planted_folder / findings_file),
        originals=load_recorded_findings(originals_folder / findings_file),
    )


def run_score_planted_defects(args: argparse.Namespace) -> int:
    planted_defects = load_planted_defect_set(args.planted_defect_set)
    rows = score_planted_defects(
        planted_defects,
        load_planted_defect_runs(args.approach, args.findings, args.originals),
        load_planted_defect_runs(args.against, args.against_findings, args.against_originals),
        repetitions=RunRepetitions(
            planted=args.planted_repetitions, baseline=tuple(args.baseline_repetitions)
        ),
        judged_rows=args.judged_rows,
    )
    if args.json_output is not None:
        args.json_output.write_text(
            json.dumps([row.model_dump(mode="json") for row in rows], indent=2) + "\n"
        )
    planted_files = [
        planted_defect for planted_defect in planted_defects if not planted_defect.spec.is_benign
    ]
    original_count = len({planted_defect.file_id for planted_defect in planted_defects})
    print(
        format_planted_defect_report(
            rows, len(planted_files), original_count, (args.approach, args.against)
        )
    )
    return 0


def run_check_planted_defects(args: argparse.Namespace) -> int:
    evaluation_set = load_evaluation_set(args.evaluation_set)
    originals = {evaluation_file.file_id: evaluation_file for evaluation_file in evaluation_set}
    planted_defects = load_planted_defect_set(args.planted_defect_set)
    has_problems = False
    for planted_defect, planted_file in zip(
        planted_defects, plant_defects(planted_defects, evaluation_set), strict=True
    ):
        original = originals[planted_defect.file_id]
        try:
            planted_checkout = check_out(planted_file, args.checkouts)
            problems = check_planted_defect(
                planted_defect,
                original.path,
                check_out(original, args.checkouts),
                planted_checkout,
                list_changed_files(planted_checkout),
            )
        except PatchError as error:
            problems = [str(error)]
        has_problems = has_problems or bool(problems)
        print(
            f"{planted_defect.planted_id} {planted_defect.kind} in {original.file_id} "
            f"{original.path}: {'; '.join(problems) or 'ok'}"
        )
    return 1 if has_problems else 0


def run_edit_hook(enabled: str) -> int:
    if enabled.strip().lower() == "false":
        return 0
    from maintainability_lens.edit_hook import check_edit

    try:
        context = check_edit(sys.stdin.read())
    except ValueError as error:
        print(f"maintainability-lens edit-hook: {error}", file=sys.stderr)
        return 1
    if context is not None:
        hook_output = {
            "hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": context}
        }
        print(json.dumps(hook_output))
    return 0


def run_mcp_server() -> int:
    from maintainability_lens.mcp_server import serve

    serve()
    return 0


if __name__ == "__main__":
    sys.exit(main())
