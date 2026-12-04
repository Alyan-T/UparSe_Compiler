"""
PHASE 3 — RECURSIVE-DESCENT PARSER for UparSe.

Input : list[Token] from Phase 2
Output: Program AST node from parser/ast.py

Technique: one Python method per BNF nonterminal. Each method consumes the
tokens that its production derives and returns the matching AST node.

The grammar is LL(1)-friendly: decisions use only the current token plus at
most one lookahead. See documentation/phase3_parser.md for FIRST/FOLLOW sets,
grammar transformations and the LR-family study demonstrations.
"""

from common import tokens as T
from common.errors import ParserError
from parser.ast import (
    ArrayAccess, AssignOp, BinaryOp, Block, BreakStmt, Call, Case,
    ContinueStmt, DoWhileStmt, EmptyStmt, ExprStmt, ForStmt,
    FuncDecl, IfStmt, Literal, Name, Param, PrintStmt, Program, ReadStmt,
    ReturnStmt, SwitchStmt, UnaryOp, VarDecl, WhileStmt,
)


TYPE_TOKENS = {T.INT, T.FLOAT, T.CHAR, T.STRING, T.BOOL}
ASSIGN_OPS = {T.ASSIGN, T.PLUSEQ, T.MINUSEQ, T.MULEQ, T.DIVEQ, T.MODEQ}
LITERAL_TOKENS = {
    T.INTLIT: "INTLIT",
    T.FLOATLIT: "FLOATLIT",
    T.CHARLIT: "CHARLIT",
    T.STRINGLIT: "STRINGLIT",
    T.TRUE: "TRUE",
    T.FALSE: "FALSE",
}


class Parser:
    """Handwritten LL(1) recursive-descent parser with AST construction."""

    def __init__(self, tokens: list):
        self.tokens = tokens
        self.pos = 0

    # ------------------------------------------------------------------
    # Token primitives
    # ------------------------------------------------------------------
    def current(self):
        return self.tokens[self.pos]

    def check(self, *types) -> bool:
        return self.current().type in types

    def advance(self):
        token = self.current()
        if token.type != T.EOF:
            self.pos += 1
        return token

    def match(self, token_type):
        if self.check(token_type):
            return self.advance()
        return None

    def expect(self, token_type, context: str | None = None):
        token = self.current()
        if token.type != token_type:
            message = context or f"expected {token_type}, found {token.type}"
            raise ParserError(message, line=token.line, column=token.column)
        return self.advance()

    # ------------------------------------------------------------------
    # Program and blocks
    # ------------------------------------------------------------------
    def parse(self) -> Program:
        program = self.program()
        self.expect(T.EOF, "expected end of file")
        return program

    def program(self) -> Program:
        start = self.expect(T.PROGRAM)
        name = self.expect(T.ID)
        self.expect(T.LBRACE)
        items = self.block_items()
        self.expect(T.RBRACE)
        return Program(name.lexeme, items, line=start.line, column=start.column)

    def block_items(self) -> list:
        """Parse <item-list> until RBRACE or EOF."""
        items = []
        while not self.check(T.RBRACE, T.EOF):
            items.append(self.item())
        return items

    def item(self):
        token = self.current()
        if token.type in TYPE_TOKENS:
            return self.var_decl(True)
        if token.type == T.FUNC:
            return self.func_decl()
        return self.statement()

    def block_stmt(self) -> Block:
        start = self.expect(T.LBRACE)
        items = self.block_items()
        self.expect(T.RBRACE)
        return Block(items, line=start.line, column=start.column)

    # ------------------------------------------------------------------
    # Declarations
    # ------------------------------------------------------------------
    def var_decl(self, consume_semi: bool) -> VarDecl:
        start = self.advance()           # type keyword
        name = self.expect(T.ID)
        size = None
        initializer = None

        if self.match(T.LBRACKET):
            size_token = self.expect(T.INTLIT, "array size must be an integer literal")
            size = size_token.value
            self.expect(T.RBRACKET)
            if self.match(T.ASSIGN):
                self.expect(T.LBRACE, "array initializer must use { ... }")
                values = []
                if not self.check(T.RBRACE):
                    values.append(self.expression())
                    while self.match(T.COMMA):
                        values.append(self.expression())
                self.expect(T.RBRACE)
                initializer = values
        elif self.match(T.ASSIGN):
            initializer = self.expression()

        if consume_semi:
            self.expect(T.SEMI, "expected ';' after variable declaration")
        return VarDecl(start.type, name.lexeme, size, initializer,
                       line=start.line, column=start.column)

    def param(self) -> Param:
        start = self.current()
        if not self.check(*TYPE_TOKENS):
            raise ParserError(f"expected parameter type, found {start.type}",
                              start.line, start.column)
        self.advance()
        name = self.expect(T.ID)
        is_array = False
        if self.match(T.LBRACKET):
            self.expect(T.RBRACKET)
            is_array = True
        return Param(start.type, name.lexeme, is_array, line=start.line, column=start.column)

    def func_decl(self) -> FuncDecl:
        start = self.expect(T.FUNC)
        if self.check(*TYPE_TOKENS, T.VOID):
            return_type = self.advance().type
        else:
            token = self.current()
            raise ParserError(f"expected return type or VOID, found {token.type}",
                              token.line, token.column)

        name = self.expect(T.ID)
        self.expect(T.LPAREN)
        params = []
        if not self.check(T.RPAREN):
            params.append(self.param())
            while self.match(T.COMMA):
                params.append(self.param())
        self.expect(T.RPAREN)
        body = self.block_stmt()
        return FuncDecl(return_type, name.lexeme, params, body,
                        line=start.line, column=start.column)

    # ------------------------------------------------------------------
    # Statements
    # ------------------------------------------------------------------
    def statement(self):
        token = self.current()

        if token.type == T.IF:
            return self.if_stmt()
        if token.type == T.SWITCH:
            return self.switch_stmt()
        if token.type == T.FOR:
            return self.for_stmt()
        if token.type == T.WHILE:
            return self.while_stmt()
        if token.type == T.DO:
            return self.do_stmt()
        if token.type == T.PRINT:
            return self.print_stmt()
        if token.type == T.READ:
            return self.read_stmt()
        if token.type == T.RETURN:
            return self.return_stmt()
        if token.type == T.BREAK:
            self.advance()
            self.expect(T.SEMI, "expected ';' after BREAK")
            return BreakStmt(line=token.line, column=token.column)
        if token.type == T.CONTINUE:
            self.advance()
            self.expect(T.SEMI, "expected ';' after CONTINUE")
            return ContinueStmt(line=token.line, column=token.column)
        if token.type == T.LBRACE:
            return self.block_stmt()
        if token.type == T.SEMI:
            self.advance()
            return EmptyStmt(line=token.line, column=token.column)

        return self.expr_stmt()

    def expr_stmt(self) -> ExprStmt:
        token = self.current()
        expr = self.expression()
        self.expect(T.SEMI, "expected ';' after expression")
        return ExprStmt(expr, line=token.line, column=token.column)

    def if_stmt(self) -> IfStmt:
        start = self.expect(T.IF)
        self.expect(T.LPAREN)
        condition = self.expression()
        self.expect(T.RPAREN)
        then_block = self.block_stmt()
        else_block = None
        if self.match(T.ELSE):
            else_block = self.block_stmt()
        return IfStmt(condition, then_block, else_block, line=start.line, column=start.column)

    def switch_stmt(self) -> SwitchStmt:
        start = self.expect(T.SWITCH)
        self.expect(T.LPAREN)
        expr = self.expression()
        self.expect(T.RPAREN)
        self.expect(T.LBRACE)
        cases = []

        while not self.check(T.RBRACE, T.EOF):
            token = self.current()
            if self.match(T.CASE):
                if not self.check(T.INTLIT, T.CHARLIT):
                    bad = self.current()
                    raise ParserError("CASE label must be an integer or character literal",
                                      bad.line, bad.column)
                label = self.literal_from_token(self.advance())
                self.expect(T.COLON)
                body = self.block_stmt()
                cases.append(Case(label, body, line=token.line, column=token.column))
            elif self.match(T.DEFAULT):
                self.expect(T.COLON)
                body = self.block_stmt()
                cases.append(Case(None, body, line=token.line, column=token.column))
            else:
                raise ParserError(f"expected CASE or DEFAULT, found {token.type}",
                                  token.line, token.column)

        self.expect(T.RBRACE)
        return SwitchStmt(expr, cases, line=start.line, column=start.column)

    def for_stmt(self) -> ForStmt:
        start = self.expect(T.FOR)
        self.expect(T.LPAREN)

        init = None
        if self.check(*TYPE_TOKENS):
            init = self.var_decl(False)
        elif not self.check(T.SEMI):
            init = self.expression()
        self.expect(T.SEMI, "expected ';' in FOR header")

        condition = None
        if not self.check(T.SEMI):
            condition = self.expression()
        self.expect(T.SEMI, "expected ';' in FOR header")

        update = None
        if not self.check(T.RPAREN):
            update = self.expression()
        self.expect(T.RPAREN)

        body = self.block_stmt()
        return ForStmt(init, condition, update, body, line=start.line, column=start.column)

    def while_stmt(self) -> WhileStmt:
        start = self.expect(T.WHILE)
        self.expect(T.LPAREN)
        condition = self.expression()
        self.expect(T.RPAREN)
        body = self.block_stmt()
        return WhileStmt(condition, body, line=start.line, column=start.column)

    def do_stmt(self) -> DoWhileStmt:
        start = self.expect(T.DO)
        body = self.block_stmt()
        self.expect(T.WHILE, "expected WHILE after DO block")
        self.expect(T.LPAREN)
        condition = self.expression()
        self.expect(T.RPAREN)
        self.expect(T.SEMI, "expected ';' after DO-WHILE")
        return DoWhileStmt(body, condition, line=start.line, column=start.column)

    def print_stmt(self) -> PrintStmt:
        start = self.expect(T.PRINT)
        self.expect(T.LPAREN)
        expr = self.expression()
        self.expect(T.RPAREN)
        self.expect(T.SEMI, "expected ';' after PRINT")
        return PrintStmt(expr, line=start.line, column=start.column)

    def read_stmt(self) -> ReadStmt:
        start = self.expect(T.READ)
        self.expect(T.LPAREN)
        target = self.expression()
        if not isinstance(target, (Name, ArrayAccess)):
            raise ParserError("READ target must be a variable or array element",
                              target.line, target.column)
        self.expect(T.RPAREN)
        self.expect(T.SEMI, "expected ';' after READ")
        return ReadStmt(target, line=start.line, column=start.column)

    def return_stmt(self) -> ReturnStmt:
        start = self.expect(T.RETURN)
        value = None
        if not self.check(T.SEMI):
            value = self.expression()
        self.expect(T.SEMI, "expected ';' after RETURN")
        return ReturnStmt(value, line=start.line, column=start.column)

    # ------------------------------------------------------------------
    # Expressions — one method per precedence level
    # ------------------------------------------------------------------
    def expression(self):
        return self.assignment()

    def assignment(self):
        left = self.or_expr()
        if self.current().type in ASSIGN_OPS:
            op = self.advance()
            right = self.assignment()      # right-associative
            return AssignOp(op.type, left, right, line=op.line, column=op.column)
        return left

    def _binary(self, subparser, operators):
        """Generic left-associative binary level implemented as a loop."""
        left = subparser()
        while self.current().type in operators:
            op = self.advance()
            right = subparser()
            left = BinaryOp(op.type, left, right, line=op.line, column=op.column)
        return left

    def or_expr(self):
        return self._binary(self.and_expr, {T.OR})

    def and_expr(self):
        return self._binary(self.equality, {T.AND})

    def equality(self):
        return self._binary(self.relational, {T.EQ, T.NE})

    def relational(self):
        return self._binary(self.additive, {T.GT, T.LT, T.GE, T.LE})

    def additive(self):
        return self._binary(self.multiplicative, {T.PLUS, T.MINUS})

    def multiplicative(self):
        return self._binary(self.unary, {T.STAR, T.SLASH, T.PERCENT})

    def unary(self):
        if self.check(T.NOT, T.MINUS, T.PLUS):
            op = self.advance()
            operand = self.unary()         # right-associative
            return UnaryOp(op.type, operand, line=op.line, column=op.column)
        return self.postfix()

    def postfix(self):
        node = self.primary()
        indices = []
        while self.match(T.LBRACKET):
            indices.append(self.expression())
            self.expect(T.RBRACKET)
        if indices:
            return ArrayAccess(node, indices, line=node.line, column=node.column)
        return node

    @staticmethod
    def literal_from_token(token) -> Literal:
        kind = LITERAL_TOKENS[token.type]
        value = True if kind == "TRUE" else False if kind == "FALSE" else token.value
        return Literal(kind, value, line=token.line, column=token.column)

    def primary(self):
        token = self.current()

        if token.type == T.ID:
            self.advance()
            if self.match(T.LPAREN):
                args = []
                if not self.check(T.RPAREN):
                    args.append(self.expression())
                    while self.match(T.COMMA):
                        args.append(self.expression())
                self.expect(T.RPAREN)
                return Call(token.lexeme, args, line=token.line, column=token.column)
            return Name(token.lexeme, line=token.line, column=token.column)

        if token.type in LITERAL_TOKENS:
            self.advance()
            return self.literal_from_token(token)

        if token.type == T.LPAREN:
            self.advance()
            node = self.expression()
            self.expect(T.RPAREN)
            return node

        raise ParserError(f"unexpected token {token.type} in expression",
                          token.line, token.column)


def parse(tokens: list) -> Program:
    """Convenience function used by main.py and the test runner."""
    return Parser(tokens).parse()
