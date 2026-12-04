"""
PHASE 4 — SYNTAX-DIRECTED TRANSLATION AND SEMANTIC ANALYSIS.

Input : Program AST from Phase 3
Output: annotated AST (each expression node gets .inferred_type) + SymbolTable

Implemented checks:
  * symbol declaration, scope nesting, redeclaration, undeclared use
  * strict type checking with the single INT -> FLOAT widening rule
  * array element type, index type, one-dimensional restriction
  * function argument count/type validation (with overload resolution)
  * return type validation, VOID handling
  * condition types, switch label types, break/continue placement

The attribute rules used here are documented in documentation/phase4_semantic.md.
"""

from common.errors import SemanticError
from parser import ast as A
from semantic.symbol_table import ParamInfo, Symbol, SymbolTable


TYPE_KEYWORDS = {"INT", "FLOAT", "CHAR", "STRING", "BOOL", "VOID"}
NUMERIC_TYPES = {"INT", "FLOAT"}
ARITHMETIC_OPS = {"PLUS", "MINUS", "STAR", "SLASH", "PERCENT"}
RELATIONAL_OPS = {"GT", "LT", "GE", "LE"}
EQUALITY_OPS = {"EQ", "NE"}
LOGICAL_OPS = {"AND", "OR"}
ASSIGN_OPS = {"ASSIGN", "PLUSEQ", "MINUSEQ", "MULEQ", "DIVEQ", "MODEQ"}


class SemanticAnalyzer:
    """Two-pass static-semantic analyser with lexical scopes."""

    def __init__(self):
        self.table = SymbolTable()
        self.loop_depth = 0
        self.switch_depth = 0
        self.current_return_type: str | None = None
        self.return_seen = False

    # ------------------------------------------------------------------
    # Entry point
    # ------------------------------------------------------------------
    def analyze(self, program: A.Program) -> tuple[A.Program, SymbolTable]:
        self._collect_functions(program.items)
        self._analyze_items(program.items, new_scope=False)
        return program, self.table

    # ------------------------------------------------------------------
    # Pass 1: function signatures (allows calls to later declarations)
    # ------------------------------------------------------------------
    def _collect_functions(self, items: list) -> None:
        for item in items:
            if not isinstance(item, A.FuncDecl):
                continue
            if self.table.current.level != 0:
                raise SemanticError("nested function declarations are not supported",
                                    item.line, item.column)

            params = [ParamInfo(p.data_type, p.is_array) for p in item.params]
            symbol = Symbol(
                name=item.name, kind="func", data_type=item.return_type,
                line=item.line, column=item.column,
                params=params, return_type=item.return_type,
            )

            for existing in self.table.functions.get(item.name, []):
                if [str(p) for p in existing.params] == [str(p) for p in params]:
                    signature = f"{item.name}({', '.join(str(p) for p in params)})"
                    raise SemanticError(f"function '{signature}' already declared",
                                        item.line, item.column)

            self.table.declare_function(symbol)

    # ------------------------------------------------------------------
    # Item / statement walking
    # ------------------------------------------------------------------
    def _analyze_items(self, items: list, new_scope: bool) -> None:
        if new_scope:
            self.table.enter_scope("block")
        for item in items:
            if isinstance(item, A.VarDecl):
                self._var_decl(item)
            elif isinstance(item, A.FuncDecl):
                self._func_decl(item)
            else:
                self._statement(item)
        if new_scope:
            self.table.exit_scope()

    def _var_decl(self, node: A.VarDecl) -> None:
        if node.data_type not in TYPE_KEYWORDS - {"VOID"}:
            raise SemanticError(f"unknown type '{node.data_type}'", node.line, node.column)

        if self.table.lookup_local(node.name) is not None:
            raise SemanticError(f"'{node.name}' is already declared in this scope",
                                node.line, node.column)
        if self.table.current.level == 0 and node.name in self.table.functions:
            raise SemanticError(f"'{node.name}' is already declared as a function",
                                node.line, node.column)

        if node.size is not None:
            if node.size <= 0:
                raise SemanticError("array size must be positive", node.line, node.column)
            if isinstance(node.initializer, list) and len(node.initializer) > node.size:
                raise SemanticError(
                    f"array initializer has {len(node.initializer)} values but size is {node.size}",
                    node.line, node.column,
                )

        if isinstance(node.initializer, list):
            for expr in node.initializer:
                actual = self._expr(expr)
                if not self.table.accepts(actual, node.data_type):
                    raise SemanticError(
                        f"cannot assign {actual} to {node.data_type} array element",
                        expr.line, expr.column,
                    )
        elif node.initializer is not None:
            actual = self._expr(node.initializer)
            if not self.table.accepts(actual, node.data_type):
                raise SemanticError(
                    f"cannot assign {actual} to {node.data_type} variable '{node.name}'",
                    node.initializer.line, node.initializer.column,
                )

        symbol = Symbol(
            name=node.name,
            kind="array" if node.size is not None else "var",
            data_type=node.data_type,
            line=node.line, column=node.column,
            size=node.size,
            is_array=node.size is not None,
        )
        self.table.declare(symbol)
        node.inferred_type = node.data_type
        node.symbol = symbol

    def _func_decl(self, node: A.FuncDecl) -> None:
        if self.table.current.level != 0:
            raise SemanticError("nested function declarations are not supported",
                                node.line, node.column)

        symbol = next(s for s in self.table.functions[node.name]
                      if len(s.params) == len(node.params)
                      and all(p.data_type == q.data_type and p.is_array == q.is_array
                              for p, q in zip(s.params, node.params)))

        previous_return = self.current_return_type
        previous_seen = self.return_seen
        self.current_return_type = node.return_type
        self.return_seen = False

        self.table.enter_scope(node.name)
        for param in node.params:
            if self.table.lookup_local(param.name) is not None:
                raise SemanticError(f"duplicate parameter '{param.name}'",
                                    param.line, param.column)
            p_symbol = Symbol(
                name=param.name, kind="param", data_type=param.data_type,
                line=param.line, column=param.column,
                is_array=param.is_array,
            )
            self.table.declare(p_symbol)
            param.symbol = p_symbol

        self._analyze_items(node.body.items, new_scope=False)

        if node.return_type != "VOID" and not self.return_seen:
            raise SemanticError(
                f"non-void function '{node.name}' has no RETURN statement",
                node.line, node.column,
            )

        node.symbol = symbol
        self.table.exit_scope()
        self.current_return_type = previous_return
        self.return_seen = previous_seen

    def _statement(self, node) -> None:
        if isinstance(node, A.ExprStmt):
            self._expr(node.expr)
        elif isinstance(node, A.Block):
            self._analyze_items(node.items, new_scope=True)
        elif isinstance(node, A.IfStmt):
            self._require_bool(node.condition, "IF condition")
            self._analyze_items(node.then_block.items, new_scope=True)
            if node.else_block is not None:
                self._analyze_items(node.else_block.items, new_scope=True)
        elif isinstance(node, A.SwitchStmt):
            self._switch_stmt(node)
        elif isinstance(node, A.ForStmt):
            self._for_stmt(node)
        elif isinstance(node, A.WhileStmt):
            self._require_bool(node.condition, "WHILE condition")
            self.loop_depth += 1
            self._analyze_items(node.body.items, new_scope=True)
            self.loop_depth -= 1
        elif isinstance(node, A.DoWhileStmt):
            self.loop_depth += 1
            self._analyze_items(node.body.items, new_scope=True)
            self.loop_depth -= 1
            self._require_bool(node.condition, "DO-WHILE condition")
        elif isinstance(node, A.PrintStmt):
            actual = self._expr(node.expr)
            if actual == "VOID":
                raise SemanticError("cannot PRINT a VOID value", node.line, node.column)
        elif isinstance(node, A.ReadStmt):
            actual = self._expr(node.target)
            if actual == "VOID":
                raise SemanticError("cannot READ into a VOID value", node.line, node.column)
        elif isinstance(node, A.ReturnStmt):
            self._return_stmt(node)
        elif isinstance(node, A.BreakStmt):
            if self.loop_depth == 0 and self.switch_depth == 0:
                raise SemanticError("BREAK outside loop or SWITCH", node.line, node.column)
        elif isinstance(node, A.ContinueStmt):
            if self.loop_depth == 0:
                raise SemanticError("CONTINUE outside loop", node.line, node.column)
        elif isinstance(node, A.EmptyStmt):
            pass
        else:
            raise SemanticError(f"unsupported statement {type(node).__name__}",
                                node.line, node.column)

    def _switch_stmt(self, node: A.SwitchStmt) -> None:
        expr_type = self._expr(node.expr)
        if expr_type not in ("INT", "CHAR"):
            raise SemanticError(f"SWITCH expression must be INT or CHAR, found {expr_type}",
                                node.expr.line, node.expr.column)

        seen = set()
        defaults = 0
        self.switch_depth += 1
        for case in node.cases:
            if case.is_default:
                defaults += 1
                if defaults > 1:
                    raise SemanticError("duplicate DEFAULT in SWITCH", case.line, case.column)
            else:
                label_type = self._literal_type(case.label)
                if label_type != expr_type:
                    raise SemanticError(
                        f"CASE label type {label_type} does not match SWITCH type {expr_type}",
                        case.label.line, case.label.column,
                    )
                if case.label.value in seen:
                    raise SemanticError(f"duplicate CASE label {case.label.value!r}",
                                        case.label.line, case.label.column)
                seen.add(case.label.value)
            self._analyze_items(case.body.items, new_scope=True)
        self.switch_depth -= 1

    def _for_stmt(self, node: A.ForStmt) -> None:
        self.table.enter_scope("for")
        if isinstance(node.init, A.VarDecl):
            self._var_decl(node.init)
        elif node.init is not None:
            self._expr(node.init)
        if node.condition is not None:
            self._require_bool(node.condition, "FOR condition")
        if node.update is not None:
            self._expr(node.update)

        self.loop_depth += 1
        self._analyze_items(node.body.items, new_scope=True)
        self.loop_depth -= 1
        self.table.exit_scope()

    def _return_stmt(self, node: A.ReturnStmt) -> None:
        if self.current_return_type is None:
            raise SemanticError("RETURN outside function", node.line, node.column)

        if self.current_return_type == "VOID":
            if node.value is not None:
                raise SemanticError("VOID function cannot return a value",
                                    node.line, node.column)
        else:
            if node.value is None:
                raise SemanticError(
                    f"non-void function must return {self.current_return_type}",
                    node.line, node.column,
                )
            actual = self._expr(node.value)
            if not self.table.accepts(actual, self.current_return_type):
                raise SemanticError(
                    f"return type mismatch: expected {self.current_return_type}, found {actual}",
                    node.value.line, node.value.column,
                )
        self.return_seen = True

    # ------------------------------------------------------------------
    # Expression attribute evaluation (SDD rules)
    # ------------------------------------------------------------------
    def _expr(self, node) -> str:
        result = self._eval_expr(node)
        node.inferred_type = result
        return result

    def _eval_expr(self, node) -> str:
        if isinstance(node, A.Literal):
            return self._literal_type(node)

        if isinstance(node, A.Name):
            symbol = self.table.lookup(node.name)
            if symbol is None:
                raise SemanticError(f"'{node.name}' is not declared in this scope",
                                    node.line, node.column)
            if symbol.kind == "func":
                raise SemanticError(f"function '{node.name}' cannot be used as a value",
                                    node.line, node.column)
            node.symbol = symbol
            return symbol.data_type

        if isinstance(node, A.ArrayAccess):
            if not isinstance(node.base, A.Name):
                raise SemanticError("array index requires an array name",
                                    node.line, node.column)
            symbol = self.table.lookup(node.base.name)
            if symbol is None:
                raise SemanticError(f"'{node.base.name}' is not declared in this scope",
                                    node.line, node.column)
            if not (symbol.kind == "array" or (symbol.kind == "param" and symbol.is_array)):
                raise SemanticError(f"'{node.base.name}' is not an array",
                                    node.line, node.column)
            if len(node.indices) != 1:
                raise SemanticError("only one-dimensional arrays are supported",
                                    node.line, node.column)
            index_type = self._expr(node.indices[0])
            if index_type != "INT":
                raise SemanticError(f"array index must be INT, found {index_type}",
                                    node.indices[0].line, node.indices[0].column)
            node.base.symbol = symbol
            return symbol.data_type

        if isinstance(node, A.Call):
            arg_types = [self._expr(arg) for arg in node.args]
            symbol = self.table.resolve_function(node.name, arg_types)
            if symbol is None:
                signature = f"{node.name}({', '.join(arg_types)})"
                raise SemanticError(f"no matching function for call '{signature}'",
                                    node.line, node.column)
            node.symbol = symbol
            return symbol.return_type

        if isinstance(node, A.UnaryOp):
            operand_type = self._expr(node.operand)
            if node.op == "NOT":
                if operand_type != "BOOL":
                    raise SemanticError(f"NOT requires BOOL, found {operand_type}",
                                        node.line, node.column)
                return "BOOL"
            if operand_type not in NUMERIC_TYPES:
                raise SemanticError(f"unary {node.op} requires a numeric operand, found {operand_type}",
                                    node.line, node.column)
            return operand_type

        if isinstance(node, A.BinaryOp):
            return self._binary_op(node)

        if isinstance(node, A.AssignOp):
            return self._assign_op(node)

        raise SemanticError(f"unsupported expression {type(node).__name__}",
                            node.line, node.column)

    def _binary_op(self, node: A.BinaryOp) -> str:
        left_type = self._expr(node.left)
        right_type = self._expr(node.right)

        if node.op in ARITHMETIC_OPS:
            if left_type not in NUMERIC_TYPES or right_type not in NUMERIC_TYPES:
                raise SemanticError(
                    f"operator {self._op_text(node.op)} requires numeric operands, "
                    f"found {left_type} and {right_type}",
                    node.line, node.column,
                )
            return "FLOAT" if "FLOAT" in (left_type, right_type) else "INT"

        if node.op in RELATIONAL_OPS:
            if left_type not in NUMERIC_TYPES or right_type not in NUMERIC_TYPES:
                raise SemanticError(
                    f"relational operator requires numeric operands, found {left_type} and {right_type}",
                    node.line, node.column,
                )
            return "BOOL"

        if node.op in EQUALITY_OPS:
            numeric = left_type in NUMERIC_TYPES and right_type in NUMERIC_TYPES
            same_non_numeric = left_type == right_type and left_type not in NUMERIC_TYPES
            if not (numeric or same_non_numeric):
                raise SemanticError(
                    f"incompatible types for equality: {left_type} and {right_type}",
                    node.line, node.column,
                )
            return "BOOL"

        if node.op in LOGICAL_OPS:
            if left_type != "BOOL" or right_type != "BOOL":
                raise SemanticError(
                    f"{node.op} requires BOOL operands, found {left_type} and {right_type}",
                    node.line, node.column,
                )
            return "BOOL"

        raise SemanticError(f"unknown binary operator {node.op}", node.line, node.column)

    def _assign_op(self, node: A.AssignOp) -> str:
        if not isinstance(node.target, (A.Name, A.ArrayAccess)):
            raise SemanticError("invalid assignment target", node.line, node.column)

        target_type = self._expr(node.target)
        value_type = self._expr(node.value)

        if node.op != "ASSIGN":
            if target_type not in NUMERIC_TYPES or value_type not in NUMERIC_TYPES:
                raise SemanticError(
                    f"compound assignment requires numeric operands, found {target_type} and {value_type}",
                    node.line, node.column,
                )

        if not self.table.accepts(value_type, target_type):
            raise SemanticError(
                f"cannot assign {value_type} to {target_type}",
                node.line, node.column,
            )
        return target_type

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _literal_type(node: A.Literal) -> str:
        if node.kind == "INTLIT":
            return "INT"
        if node.kind == "FLOATLIT":
            return "FLOAT"
        if node.kind == "CHARLIT":
            return "CHAR"
        if node.kind == "STRINGLIT":
            return "STRING"
        if node.kind in ("TRUE", "FALSE"):
            return "BOOL"
        raise SemanticError(f"unknown literal kind {node.kind}", node.line, node.column)

    @staticmethod
    def _op_text(op: str) -> str:
        return {
            "PLUS": "+", "MINUS": "-", "STAR": "*", "SLASH": "/", "PERCENT": "%",
        }.get(op, op)

    def _require_bool(self, node, context: str) -> None:
        actual = self._expr(node)
        if actual != "BOOL":
            raise SemanticError(f"{context} must be BOOL, found {actual}",
                                node.line, node.column)


def analyze(program: A.Program) -> tuple[A.Program, SymbolTable]:
    """Convenience function used by main.py and the test runner."""
    return SemanticAnalyzer().analyze(program)
