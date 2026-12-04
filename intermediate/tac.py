"""
PHASE 5 — THREE ADDRESS CODE GENERATOR for UparSe.

Input : annotated Program AST + SymbolTable from Phase 4
Output: list[TACInstr]

A TAC instruction has at most three addresses: one result and two operands.
Complex expressions are flattened into temporaries (t1, t2, ...); control flow
uses labels and goto/ifFalse instructions.
"""

from dataclasses import dataclass
from typing import Any

from parser import ast as A
from semantic.symbol_table import SymbolTable


BINARY_OP = {
    "PLUS": "+", "MINUS": "-", "STAR": "*", "SLASH": "/", "PERCENT": "%",
    "EQ": "==", "NE": "!=", "LT": "<", "LE": "<=", "GT": ">", "GE": ">=",
    "AND": "AND", "OR": "OR",
}
UNARY_OP = {"NOT": "NOT", "MINUS": "-", "PLUS": "+"}
COMPOUND_BASE = {
    "PLUSEQ": "PLUS", "MINUSEQ": "MINUS", "MULEQ": "STAR",
    "DIVEQ": "SLASH", "MODEQ": "PERCENT",
}


@dataclass
class TACInstr:
    op: str
    arg1: Any = None
    arg2: Any = None
    result: Any = None


def format_literal(node: A.Literal) -> str:
    """Convert a literal AST node into a TAC operand string."""
    if node.kind == "INTLIT":
        return str(node.value)
    if node.kind == "FLOATLIT":
        return str(node.value)
    if node.kind == "CHARLIT":
        return repr(node.value)
    if node.kind == "STRINGLIT":
        return '"' + node.value + '"'
    if node.kind in ("TRUE", "FALSE"):
        return "true" if node.value else "false"
    return str(node.value)


def format_instr(instr: TACInstr) -> str:
    """Human-readable one-line form used in expected files and viva demos."""
    op = instr.op

    if op == "LABEL":
        return f"{instr.result}:"
    if op == "GOTO":
        return f"goto {instr.result}"
    if op == "IF_FALSE":
        return f"ifFalse {instr.arg1} goto {instr.result}"
    if op == "ASSIGN":
        return f"{instr.result} = {instr.arg1}"
    if op == "PARAM":
        return f"param {instr.arg1}"
    if op == "PARAM_DECL":
        return f"paramDecl {instr.result}"
    if op == "CALL":
        return f"{instr.result} = call {instr.arg1}"
    if op == "RETURN":
        return "return" if instr.arg1 is None else f"return {instr.arg1}"
    if op == "PRINT":
        return f"print {instr.arg1}"
    if op == "CAST_FLOAT":
        return f"{instr.result} = float({instr.arg1})"
    if op == "READ":
        return f"read {instr.result}"
    if op == "INDEX_GET":
        return f"{instr.result} = {instr.arg1}[{instr.arg2}]"
    if op == "ARRAY_SET":
        return f"{instr.arg1}[{instr.arg2}] = {instr.result}"
    if op in BINARY_OP:
        return f"{instr.result} = {instr.arg1} {BINARY_OP[op]} {instr.arg2}"
    if op in UNARY_OP:
        return f"{instr.result} = {UNARY_OP[op]} {instr.arg1}"
    return f"{op} {instr.arg1} {instr.arg2} {instr.result}".strip()


def dump_tac(instructions: list[TACInstr]) -> str:
    return "".join(format_instr(i) + "\n" for i in instructions)


class TACGenerator:
    """Walks the annotated AST and emits TAC instructions."""

    def __init__(self, symbols: SymbolTable):
        self.symbols = symbols
        self.code: list[TACInstr] = []
        self.temp_count = 0
        self.label_count = 0
        self.contexts: list[dict] = []   # break / continue labels
        self.current_return_type: str | None = None

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def new_temp(self) -> str:
        self.temp_count += 1
        return f"t{self.temp_count}"

    def new_label(self) -> str:
        self.label_count += 1
        return f"L{self.label_count}"

    def emit(self, op: str, arg1=None, arg2=None, result=None) -> TACInstr:
        instr = TACInstr(op, arg1, arg2, result)
        self.code.append(instr)
        return instr

    def coerce(self, value: str, actual: str | None, expected: str | None) -> str:
        """Apply the single implicit conversion INT -> FLOAT, if needed."""
        if actual == "INT" and expected == "FLOAT":
            temp = self.new_temp()
            self.emit("CAST_FLOAT", value, result=temp)
            return temp
        return value

    @staticmethod
    def func_label_from_types(name: str, param_types: list[str],
                              is_array: list[bool] | None = None) -> str:
        if not param_types:
            return name
        parts = []
        for i, data_type in enumerate(param_types):
            array = bool(is_array[i]) if is_array is not None else False
            parts.append(data_type + ("ARR" if array else ""))
        return name + "_" + "_".join(parts)

    def func_label_from_symbol(self, symbol) -> str:
        return self.func_label_from_types(
            symbol.name,
            [p.data_type for p in symbol.params],
            [p.is_array for p in symbol.params],
        )

    def push_context(self, break_label: str | None, continue_label: str | None) -> None:
        self.contexts.append({"break": break_label, "continue": continue_label})

    def pop_context(self) -> None:
        self.contexts.pop()

    def break_label(self) -> str:
        for context in reversed(self.contexts):
            if context["break"] is not None:
                return context["break"]
        raise RuntimeError("BREAK without context (semantic phase should catch this)")

    def continue_label(self) -> str:
        for context in reversed(self.contexts):
            if context["continue"] is not None:
                return context["continue"]
        raise RuntimeError("CONTINUE without context (semantic phase should catch this)")

    # ------------------------------------------------------------------
    # Entry point
    # ------------------------------------------------------------------
    def generate(self, program: A.Program) -> list[TACInstr]:
        # Function bodies are emitted as labelled blocks. They must not be
        # executed by falling through from the main program, so we jump over
        # them to the `main` entry label. For programs without functions no
        # jump is emitted (the code stays a single linear block).
        functions = [i for i in program.items if isinstance(i, A.FuncDecl)]
        main_items = [i for i in program.items if not isinstance(i, A.FuncDecl)]

        if functions:
            self.emit("GOTO", result="main")
            for func in functions:
                self.func_decl(func)
            self.emit("LABEL", result="main")

        for item in main_items:
            if isinstance(item, A.VarDecl):
                self.var_decl(item)
            else:
                self.statement(item)
        return self.code

    # ------------------------------------------------------------------
    # Declarations and functions
    # ------------------------------------------------------------------
    def var_decl(self, node: A.VarDecl) -> None:
        if node.initializer is None:
            return

        if isinstance(node.initializer, list):
            for index, expr in enumerate(node.initializer):
                value = self.expr(expr)
                value = self.coerce(value, getattr(expr, "inferred_type", None),
                                    node.data_type)
                self.emit("ARRAY_SET", node.name, str(index), value)
            return

        value = self.expr(node.initializer)
        value = self.coerce(value, getattr(node.initializer, "inferred_type", None),
                            node.data_type)
        self.emit("ASSIGN", value, result=node.name)

    def func_decl(self, node: A.FuncDecl) -> None:
        label = self.func_label_from_types(
            node.name,
            [p.data_type for p in node.params],
            [p.is_array for p in node.params],
        )
        self.emit("LABEL", result=label)
        for param in node.params:
            self.emit("PARAM_DECL", result=param.name)

        previous_return_type = self.current_return_type
        self.current_return_type = node.return_type
        for item in node.body.items:
            if isinstance(item, A.VarDecl):
                self.var_decl(item)
            elif isinstance(item, A.FuncDecl):
                self.func_decl(item)
            else:
                self.statement(item)
        self.current_return_type = previous_return_type

        if node.return_type == "VOID":
            self.emit("RETURN")

    # ------------------------------------------------------------------
    # Expressions
    # ------------------------------------------------------------------
    def expr(self, node) -> str:
        """Return the operand holding node's value."""
        if isinstance(node, A.Literal):
            return format_literal(node)

        if isinstance(node, A.Name):
            return node.name

        if isinstance(node, A.ArrayAccess):
            index = self.expr(node.indices[0])
            temp = self.new_temp()
            self.emit("INDEX_GET", node.base.name, index, temp)
            return temp

        if isinstance(node, A.UnaryOp):
            operand = self.expr(node.operand)
            temp = self.new_temp()
            self.emit(node.op, operand, result=temp)
            return temp

        if isinstance(node, A.BinaryOp):
            left = self.expr(node.left)
            right = self.expr(node.right)
            temp = self.new_temp()
            self.emit(node.op, left, right, temp)
            return temp

        if isinstance(node, A.Call):
            for arg, param in zip(node.args, node.symbol.params):
                value = self.expr(arg)
                value = self.coerce(value, getattr(arg, "inferred_type", None),
                                    param.data_type)
                self.emit("PARAM", value)
            temp = self.new_temp()
            label = self.func_label_from_symbol(node.symbol)
            self.emit("CALL", label, result=temp)
            return temp

        if isinstance(node, A.AssignOp):
            value = self.assignment_value(node)
            self.store_target(node.target, value)
            return value

        raise RuntimeError(f"unsupported expression in TAC: {type(node).__name__}")

    def assignment_value(self, node: A.AssignOp) -> str:
        value = self.expr(node.value)
        if node.op == "ASSIGN":
            return self.coerce(value, getattr(node.value, "inferred_type", None),
                               getattr(node.target, "inferred_type", None))
        target_type = getattr(node.target, "inferred_type", None)
        value = self.coerce(value, getattr(node.value, "inferred_type", None),
                            target_type)
        # For compound assignment we need the current target value.
        if isinstance(node.target, A.Name):
            current = node.target.name
        elif isinstance(node.target, A.ArrayAccess):
            index = self.expr(node.target.indices[0])
            current = self.new_temp()
            self.emit("INDEX_GET", node.target.base.name, index, current)
        else:
            raise RuntimeError("invalid assignment target in TAC")

        temp = self.new_temp()
        self.emit(COMPOUND_BASE[node.op], current, value, temp)
        return temp

    def store_target(self, target, value: str) -> None:
        if isinstance(target, A.Name):
            self.emit("ASSIGN", value, result=target.name)
        elif isinstance(target, A.ArrayAccess):
            index = self.expr(target.indices[0])
            self.emit("ARRAY_SET", target.base.name, index, value)
        else:
            raise RuntimeError("invalid assignment target in TAC")

    # ------------------------------------------------------------------
    # Statements
    # ------------------------------------------------------------------
    def statement(self, node) -> None:
        if isinstance(node, A.ExprStmt):
            self.expr(node.expr)
        elif isinstance(node, A.Block):
            for item in node.items:
                self.statement(item)
        elif isinstance(node, A.IfStmt):
            self.if_stmt(node)
        elif isinstance(node, A.SwitchStmt):
            self.switch_stmt(node)
        elif isinstance(node, A.ForStmt):
            self.for_stmt(node)
        elif isinstance(node, A.WhileStmt):
            self.while_stmt(node)
        elif isinstance(node, A.DoWhileStmt):
            self.do_while_stmt(node)
        elif isinstance(node, A.PrintStmt):
            self.emit("PRINT", self.expr(node.expr))
        elif isinstance(node, A.ReadStmt):
            self.read_stmt(node)
        elif isinstance(node, A.ReturnStmt):
            value = self.expr(node.value) if node.value is not None else None
            if value is not None:
                value = self.coerce(value, getattr(node.value, "inferred_type", None),
                                    self.current_return_type)
            self.emit("RETURN", value)
        elif isinstance(node, A.BreakStmt):
            self.emit("GOTO", result=self.break_label())
        elif isinstance(node, A.ContinueStmt):
            self.emit("GOTO", result=self.continue_label())
        elif isinstance(node, A.EmptyStmt):
            pass
        else:
            raise RuntimeError(f"unsupported statement in TAC: {type(node).__name__}")

    def if_stmt(self, node: A.IfStmt) -> None:
        condition = self.expr(node.condition)
        else_label = self.new_label()
        end_label = self.new_label()
        self.emit("IF_FALSE", condition, result=else_label)

        for item in node.then_block.items:
            self.statement(item)
        self.emit("GOTO", result=end_label)

        self.emit("LABEL", result=else_label)
        if node.else_block is not None:
            for item in node.else_block.items:
                self.statement(item)
        self.emit("LABEL", result=end_label)

    def switch_stmt(self, node: A.SwitchStmt) -> None:
        switch_value = self.expr(node.expr)
        end_label = self.new_label()
        self.push_context(end_label, None)

        for case in node.cases:
            next_label = self.new_label()
            if not case.is_default:
                label_value = format_literal(case.label)
                comparison = self.new_temp()
                self.emit("EQ", switch_value, label_value, comparison)
                self.emit("IF_FALSE", comparison, result=next_label)
            for item in case.body.items:
                self.statement(item)
            self.emit("GOTO", result=end_label)
            self.emit("LABEL", result=next_label)

        self.emit("LABEL", result=end_label)
        self.pop_context()

    def for_stmt(self, node: A.ForStmt) -> None:
        if isinstance(node.init, A.VarDecl):
            self.var_decl(node.init)
        elif node.init is not None:
            self.expr(node.init)

        cond_label = self.new_label()
        update_label = self.new_label()
        end_label = self.new_label()
        self.emit("LABEL", result=cond_label)

        if node.condition is not None:
            condition = self.expr(node.condition)
            self.emit("IF_FALSE", condition, result=end_label)

        self.push_context(end_label, update_label)
        for item in node.body.items:
            self.statement(item)
        self.pop_context()

        self.emit("LABEL", result=update_label)
        if node.update is not None:
            self.expr(node.update)
        self.emit("GOTO", result=cond_label)
        self.emit("LABEL", result=end_label)

    def while_stmt(self, node: A.WhileStmt) -> None:
        cond_label = self.new_label()
        end_label = self.new_label()
        self.emit("LABEL", result=cond_label)
        condition = self.expr(node.condition)
        self.emit("IF_FALSE", condition, result=end_label)

        self.push_context(end_label, cond_label)
        for item in node.body.items:
            self.statement(item)
        self.pop_context()

        self.emit("GOTO", result=cond_label)
        self.emit("LABEL", result=end_label)

    def do_while_stmt(self, node: A.DoWhileStmt) -> None:
        body_label = self.new_label()
        cond_label = self.new_label()
        end_label = self.new_label()
        self.emit("LABEL", result=body_label)

        self.push_context(end_label, cond_label)
        for item in node.body.items:
            self.statement(item)
        self.pop_context()

        self.emit("LABEL", result=cond_label)
        condition = self.expr(node.condition)
        self.emit("IF_FALSE", condition, result=end_label)
        self.emit("GOTO", result=body_label)
        self.emit("LABEL", result=end_label)

    def read_stmt(self, node: A.ReadStmt) -> None:
        if isinstance(node.target, A.Name):
            self.emit("READ", result=node.target.name)
            return
        if isinstance(node.target, A.ArrayAccess):
            index = self.expr(node.target.indices[0])
            temp = self.new_temp()
            self.emit("READ", result=temp)
            self.emit("ARRAY_SET", node.target.base.name, index, temp)
            return
        raise RuntimeError("invalid READ target in TAC")


def generate(program: A.Program, symbols: SymbolTable) -> list[TACInstr]:
    """Convenience function used by main.py and the test runner."""
    return TACGenerator(symbols).generate(program)
