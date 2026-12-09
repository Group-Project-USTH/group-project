import json
import subprocess
from pathlib import Path

import pytest
from upstream_repository import Upstream

from maintainability_lens.evaluation import check_out, list_changed_files, load_evaluation_set


def test_evaluation_set_is_loaded_in_file_order(tmp_path: Path) -> None:
    entries = [
        {
            "file_id": file_id,
            "project": "p",
            "licence": "MIT",
            "repository_url": "https://example.com/p",
            "commit": "a" * 40,
            "path": f"{file_id}.py",
            "url": "https://example.com",
        }
        for file_id in ("F01", "F02")
    ]
    evaluation_set_file = tmp_path / "evaluation_set.json"
    evaluation_set_file.write_text(json.dumps(entries))

    evaluation_set = load_evaluation_set(evaluation_set_file)

    assert [evaluation_file.path for evaluation_file in evaluation_set] == ["F01.py", "F02.py"]


def test_check_out_gets_the_pinned_commit_not_the_latest(
    tmp_path: Path, upstream: Upstream
) -> None:
    pinned = upstream.commit("app.py", "VERSION = 1\n")
    upstream.commit("app.py", "VERSION = 2\n")

    checkout = check_out(upstream.describe(pinned, "app.py"), tmp_path / "checkouts")

    assert (checkout / "app.py").read_text() == "VERSION = 1\n"


def test_check_out_reuses_an_existing_checkout(tmp_path: Path, upstream: Upstream) -> None:
    pinned = upstream.commit("app.py", "VERSION = 1\n")
    first = check_out(upstream.describe(pinned, "app.py"), tmp_path / "checkouts")
    (upstream.repository / ".git").rename(tmp_path / "moved-away")

    second = check_out(upstream.describe(pinned, "app.py"), tmp_path / "checkouts")

    assert second == first


def test_check_out_rejects_a_checkout_at_another_commit(tmp_path: Path, upstream: Upstream) -> None:
    pinned = upstream.commit("app.py", "VERSION = 1\n")
    checkout = check_out(upstream.describe(pinned, "app.py"), tmp_path / "checkouts")
    later = upstream.commit("app.py", "VERSION = 2\n")
    git = ["git", "-C", str(checkout)]
    subprocess.run(
        [*git, "fetch", "-q", "--depth", "1", upstream.repository.as_uri(), later], check=True
    )
    subprocess.run([*git, "checkout", "-q", "FETCH_HEAD"], check=True)

    with pytest.raises(RuntimeError, match="not at"):
        check_out(upstream.describe(pinned, "app.py"), tmp_path / "checkouts")


def write_patch(tmp_path: Path, name: str, old: str, new: str) -> Path:
    patch = tmp_path / name
    patch.write_text(f"--- a/app.py\n+++ b/app.py\n@@ -1 +1 @@\n-{old}\n+{new}\n")
    return patch


def test_check_out_applies_the_patch_to_a_copy_and_leaves_the_checkout_alone(
    tmp_path: Path, upstream: Upstream
) -> None:
    pinned = upstream.commit("app.py", "VERSION = 1\n")
    original = upstream.describe(pinned, "app.py")
    patch = write_patch(tmp_path, "P01.patch", "VERSION = 1", "VERSION = 2")
    planted = original.model_copy(update={"file_id": "P01", "patch": patch})

    planted_checkout = check_out(planted, tmp_path / "checkouts")

    assert (planted_checkout / "app.py").read_text() == "VERSION = 2\n"
    assert (check_out(original, tmp_path / "checkouts") / "app.py").read_text() == "VERSION = 1\n"


def test_check_out_reuses_a_patched_copy(tmp_path: Path, upstream: Upstream) -> None:
    pinned = upstream.commit("app.py", "VERSION = 1\n")
    patch = write_patch(tmp_path, "P01.patch", "VERSION = 1", "VERSION = 2")
    planted = upstream.describe(pinned, "app.py", "P01").model_copy(update={"patch": patch})
    first = check_out(planted, tmp_path / "checkouts")

    second = check_out(planted, tmp_path / "checkouts")

    assert second == first
    assert (second / "app.py").read_text() == "VERSION = 2\n"


def test_check_out_rejects_a_copy_patched_with_another_patch(
    tmp_path: Path, upstream: Upstream
) -> None:
    pinned = upstream.commit("app.py", "VERSION = 1\n")
    planted = upstream.describe(pinned, "app.py", "P01")
    first_patch = write_patch(tmp_path, "first.patch", "VERSION = 1", "VERSION = 2")
    check_out(planted.model_copy(update={"patch": first_patch}), tmp_path / "checkouts")
    second_patch = write_patch(tmp_path, "second.patch", "VERSION = 1", "VERSION = 3")

    with pytest.raises(RuntimeError, match="patch"):
        check_out(planted.model_copy(update={"patch": second_patch}), tmp_path / "checkouts")


def test_changed_files_of_a_patched_copy_are_listed(tmp_path: Path, upstream: Upstream) -> None:
    pinned = upstream.commit("app.py", "VERSION = 1\n")
    patch = tmp_path / "P01.patch"
    patch.write_text(
        "--- a/app.py\n+++ b/app.py\n@@ -1 +1 @@\n-VERSION = 1\n+VERSION = 2\n"
        "--- /dev/null\n+++ b/extra.py\n@@ -0,0 +1 @@\n+EXTRA = 1\n"
    )
    planted = upstream.describe(pinned, "app.py", "P01").model_copy(update={"patch": patch})

    changed_files = list_changed_files(check_out(planted, tmp_path / "checkouts"))

    assert changed_files == ["app.py", "extra.py"]
