"""
Optional smoke test for the Streamlit interface.

Run from CompilerProject after installing the optional dependency:

    python ui/smoke_test.py

This is NOT part of run_all.py because the compiler core must remain
dependency-free.
"""

import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "ui" / "app.py"


def new_app():
    return AppTest.from_file(str(APP), default_timeout=60).run()


def check(name: str, condition: bool) -> bool:
    print(f"{'PASS' if condition else 'FAIL'}  {name}")
    return condition


def main() -> int:
    results = []

    app = new_app()
    results.append(check("app boots without exceptions", len(app.exception) == 0))
    results.append(check("two buttons rendered", len(app.button) == 2))
    results.append(check(
        "source save button rendered",
        len(app.download_button) >= 1
        and "Save source" in app.download_button[0].label,
    ))

    app.button[0].click().run()
    results.append(check(
        "default program compiles and prints",
        len(app.exception) == 0
        and any("greater" in c.value for c in app.code),
    ))

    app = new_app()
    app.selectbox[0].set_value("[invalid] semantic_invalid_01.upr").run()
    app.button[0].click().run()
    results.append(check(
        "invalid example shows a clean semantic error",
        len(app.exception) == 0
        and len(app.error) == 1
        and "[SEMANTIC]" in app.error[0].value,
    ))

    app = new_app()
    app.selectbox[0].set_value("[valid] vm_valid_04.upr").run()
    app.text_input[0].set_value("10").run()
    app.button[0].click().run()
    codes = [c.value.replace(chr(0x2502), "|") for c in app.code]
    results.append(check(
        "function/array demo prints 9, 6, 11",
        len(app.exception) == 0
        and " 1 | 9" in codes
        and " 2 | 6" in codes
        and " 3 | 11" in codes,
    ))

    failures = results.count(False)
    print(f"\nSummary: {failures} FAILURE(S)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
