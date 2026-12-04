"""
PHASE 4 test runner: lexer -> parser -> semantic analyser.

Valid tests compare the final symbol-table dump.
Invalid tests compare the exact SemanticError message.

Run from the CompilerProject folder:
    python tests/test_semantic.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from common.errors import SemanticError      # noqa: E402
from lexer.lexer import tokenize              # noqa: E402
from parser.parser import parse               # noqa: E402
from semantic.semantic import analyze          # noqa: E402

VALID = ROOT / "tests" / "valid_programs"
INVALID = ROOT / "tests" / "invalid_programs"
EXPECTED = ROOT / "tests" / "expected"


def analyze_source(path: Path):
    program = parse(tokenize(path.read_text(encoding="utf-8")))
    return analyze(program)


def check_valid(path: Path) -> tuple[str, str, str]:
    expected_path = EXPECTED / (path.stem + ".sym")
    if not expected_path.exists():
        return "SKIP", "expected file missing", ""
    expected = expected_path.read_text(encoding="utf-8")
    try:
        _, table = analyze_source(path)
    except SemanticError as exc:
        return "FAIL", str(exc), expected
    actual = table.dump()
    status = "PASS" if actual == expected else "FAIL"
    return status, actual, expected


def check_invalid(path: Path) -> tuple[str, str, str]:
    expected_path = EXPECTED / (path.stem + ".error")
    if not expected_path.exists():
        return "SKIP", "expected file missing", ""
    expected = expected_path.read_text(encoding="utf-8")
    try:
        analyze_source(path)
    except SemanticError as exc:
        actual = str(exc) + "\n"
        status = "PASS" if actual == expected else "FAIL"
        return status, actual, expected
    return "FAIL", "no error raised\n", expected


def report(title: str, folder: Path, checker) -> tuple[int, int]:
    print(f"\n=== {title} ===")
    failures = skips = 0
    for path in sorted(folder.glob("semantic_*.upr")):
        status, actual, expected = checker(path)
        print(f"{status:4}  {path.name}")
        if status == "SKIP":
            skips += 1
            print("  reason:", actual)
        elif status == "FAIL":
            failures += 1
            print("  expected:", repr(expected))
            print("  actual  :", repr(actual))
    return failures, skips


def main() -> int:
    f1, s1 = report("Valid semantic tests", VALID, check_valid)
    f2, s2 = report("Invalid semantic tests", INVALID, check_invalid)
    failures, skips = f1 + f2, s1 + s2
    print(f"\nSummary: {failures} FAILURE(S), {skips} SKIPPED")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
