import json
from pathlib import Path

import pytest

from maintainability_lens.config import EDIT_CHECK_VARIABLE, is_edit_check_enabled

REPOSITORY = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    ("value", "is_enabled"),
    [(None, True), ("", True), ("true", True), ("false", False), (" False ", False)],
)
def test_the_edit_check_is_on_unless_it_is_switched_off(
    value: str | None, is_enabled: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(EDIT_CHECK_VARIABLE, raising=False)
    if value is not None:
        monkeypatch.setenv(EDIT_CHECK_VARIABLE, value)

    assert is_edit_check_enabled() is is_enabled


def test_the_variable_is_the_one_claude_code_exports_for_the_plugin_option() -> None:
    manifest = json.loads((REPOSITORY / ".claude-plugin" / "plugin.json").read_text())

    [option] = manifest["userConfig"]
    assert f"CLAUDE_PLUGIN_OPTION_{option.upper()}" == EDIT_CHECK_VARIABLE


def test_the_hook_runs_without_a_saved_plugin_option() -> None:
    hooks = (REPOSITORY / "plugin" / "hooks" / "hooks.json").read_text()

    assert "user_config" not in hooks
