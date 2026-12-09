import subprocess
from pathlib import Path

from pydantic import BaseModel, TypeAdapter

SHORT_COMMIT_LENGTH = 12


class PatchError(RuntimeError):
    pass


class EvaluationFile(BaseModel):
    file_id: str
    project: str
    licence: str
    repository_url: str
    commit: str
    path: str
    url: str
    patch: Path | None = None


def load_evaluation_set(evaluation_set_file: Path) -> list[EvaluationFile]:
    return TypeAdapter(list[EvaluationFile]).validate_json(evaluation_set_file.read_bytes())


def run_git(checkout: Path, *arguments: str) -> str:
    completed = subprocess.run(
        ["git", "-C", str(checkout), *arguments], check=True, capture_output=True, text=True
    )
    return completed.stdout.strip()


def find_checkout(evaluation_file: EvaluationFile, checkouts: Path) -> Path:
    name = f"{evaluation_file.project}-{evaluation_file.commit[:SHORT_COMMIT_LENGTH]}"
    if evaluation_file.patch is not None:
        name += f"-{evaluation_file.file_id}"
    return checkouts / name


def check_out(evaluation_file: EvaluationFile, checkouts: Path) -> Path:
    if evaluation_file.patch is not None:
        return check_out_patched(evaluation_file, evaluation_file.patch, checkouts)
    checkout = find_checkout(evaluation_file, checkouts)
    if not checkout.exists():
        checkout.mkdir(parents=True)
        run_git(checkout, "init", "-q")
        run_git(
            checkout,
            "fetch",
            "-q",
            "--depth",
            "1",
            evaluation_file.repository_url,
            evaluation_file.commit,
        )
        run_git(checkout, "checkout", "-q", "FETCH_HEAD")
    head = run_git(checkout, "rev-parse", "HEAD")
    if head != evaluation_file.commit:
        raise RuntimeError(f"{checkout} is at {head}, not at {evaluation_file.commit}")
    return checkout


def check_out_patched(evaluation_file: EvaluationFile, patch: Path, checkouts: Path) -> Path:
    checkout = find_checkout(evaluation_file, checkouts)
    if not checkout.exists():
        original = check_out(evaluation_file.model_copy(update={"patch": None}), checkouts)
        worktree = str(checkout.resolve())
        run_git(original, "worktree", "add", "-q", "--detach", worktree, evaluation_file.commit)
        try:
            run_git(checkout, "apply", str(patch.resolve()))
        except subprocess.CalledProcessError as error:
            run_git(original, "worktree", "remove", "--force", worktree)
            raise PatchError(f"{patch} does not apply to {original}: {error.stderr}") from error
    head = run_git(checkout, "rev-parse", "HEAD")
    if head != evaluation_file.commit:
        raise RuntimeError(f"{checkout} is at {head}, not at {evaluation_file.commit}")
    try:
        run_git(checkout, "apply", "--check", "--reverse", str(patch.resolve()))
    except subprocess.CalledProcessError as error:
        raise PatchError(f"{checkout} does not hold the patch {patch}: remove it") from error
    return checkout


def list_changed_files(checkout: Path) -> list[str]:
    tracked = run_git(checkout, "diff", "--name-only", "HEAD").splitlines()
    untracked = run_git(checkout, "ls-files", "--others", "--exclude-standard").splitlines()
    return sorted(tracked + untracked)
