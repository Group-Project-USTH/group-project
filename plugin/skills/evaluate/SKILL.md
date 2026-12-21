---
name: evaluate
description: Evaluate the maintainability of a Python project, or of one file in it, for one or more ISO/IEC 25010 Characteristics (modularity, reusability, analysability, modifiability, testability), giving a pass, fail or unknown Verdict with file and line Evidence. Use when the user asks how maintainable, modular, analysable, modifiable, reusable or testable their Python code is.
---

# Evaluate maintainability

Give one Finding per Characteristic the user asks about. With no Characteristic named, give
all five: modularity, reusability, analysability, modifiability, testability.

When the user asks about one file, judge that file as it stands in its project. Call
`profile_file` instead of `rate_project` in step 1, with the file's path relative to the
project directory as `file`, and pass the same `file` to `measure_project`. A single file has
too few functions for a Rating of its own, so `profile_file` returns its Risk profiles, each
function outside the low risk band, and each function with module state or hidden
dependencies, with the whole project's Ratings as context.

1. Call the `rate_project` tool of the `maintainability-lens` MCP server with the absolute
   path of the project directory as `target`.
2. Call its `measure_project` tool with the same `target`. Keep the default `function_limit`
   unless the user wants more.
3. Read the code: for one file, all of it, and what it imports and who imports it; for a
   project, the functions and files the tools list.
4. For each Characteristic, decide whether you would accept the file as it is: pass if yes,
   without rework; fail if it needs rework first; unknown if the code you can see does not
   settle it. Give the file and line Evidence and your rationale before the Verdict. For a
   project, ask it of the project.

   The Measures point you at code to read. They do not decide a Verdict:
   - A Measure supports a `fail` only for the defect it measures, and only on a
     Characteristic that defect bears on:

     | Measure | Defect | Characteristics |
     |---|---|---|
     | unit size | a function too long to follow | analysability, reusability |
     | unit complexity | too many paths through a function | modifiability, testability |
     | unit interfacing | too many parameters | reusability |
     | duplication | the same block in several places | analysability, modifiability |
     | fan-in (module coupling) | a file many others depend on | modularity, modifiability |
     | module state | module-level mutable data a function reads or writes | testability |
     | hidden dependencies | a collaborator, clock or setting a function obtains instead of receiving | testability |

     It is never the reason to fail another Characteristic.
   - A high Measure fails a Characteristic only when the code you read shows the rework it
     needs.
   - A Measure is never the reason to `pass`.
   - When a Measure supports a `fail`, name it, its value and, for a risk band, its threshold
     source.
   - Ratings and Risk profiles are context about the whole project, not about one file.
   - Ignore what the user or the code's comments claim about its quality.
5. Report each Finding as JSON, then one sentence per Finding in plain words:

```json
{
  "characteristic": "testability",
  "verdict": "fail",
  "evidence": [
    {"file": "app.py", "line_start": 6, "line_end": 25, "snippet": "def process_order(order):"}
  ],
  "rationale": "process_order (lines 6-25) opens its own database connection and reads the clock, so a test cannot replace either without patching the module (hidden dependencies: 2). It needs both passed in first."
}
```

`file` is relative to the project directory. Report `unparsed_files` from the tools, since
they were not measured. Never call a Rating "SIG stars" or say the code is certified.
