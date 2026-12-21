from pathlib import Path

from maintainability_lens.evaluation import (
    PlantedDefect,
    PlantedDefectKind,
    PlantedLines,
    check_planted_defect,
)

SHORT_FUNCTION = "def total(prices):\n    return sum(prices)\n"
LONG_FUNCTION = (
    "def total(prices):\n"
    + "".join(f"    step_{index} = {index}\n" for index in range(35))
    + "    return sum(prices)\n"
)


def write_project(folder: Path, source: str) -> Path:
    folder.mkdir(parents=True)
    (folder / "app.py").write_text(source)
    return folder


def planted(kind: PlantedDefectKind, line_end: int, file: str = "app.py") -> PlantedDefect:
    return PlantedDefect(
        planted_id="P01",
        file_id="F01",
        kind=kind,
        patch=Path("P01.patch"),
        planted_lines=[PlantedLines(file=file, line_start=1, line_end=line_end)],
    )


def check(tmp_path: Path, defect: PlantedDefect, planted_source: str) -> list[str]:
    return check_planted_defect(
        defect,
        "app.py",
        write_project(tmp_path / "original", SHORT_FUNCTION),
        write_project(tmp_path / "planted", planted_source),
        ["app.py"],
    )


def test_long_function_that_reaches_high_risk_unit_size_passes(tmp_path: Path) -> None:
    assert check(tmp_path, planted(PlantedDefectKind.LONG_FUNCTION, 37), LONG_FUNCTION) == []


def test_measured_defect_that_leaves_its_system_property_low_is_reported(
    tmp_path: Path,
) -> None:
    source = "def total(prices):\n    subtotal = sum(prices)\n    return subtotal\n"

    problems = check(tmp_path, planted(PlantedDefectKind.LONG_FUNCTION, 3), source)

    assert any("unit_size" in problem for problem in problems)


def test_meaningless_names_that_change_no_band_pass(tmp_path: Path) -> None:
    source = "def total(tmp):\n    return sum(tmp)\n"

    assert check(tmp_path, planted(PlantedDefectKind.MEANINGLESS_NAMES, 2), source) == []


def test_not_measured_defect_that_changes_a_band_is_reported(tmp_path: Path) -> None:
    problems = check(tmp_path, planted(PlantedDefectKind.MEANINGLESS_NAMES, 37), LONG_FUNCTION)

    assert any("band" in problem for problem in problems)


def test_changed_file_without_planted_lines_is_reported(tmp_path: Path) -> None:
    defect = planted(PlantedDefectKind.MEANINGLESS_NAMES, 2)

    problems = check_planted_defect(
        defect,
        "app.py",
        write_project(tmp_path / "original", SHORT_FUNCTION),
        write_project(tmp_path / "planted", "def total(tmp):\n    return sum(tmp)\n"),
        ["app.py", "other.py"],
    )

    assert any("other.py" in problem for problem in problems)


def test_planted_lines_past_the_end_of_the_file_are_reported(tmp_path: Path) -> None:
    source = "def total(tmp):\n    return sum(tmp)\n"

    problems = check(tmp_path, planted(PlantedDefectKind.MEANINGLESS_NAMES, 9), source)

    assert any("line 9" in problem for problem in problems)


def test_planted_file_that_does_not_parse_is_reported(tmp_path: Path) -> None:
    problems = check(tmp_path, planted(PlantedDefectKind.MEANINGLESS_NAMES, 1), "def total(:\n")

    assert any("parse" in problem for problem in problems)


def test_benign_long_mapping_that_reaches_high_risk_unit_size_passes(tmp_path: Path) -> None:
    benign = planted(PlantedDefectKind.BENIGN_LONG_MAPPING, 37)

    assert check(tmp_path, benign, LONG_FUNCTION) == []


def test_benign_control_that_leaves_its_measure_low_is_reported(tmp_path: Path) -> None:
    source = "def total(prices):\n    subtotal = sum(prices)\n    return subtotal\n"

    problems = check(tmp_path, planted(PlantedDefectKind.BENIGN_LONG_MAPPING, 3), source)

    assert any("unit_size" in problem for problem in problems)


def test_message_chain_that_changes_no_band_passes(tmp_path: Path) -> None:
    source = "def total(prices):\n    return sum(prices.catalogue().items().values())\n"

    assert check(tmp_path, planted(PlantedDefectKind.MESSAGE_CHAIN, 2), source) == []
