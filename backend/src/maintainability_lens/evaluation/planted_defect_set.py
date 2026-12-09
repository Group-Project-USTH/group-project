from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, Field, TypeAdapter

from maintainability_lens.evaluation.evaluation_set import EvaluationFile
from maintainability_lens.schemas import Characteristic, SystemProperty


class PlantedDefectKind(StrEnum):
    LONG_FUNCTION = "long_function"
    COPIED_BLOCK = "copied_block"
    TANGLED_BRANCHING = "tangled_branching"
    LONG_PARAMETER_LIST = "long_parameter_list"
    HUB = "hub"
    MEANINGLESS_NAMES = "meaningless_names"
    SCATTERED_LITERALS = "scattered_literals"
    HARD_WIRED_DEPENDENCY = "hard_wired_dependency"
    HARD_CODED_SPECIALISATION = "hard_coded_specialisation"
    PRIVATE_REACH_IN = "private_reach_in"


@dataclass(frozen=True)
class PlantedDefectKindSpec:
    primary: Characteristic
    also_expected: tuple[Characteristic, ...]
    measured_as: SystemProperty | None
    may_improve: SystemProperty | None = None


# Why: fixed in docs/evaluation/planted-defects.md before any planted defect was written.
PLANTED_DEFECT_KINDS = {
    PlantedDefectKind.LONG_FUNCTION: PlantedDefectKindSpec(
        Characteristic.ANALYSABILITY,
        (Characteristic.REUSABILITY, Characteristic.MODIFIABILITY, Characteristic.TESTABILITY),
        SystemProperty.UNIT_SIZE,
    ),
    PlantedDefectKind.COPIED_BLOCK: PlantedDefectKindSpec(
        Characteristic.MODIFIABILITY, (Characteristic.ANALYSABILITY,), SystemProperty.DUPLICATION
    ),
    PlantedDefectKind.TANGLED_BRANCHING: PlantedDefectKindSpec(
        Characteristic.TESTABILITY,
        (Characteristic.MODIFIABILITY, Characteristic.ANALYSABILITY),
        SystemProperty.UNIT_COMPLEXITY,
    ),
    PlantedDefectKind.LONG_PARAMETER_LIST: PlantedDefectKindSpec(
        Characteristic.REUSABILITY, (Characteristic.ANALYSABILITY,), SystemProperty.UNIT_INTERFACING
    ),
    PlantedDefectKind.HUB: PlantedDefectKindSpec(
        Characteristic.MODULARITY, (Characteristic.MODIFIABILITY,), SystemProperty.MODULE_COUPLING
    ),
    PlantedDefectKind.MEANINGLESS_NAMES: PlantedDefectKindSpec(
        Characteristic.ANALYSABILITY, (Characteristic.MODIFIABILITY,), None
    ),
    PlantedDefectKind.SCATTERED_LITERALS: PlantedDefectKindSpec(
        Characteristic.MODIFIABILITY, (Characteristic.ANALYSABILITY,), None
    ),
    PlantedDefectKind.HARD_WIRED_DEPENDENCY: PlantedDefectKindSpec(
        Characteristic.TESTABILITY, (Characteristic.REUSABILITY,), None
    ),
    PlantedDefectKind.HARD_CODED_SPECIALISATION: PlantedDefectKindSpec(
        Characteristic.REUSABILITY, (), None, may_improve=SystemProperty.UNIT_INTERFACING
    ),
    PlantedDefectKind.PRIVATE_REACH_IN: PlantedDefectKindSpec(
        Characteristic.MODULARITY, (Characteristic.MODIFIABILITY,), None
    ),
}


class PlantedLines(BaseModel):
    file: str = Field(min_length=1)
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)


class PlantedDefect(BaseModel):
    planted_id: str
    file_id: str
    kind: PlantedDefectKind
    patch: Path
    planted_lines: list[PlantedLines] = Field(min_length=1)

    @property
    def spec(self) -> PlantedDefectKindSpec:
        return PLANTED_DEFECT_KINDS[self.kind]


def load_planted_defect_set(planted_defect_set_file: Path) -> list[PlantedDefect]:
    planted_defects = TypeAdapter(list[PlantedDefect]).validate_json(
        planted_defect_set_file.read_bytes()
    )
    return [
        planted_defect.model_copy(
            update={"patch": planted_defect_set_file.parent / planted_defect.patch}
        )
        for planted_defect in planted_defects
    ]


def plant_defects(
    planted_defects: list[PlantedDefect], evaluation_set: list[EvaluationFile]
) -> list[EvaluationFile]:
    originals = {evaluation_file.file_id: evaluation_file for evaluation_file in evaluation_set}
    planted_files = []
    for planted_defect in planted_defects:
        if planted_defect.file_id not in originals:
            raise ValueError(
                f"{planted_defect.planted_id} plants into {planted_defect.file_id}, "
                "which is not in the Evaluation set"
            )
        planted_files.append(
            originals[planted_defect.file_id].model_copy(
                update={"file_id": planted_defect.planted_id, "patch": planted_defect.patch}
            )
        )
    return planted_files
