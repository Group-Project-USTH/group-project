import contextlib
import subprocess
import tarfile
import tempfile
from pathlib import Path

from maintainability_lens.measures.project_measures import measure_project
from maintainability_lens.schemas import ProjectMeasures


def run_git(target: Path, *arguments: str) -> str:
    completed = subprocess.run(
        ["git", "-C", str(target), *arguments], capture_output=True, text=True, check=False
    )
    if completed.returncode != 0:
        raise ValueError(f"git {arguments[0]} failed: {completed.stderr.strip()}")
    return completed.stdout


def find_fork_commit(target: Path, base: str) -> str:
    if base.startswith("-"):
        raise ValueError(f"not a git revision: {base}")
    return run_git(target, "merge-base", base, "HEAD").strip()


def find_changed_python_files(target: Path, commit: str) -> list[str]:
    changed = run_git(target, "diff", "--name-only", "--relative", "-z", commit).split("\0")
    untracked = run_git(target, "ls-files", "--others", "--exclude-standard", "-z").split("\0")
    return sorted({file for file in [*changed, *untracked] if file.endswith(".py")})


def extract_python_files(archive: subprocess.Popen[bytes], checkout: Path) -> None:
    assert archive.stdout is not None
    with tarfile.open(fileobj=archive.stdout, mode="r|") as members:
        for member in members:
            if member.isfile() and member.name.endswith(".py"):
                members.extract(member, checkout, filter="data")


def measure_commit(target: Path, commit: str) -> ProjectMeasures:
    with tempfile.TemporaryDirectory() as folder:
        checkout = Path(folder) / target.resolve().name
        checkout.mkdir()
        # Why: run in a subfolder, git archive exports only that subfolder, with paths
        # relative to it, which is how measure_project names files.
        with subprocess.Popen(
            ["git", "-C", str(target), "archive", "--format=tar", commit],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        ) as archive:
            # Why: when git fails, the archive is empty or cut short; git's stderr says why.
            with contextlib.suppress(tarfile.ReadError):
                extract_python_files(archive, checkout)
            error = archive.stderr.read().decode().strip() if archive.stderr else ""
        if archive.returncode != 0:
            raise ValueError(f"git archive failed: {error}")
        return measure_project(checkout)
