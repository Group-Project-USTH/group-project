import hashlib
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HASH_SEEDS = ("0", "1", "2")
WORKER_COUNT = 6
MEASURE_AND_RATE = """
import sys
from pathlib import Path
from maintainability_lens.measures import measure_project
from maintainability_lens.ratings import rate_project
measures = measure_project(Path(sys.argv[1]))
print(measures.model_dump_json())
print(rate_project(measures).model_dump_json())
"""


def digest_output(project: Path, hash_seed: str) -> str:
    completed = subprocess.run(
        [sys.executable, "-c", MEASURE_AND_RATE, str(project)],
        env={**os.environ, "PYTHONHASHSEED": hash_seed},
        capture_output=True,
        check=True,
    )
    return hashlib.sha256(completed.stdout).hexdigest()


def main() -> None:
    projects = [Path(argument) for argument in sys.argv[1:]]
    runs = [(project, hash_seed) for project in projects for hash_seed in HASH_SEEDS]
    with ThreadPoolExecutor(WORKER_COUNT) as executor:
        digests = list(executor.map(lambda run: digest_output(*run), runs))
    identical_count = 0
    for position, project in enumerate(projects):
        start = position * len(HASH_SEEDS)
        distinct_digests = set(digests[start : start + len(HASH_SEEDS)])
        identical_count += len(distinct_digests) == 1
        print(f"{project.name}: {len(distinct_digests)} distinct output(s)")
    print(f"identical: {identical_count} of {len(projects)} projects")


if __name__ == "__main__":
    main()
