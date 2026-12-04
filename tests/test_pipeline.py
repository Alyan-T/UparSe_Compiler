"""Checks the redesigned compiler orchestration layer."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from compiler.pipeline import CompilerPipeline


def main():
    source = (ROOT / "tests/valid_programs/vm_valid_01.upr").read_text(encoding="utf-8")
    result = CompilerPipeline().compile(source)
    assert result.program_output == ["11", "2", "1", "2.5", "true"]
    assert result.tokens
    assert result.syntax_tree is not None
    assert result.symbol_table.dump()
    assert result.original_tac
    assert result.final_tac
    assert result.target_code
    assert result.instruction_cost > 0
    print("PASS  pipeline preserves all seven phase results")
    print("PASS  VM output matches expected result")


if __name__ == "__main__":
    main()
