from collections import Counter
from pathlib import Path

from maintainability_lens.evaluation.planted_defect_set import PlantedDefect
from maintainability_lens.measures import DUPLICATION_BLOCK_LINES, measure_project, scope_to_file
from maintainability_lens.ratings import BAND_SEVERITY, profile_file, rate_project
from maintainability_lens.schemas import FileProfile, ProjectMeasures, RiskBand, SystemProperty

HIGH_RISK_BANDS = (RiskBand.HIGH, RiskBand.VERY_HIGH)
UNIT_SYSTEM_PROPERTIES = (
    SystemProperty.UNIT_SIZE,
    SystemProperty.UNIT_COMPLEXITY,
    SystemProperty.UNIT_INTERFACING,
)


def profile_target(project_measures: ProjectMeasures, file: str) -> FileProfile:
    return profile_file(file, scope_to_file(project_measures, file), rate_project(project_measures))


def count_high_risk_units(profile: FileProfile, system_property: SystemProperty) -> int:
    return sum(
        unit.system_property is system_property and unit.band in HIGH_RISK_BANDS
        for unit in profile.units_above_low_risk
    )


def count_bands(
    profile: FileProfile, ignored: SystemProperty | None
) -> Counter[tuple[SystemProperty, RiskBand]]:
    return Counter(
        (unit.system_property, unit.band)
        for unit in profile.units_above_low_risk
        if unit.system_property is not ignored
    )


def find_recording_problems(
    planted_defect: PlantedDefect,
    target_file: str,
    planted_checkout: Path,
    changed_files: list[str],
) -> list[str]:
    planted_files = {lines.file for lines in planted_defect.planted_lines}
    problems = [
        f"the patch changes {file} but records no planted lines in it"
        for file in sorted(set(changed_files) - planted_files)
    ]
    problems += [
        f"planted lines are recorded in {file}, which the patch does not change"
        for file in sorted(planted_files - set(changed_files))
    ]
    if target_file not in changed_files:
        problems.append(f"the patch does not change {target_file}")
    for lines in planted_defect.planted_lines:
        path = planted_checkout / lines.file
        line_count = len(path.read_text().splitlines()) if path.is_file() else 0
        if not lines.line_start <= lines.line_end <= line_count:
            problems.append(
                f"planted lines {lines.file} line {lines.line_start} to line {lines.line_end} "
                f"are not within its {line_count} lines"
            )
    return problems


def find_measured_problems(
    system_property: SystemProperty, original: FileProfile, planted: FileProfile
) -> list[str]:
    if system_property in UNIT_SYSTEM_PROPERTIES:
        if count_high_risk_units(planted, system_property) > count_high_risk_units(
            original, system_property
        ):
            return []
        return [
            f"no unit of {planted.file} moved into the high or very high {system_property} band"
        ]
    if system_property is SystemProperty.DUPLICATION:
        if planted.duplicated_lines >= original.duplicated_lines + DUPLICATION_BLOCK_LINES:
            return []
        return [
            f"{planted.file} has {planted.duplicated_lines} duplicated lines, "
            f"not {DUPLICATION_BLOCK_LINES} more than {original.duplicated_lines}"
        ]
    if (
        planted.fan_in_band in HIGH_RISK_BANDS
        and BAND_SEVERITY[planted.fan_in_band] > BAND_SEVERITY[original.fan_in_band]
    ):
        return []
    return [
        f"{planted.file}'s fan-in {planted.fan_in} is in the {planted.fan_in_band} "
        f"{system_property} band, not moved into high or very high"
    ]


def find_unmeasured_problems(
    planted_defect: PlantedDefect, original: FileProfile, planted: FileProfile
) -> list[str]:
    problems = []
    may_improve = planted_defect.spec.may_improve
    if count_bands(original, may_improve) != count_bands(planted, may_improve):
        problems.append(f"a unit of {planted.file} changed its risk band")
    if planted.fan_in_band is not original.fan_in_band:
        problems.append(f"{planted.file}'s fan-in changed its risk band")
    if planted.duplicated_lines != original.duplicated_lines:
        problems.append(f"{planted.file}'s duplicated lines changed")
    return problems


def check_planted_defect(
    planted_defect: PlantedDefect,
    target_file: str,
    original_checkout: Path,
    planted_checkout: Path,
    changed_files: list[str],
) -> list[str]:
    problems = find_recording_problems(planted_defect, target_file, planted_checkout, changed_files)
    planted_measures = measure_project(planted_checkout)
    unparsed = sorted(set(changed_files) & set(planted_measures.unparsed_files))
    if unparsed:
        return [*problems, *(f"{file} does not parse" for file in unparsed)]
    original = profile_target(measure_project(original_checkout), target_file)
    planted = profile_target(planted_measures, target_file)
    measured_as = planted_defect.spec.measured_as
    if measured_as is None:
        return problems + find_unmeasured_problems(planted_defect, original, planted)
    return problems + find_measured_problems(measured_as, original, planted)
