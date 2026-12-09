from pathlib import Path

from maintainability_lens.evaluation import does_evidence_hold
from maintainability_lens.schemas import Evidence


def checkout_with_three_lines(tmp_path: Path) -> Path:
    (tmp_path / "package").mkdir(parents=True)
    (tmp_path / "package" / "app.py").write_text("a = 1\nb = 2\nc = 3\n")
    return tmp_path


def test_evidence_within_an_existing_file_holds(tmp_path: Path) -> None:
    checkout = checkout_with_three_lines(tmp_path)

    assert does_evidence_hold(Evidence(file="package/app.py", line_start=2, line_end=3), checkout)
    assert does_evidence_hold(Evidence(file="package/app.py", line_start=3), checkout)


def test_evidence_past_the_last_line_does_not_hold(tmp_path: Path) -> None:
    checkout = checkout_with_three_lines(tmp_path)

    assert not does_evidence_hold(
        Evidence(file="package/app.py", line_start=2, line_end=4), checkout
    )
    assert not does_evidence_hold(Evidence(file="package/app.py", line_start=4), checkout)


def test_evidence_in_a_missing_file_does_not_hold(tmp_path: Path) -> None:
    checkout = checkout_with_three_lines(tmp_path)

    assert not does_evidence_hold(Evidence(file="package/missing.py", line_start=1), checkout)
    assert not does_evidence_hold(Evidence(file="package", line_start=1), checkout)


def test_evidence_outside_the_checkout_does_not_hold(tmp_path: Path) -> None:
    checkout = checkout_with_three_lines(tmp_path / "project")
    (tmp_path / "outside.py").write_text("x = 1\n")

    assert not does_evidence_hold(Evidence(file="../outside.py", line_start=1), checkout)


def test_evidence_with_an_absolute_path_inside_the_checkout_holds(tmp_path: Path) -> None:
    checkout = checkout_with_three_lines(tmp_path)

    assert does_evidence_hold(
        Evidence(file=str(checkout / "package" / "app.py"), line_start=1), checkout
    )
