import subprocess
import tempfile
from collections.abc import Iterable
from pathlib import Path

from maintainability_lens.measures.project_measures import measure_project
from maintainability_lens.schemas import ProjectMeasures, RenamedFile

REGULAR_FILE_MODES = frozenset({"100644", "100755"})
# Why: git merge-base exits 1 without a message when the two commits share no history.
NO_COMMON_COMMIT_EXIT_CODE = 1
PythonFile = tuple[str, bytes]


def call_git(
    target: Path, *arguments: str, input_bytes: bytes | None = None
) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        ["git", "-C", str(target), *arguments], input=input_bytes, capture_output=True, check=False
    )


def describe_git_failure(command: str, completed: subprocess.CompletedProcess[bytes]) -> str:
    return f"git {command} failed: {completed.stderr.decode(errors='replace').strip()}"


def run_git(target: Path, *arguments: str, input_bytes: bytes | None = None) -> bytes:
    completed = call_git(target, *arguments, input_bytes=input_bytes)
    if completed.returncode != 0:
        raise ValueError(describe_git_failure(arguments[0], completed))
    return completed.stdout


def split_paths(output: bytes) -> list[str]:
    return [path for path in output.decode().split("\0") if path]


def find_fork_commit(target: Path, base: str) -> str:
    if base.startswith("-"):
        raise ValueError(f"not a git revision: {base}")
    completed = call_git(target, "merge-base", base, "HEAD")
    if completed.returncode == 0:
        return completed.stdout.decode().strip()
    if completed.returncode == NO_COMMON_COMMIT_EXIT_CODE and not completed.stderr.strip():
        raise ValueError(f"{base} and HEAD have no commit in common")
    raise ValueError(describe_git_failure("merge-base", completed))


def find_changed_python_files(target: Path, commit: str) -> list[str]:
    changed = split_paths(run_git(target, "diff", "--name-only", "--relative", "-z", commit))
    untracked = split_paths(run_git(target, "ls-files", "--others", "--exclude-standard", "-z"))
    return sorted({file for file in [*changed, *untracked] if file.endswith(".py")})


def find_renamed_python_files(target: Path, compared_revisions: str) -> list[RenamedFile]:
    fields = split_paths(
        run_git(
            target,
            "diff",
            "--find-renames",
            "--diff-filter=R",
            "--name-status",
            "--relative",
            "-z",
            compared_revisions,
        )
    )
    return [
        RenamedFile(base_file=base_file, file=file)
        for base_file, file in zip(fields[1::3], fields[2::3], strict=True)
        if base_file.endswith(".py") and file.endswith(".py")
    ]


def measure_python_files(target: Path, python_files: Iterable[PythonFile]) -> ProjectMeasures:
    with tempfile.TemporaryDirectory() as folder:
        checkout = Path(folder) / target.resolve().name
        checkout.mkdir()
        for relative_file, content in python_files:
            path = checkout / relative_file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        return measure_project(checkout)


def read_blobs(target: Path, object_ids: list[str]) -> list[bytes]:
    output = run_git(
        target,
        "cat-file",
        "--batch",
        input_bytes="".join(f"{object_id}\n" for object_id in object_ids).encode(),
    )
    blobs = []
    position = 0
    for _ in object_ids:
        header_end = output.index(b"\n", position)
        size = int(output[position:header_end].decode().split()[2])
        blobs.append(output[header_end + 1 : header_end + 1 + size])
        position = header_end + 1 + size + 1
    return blobs


def measure_commit(target: Path, commit: str) -> ProjectMeasures:
    # Why: run in a subfolder, git ls-tree lists only that subfolder, with paths relative to
    # it, which is how measure_project names files. Unlike git archive, it ignores the
    # export-ignore and export-subst attributes, so the commit matches its working tree.
    entries = split_paths(run_git(target, "ls-tree", "-r", "-z", commit))
    python_blobs = []
    for entry in entries:
        metadata, relative_file = entry.split("\t", 1)
        mode, object_type, object_id = metadata.split()
        if object_type == "blob" and mode in REGULAR_FILE_MODES and relative_file.endswith(".py"):
            python_blobs.append((relative_file, object_id))
    contents = read_blobs(target, [object_id for _, object_id in python_blobs])
    return measure_python_files(
        target, zip([relative_file for relative_file, _ in python_blobs], contents, strict=True)
    )


def read_readable_files(target: Path, relative_files: list[str]) -> list[PythonFile]:
    python_files = []
    for relative_file in relative_files:
        try:
            python_files.append((relative_file, (target / relative_file).read_bytes()))
        except OSError:
            continue
    return python_files


def measure_working_tree(target: Path) -> ProjectMeasures:
    listed = split_paths(
        run_git(target, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
    )
    visible_files = sorted(
        {file for file in listed if file.endswith(".py") and (target / file).is_file()}
    )
    return measure_python_files(target, read_readable_files(target, visible_files))
