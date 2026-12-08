from functools import cache
from pathlib import Path

from maintainability_lens.schemas import Evidence


@cache
def count_file_lines(file: Path) -> int:
    return len(file.read_text(errors="replace").splitlines())


def does_evidence_hold(evidence: Evidence, checkout: Path) -> bool:
    cited_file = (checkout / evidence.file).resolve()
    if not cited_file.is_relative_to(checkout.resolve()) or not cited_file.is_file():
        return False
    last_cited_line = evidence.line_end or evidence.line_start
    return last_cited_line <= count_file_lines(cited_file)
