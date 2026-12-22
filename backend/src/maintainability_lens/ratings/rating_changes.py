from collections import defaultdict
from collections.abc import Iterator, Mapping
from itertools import zip_longest

from maintainability_lens.ratings.file_profile import BAND_SEVERITY, UNIT_RISK_PROFILE_RULES
from maintainability_lens.ratings.project_ratings import rate_project
from maintainability_lens.ratings.risk_profiles import MODULE_COUPLING_BAND_LIMITS, band_of
from maintainability_lens.schemas import (
    ChangeScope,
    CharacteristicRatingChange,
    FanInChange,
    Measure,
    MeasureName,
    ProjectMeasures,
    ProjectRatings,
    RatingChanges,
    RemovedUnit,
    RiskBand,
    SystemProperty,
    SystemPropertyRatingChange,
    UnitBandChange,
)

UnitName = tuple[str, str]
UnitMeasures = dict[SystemProperty, tuple[Measure, RiskBand]]
UnitPair = tuple[UnitMeasures, UnitMeasures]
NO_UNIT: UnitMeasures = {}
CurrentFileNames = Mapping[str, str]


def production_measures(project_measures: ProjectMeasures, name: MeasureName) -> list[Measure]:
    return sorted(
        (
            measure
            for measure in project_measures.measures
            if measure.name is name and not measure.is_test_code
        ),
        key=lambda measure: (measure.file, measure.line_start),
    )


def band_production_units(
    project_measures: ProjectMeasures, current_file_names: CurrentFileNames
) -> dict[UnitName, list[UnitMeasures]]:
    units: dict[UnitName, dict[int, UnitMeasures]] = defaultdict(lambda: defaultdict(dict))
    for rule in UNIT_RISK_PROFILE_RULES:
        for measure in production_measures(project_measures, rule.banded_by):
            if measure.function is None:
                continue
            file = current_file_names.get(measure.file, measure.file)
            unit = units[(file, measure.function)][measure.line_start]
            unit[rule.system_property] = (measure, band_of(measure.value, rule.band_limits))
    return {
        name: [units_by_line[line] for line in sorted(units_by_line)]
        for name, units_by_line in units.items()
    }


def values_of(unit: UnitMeasures) -> dict[SystemProperty, int]:
    return {system_property: measure.value for system_property, (measure, _) in unit.items()}


def pair_changed_units(
    base_units: list[UnitMeasures], current_units: list[UnitMeasures]
) -> Iterator[UnitPair]:
    unmatched_base_units = list(base_units)
    changed_units = []
    for unit in current_units:
        for index, base_unit in enumerate(unmatched_base_units):
            if values_of(base_unit) == values_of(unit):
                del unmatched_base_units[index]
                break
        else:
            changed_units.append(unit)
    yield from zip_longest(unmatched_base_units, changed_units, fillvalue=NO_UNIT)


def find_changed_units(
    base_measures: ProjectMeasures,
    current_measures: ProjectMeasures,
    current_file_names: CurrentFileNames,
) -> Iterator[tuple[str, UnitPair]]:
    base_units = band_production_units(base_measures, current_file_names)
    current_units = band_production_units(current_measures, {})
    for name in base_units | current_units:
        for pair in pair_changed_units(base_units.get(name, []), current_units.get(name, [])):
            yield name[1], pair


def severity_of(band: RiskBand | None) -> int:
    return BAND_SEVERITY[band or RiskBand.LOW]


def compare_units(
    base_measures: ProjectMeasures,
    current_measures: ProjectMeasures,
    current_file_names: CurrentFileNames,
) -> Iterator[UnitBandChange]:
    for function, (base_unit, unit) in find_changed_units(
        base_measures, current_measures, current_file_names
    ):
        for system_property, (measure, band) in unit.items():
            base_measure, base_band = base_unit.get(system_property, (None, None))
            if severity_of(base_band) == BAND_SEVERITY[band]:
                continue
            yield UnitBandChange(
                file=measure.file,
                function=function,
                line_start=measure.line_start,
                line_end=measure.line_end,
                system_property=system_property,
                base_value=None if base_measure is None else base_measure.value,
                base_band=base_band,
                value=measure.value,
                band=band,
            )


def find_removed_units(
    base_measures: ProjectMeasures,
    current_measures: ProjectMeasures,
    current_file_names: CurrentFileNames,
) -> list[RemovedUnit]:
    removed_units = [
        RemovedUnit(
            file=base_measure.file,
            function=function,
            line_start=base_measure.line_start,
            line_end=base_measure.line_end,
            system_property=system_property,
            base_value=base_measure.value,
            base_band=base_band,
        )
        for function, (base_unit, unit) in find_changed_units(
            base_measures, current_measures, current_file_names
        )
        for system_property, (base_measure, base_band) in base_unit.items()
        if system_property not in unit and base_band is not RiskBand.LOW
    ]
    return sorted(
        removed_units, key=lambda unit: (-BAND_SEVERITY[unit.base_band], -unit.base_value)
    )


def find_worsened_fan_in_files(
    base_measures: ProjectMeasures,
    current_measures: ProjectMeasures,
    current_file_names: CurrentFileNames,
) -> list[FanInChange]:
    base_fan_ins = {
        current_file_names.get(measure.file, measure.file): measure.value
        for measure in production_measures(base_measures, MeasureName.FILE_FAN_IN)
    }
    changes = []
    for measure in production_measures(current_measures, MeasureName.FILE_FAN_IN):
        base_fan_in = base_fan_ins.get(measure.file)
        base_band = (
            None if base_fan_in is None else band_of(base_fan_in, MODULE_COUPLING_BAND_LIMITS)
        )
        band = band_of(measure.value, MODULE_COUPLING_BAND_LIMITS)
        if BAND_SEVERITY[band] > severity_of(base_band):
            changes.append(
                FanInChange(
                    file=measure.file,
                    base_fan_in=base_fan_in,
                    base_band=base_band,
                    fan_in=measure.value,
                    band=band,
                )
            )
    return sorted(changes, key=lambda change: (-BAND_SEVERITY[change.band], -change.fan_in))


def compare_characteristic_ratings(
    base_ratings: ProjectRatings, ratings: ProjectRatings
) -> list[CharacteristicRatingChange]:
    base_by_characteristic = {
        entry.characteristic: entry.rating for entry in base_ratings.characteristic_ratings
    }
    return [
        CharacteristicRatingChange(
            characteristic=entry.characteristic,
            base_rating=base_by_characteristic.get(entry.characteristic),
            rating=entry.rating,
            is_partial=entry.is_partial,
        )
        for entry in ratings.characteristic_ratings
    ]


def compare_system_property_ratings(
    base_ratings: ProjectRatings, ratings: ProjectRatings
) -> list[SystemPropertyRatingChange]:
    base_by_system_property = {
        entry.system_property: entry.rating for entry in base_ratings.system_property_ratings
    }
    return [
        SystemPropertyRatingChange(
            system_property=entry.system_property,
            base_rating=base_by_system_property.get(entry.system_property),
            rating=entry.rating,
        )
        for entry in ratings.system_property_ratings
    ]


def is_worse(change: UnitBandChange) -> bool:
    return BAND_SEVERITY[change.band] > severity_of(change.base_band)


def compare_ratings(
    base_measures: ProjectMeasures, current_measures: ProjectMeasures, change_scope: ChangeScope
) -> RatingChanges:
    base_ratings, ratings = rate_project(base_measures), rate_project(current_measures)
    current_file_names = {renamed.base_file: renamed.file for renamed in change_scope.renamed_files}
    unit_changes = list(compare_units(base_measures, current_measures, current_file_names))
    return RatingChanges(
        **change_scope.model_dump(),
        characteristic_changes=compare_characteristic_ratings(base_ratings, ratings),
        system_property_changes=compare_system_property_ratings(base_ratings, ratings),
        base_duplicated_percentage=base_ratings.duplicated_percentage,
        duplicated_percentage=ratings.duplicated_percentage,
        worsened_units=sorted(
            filter(is_worse, unit_changes),
            key=lambda change: (-BAND_SEVERITY[change.band], -change.value),
        ),
        improved_units=sorted(
            (change for change in unit_changes if not is_worse(change)),
            key=lambda change: (-severity_of(change.base_band), change.value),
        ),
        removed_units=find_removed_units(base_measures, current_measures, current_file_names),
        worsened_fan_in_files=find_worsened_fan_in_files(
            base_measures, current_measures, current_file_names
        ),
        unparsed_files=ratings.unparsed_files,
    )
