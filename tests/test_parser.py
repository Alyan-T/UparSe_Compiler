"""
PHASE 3 test runner: lexer -> parser -> AST dump comparison.

Run from the CompilerProject folder:
    python tests/test_parser.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from common.errors import ParserError      # noqa: E402
from lexer.lexer import tokenize            # noqa: E402
from parser.ast import dump_ast              # noqa: E402
from parser.parser import parse              # noqa: E402

VALID = ROOT / "tests" / "valid_programs"
INVALID = ROOT / "tests" / "invalid_programs"
EXPECTED = ROOT / "tests" / "expected"


def parse_source(path: Path):
    return parse(tokenize(path.read_text(encoding="utf-8")))


def check_valid(path: Path) -> tuple[str, str, str]:
    expected_path = EXPECTED / (path.stem + ".ast")
    if not expected_path.exists():
        return "SKIP", "expected file missing", ""
    expected = expected_path.read_text(encoding="utf-8")
    try:
        actual = dump_ast(parse_source(path))
    except ParserError as exc:
        return "FAIL", str(exc), expected
    status = "PASS" if actual == expected else "FAIL"
    return status, actual, expected


def check_invalid(path: Path) -> tuple[str, str, str]:
    expected_path = EXPECTED / (path.stem + ".error")
    if not expected_path.exists():
        return "SKIP", "expected file missing", ""
    expected = expected_path.read_text(encoding="utf-8")
    try:
        parse_source(path)
    except ParserError as exc:
        actual = str(exc) + "\n"
        status = "PASS" if actual == expected else "FAIL"
        return status, actual, expected
    return "FAIL", "no error raised\n", expected


def report(title: str, folder: Path, checker) -> tuple[int, int]:
    print(f"\n=== {title} ===")
    failures = skips = 0
    for path in sorted(folder.glob("parser_*.upr")):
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
    f1, s1 = report("Valid syntax tests", VALID, check_valid)
    f2, s2 = report("Invalid syntax tests", INVALID, check_invalid)
    failures, skips = f1 + f2, s1 + s2
    print(f"\nSummary: {failures} FAILURE(S), {skips} SKIPPED")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
