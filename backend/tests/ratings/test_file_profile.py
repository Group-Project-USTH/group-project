from pathlib import Path

import pytest

from maintainability_lens.measures import measure_project, scope_to_file
from maintainability_lens.ratings import profile_file, rate_project
from maintainability_lens.schemas import FileProfile, RiskBand, SystemProperty

LONG_FUNCTION = (
    "def long_function(x):\n"
    + "".join(f"    x = x + {step}\n" for step in range(33))
    + "    return x\n"
)
SHORT_FUNCTION = "def short_function(a, b, c, d, e):\n    return a\n"


def write_project(target: Path) -> None:
    (target / "app.py").write_text(LONG_FUNCTION + SHORT_FUNCTION)
    for importer in ("one", "two", "three", "four"):
        (target / f"{importer}.py").write_text("import app\n")
    (target / "test_app.py").write_text("import app\n\n\ndef test_app():\n    assert app\n")


def profile(target: Path, file: str) -> FileProfile:
    project_measures = measure_project(target)
    return profile_file(file, scope_to_file(project_measures, file), rate_project(project_measures))


def test_lists_each_unit_outside_the_low_band_with_its_value_and_band(tmp_path: Path) -> None:
    write_project(tmp_path)

    file_profile = profile(tmp_path, "app.py")

    assert [
        (unit.system_property, unit.function, unit.value, unit.band)
        for unit in file_profile.units_above_low_risk
    ] == [
        (SystemProperty.UNIT_SIZE, "long_function", 35, RiskBand.HIGH),
        (SystemProperty.UNIT_INTERFACING, "short_function", 5, RiskBand.HIGH),
    ]
    assert file_profile.unit_count == 2
    assert [unit.band_starts_above for unit in file_profile.units_above_low_risk] == [30, 4]


def test_gives_the_files_own_risk_profiles_and_fan_in_band(tmp_path: Path) -> None:
    write_project(tmp_path)

    file_profile = profile(tmp_path, "app.py")

    unit_size = next(
        risk_profile
        for risk_profile in file_profile.risk_profiles
        if risk_profile.system_property is SystemProperty.UNIT_SIZE
    )
    assert unit_size.lines_of_code_per_band[RiskBand.HIGH] == 35
    assert unit_size.lines_of_code_per_band[RiskBand.LOW] == 2
    assert (file_profile.fan_in, file_profile.fan_in_band) == (4, RiskBand.MODERATE)
    assert file_profile.lines_of_code == 37
    assert file_profile.duplicated_lines == 0


def test_carries_the_projects_ratings_not_a_rating_of_the_file(tmp_path: Path) -> None:
    write_project(tmp_path)
    project_ratings = rate_project(measure_project(tmp_path))

    file_profile = profile(tmp_path, "app.py")

    assert file_profile.project_characteristic_ratings == project_ratings.characteristic_ratings
    assert file_profile.project_system_property_ratings == project_ratings.system_property_ratings


def test_profiles_a_test_file_although_ratings_leave_it_out(tmp_path: Path) -> None:
    write_project(tmp_path)

    file_profile = profile(tmp_path, "test_app.py")

    assert file_profile.is_test_code
    assert file_profile.unit_count == 1
    assert file_profile.lines_of_code == 3


def test_an_unparsed_file_has_no_profile(tmp_path: Path) -> None:
    (tmp_path / "broken.py").write_text("def broken(:\n")

    with pytest.raises(ValueError, match="could not be parsed"):
        profile(tmp_path, "broken.py")


def write_project_with_hidden_dependencies(target: Path) -> None:
    (target / "store.py").write_text("class Store:\n    pass\n")
    (target / "app.py").write_text(
        "import time\nfrom store import Store\n\nSEEN = set()\n\n\n"
        "class Cache:\n    def __init__(self):\n        self.store = Store()\n\n"
        "    def remember(self, key):\n        SEEN.add(key)\n"
        "        return Store(), time.time()\n"
    )
    (target / "test_app.py").write_text(
        "from store import Store\n\n\ndef test_store():\n    assert Store()\n"
    )


def test_lists_the_units_with_module_state_or_hidden_dependencies(tmp_path: Path) -> None:
    write_project_with_hidden_dependencies(tmp_path)

    file_profile = profile(tmp_path, "app.py")

    assert [(unit.function, unit.value) for unit in file_profile.units_with_module_state] == [
        ("Cache.remember", 1)
    ]
    assert [
        (unit.function, unit.value, unit.is_constructor_or_factory)
        for unit in file_profile.units_with_hidden_dependencies
    ] == [("Cache.remember", 2, False), ("Cache.__init__", 1, True)]


def test_lists_no_unit_of_test_code(tmp_path: Path) -> None:
    write_project_with_hidden_dependencies(tmp_path)

    file_profile = profile(tmp_path, "test_app.py")

    assert file_profile.units_with_hidden_dependencies == []
