from pathlib import Path

from maintainability_lens.measures import ProjectMeasureCache, measure_project
from maintainability_lens.schemas import MeasureName, ProjectMeasures


class CountingMeasurer:
    def __init__(self) -> None:
        self.measured_targets: list[Path] = []

    def __call__(self, target: Path) -> ProjectMeasures:
        self.measured_targets.append(target)
        return measure_project(target)


def lines_of_code_of(project_measures: ProjectMeasures, file: str) -> int:
    [measure] = [
        measure
        for measure in project_measures.measures
        if measure.name is MeasureName.FILE_LINES_OF_CODE and measure.file == file
    ]
    return measure.value


def test_an_unchanged_project_is_measured_once(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text("def f(x):\n    return x\n")
    measurer = CountingMeasurer()
    cache = ProjectMeasureCache(measurer)

    first = cache.measure(tmp_path)
    second = cache.measure(tmp_path)

    assert second == first
    assert len(measurer.measured_targets) == 1


def test_an_edited_file_is_measured_again(tmp_path: Path) -> None:
    app = tmp_path / "app.py"
    app.write_text("def f(x):\n    return x\n")
    cache = ProjectMeasureCache()
    cache.measure(tmp_path)

    app.write_text("def f(x):\n    y = x + 1\n    return y\n")

    assert lines_of_code_of(cache.measure(tmp_path), "app.py") == 3


def test_an_added_or_removed_file_is_measured_again(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text("def f(x):\n    return x\n")
    cache = ProjectMeasureCache()
    cache.measure(tmp_path)

    (tmp_path / "extra.py").write_text("def g(x):\n    return x\n")
    assert lines_of_code_of(cache.measure(tmp_path), "extra.py") == 2

    (tmp_path / "extra.py").unlink()
    assert not [
        measure for measure in cache.measure(tmp_path).measures if measure.file == "extra.py"
    ]


def test_only_the_most_recently_used_projects_are_kept(tmp_path: Path) -> None:
    projects = [tmp_path / name for name in ("a", "b", "c")]
    for project in projects:
        project.mkdir()
        (project / "app.py").write_text("def f(x):\n    return x\n")
    measurer = CountingMeasurer()
    cache = ProjectMeasureCache(measurer, project_limit=2)

    for project in [*projects, projects[2], projects[0]]:
        cache.measure(project)

    assert measurer.measured_targets == [*projects, projects[0]]
