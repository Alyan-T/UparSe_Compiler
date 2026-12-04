"""
PHASE 6 test runner: full pipeline through the optimizer.

Each test writes a before/CFG/after report and compares it to the expected
.opt file. It also asserts that optimization never increases instruction
count.

Run from the CompilerProject folder:
    python tests/test_optimizer.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from intermediate.tac import generate                    # noqa: E402
from lexer.lexer import tokenize                         # noqa: E402
from optimizer.optimizer import before_after, optimize   # noqa: E402
from parser.parser import parse                          # noqa: E402
from semantic.semantic import analyze                    # noqa: E402

VALID = ROOT / "tests" / "valid_programs"
EXPECTED = ROOT / "tests" / "expected"


def build_report(path: Path) -> tuple[str, int, int]:
    program = parse(tokenize(path.read_text(encoding="utf-8")))
    program, symbols = analyze(program)
    code = generate(program, symbols)
    return before_after(code), len(code), len(optimize(code))


def main() -> int:
    print("\n=== Optimizer before/after tests ===")
    failures = skips = 0
    for path in sorted(VALID.glob("opt_*.upr")):
        expected_path = EXPECTED / (path.stem + ".opt")
        if not expected_path.exists():
            print(f"SKIP  {path.name}  (expected file missing)")
            skips += 1
            continue
        expected = expected_path.read_text(encoding="utf-8")
        try:
            actual, before, after = build_report(path)
        except Exception as exc:                          # noqa: BLE001
            print(f"FAIL  {path.name}  ({type(exc).__name__}: {exc})")
            failures += 1
            continue

        status = "PASS" if actual == expected and after <= before else "FAIL"
        print(f"{status}  {path.name}  instructions: {before} -> {after}")
        if status == "FAIL":
            failures += 1
            if actual != expected:
                print("  expected:\n" + expected)
                print("  actual  :\n" + actual)
            else:
                print("  optimization increased instruction count")
    print(f"\nSummary: {failures} FAILURE(S), {skips} SKIPPED")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
