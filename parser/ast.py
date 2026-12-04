"""
PHASE 3 — Abstract Syntax Tree node classes.

Every node stores the line/column of the token that started it, so later
phases can report errors at the right source position.

Owner: Member 2 (other phases import this file, never edit it).
"""

from dataclasses import dataclass
from typing import Any


@dataclass(kw_only=True)
class ASTNode:
    """Base class for every AST node.

    line/column are keyword-only so each subclass can take its own fields
    positionally first, e.g. Name(name, line=..., column=...).
    """
    line: int
    column: int


# ---------------------------------------------------------------------------
# Program, declarations, blocks
# ---------------------------------------------------------------------------
@dataclass
class Program(ASTNode):
    name: str
    items: list


@dataclass
class VarDecl(ASTNode):
    data_type: str
    name: str
    size: int | None
    initializer: Any = None          # Expr or list[Expr] for arrays


@dataclass
class Param(ASTNode):
    data_type: str
    name: str
    is_array: bool


@dataclass
class FuncDecl(ASTNode):
    return_type: str
    name: str
    params: list[Param]
    body: "Block"


@dataclass
class Block(ASTNode):
    items: list


# ---------------------------------------------------------------------------
# Expressions
# ---------------------------------------------------------------------------
@dataclass
class Literal(ASTNode):
    kind: str                        # INTLIT, FLOATLIT, CHARLIT, STRINGLIT, TRUE, FALSE
    value: Any


@dataclass
class Name(ASTNode):
    name: str


@dataclass
class ArrayAccess(ASTNode):
    base: ASTNode                    # usually a Name; semantic phase checks this
    indices: list[ASTNode]


@dataclass
class Call(ASTNode):
    name: str
    args: list[ASTNode]


@dataclass
class UnaryOp(ASTNode):
    op: str
    operand: ASTNode


@dataclass
class BinaryOp(ASTNode):
    op: str
    left: ASTNode
    right: ASTNode


@dataclass
class AssignOp(ASTNode):
    op: str                          # ASSIGN, PLUSEQ, ...
    target: ASTNode                  # Name or ArrayAccess
    value: ASTNode


# ---------------------------------------------------------------------------
# Statements
# ---------------------------------------------------------------------------
@dataclass
class ExprStmt(ASTNode):
    expr: ASTNode


@dataclass
class IfStmt(ASTNode):
    condition: ASTNode
    then_block: Block
    else_block: Block | None


@dataclass
class Case(ASTNode):
    label: Literal | None            # None means DEFAULT
    body: Block

    @property
    def is_default(self) -> bool:
        return self.label is None


@dataclass
class SwitchStmt(ASTNode):
    expr: ASTNode
    cases: list[Case]


@dataclass
class ForStmt(ASTNode):
    init: Any                        # VarDecl | Expr | None
    condition: ASTNode | None
    update: ASTNode | None
    body: Block


@dataclass
class WhileStmt(ASTNode):
    condition: ASTNode
    body: Block


@dataclass
class DoWhileStmt(ASTNode):
    body: Block
    condition: ASTNode


@dataclass
class PrintStmt(ASTNode):
    expr: ASTNode


@dataclass
class ReadStmt(ASTNode):
    target: ASTNode


@dataclass
class ReturnStmt(ASTNode):
    value: ASTNode | None


@dataclass
class BreakStmt(ASTNode):
    pass


@dataclass
class ContinueStmt(ASTNode):
    pass


@dataclass
class EmptyStmt(ASTNode):
    pass


# ---------------------------------------------------------------------------
# AST dumping — used by tests, documentation and viva demonstrations
# ---------------------------------------------------------------------------
def _label(node: ASTNode) -> str:
    """One-line description of a node (without its children)."""
    if isinstance(node, Program):
        return f"Program({node.name})"
    if isinstance(node, VarDecl):
        size = f"[{node.size}]" if node.size is not None else ""
        return f"VarDecl({node.data_type} {node.name}{size})"
    if isinstance(node, Param):
        suffix = "[]" if node.is_array else ""
        return f"Param({node.data_type} {node.name}{suffix})"
    if isinstance(node, FuncDecl):
        return f"FuncDecl({node.return_type} {node.name})"
    if isinstance(node, Block):
        return "Block"
    if isinstance(node, Literal):
        return f"Literal({node.kind}:{node.value!r})"
    if isinstance(node, Name):
        return f"Name({node.name})"
    if isinstance(node, ArrayAccess):
        return "ArrayAccess"
    if isinstance(node, Call):
        return f"Call({node.name})"
    if isinstance(node, UnaryOp):
        return f"UnaryOp({node.op})"
    if isinstance(node, BinaryOp):
        return f"BinaryOp({node.op})"
    if isinstance(node, AssignOp):
        return f"AssignOp({node.op})"
    if isinstance(node, ExprStmt):
        return "ExprStmt"
    if isinstance(node, IfStmt):
        return "IfStmt"
    if isinstance(node, Case):
        return f"Case({node.label.value!r})" if node.label else "Case(DEFAULT)"
    if isinstance(node, SwitchStmt):
        return "SwitchStmt"
    if isinstance(node, ForStmt):
        return "ForStmt"
    if isinstance(node, WhileStmt):
        return "WhileStmt"
    if isinstance(node, DoWhileStmt):
        return "DoWhileStmt"
    if isinstance(node, PrintStmt):
        return "PrintStmt"
    if isinstance(node, ReadStmt):
        return "ReadStmt"
    if isinstance(node, ReturnStmt):
        return "ReturnStmt"
    if isinstance(node, BreakStmt):
        return "BreakStmt"
    if isinstance(node, ContinueStmt):
        return "ContinueStmt"
    if isinstance(node, EmptyStmt):
        return "EmptyStmt"
    return type(node).__name__


def _children(node: ASTNode) -> list[ASTNode]:
    """AST children in source order, for recursive dumping/walking."""
    if isinstance(node, Program):
        return list(node.items)
    if isinstance(node, VarDecl):
        if node.initializer is None:
            return []
        if isinstance(node.initializer, list):
            return list(node.initializer)
        return [node.initializer]
    if isinstance(node, FuncDecl):
        return list(node.params) + [node.body]
    if isinstance(node, Block):
        return list(node.items)
    if isinstance(node, ArrayAccess):
        return [node.base] + list(node.indices)
    if isinstance(node, Call):
        return list(node.args)
    if isinstance(node, UnaryOp):
        return [node.operand]
    if isinstance(node, BinaryOp):
        return [node.left, node.right]
    if isinstance(node, AssignOp):
        return [node.target, node.value]
    if isinstance(node, ExprStmt):
        return [node.expr]
    if isinstance(node, IfStmt):
        result = [node.condition, node.then_block]
        if node.else_block is not None:
            result.append(node.else_block)
        return result
    if isinstance(node, Case):
        result = [] if node.label is None else [node.label]
        return result + [node.body]
    if isinstance(node, SwitchStmt):
        return [node.expr] + list(node.cases)
    if isinstance(node, ForStmt):
        result = []
        if node.init is not None:
            result.append(node.init)
        if node.condition is not None:
            result.append(node.condition)
        if node.update is not None:
            result.append(node.update)
        result.append(node.body)
        return result
    if isinstance(node, WhileStmt):
        return [node.condition, node.body]
    if isinstance(node, DoWhileStmt):
        return [node.body, node.condition]
    if isinstance(node, PrintStmt):
        return [node.expr]
    if isinstance(node, ReadStmt):
        return [node.target]
    if isinstance(node, ReturnStmt):
        return [] if node.value is None else [node.value]
    return []


def dump_ast(node: ASTNode, indent: int = 0) -> str:
    """Return a newline-terminated tree string, e.g. for expected-output files."""
    pad = "  " * indent
    line = f"{pad}{_label(node)} @ {node.line}:{node.column}\n"
    for child in _children(node):
        line += dump_ast(child, indent + 1)
    return line
