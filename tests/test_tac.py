"""
PHASE 5 test runner: lexer -> parser -> semantic analyser -> TAC generator.

Valid tests compare the generated TAC text with the expected .tac files.
TAC errors are internal errors, so any exception is a FAIL.

Run from the CompilerProject folder:
    python tests/test_tac.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from intermediate.tac import dump_tac, generate          # noqa: E402
from lexer.lexer import tokenize                         # noqa: E402
from parser.parser import parse                          # noqa: E402
from semantic.semantic import analyze                    # noqa: E402

VALID = ROOT / "tests" / "valid_programs"
EXPECTED = ROOT / "tests" / "expected"


def generate_source(path: Path) -> str:
    program = parse(tokenize(path.read_text(encoding="utf-8")))
    program, symbols = analyze(program)
    return dump_tac(generate(program, symbols))


def check_valid(path: Path) -> tuple[str, str, str]:
    expected_path = EXPECTED / (path.stem + ".tac")
    if not expected_path.exists():
        return "SKIP", "expected file missing", ""
    expected = expected_path.read_text(encoding="utf-8")
    try:
        actual = generate_source(path)
    except Exception as exc:                              # noqa: BLE001
        return "FAIL", f"{type(exc).__name__}: {exc}", expected
    status = "PASS" if actual == expected else "FAIL"
    return status, actual, expected


def main() -> int:
    print("\n=== Valid TAC tests ===")
    failures = skips = 0
    for path in sorted(VALID.glob("tac_*.upr")):
        status, actual, expected = check_valid(path)
        print(f"{status:4}  {path.name}")
        if status == "SKIP":
            skips += 1
            print("  reason:", actual)
        elif status == "FAIL":
            failures += 1
            print("  expected:\n" + expected)
            print("  actual  :\n" + actual)
    print(f"\nSummary: {failures} FAILURE(S), {skips} SKIPPED")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
