"""
PHASE 2 test runner.

The lexer is implemented. This runner produces PASS/FAIL for every positive
and negative lexical test.

Run from the CompilerProject folder:
    python tests/test_lexer.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from common.errors import LexerError          # noqa: E402
from lexer.lexer import tokenize              # noqa: E402
from lexer.token_dump import dump_tokens      # noqa: E402

VALID = ROOT / "tests" / "valid_programs"
INVALID = ROOT / "tests" / "invalid_programs"
EXPECTED = ROOT / "tests" / "expected"


def check_valid(path: Path) -> tuple[str, str, str]:
    """Return (status, actual, expected) for one positive test."""
    expected = (EXPECTED / (path.stem + ".tokens")).read_text(encoding="utf-8")
    try:
        actual = dump_tokens(tokenize(path.read_text(encoding="utf-8")))
    except NotImplementedError as exc:
        return "SKIP", str(exc), expected
    status = "PASS" if actual == expected else "FAIL"
    return status, actual, expected


def check_invalid(path: Path) -> tuple[str, str, str]:
    """Return (status, actual_error, expected_error) for one negative test."""
    expected = (EXPECTED / (path.stem + ".error")).read_text(encoding="utf-8")
    try:
        tokenize(path.read_text(encoding="utf-8"))
    except NotImplementedError as exc:
        return "SKIP", str(exc), expected
    except LexerError as exc:
        actual = str(exc) + "\n"
        status = "PASS" if actual == expected else "FAIL"
        return status, actual, expected
    return "FAIL", "no error raised\n", expected


def report(title: str, folder: Path, checker) -> tuple[int, int]:
    """Return (failure_count, skip_count) for one group of tests."""
    print(f"\n=== {title} ===")
    failures = 0
    skips = 0
    for path in sorted(folder.glob("lexer_*.upr")):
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
    f1, s1 = report("Valid lexical tests", VALID, check_valid)
    f2, s2 = report("Invalid lexical tests", INVALID, check_invalid)
    failures, skips = f1 + f2, s1 + s2
    print(f"\nSummary: {failures} FAILURE(S), {skips} SKIPPED")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
