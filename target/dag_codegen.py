"""
PHASE 7 — DAG-BASED CODE GENERATION DEMONSTRATION.

The production instruction selector in target/codegen.py walks the optimized
TAC list directly. This module shows the equivalent DAG-based view: each
basic block is turned into a DAG, every distinct expression node selects one
target instruction, and shared nodes reuse the same destination register.

It is a teaching/demo module: the selected program is still produced by
CodeGenerator, and this report explains how DAG sharing avoids duplicate
instructions.
"""

from intermediate.tac import TACInstr
from optimizer.basic_blocks import build_cfg
from optimizer.dag_opt import build_block_dag
from optimizer.optimizer import PURE_OPS, is_temp
from semantic.symbol_table import SymbolTable
from target.codegen import BINARY_TARGET, UNARY_TARGET, CodeGenerator


def _target_op(instr: TACInstr) -> str:
    if instr.op in BINARY_TARGET:
        return BINARY_TARGET[instr.op]
    if instr.op in UNARY_TARGET:
        return UNARY_TARGET[instr.op]
    if instr.op == "CAST_FLOAT":
        return "FLOAT"
    if instr.op == "INDEX_GET":
        return "INDEX_GET"
    return instr.op


def dag_codegen_report(tac: list[TACInstr], symbols: SymbolTable) -> str:
    """One target instruction per DAG node; explicit sharing for duplicates."""
    generator = CodeGenerator(symbols)
    cfg = build_cfg(tac)
    lines: list[str] = []

    for block in cfg.blocks:
        dag = build_block_dag(tac, block)
        lines.append(f"BLOCK B{block.id}")
        seen_nodes: set[int] = set()
        for i in range(block.start, block.end + 1):
            instr = tac[i]
            if instr.op not in PURE_OPS or not is_temp(instr.result):
                continue
            node = dag.memo.get((instr.op, instr.arg1, instr.arg2))
            if node is None or node.id in seen_nodes:
                continue
            seen_nodes.add(node.id)
            operands = [
                generator.operand(instr.arg1),
                generator.operand(instr.arg2),
            ]
            operands = [o for o in operands if o]
            lines.append(
                f"  n{node.id}: {_target_op(instr)} "
                f"{generator.operand(instr.result)}, {', '.join(operands)}"
            )
        for second, first in dag.duplicates.items():
            lines.append(
                f"  REUSE {second} -> {first} "
                f"(one instruction instead of two)"
            )

    return "\n".join(lines) + "\n"
