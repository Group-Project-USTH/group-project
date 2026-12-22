from pathlib import Path

from maintainability_lens.measures import measure_project
from maintainability_lens.ratings import compare_ratings, rate_project
from maintainability_lens.schemas import (
    ChangeScope,
    Characteristic,
    RatingChanges,
    RenamedFile,
    RiskBand,
    SystemProperty,
)


def function_of(name: str, body_line_count: int, parameters: str = "x") -> str:
    body = "".join(f"    x = x + {step}\n" for step in range(body_line_count))
    return f"def {name}({parameters}):\n{body}    return x\n"


def write_files(project: Path, files: dict[str, str]) -> Path:
    project.mkdir(parents=True)
    for file, source in files.items():
        (project / file).parent.mkdir(parents=True, exist_ok=True)
        (project / file).write_text(source)
    return project


def compare(
    tmp_path: Path,
    base_files: dict[str, str],
    files: dict[str, str],
    renamed_files: list[RenamedFile] | None = None,
) -> RatingChanges:
    base = measure_project(write_files(tmp_path / "base" / "project", base_files))
    current = measure_project(write_files(tmp_path / "current" / "project", files))
    change_scope = ChangeScope(
        base="main",
        base_commit="abc123",
        changed_files=["app.py"],
        renamed_files=renamed_files or [],
    )
    return compare_ratings(base, current, change_scope)


def test_a_function_that_grew_into_a_worse_band_is_listed_with_both_values(
    tmp_path: Path,
) -> None:
    changes = compare(
        tmp_path, {"app.py": function_of("grow", 10)}, {"app.py": function_of("grow", 40)}
    )

    [unit] = changes.worsened_units
    assert (unit.file, unit.function, unit.system_property) == (
        "app.py",
        "grow",
        SystemProperty.UNIT_SIZE,
    )
    assert (unit.base_value, unit.base_band, unit.value, unit.band) == (
        12,
        RiskBand.LOW,
        42,
        RiskBand.HIGH,
    )
    assert changes.improved_units == []


def test_a_new_function_outside_the_low_band_is_listed_without_a_base(tmp_path: Path) -> None:
    changes = compare(
        tmp_path,
        {"app.py": function_of("old", 2)},
        {"app.py": function_of("old", 2) + "\n\n" + function_of("new", 2, "a, b, c")},
    )

    [unit] = changes.worsened_units
    assert (unit.function, unit.system_property, unit.base_band, unit.band) == (
        "new",
        SystemProperty.UNIT_INTERFACING,
        None,
        RiskBand.MODERATE,
    )


def test_a_function_that_shrank_into_a_better_band_is_listed_as_improved(
    tmp_path: Path,
) -> None:
    changes = compare(
        tmp_path, {"app.py": function_of("shrink", 70)}, {"app.py": function_of("shrink", 5)}
    )

    assert changes.worsened_units == []
    [unit] = changes.improved_units
    assert (unit.function, unit.base_band, unit.band) == (
        "shrink",
        RiskBand.VERY_HIGH,
        RiskBand.LOW,
    )


def test_test_code_is_left_out(tmp_path: Path) -> None:
    changes = compare(
        tmp_path,
        {"tests/test_app.py": function_of("test_grow", 2)},
        {"tests/test_app.py": function_of("test_grow", 70)},
    )

    assert changes.worsened_units == []


def test_a_file_whose_fan_in_moved_to_a_worse_band_is_listed(tmp_path: Path) -> None:
    importers = {f"user_{index}.py": "import core\n" for index in range(4)}
    changes = compare(
        tmp_path,
        {"core.py": "VALUE = 1\n", "user_0.py": "import core\n"},
        {"core.py": "VALUE = 1\n", **importers},
    )

    [file] = changes.worsened_fan_in_files
    assert (file.file, file.base_fan_in, file.base_band, file.fan_in, file.band) == (
        "core.py",
        1,
        RiskBand.LOW,
        4,
        RiskBand.MODERATE,
    )


def test_gives_each_rating_before_and_after(tmp_path: Path) -> None:
    base_files = {"app.py": function_of("grow", 10)}
    files = {"app.py": function_of("grow", 70)}
    changes = compare(tmp_path, base_files, files)

    base_ratings = rate_project(measure_project(tmp_path / "base" / "project"))
    ratings = rate_project(measure_project(tmp_path / "current" / "project"))
    unit_size = next(
        change
        for change in changes.system_property_changes
        if change.system_property is SystemProperty.UNIT_SIZE
    )
    base_unit_size, unit_size_now = (
        next(
            rating.rating
            for rating in project_ratings.system_property_ratings
            if rating.system_property is SystemProperty.UNIT_SIZE
        )
        for project_ratings in (base_ratings, ratings)
    )
    assert (unit_size.base_rating, unit_size.rating) == (base_unit_size, unit_size_now)
    assert unit_size.base_rating != unit_size.rating
    assert [change.characteristic for change in changes.characteristic_changes] == list(
        Characteristic
    )
    assert (changes.base, changes.base_commit, changes.changed_files) == (
        "main",
        "abc123",
        ["app.py"],
    )


def test_a_removed_function_outside_the_low_band_is_listed_as_removed(tmp_path: Path) -> None:
    changes = compare(
        tmp_path,
        {"app.py": function_of("short", 2) + "\n\n" + function_of("long", 40)},
        {"app.py": function_of("short", 2)},
    )

    [unit] = changes.removed_units
    assert (unit.file, unit.function, unit.system_property, unit.base_value, unit.base_band) == (
        "app.py",
        "long",
        SystemProperty.UNIT_SIZE,
        42,
        RiskBand.HIGH,
    )
    assert changes.worsened_units == []
    assert changes.improved_units == []


def test_a_renamed_function_is_listed_as_removed_and_as_new_with_the_same_value(
    tmp_path: Path,
) -> None:
    changes = compare(
        tmp_path, {"app.py": function_of("before", 40)}, {"app.py": function_of("after", 40)}
    )

    [removed] = changes.removed_units
    [new] = changes.worsened_units
    assert (removed.function, removed.base_value, removed.base_band) == (
        "before",
        42,
        RiskBand.HIGH,
    )
    assert (new.function, new.base_band, new.value, new.band) == (
        "after",
        None,
        42,
        RiskBand.HIGH,
    )


def test_a_definition_added_above_an_unchanged_one_of_the_same_name_is_the_new_one(
    tmp_path: Path,
) -> None:
    unchanged = function_of("load", 40)
    changes = compare(
        tmp_path,
        {"app.py": unchanged},
        {"app.py": function_of("load", 70) + "\n\n" + unchanged},
    )

    [new] = changes.worsened_units
    assert (new.line_start, new.base_value, new.value, new.band) == (
        1,
        None,
        72,
        RiskBand.VERY_HIGH,
    )
    assert changes.improved_units == []
    assert changes.removed_units == []


def test_a_definition_removed_above_an_unchanged_one_of_the_same_name_is_the_removed_one(
    tmp_path: Path,
) -> None:
    unchanged = function_of("load", 40)
    changes = compare(
        tmp_path,
        {"app.py": function_of("load", 70) + "\n\n" + unchanged},
        {"app.py": unchanged},
    )

    [removed] = changes.removed_units
    assert (removed.line_start, removed.base_value) == (1, 72)
    assert changes.worsened_units == []
    assert changes.improved_units == []


def test_a_changed_definition_is_compared_with_the_same_named_one_that_is_not_unchanged(
    tmp_path: Path,
) -> None:
    unchanged = function_of("load", 40)
    changes = compare(
        tmp_path,
        {"app.py": function_of("load", 10) + "\n\n" + unchanged},
        {"app.py": unchanged + "\n\n" + function_of("load", 70)},
    )

    [grown] = changes.worsened_units
    assert (grown.base_value, grown.value) == (12, 72)
    assert changes.improved_units == []
    assert changes.removed_units == []


def test_same_named_definitions_are_matched_on_all_their_measures_together(
    tmp_path: Path,
) -> None:
    changes = compare(
        tmp_path,
        {"app.py": function_of("load", 40, "a, b, c")},
        {
            "app.py": function_of("load", 40, "a, b, c, d, e")
            + "\n\n"
            + function_of("load", 40, "a, b, c")
        },
    )

    assert {(unit.line_start, unit.system_property) for unit in changes.worsened_units} == {
        (1, SystemProperty.UNIT_SIZE),
        (1, SystemProperty.UNIT_INTERFACING),
    }


BEFORE_TO_AFTER = RenamedFile(base_file="before.py", file="after.py")


def test_an_unchanged_function_in_a_renamed_file_is_not_listed(tmp_path: Path) -> None:
    source = function_of("long", 40)
    changes = compare(tmp_path, {"before.py": source}, {"after.py": source}, [BEFORE_TO_AFTER])

    assert changes.worsened_units == []
    assert changes.improved_units == []
    assert changes.removed_units == []
    assert changes.renamed_files == [BEFORE_TO_AFTER]


def test_a_function_that_grew_in_a_renamed_file_is_listed_with_both_values(
    tmp_path: Path,
) -> None:
    changes = compare(
        tmp_path,
        {"before.py": function_of("grow", 10)},
        {"after.py": function_of("grow", 40)},
        [BEFORE_TO_AFTER],
    )

    [unit] = changes.worsened_units
    assert (unit.file, unit.base_value, unit.value) == ("after.py", 12, 42)


def test_a_function_removed_from_a_renamed_file_is_listed_at_its_place_in_the_base(
    tmp_path: Path,
) -> None:
    changes = compare(
        tmp_path,
        {"before.py": function_of("short", 2) + "\n\n" + function_of("long", 40)},
        {"after.py": function_of("short", 2)},
        [BEFORE_TO_AFTER],
    )

    [removed] = changes.removed_units
    assert (removed.file, removed.function) == ("before.py", "long")


def test_the_fan_in_of_a_renamed_file_is_compared_with_its_old_one(tmp_path: Path) -> None:
    changes = compare(
        tmp_path,
        {"before.py": "VALUE = 1\n"}
        | {f"user_{index}.py": "import before\n" for index in range(4)},
        {"after.py": "VALUE = 1\n"} | {f"user_{index}.py": "import after\n" for index in range(4)},
        [BEFORE_TO_AFTER],
    )

    assert changes.worsened_fan_in_files == []
