from collections import OrderedDict
from collections.abc import Callable
from pathlib import Path

from maintainability_lens.measures.project_measures import find_project_modules, measure_project
from maintainability_lens.schemas import ProjectMeasures

DEFAULT_PROJECT_LIMIT = 4

ModuleFingerprint = tuple[tuple[str, int, int], ...]


def fingerprint_modules(target: Path) -> ModuleFingerprint:
    return tuple(
        (path.relative_to(target).as_posix(), status.st_mtime_ns, status.st_size)
        for path in find_project_modules(target)
        for status in (path.stat(),)
    )


class ProjectMeasureCache:
    def __init__(
        self,
        measure: Callable[[Path], ProjectMeasures] = measure_project,
        project_limit: int = DEFAULT_PROJECT_LIMIT,
    ) -> None:
        self._measure = measure
        self._project_limit = project_limit
        self._entries: OrderedDict[Path, tuple[ModuleFingerprint, ProjectMeasures]] = OrderedDict()

    def measure(self, target: Path) -> ProjectMeasures:
        if not target.is_dir():
            return self._measure(target)
        key = target.resolve()
        fingerprint = fingerprint_modules(target)
        cached = self._entries.get(key)
        if cached is not None and cached[0] == fingerprint:
            self._entries.move_to_end(key)
            return cached[1]
        project_measures = self._measure(target)
        self._entries[key] = (fingerprint, project_measures)
        self._entries.move_to_end(key)
        while len(self._entries) > self._project_limit:
            self._entries.popitem(last=False)
        return project_measures
