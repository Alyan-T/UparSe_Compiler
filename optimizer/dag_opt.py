"""
PHASE 6 — DAG-BASED LOCAL OPTIMIZATION.

A DAG is built for each basic block. Every distinct expression becomes one
node; repeated expressions point to the SAME node. The duplicate instructions
are then deleted and all uses of the second temporary are replaced by the
first one.

This is the IR-level counterpart of semantic/dag.py (which demonstrated DAG
sharing on the expression AST).
"""

from dataclasses import dataclass
from typing import Any

from intermediate.tac import TACInstr, BINARY_OP, UNARY_OP
from optimizer.basic_blocks import build_cfg
from optimizer.optimizer import PURE_OPS, is_temp, _resolve


PURE_TEXT = {**BINARY_OP, **UNARY_OP, "CAST_FLOAT": "float", "INDEX_GET": "index"}


@dataclass
class DAGNode:
    id: int
    label: str
    result: str
    left: Any = None
    right: Any = None


class BlockDAG:
    def __init__(self):
        self.nodes: list[DAGNode] = []
        self.memo: dict[tuple, DAGNode] = {}
        self.duplicates: dict[str, str] = {}     # second temp -> first temp

    def _node(self, label: str, result: str, left=None, right=None) -> DAGNode:
        node = DAGNode(len(self.nodes), label, result, left, right)
        self.nodes.append(node)
        return node

    def add(self, instr: TACInstr) -> DAGNode | None:
        if instr.op not in PURE_OPS or not is_temp(instr.result):
            return None
        key = (instr.op, instr.arg1, instr.arg2)
        if key in self.memo:
            first = self.memo[key].result
            self.duplicates[instr.result] = first
            return self.memo[key]
        label = PURE_TEXT.get(instr.op, instr.op)
        left = self.memo.get((instr.op, instr.arg1, None))
        node = self._node(label, instr.result, left=left)
        self.memo[key] = node
        return node

    def dump(self) -> str:
        lines = []
        for node in self.nodes:
            left = f"n{node.left.id}" if node.left else "-"
            lines.append(f"n{node.id} = {node.label:<8} result={node.result:<4} left={left}")
        for second, first in self.duplicates.items():
            lines.append(f"SHARE {second} -> {first}")
        return "\n".join(lines) + "\n"


def build_block_dag(code: list[TACInstr], block) -> BlockDAG:
    """Build a DAG for one basic block."""
    dag = BlockDAG()
    for i in range(block.start, block.end + 1):
        dag.add(code[i])
    return dag


def dag_optimize(code: list[TACInstr]) -> list[TACInstr]:
    """Remove duplicate expressions using DAG node sharing."""
    cfg = build_cfg(code)
    rename: dict[str, str] = {}
    removed: set[int] = set()

    for block in cfg.blocks:
        dag = build_block_dag(code, block)
        for second, first in dag.duplicates.items():
            rename[second] = _resolve(first, rename)

    for i, instr in enumerate(code):
        if instr.result in rename:
            removed.add(i)

    output = []
    for i, instr in enumerate(code):
        if i in removed:
            continue
        arg1 = _resolve(instr.arg1, rename)
        arg2 = _resolve(instr.arg2, rename)
        output.append(TACInstr(instr.op, arg1, arg2, instr.result))
    return output


def dag_report(code: list[TACInstr]) -> str:
    """Text report of all basic-block DAGs, for documentation and viva."""
    cfg = build_cfg(code)
    text = ""
    for block in cfg.blocks:
        text += f"BLOCK B{block.id}\n"
        text += build_block_dag(code, block).dump()
    return text
