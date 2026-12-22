"""Shared data model for the verdicts the agent produces."""

from enum import StrEnum
from typing import Self

from pydantic import BaseModel, Field, computed_field, model_validator


class Characteristic(StrEnum):
    """ISO/IEC 25010 maintainability sub-characteristics."""

    MODULARITY = "modularity"
    REUSABILITY = "reusability"
    ANALYSABILITY = "analysability"
    MODIFIABILITY = "modifiability"
    TESTABILITY = "testability"


class Verdict(StrEnum):
    """Pass, fail or unknown for one characteristic."""

    PASS = "pass"
    FAIL = "fail"
    UNKNOWN = "unknown"


class Evidence(BaseModel):
    """A file location backing a verdict."""

    file: str = Field(min_length=1, description="Path relative to the analysed project root.")
    line_start: int = Field(ge=1)
    line_end: int | None = Field(default=None, ge=1)
    snippet: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def _check_line_range(self) -> Self:
        if self.line_end is not None and self.line_end < self.line_start:
            raise ValueError("line_end must be >= line_start")
        return self


class MeasureName(StrEnum):
    CYCLOMATIC_COMPLEXITY = "cyclomatic_complexity"
    FUNCTION_LINES_OF_CODE = "function_lines_of_code"
    COGNITIVE_COMPLEXITY = "cognitive_complexity"
    PARAMETER_COUNT = "parameter_count"
    FILE_LINES_OF_CODE = "file_lines_of_code"
    DUPLICATED_LINES = "duplicated_lines"
    FILE_FAN_IN = "file_fan_in"
    MODULE_STATE = "module_state"
    HIDDEN_DEPENDENCIES = "hidden_dependencies"


class Measure(BaseModel):
    name: MeasureName
    value: int
    function: str | None = None
    file: str = Field(min_length=1)
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)
    is_test_code: bool = False
    # Why: carried only to the units_with_hidden_dependencies entries, not shown on every Measure.
    is_constructor_or_factory: bool = Field(default=False, exclude=True)


class CountedUnit(BaseModel):
    function: str
    file: str
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)
    value: int = Field(ge=1)


class UnitWithHiddenDependencies(CountedUnit):
    is_constructor_or_factory: bool


class ProjectMeasures(BaseModel):
    measures: list[Measure] = Field(default_factory=list)
    unparsed_files: list[str] = Field(default_factory=list)

    def find_production_units_measured_by(self, name: MeasureName) -> list[tuple[str, Measure]]:
        return sorted(
            (
                (measure.function, measure)
                for measure in self.measures
                if measure.name is name
                and measure.function is not None
                and not measure.is_test_code
            ),
            key=lambda unit: (-unit[1].value, unit[1].file, unit[1].line_start),
        )

    def list_units_with_module_state(self) -> list[CountedUnit]:
        return [
            CountedUnit(
                function=function,
                file=measure.file,
                line_start=measure.line_start,
                line_end=measure.line_end,
                value=measure.value,
            )
            for function, measure in self.find_production_units_measured_by(
                MeasureName.MODULE_STATE
            )
        ]

    def list_units_with_hidden_dependencies(self) -> list[UnitWithHiddenDependencies]:
        return [
            UnitWithHiddenDependencies(
                function=function,
                file=measure.file,
                line_start=measure.line_start,
                line_end=measure.line_end,
                value=measure.value,
                is_constructor_or_factory=measure.is_constructor_or_factory,
            )
            for function, measure in self.find_production_units_measured_by(
                MeasureName.HIDDEN_DEPENDENCIES
            )
        ]


class ProjectMeasureSummary(BaseModel):
    measures: list[Measure]
    function_count: int = Field(ge=0)
    units_with_module_state: list[CountedUnit]
    units_with_hidden_dependencies: list[UnitWithHiddenDependencies]
    unparsed_files: list[str]


class SystemProperty(StrEnum):
    UNIT_SIZE = "unit_size"
    UNIT_COMPLEXITY = "unit_complexity"
    UNIT_INTERFACING = "unit_interfacing"
    MODULE_COUPLING = "module_coupling"
    DUPLICATION = "duplication"
    COMPONENT_INDEPENDENCE = "component_independence"
    COMPONENT_ENTANGLEMENT = "component_entanglement"


class RiskBand(StrEnum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    VERY_HIGH = "very_high"


class RiskProfile(BaseModel):
    system_property: SystemProperty
    lines_of_code_per_band: dict[RiskBand, int]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def percentage_per_band(self) -> dict[RiskBand, float]:
        total = sum(self.lines_of_code_per_band.values())
        return {
            band: round(100 * self.lines_of_code_per_band.get(band, 0) / total, 1) if total else 0.0
            for band in RiskBand
        }


class Rating(StrEnum):
    PLUS_PLUS = "++"
    PLUS = "+"
    NEUTRAL = "o"
    MINUS = "-"
    MINUS_MINUS = "--"


class SystemPropertyRating(BaseModel):
    system_property: SystemProperty
    rating: Rating | None = None
    threshold_source: str


class CharacteristicRating(BaseModel):
    characteristic: Characteristic
    rating: Rating | None
    is_partial: bool
    rated_from: list[SystemProperty]
    missing: list[SystemProperty]


class ProjectRatings(BaseModel):
    characteristic_ratings: list[CharacteristicRating]
    system_property_ratings: list[SystemPropertyRating]
    risk_profiles: list[RiskProfile]
    production_lines_of_code: int = Field(ge=0)
    test_lines_of_code: int = Field(ge=0)
    duplicated_percentage: float | None
    most_duplicated_files: list[Measure]
    highest_fan_in_files: list[Measure]
    unparsed_files: list[str]


class BandedUnit(BaseModel):
    system_property: SystemProperty
    function: str
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)
    value: int
    band: RiskBand
    band_starts_above: int


class FileProfile(BaseModel):
    file: str
    is_test_code: bool
    lines_of_code: int = Field(ge=0)
    unit_count: int = Field(ge=0)
    duplicated_lines: int = Field(ge=0)
    fan_in: int = Field(ge=0)
    fan_in_band: RiskBand
    risk_profiles: list[RiskProfile]
    units_above_low_risk: list[BandedUnit]
    units_with_module_state: list[CountedUnit]
    units_with_hidden_dependencies: list[UnitWithHiddenDependencies]
    project_characteristic_ratings: list[CharacteristicRating]
    project_system_property_ratings: list[SystemPropertyRating]


class CharacteristicRatingChange(BaseModel):
    characteristic: Characteristic
    base_rating: Rating | None
    rating: Rating | None
    is_partial: bool


class SystemPropertyRatingChange(BaseModel):
    system_property: SystemProperty
    base_rating: Rating | None
    rating: Rating | None


class UnitBandChange(BaseModel):
    file: str
    function: str
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)
    system_property: SystemProperty
    base_value: int | None
    base_band: RiskBand | None
    value: int
    band: RiskBand


class RemovedUnit(BaseModel):
    file: str
    function: str
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)
    system_property: SystemProperty
    base_value: int
    base_band: RiskBand


class FanInChange(BaseModel):
    file: str
    base_fan_in: int | None
    base_band: RiskBand | None
    fan_in: int = Field(ge=0)
    band: RiskBand


class RenamedFile(BaseModel):
    base_file: str
    file: str


class ChangeScope(BaseModel):
    base: str
    base_commit: str
    changed_files: list[str]
    renamed_files: list[RenamedFile]


class RatingChanges(ChangeScope):
    characteristic_changes: list[CharacteristicRatingChange]
    system_property_changes: list[SystemPropertyRatingChange]
    base_duplicated_percentage: float | None
    duplicated_percentage: float | None
    worsened_units: list[UnitBandChange]
    improved_units: list[UnitBandChange]
    removed_units: list[RemovedUnit]
    worsened_fan_in_files: list[FanInChange]
    unparsed_files: list[str]


class Finding(BaseModel):
    """One verdict for one characteristic."""

    characteristic: Characteristic
    evidence: list[Evidence] = Field(default_factory=list)
    rationale: str
    verdict: Verdict

    @model_validator(mode="after")
    def _pass_or_fail_needs_evidence(self) -> Self:
        if self.verdict is not Verdict.UNKNOWN and not self.evidence:
            raise ValueError("PASS/FAIL verdicts must cite at least one Evidence")
        return self
