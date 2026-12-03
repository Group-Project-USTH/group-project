from pathlib import Path

from pydantic import BaseModel

from maintainability_lens.measures import is_test_file, measure_source
from maintainability_lens.ratings import BAND_SEVERITY, find_units_above_low_risk
from maintainability_lens.schemas import BandedUnit, RiskBand, SystemProperty

REPORTED_BANDS = frozenset({RiskBand.HIGH, RiskBand.VERY_HIGH})
MEASURE_DESCRIPTIONS = {
    SystemProperty.UNIT_SIZE: "{value} lines of code",
    SystemProperty.UNIT_COMPLEXITY: "cyclomatic complexity {value}",
    SystemProperty.UNIT_INTERFACING: "{value} parameters",
}
REPORT_ORDER = {
    system_property: order for order, system_property in enumerate(MEASURE_DESCRIPTIONS)
}
UnitKey = tuple[SystemProperty, str]


class EditedFile(BaseModel):
    file_path: str
    old_string: str | None = None
    new_string: str | None = None
    replace_all: bool = False


class HookInput(BaseModel):
    cwd: str
    tool_name: str
    tool_input: EditedFile


def display_path(path: Path, cwd: Path) -> str:
    return path.relative_to(cwd).as_posix() if path.is_relative_to(cwd) else path.as_posix()


def read_source(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def rebuild_previous_source(edited_file: EditedFile, current_source: str) -> str | None:
    old_string, new_string = edited_file.old_string, edited_file.new_string
    if old_string is None or not new_string or new_string not in current_source:
        return None
    if edited_file.replace_all:
        return current_source.replace(new_string, old_string)
    return current_source.replace(new_string, old_string, 1)


def find_units_above_low_risk_in(source: str, relative_file: str) -> list[BandedUnit] | None:
    measures = measure_source(source, relative_file)
    return None if measures is None else find_units_above_low_risk(measures)


def find_worsened_units(
    previous_units: list[BandedUnit] | None, current_units: list[BandedUnit]
) -> list[BandedUnit]:
    previous_bands: dict[UnitKey, RiskBand] = {
        (unit.system_property, unit.function): unit.band for unit in previous_units or []
    }
    return [
        unit
        for unit in current_units
        if unit.band in REPORTED_BANDS
        and BAND_SEVERITY[unit.band]
        > BAND_SEVERITY[previous_bands.get((unit.system_property, unit.function), RiskBand.LOW)]
    ]


def describe_unit(unit: BandedUnit) -> str:
    band = unit.band.value.replace("_", " ")
    measure = MEASURE_DESCRIPTIONS[unit.system_property].format(value=unit.value)
    system_property = unit.system_property.value.replace("_", " ")
    return (
        f"- {unit.function} (lines {unit.line_start}-{unit.line_end}): {measure}, {band} risk "
        f"for {system_property} ({band} is above {unit.band_starts_above})"
    )


def check_edit(hook_input_json: str) -> str | None:
    hook_input = HookInput.model_validate_json(hook_input_json)
    path = Path(hook_input.tool_input.file_path)
    relative_file = display_path(path, Path(hook_input.cwd))
    if path.suffix != ".py" or is_test_file(relative_file):
        return None
    current_source = read_source(path)
    if current_source is None:
        return None
    current_units = find_units_above_low_risk_in(current_source, relative_file)
    if current_units is None:
        return None
    previous_units = None
    if hook_input.tool_name == "Edit":
        previous_source = rebuild_previous_source(hook_input.tool_input, current_source)
        if previous_source is None:
            return None
        previous_units = find_units_above_low_risk_in(previous_source, relative_file)
    worsened_units = find_worsened_units(previous_units, current_units)
    if not worsened_units:
        return None
    lines = [
        describe_unit(unit)
        for unit in sorted(
            worsened_units, key=lambda unit: (unit.line_start, REPORT_ORDER[unit.system_property])
        )
    ]
    return "\n".join([f"maintainability-lens measured {relative_file} after this edit:", *lines])
