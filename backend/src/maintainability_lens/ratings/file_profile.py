from maintainability_lens.ratings.risk_profiles import (
    MODULE_COUPLING_BAND_LIMITS,
    RISK_PROFILE_RULES,
    RiskProfileRule,
    band_of,
    build_risk_profiles,
)
from maintainability_lens.schemas import (
    BandedUnit,
    FileProfile,
    Measure,
    MeasureName,
    ProjectMeasures,
    ProjectRatings,
    RiskBand,
)

UNIT_RISK_PROFILE_RULES = tuple(
    rule for rule in RISK_PROFILE_RULES if rule.weight is MeasureName.FUNCTION_LINES_OF_CODE
)
BAND_SEVERITY = {band: severity for severity, band in enumerate(RiskBand)}


def find_band_start(band: RiskBand, rule: RiskProfileRule) -> int:
    return (0, *rule.band_limits)[BAND_SEVERITY[band]]


def band_units(measures: list[Measure], rule: RiskProfileRule) -> list[BandedUnit]:
    units = [
        BandedUnit(
            system_property=rule.system_property,
            function=measure.function,
            line_start=measure.line_start,
            line_end=measure.line_end,
            value=measure.value,
            band=band,
            band_starts_above=find_band_start(band, rule),
        )
        for measure in measures
        for band in (band_of(measure.value, rule.band_limits),)
        if measure.name is rule.banded_by and measure.function is not None
    ]
    return sorted(
        (unit for unit in units if unit.band is not RiskBand.LOW), key=lambda unit: -unit.value
    )


def find_units_above_low_risk(measures: list[Measure]) -> list[BandedUnit]:
    units = [unit for rule in UNIT_RISK_PROFILE_RULES for unit in band_units(measures, rule)]
    return sorted(units, key=lambda unit: -BAND_SEVERITY[unit.band])


def value_of(measures: list[Measure], name: MeasureName) -> int:
    return sum(measure.value for measure in measures if measure.name is name)


def as_production_code(measures: list[Measure]) -> list[Measure]:
    return [measure.model_copy(update={"is_test_code": False}) for measure in measures]


def profile_file(
    file: str, file_measures: ProjectMeasures, project_ratings: ProjectRatings
) -> FileProfile:
    if file in file_measures.unparsed_files:
        raise ValueError(f"{file} could not be parsed, so it has no Measures")
    measures = as_production_code(file_measures.measures)
    fan_in = value_of(measures, MeasureName.FILE_FAN_IN)
    return FileProfile(
        file=file,
        is_test_code=any(measure.is_test_code for measure in file_measures.measures),
        lines_of_code=value_of(measures, MeasureName.FILE_LINES_OF_CODE),
        unit_count=sum(
            1 for measure in measures if measure.name is MeasureName.FUNCTION_LINES_OF_CODE
        ),
        duplicated_lines=value_of(measures, MeasureName.DUPLICATED_LINES),
        fan_in=fan_in,
        fan_in_band=band_of(fan_in, MODULE_COUPLING_BAND_LIMITS),
        risk_profiles=build_risk_profiles(ProjectMeasures(measures=measures)),
        units_above_low_risk=find_units_above_low_risk(measures),
        units_with_module_state=file_measures.list_units_measured_by(MeasureName.MODULE_STATE),
        units_with_constructed_collaborators=file_measures.list_units_measured_by(
            MeasureName.CONSTRUCTED_COLLABORATORS
        ),
        project_characteristic_ratings=project_ratings.characteristic_ratings,
        project_system_property_ratings=project_ratings.system_property_ratings,
    )
