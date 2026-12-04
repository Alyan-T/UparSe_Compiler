"""
PHASE 7 test runner: full pipeline lexer -> parser -> semantic -> TAC
-> optimizer -> instruction selection -> VM execution.

Valid tests compare VM output and target-program cost with expected files.
Invalid tests compare the exact VMError message.

Run from the CompilerProject folder:
    python tests/test_vm.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from intermediate.tac import generate                    # noqa: E402
from lexer.lexer import tokenize                         # noqa: E402
from optimizer.optimizer import optimize                 # noqa: E402
from parser.parser import parse                          # noqa: E402
from semantic.semantic import analyze                    # noqa: E402
from target.codegen import generate_target               # noqa: E402
from target.vm import VM, VMError                        # noqa: E402

VALID = ROOT / "tests" / "valid_programs"
INVALID = ROOT / "tests" / "invalid_programs"
EXPECTED = ROOT / "tests" / "expected"

INPUTS = {
    "vm_valid_04": [10],
}
INVALID_INPUTS = {
    "vm_invalid_03": [],          # deliberately provide no input
}


def compile_and_run(path: Path, inputs=None):
    program = parse(tokenize(path.read_text(encoding="utf-8")))
    program, symbols = analyze(program)
    tac = optimize(generate(program, symbols))
    code, registers, cost = generate_target(tac, symbols)
    output = VM(code, inputs).run()
    return output, cost, registers


def check_valid(path: Path) -> tuple[str, str, str]:
    expected_path = EXPECTED / (path.stem + ".out")
    if not expected_path.exists():
        return "SKIP", "expected file missing", ""
    expected = expected_path.read_text(encoding="utf-8")
    try:
        output, cost, _ = compile_and_run(path, INPUTS.get(path.stem))
    except Exception as exc:                              # noqa: BLE001
        return "FAIL", f"{type(exc).__name__}: {exc}", expected
    actual = "=== OUTPUT ===\n" + "".join(f"{line}\n" for line in output)
    actual += f"=== COST ===\n{cost}\n"
    status = "PASS" if actual == expected else "FAIL"
    return status, actual, expected


def check_invalid(path: Path) -> tuple[str, str, str]:
    expected_path = EXPECTED / (path.stem + ".error")
    if not expected_path.exists():
        return "SKIP", "expected file missing", ""
    expected = expected_path.read_text(encoding="utf-8")
    try:
        compile_and_run(path, INVALID_INPUTS.get(path.stem, [0]))
    except VMError as exc:
        actual = str(exc) + "\n"
        status = "PASS" if actual == expected else "FAIL"
        return status, actual, expected
    except Exception as exc:                              # noqa: BLE001
        return "FAIL", f"{type(exc).__name__}: {exc}", expected
    return "FAIL", "no VMError raised\n", expected


def report(title: str, folder: Path, checker) -> tuple[int, int]:
    print(f"\n=== {title} ===")
    failures = skips = 0
    for path in sorted(folder.glob("vm_*.upr")):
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
    f1, s1 = report("Valid VM execution tests", VALID, check_valid)
    f2, s2 = report("Invalid VM execution tests", INVALID, check_invalid)
    failures, skips = f1 + f2, s1 + s2
    print(f"\nSummary: {failures} FAILURE(S), {skips} SKIPPED")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
