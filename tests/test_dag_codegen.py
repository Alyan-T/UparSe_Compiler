"""
PHASE 7 test for the DAG-based code generation demonstration.

Run from the CompilerProject folder:
    python tests/test_dag_codegen.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from intermediate.tac import generate                    # noqa: E402
from lexer.lexer import tokenize                         # noqa: E402
from parser.parser import parse                          # noqa: E402
from semantic.semantic import analyze                    # noqa: E402
from target.dag_codegen import dag_codegen_report        # noqa: E402

SOURCE = ROOT / "tests" / "valid_programs" / "opt_valid_02.upr"


def main() -> int:
    program = parse(tokenize(SOURCE.read_text(encoding="utf-8")))
    program, symbols = analyze(program)
    # Use the unoptimized TAC: the DAG demonstration must see the duplicate
    # a*b expressions in order to show node sharing.
    tac = generate(program, symbols)
    report = dag_codegen_report(tac, symbols)

    print("=== DAG-based code generation report ===")
    print(report, end="")

    checks = {
        "one DAG node for a*b": "n0: MUL" in report,
        "second a*b shared": "REUSE t2 -> t1" in report,
        "repeated y use shared": "REUSE t4 -> t1" in report,
    }
    failures = 0
    for name, passed in checks.items():
        print(f"{'PASS' if passed else 'FAIL'}  {name}")
        if not passed:
            failures += 1
    print(f"\nSummary: {failures} FAILURE(S)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
