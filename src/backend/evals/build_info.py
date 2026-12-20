"""Write evals/results/build_info.json: the backend test count shown by GET /quality.

The Lambda cannot run pytest, so the count is measured here (pytest --collect-only) and shipped as a file.
Run it after the tests change:  cd src/backend; uv run --offline python -m evals.build_info
"""

import re
import subprocess
import sys
from pathlib import Path

from ._common import write_result

BACKEND = Path(__file__).resolve().parent.parent


def count_tests() -> int:
    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q"], cwd=BACKEND,
                         capture_output=True, text=True, check=True).stdout
    match = re.search(r"(\d+) tests? collected", out) or re.search(r"^(\d+) tests?", out, re.M)
    if not match:
        raise RuntimeError("could not read the test count from pytest output")
    return int(match.group(1))


def main() -> int:
    n = count_tests()
    print("wrote", write_result("build_info", {"eval": "build_info", "backend_tests": n}))
    print("backend tests:", n)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
