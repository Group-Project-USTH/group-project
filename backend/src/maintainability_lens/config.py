import os

# Why: Claude Code exports each plugin option under this name. It fails a hook that names an
# option in its arguments when the user has not saved a value, even if the option has a default.
EDIT_CHECK_VARIABLE = "CLAUDE_PLUGIN_OPTION_CHECK_EDITS"


def is_edit_check_enabled() -> bool:
    return os.environ.get(EDIT_CHECK_VARIABLE, "").strip().lower() != "false"
