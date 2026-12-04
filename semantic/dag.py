"""
PHASE 4 — Directed Acyclic Graph for expression ASTs.

A DAG removes duplicate subtree nodes by memoising them. This is used to
demonstrate common-subexpression sharing; the optimizer in Phase 6 reuses
the same idea at the TAC level.

Example:
    a = b * c + b * c
The two `b * c` subtrees become ONE DAG node.
"""

from dataclasses import dataclass
from typing import Any

from parser import ast as A


@dataclass
class DAGNode:
    id: int
    label: str
    op: str
    value: Any = None
    left: "DAGNode | None" = None
    right: "DAGNode | None" = None


class DAG:
    def __init__(self):
        self.nodes: list[DAGNode] = []
        self.memo: dict[tuple, DAGNode] = {}

    def _new(self, label: str, op: str, left=None, right=None, value=None) -> DAGNode:
        node = DAGNode(len(self.nodes), label, op, value, left, right)
        self.nodes.append(node)
        return node

    @staticmethod
    def _op_text(op: str) -> str:
        return {
            "PLUS": "+", "MINUS": "-", "STAR": "*", "SLASH": "/", "PERCENT": "%",
            "EQ": "==", "NE": "!=", "LT": "<", "LE": "<=", "GT": ">", "GE": ">=",
            "AND": "AND", "OR": "OR", "NOT": "NOT", "ASSIGN": "=",
        }.get(op, op)

    def _key(self, expr) -> tuple:
        if isinstance(expr, A.Literal):
            return ("LIT", expr.kind, expr.value)
        if isinstance(expr, A.Name):
            return ("NAME", expr.name)
        if isinstance(expr, A.ArrayAccess):
            return ("INDEX", self._key(expr.base),
                    tuple(self._key(i) for i in expr.indices))
        if isinstance(expr, A.Call):
            return ("CALL", expr.name, tuple(self._key(a) for a in expr.args))
        if isinstance(expr, A.UnaryOp):
            return ("UNARY", expr.op, self._key(expr.operand))
        if isinstance(expr, A.BinaryOp):
            return ("BIN", expr.op, self._key(expr.left), self._key(expr.right))
        if isinstance(expr, A.AssignOp):
            return ("ASSIGN", expr.op, self._key(expr.target), self._key(expr.value))
        return ("OTHER", type(expr).__name__, expr.line, expr.column)

    def build(self, expr) -> DAGNode:
        """Build (or reuse) a DAG node for expr and return it."""
        key = self._key(expr)
        if key in self.memo:
            return self.memo[key]

        if isinstance(expr, A.Literal):
            node = self._new(f"LIT {expr.kind}:{expr.value!r}", expr.kind,
                             value=expr.value)
        elif isinstance(expr, A.Name):
            node = self._new(f"NAME {expr.name}", "NAME", value=expr.name)
        elif isinstance(expr, A.ArrayAccess):
            base = self.build(expr.base)
            index = self.build(expr.indices[0]) if expr.indices else None
            node = self._new("INDEX", "[]", left=base, right=index)
        elif isinstance(expr, A.Call):
            args = [self.build(a) for a in expr.args]
            left = args[0] if args else None
            right = None
            for arg in args[1:]:
                right = self._new("ARG", ",", right, arg)
            node = self._new(f"CALL {expr.name}", "CALL", left, right)
        elif isinstance(expr, A.UnaryOp):
            node = self._new(f"UNARY {self._op_text(expr.op)}", expr.op,
                             left=self.build(expr.operand))
        elif isinstance(expr, A.BinaryOp):
            node = self._new(f"BIN {self._op_text(expr.op)}", expr.op,
                             self.build(expr.left), self.build(expr.right))
        elif isinstance(expr, A.AssignOp):
            node = self._new(f"ASSIGN {self._op_text(expr.op)}", expr.op,
                             self.build(expr.target), self.build(expr.value))
        else:
            node = self._new(type(expr).__name__, "OTHER")

        self.memo[key] = node
        return node

    def dump(self) -> str:
        """Text representation showing node ids and sharing."""
        lines = []
        for node in self.nodes:
            left = f"n{node.left.id}" if node.left else "-"
            right = f"n{node.right.id}" if node.right else "-"
            lines.append(f"n{node.id} = {node.label:<18} left={left:<4} right={right}")
        return "\n".join(lines) + "\n"


def build_dag(expr) -> DAG:
    """Convenience wrapper: build a DAG rooted at expr."""
    dag = DAG()
    dag.build(expr)
    return dag
