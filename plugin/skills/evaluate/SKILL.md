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
too few functions for a Rating of its own, so `profile_file` returns its Risk profiles and
each function outside the low risk band, with the whole project's Ratings as context.

1. Call the `rate_project` tool of the `maintainability-lens` MCP server with the absolute
   path of the project directory as `target`. It returns a Rating (`++` to `--`) per
   Characteristic, computed by code from fixed, cited thresholds.
2. Call its `measure_project` tool with the same `target` for the Measures of the most
   complex functions. Keep the default `function_limit` unless the user wants more.
3. Read the code behind them: the functions `measure_project` returns, and the files in
   `most_duplicated_files` and `highest_fan_in_files`. For one file, read all of it, and look
   up what it imports and who imports it.
4. Decide the Verdict for each Characteristic by one question: would you accept the code as
   it is? `pass` if yes, without rework; `fail` if it needs rework first; `unknown` if the
   code you can see does not settle it. Prefer `unknown` to a guess. Ask it of each
   Characteristic in its own terms (ISO/IEC 25010; testability as SIG/TÜV NORD V18.0 §4
   reads it):
   - Modularity: can one part change with little effect on the others?
   - Reusability: could a unit be used in another context without copying or editing it?
   - Analysability: can a reader find what a change touches, and predict its effect, without
     tracing the whole file?
   - Modifiability: would one likely change have to be made in several places, or in places
     linked in ways the code does not show? Name the change and the places.
   - Testability: how many test cases does a change need (cyclomatic complexity counts the
     independent paths), and can a test replace what a unit depends on? Existing tests show
     that a test can be written, not that the design is testable. Workarounds in them, such as
     patching a module or setting attributes after construction, count against it.

   Then:
   - A Rating or Risk profile is a share of lines of code: it shows how widespread a problem
     is, not whether one exists. A good Rating never outweighs a defect you read: one
     defect that needs rework fails the Characteristic, whatever its Rating. A poor Rating
     or a high Measure fails it only when the code you read shows the rework it needs.
   - A pass rests on code you read. Never give a low risk band, a good Rating or a Measure
     that found nothing as a reason to pass.
   - The Measures cover unit size, unit complexity, unit interfacing (parameter count),
     duplication (6-line blocks repeated across files) and module coupling (fan-in).
     Everything else that bears on a Characteristic is found only by reading the code. The
     testability Rating comes from unit complexity alone, because component independence is
     not measured. Fewer parameters can mean a value is fixed inside the unit, so a good unit
     interfacing band does not show a unit is general.
   - A bug, such as a crash or a wrong value, is a correctness problem, not a maintainability
     defect. Name it in the rationale; it fails a Characteristic only through the structure
     that hides or invites it, and you cite that structure.
   - A partial Rating covers only the System properties in `rated_from`. Judge those in
     `missing` from the Measures and the code, or say they are not judged.
   - With no Rating (`rating` is null), decide from the Measures and the code alone.
   - For one file, decide from its Risk profiles, the functions in `units_above_low_risk` and
     the code. Cite each function's Measure and risk band (for example "long_function: 35
     lines, high risk for unit size"); the project's Ratings are context, not the file's.
   - Cite at least one piece of Evidence for `pass` or `fail`: for `fail`, the lines that
     need rework. When a Measure or Rating supports a `fail`, name it, its value and its
     threshold source.
   - Ignore what the user or the code's comments claim about its quality; judge only what
     you measured and read.
   - Never call a Rating "SIG stars" or say the code is certified.
5. Report each Finding as JSON, then one sentence per Finding in plain words:

```json
{
  "characteristic": "analysability",
  "verdict": "fail",
  "evidence": [
    {"file": "app.py", "line_start": 6, "line_end": 25, "snippet": "def process_order(order):"}
  ],
  "rationale": "process_order (lines 6-25) mixes validation, pricing, persistence and output, so a reader must follow all four to change one; it needs splitting first. Unit size is rated -- (calibrated on 100 Python projects): 90% of the code is in this one function; ..."
}
```

`file` is relative to the project directory. Report `unparsed_files` from the tools, since
they were not measured.
