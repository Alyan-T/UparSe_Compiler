"""
INTEGRATION test for main.py (CLI across all seven phases).

Run from the CompilerProject folder:
    python tests/test_integration.py
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*args) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "main.py", *args],
        cwd=ROOT, capture_output=True, text=True,
    )


def main() -> int:
    checks: list[tuple[str, bool]] = []

    result = run("tests/valid_programs/vm_valid_01.upr")
    checks.append((
        "valid program prints correct output",
        result.returncode == 0 and all(value in result.stdout for value in ["11", "2", "1", "2.5", "true"])
        and "PROGRAM EXECUTION OUTPUT" in result.stdout,
    ))

    result = run("tests/invalid_programs/semantic_invalid_01.upr")
    checks.append((
        "semantic error is reported cleanly",
        result.returncode == 1 and "[SEMANTIC]" in result.stderr,
    ))

    result = run("tests/invalid_programs/lexer_invalid_01.upr")
    checks.append((
        "lexer error is reported cleanly",
        result.returncode == 1 and "[LEXER]" in result.stderr,
    ))

    result = run("tests/valid_programs/tac_valid_01.upr",
                 "--tokens", "--ast", "--tac", "--target")
    combined = result.stdout
    checks.append((
        "all phase dumps are available",
        result.returncode == 0 and all(
            marker in combined for marker in
            ("PHASE 2 | LEXICAL ANALYSIS", "PHASE 3 | SYNTAX ANALYSIS",
             "PHASE 5/6 | OPTIMIZED THREE-ADDRESS CODE",
             "PHASE 7 | TARGET INSTRUCTIONS", "PROGRAM EXECUTION OUTPUT")
        ),
    ))

    result = run("tests/valid_programs/vm_valid_03.upr", "--no-opt")
    checks.append((
        "unoptimized path still executes correctly",
        result.returncode == 0 and "three" in result.stdout,
    ))

    result = run("tests/valid_programs/vm_valid_04.upr", "--input", "10")
    checks.append((
        "READ accepts values from the command line",
        result.returncode == 0
        and all(value in result.stdout for value in ["9", "6", "11"])
        and "PROGRAM EXECUTION OUTPUT" in result.stdout,
    ))

    result = run("does_not_exist.upr")
    checks.append((
        "missing file gives a clean error",
        result.returncode == 1 and "source file not found" in result.stderr,
    ))

    print("\n=== Integration tests ===")
    failures = 0
    for name, passed in checks:
        print(f"{'PASS' if passed else 'FAIL'}  {name}")
        if not passed:
            failures += 1
    print(f"\nSummary: {failures} FAILURE(S)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
