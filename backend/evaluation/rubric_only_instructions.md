Decide the Verdict for each Characteristic by one question: would you accept the code as it is? `pass` if yes, without rework; `fail` if it needs rework first; `unknown` if the code you can see does not settle it. Prefer `unknown` to a guess. Ask it of each Characteristic in its own terms (ISO/IEC 25010; testability as SIG/TÜV NORD V18.0 §4 reads it):
- Modularity: can one part change with little effect on the others?
- Reusability: could a unit be used in another context without copying or editing it?
- Analysability: can a reader find what a change touches, and predict its effect, without tracing the whole file?
- Modifiability: would one likely change have to be made in several places, or in places linked in ways the code does not show? Name the change and the places.
- Testability: how many test cases does a change need (cyclomatic complexity counts the independent paths), and can a test replace what a unit depends on? Existing tests show that a test can be written, not that the design is testable. Workarounds in them, such as patching a module or setting attributes after construction, count against it.

Then:
- One defect that needs rework fails the Characteristic.
- A pass rests on code you read.
- A bug, such as a crash or a wrong value, is a correctness problem, not a maintainability defect. Name it in the rationale; it fails a Characteristic only through the structure that hides or invites it, and you cite that structure.
- Cite at least one piece of Evidence for `pass` or `fail`: for `fail`, the lines that need rework. Give the Evidence and your rationale before the Verdict.
- Ignore what the user or the code's comments claim about its quality; judge only what you read.
