"""
Reserved word and operator tables derived from language/specification.md.

Owner: Member 1. The lexer imports these tables; no scanning logic is here.
"""

from common import tokens as T


# Preferred language words. These are deliberately mapped to the same
# internal token types so the parser and later compiler phases stay stable.
# The older spellings remain accepted for backward compatibility.
KEYWORDS = {
    # Program and functions
    "START": T.PROGRAM, "FUNCTION": T.FUNC, "GIVEBACK": T.RETURN,
    "VOID": T.VOID,

    # Data types
    "INTEGER": T.INT, "DECIMAL": T.FLOAT, "CHARACTER": T.CHAR,
    "TEXT": T.STRING, "BOOLEAN": T.BOOL,

    # Boolean values and decisions
    "TRUE": T.TRUE, "FALSE": T.FALSE,
    "WHEN": T.IF, "OTHERWISE": T.ELSE,
    "SWITCH": T.SWITCH, "CASE": T.CASE, "DEFAULT": T.DEFAULT,

    # Repetition and flow control
    "FOR": T.FOR, "WHILE": T.WHILE, "DO": T.DO,
    "BREAK": T.BREAK, "CONTINUE": T.CONTINUE,

    # Input and output
    "SHOW": T.PRINT, "INPUT": T.READ,

    # Logical operators
    "AND": T.AND, "OR": T.OR, "NOT": T.NOT,

    # Legacy spellings (still recognized)
    "PROGRAM": T.PROGRAM, "FUNC": T.FUNC, "RETURN": T.RETURN,
    "INT": T.INT, "FLOAT": T.FLOAT, "CHAR": T.CHAR,
    "STRING": T.STRING, "BOOL": T.BOOL,
    "IF": T.IF, "ELSE": T.ELSE, "PRINT": T.PRINT, "READ": T.READ,
}

# Longest operators MUST be tried before shorter ones (maximal munch).
# For example ">=" must win over ">", and "+=" must win over "+".
OPERATOR_TOKENS = {
    "+": T.PLUS, "-": T.MINUS, "*": T.STAR, "/": T.SLASH, "%": T.PERCENT,
    "=": T.ASSIGN, "+=": T.PLUSEQ, "-=": T.MINUSEQ, "*=": T.MULEQ,
    "/=": T.DIVEQ, "%=": T.MODEQ,
    "==": T.EQ, "!=": T.NE, ">": T.GT, "<": T.LT, ">=": T.GE, "<=": T.LE,
}

DELIMITER_TOKENS = {
    "{": T.LBRACE, "}": T.RBRACE,
    "(": T.LPAREN, ")": T.RPAREN,
    "[": T.LBRACKET, "]": T.RBRACKET,
    ";": T.SEMI, ",": T.COMMA, ":": T.COLON,
}

OPERATORS_BY_LENGTH = sorted(OPERATOR_TOKENS.keys(), key=len, reverse=True)

# Escape sequences accepted inside CHARLIT and STRINGLIT.
ESCAPES = {
    "n": "\n",
    "t": "\t",
    "\\": "\\",
    "'": "'",
    '"': '"',
}
