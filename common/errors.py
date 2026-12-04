"""
Shared error type used by every compiler phase.

Initial Phase 2 version written by Member 1 so the lexer can raise errors.
Member 2 reviews and extends this file in Phase 4. Nobody else edits it.
"""


class CompilerError(Exception):
    """Base class for all compiler errors.

    phase   : "LEXER", "PARSER", "SEMANTIC", "TAC", "CODEGEN" or "VM"
    message : short human-readable explanation
    line    : 1-based source line (or 0 if unknown)
    column  : 1-based source column (or 0 if unknown)
    """

    def __init__(self, phase: str, message: str, line: int = 0, column: int = 0):
        super().__init__(message)
        self.phase = phase
        self.message = message
        self.line = line
        self.column = column

    def __str__(self) -> str:
        return f"[{self.phase}] {self.line}:{self.column}: {self.message}"


class LexerError(CompilerError):
    """Lexical error: an invalid character or an unterminated literal."""

    def __init__(self, message: str, line: int, column: int):
        super().__init__("LEXER", message, line, column)


class ParserError(CompilerError):
    """Syntax error: token sequence does not match the UparSe BNF."""

    def __init__(self, message: str, line: int, column: int):
        super().__init__("PARSER", message, line, column)


class SemanticError(CompilerError):
    """Static-semantic error: declaration, scope, type or signature problem."""

    def __init__(self, message: str, line: int, column: int):
        super().__init__("SEMANTIC", message, line, column)
