"""
Shared Token definition for all seven phases.

Owner: Member 1 (other phases only import this file).
Token.type is ALWAYS exactly one of the BNF terminal names in language/grammar.txt.
Token.category is a broad class used in documentation and error messages.
"""

from dataclasses import dataclass
from typing import Any


# ---------------------------------------------------------------------------
# Keyword token types (grammar terminals)
# ---------------------------------------------------------------------------
PROGRAM = "PROGRAM"
FUNC = "FUNC"
RETURN = "RETURN"
VOID = "VOID"
INT = "INT"
FLOAT = "FLOAT"
CHAR = "CHAR"
STRING = "STRING"
BOOL = "BOOL"
TRUE = "TRUE"
FALSE = "FALSE"
IF = "IF"
ELSE = "ELSE"
SWITCH = "SWITCH"
CASE = "CASE"
DEFAULT = "DEFAULT"
FOR = "FOR"
WHILE = "WHILE"
DO = "DO"
BREAK = "BREAK"
CONTINUE = "CONTINUE"
PRINT = "PRINT"
READ = "READ"
AND = "AND"
OR = "OR"
NOT = "NOT"

# ---------------------------------------------------------------------------
# Identifiers and literals
# ---------------------------------------------------------------------------
ID = "ID"
INTLIT = "INTLIT"
FLOATLIT = "FLOATLIT"
CHARLIT = "CHARLIT"
STRINGLIT = "STRINGLIT"

# ---------------------------------------------------------------------------
# Delimiters
# ---------------------------------------------------------------------------
LBRACE = "LBRACE"
RBRACE = "RBRACE"
LPAREN = "LPAREN"
RPAREN = "RPAREN"
LBRACKET = "LBRACKET"
RBRACKET = "RBRACKET"
SEMI = "SEMI"
COMMA = "COMMA"
COLON = "COLON"

# ---------------------------------------------------------------------------
# Operators
# ---------------------------------------------------------------------------
PLUS = "PLUS"
MINUS = "MINUS"
STAR = "STAR"
SLASH = "SLASH"
PERCENT = "PERCENT"
ASSIGN = "ASSIGN"
PLUSEQ = "PLUSEQ"
MINUSEQ = "MINUSEQ"
MULEQ = "MULEQ"
DIVEQ = "DIVEQ"
MODEQ = "MODEQ"
EQ = "EQ"
NE = "NE"
LT = "LT"
LE = "LE"
GT = "GT"
GE = "GE"

# ---------------------------------------------------------------------------
# End of input
# ---------------------------------------------------------------------------
EOF = "EOF"


KEYWORD_TYPES = frozenset({
    PROGRAM, FUNC, RETURN, VOID, INT, FLOAT, CHAR, STRING, BOOL,
    TRUE, FALSE, IF, ELSE, SWITCH, CASE, DEFAULT, FOR, WHILE, DO,
    BREAK, CONTINUE, PRINT, READ, AND, OR, NOT,
})

IDENTIFIER_TYPES = frozenset({ID})
NUMBER_TYPES = frozenset({INTLIT, FLOATLIT})
CHAR_TYPES = frozenset({CHARLIT})
STRING_TYPES = frozenset({STRINGLIT})
DELIMITER_TYPES = frozenset({
    LBRACE, RBRACE, LPAREN, RPAREN, LBRACKET, RBRACKET, SEMI, COMMA, COLON,
})
OPERATOR_TYPES = frozenset({
    PLUS, MINUS, STAR, SLASH, PERCENT, ASSIGN, PLUSEQ, MINUSEQ, MULEQ,
    DIVEQ, MODEQ, EQ, NE, LT, LE, GT, GE,
})


def category_of(token_type: str) -> str:
    """Map a specific token type to its broad category."""
    if token_type in KEYWORD_TYPES:
        return "KEYWORD"
    if token_type in IDENTIFIER_TYPES:
        return "IDENTIFIER"
    if token_type in NUMBER_TYPES:
        return "NUMBER"
    if token_type in CHAR_TYPES:
        return "CHAR"
    if token_type in STRING_TYPES:
        return "STRING"
    if token_type in DELIMITER_TYPES:
        return "DELIMITER"
    if token_type in OPERATOR_TYPES:
        return "OPERATOR"
    if token_type == EOF:
        return "EOF"
    return "UNKNOWN"


@dataclass(frozen=True)
class Token:
    """One lexical unit.

    type   : BNF terminal name, e.g. "INT", "ID", "INTLIT", "SEMI"
    value  : Python int / float / str for literals; lexeme text otherwise
    lexeme : exact substring from the source file
    line   : 1-based line number of the first character
    column : 1-based column number of the first character
    """

    type: str
    lexeme: str
    value: Any
    line: int
    column: int

    @property
    def category(self) -> str:
        return category_of(self.type)

    def __str__(self) -> str:
        return f"{self.type}({self.value!r})@{self.line}:{self.column}"
