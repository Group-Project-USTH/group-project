# Maintainability evaluation

A Claude Code plugin that evaluates the maintainability of Python code (ISO/IEC 25010), one
Characteristic at a time.

## Language

**Characteristic**:
One of the five ISO/IEC 25010 maintainability sub-characteristics: modularity, reusability,
analysability, modifiability, testability.
_Avoid_: sub-characteristic (in code), metric, criterion, quality attribute

**Verdict**:
`pass`, `fail` or `unknown` for one characteristic.
_Avoid_: result, answer, outcome, decision, label

**Evidence**:
A file and line range, with an optional snippet, that supports a verdict.
_Avoid_: citation, reference, proof, location

**Measure**:
One number computed from the code, such as the cyclomatic complexity of one function, with
the file and line range it applies to. Computed by our code, never by the LLM. What
SonarQube and other tools call a "metric" is a Measure here.
_Avoid_: metric, score, statistic

**System property**:
One of the SIG properties rated from Measures, as listed in the SIG/TÜV NORD criteria V18.0
(2026): duplication, unit size, unit complexity, unit interfacing, module coupling, component
independence, component entanglement. A unit is one function or method. Each System property
feeds one or more Characteristics. Volume (lines of code) is reported but not rated.
_Avoid_: factor, dimension, aspect

**Risk profile**:
For one System property, the share of production lines of code in each risk band (low,
moderate, high, very high). Each unit (or, for module coupling, each file) adds its lines of
code to the band its Measure falls in.
_Avoid_: distribution, histogram

**Rating**:
`++`, `+`, `o`, `-` or `--` for one System property or Characteristic, computed by our code
from Risk profiles and fixed thresholds, never by the LLM. A Verdict is decided with the
Rating in hand, not replaced by it. A System property without a published five-level table
is rated with limits calibrated on the Calibration set. A Characteristic's Rating is the
average of its rated System properties, and is partial when some of them are not measured.
_Avoid_: score, grade, stars, rank

**Finding**:
One verdict for one characteristic, with its evidence and rationale. A pass or fail
finding must cite evidence.
_Avoid_: result, assessment, issue, report

**Evaluation set**:
The Python files, each at a pinned commit, on which every Approach gives Verdicts so that the
Approaches can be compared.
_Avoid_: dataset, benchmark, rated set

**Calibration set**:
The Python projects, each at a pinned commit, whose Risk profiles set the Rating thresholds of
the System properties that have no published five-level table. No project is in both the
Calibration set and the Evaluation set.
_Avoid_: benchmark, corpus, training set

**Approach**:
One way of giving Verdicts on the Evaluation set: size only, Ratings only, the Claude Code
skill, Claude Code without the plugin, Claude Code with the SonarQube plugin, Claude Code with
the skill's rubric alone (no MCP server, no Measures), Claude Code with the Measures alone (the
MCP server, no skill), or the DeepAgents agent (removed, but its recorded Findings are still
scored).
_Avoid_: baseline, executor, method, strategy

**Run**:
One evaluation of one file of the Evaluation set, or of a copy with a Planted defect, by one
Approach, giving a Finding per Characteristic. Repeating it on the same file measures stability.
_Avoid_: job, execution, trial

**Planted defect**:
One deliberate maintainability defect added to a copy of an Evaluation set file, behaviour
preserved, with the Characteristic it is meant to worsen and the lines it occupies, so the
right Verdict is known. The planted-defect set is all of them, with any Benign controls.
_Avoid_: mutant, injected bug, seeded fault

**Benign control**:
One behaviour-preserving change to a copy of an Evaluation set file that moves a Measure into
a high or very high risk band without adding a defect that needs rework, so the right Verdict
is `pass`. Failing it is a false alarm. Recorded and checked like a Planted defect, but
scored only in its own rows.
_Avoid_: negative control, decoy, benign mutant
