"""
UparSe — run every phase test suite and the end-to-end integration suite.

Usage (from the CompilerProject folder):
    python run_all.py

Each suite is a separate script in tests/. This runner only orchestrates them;
it does not duplicate any test logic.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

SUITES = [
    "test_lexer.py",
    "test_parser.py",
    "test_semantic.py",
    "test_tac.py",
    "test_optimizer.py",
    "test_vm.py",
    "test_dag_codegen.py",
    "test_pipeline.py",
    "test_integration.py",
]


def main() -> int:
    failures = 0
    print("=== UparSe full test run ===")
    for suite in SUITES:
        result = subprocess.run(
            [sys.executable, str(Path("tests") / suite)],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        summary = ""
        for line in result.stdout.splitlines():
            if line.startswith("Summary:"):
                summary = line
                break
        status = "PASS" if result.returncode == 0 else "FAIL"
        print(f"{status:4}  {suite:24} {summary}")
        if result.returncode != 0:
            failures += 1
            print(result.stdout, end="")
            print(result.stderr, end="")

    print(f"\nSuites: {len(SUITES) - failures}/{len(SUITES)} PASS")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
