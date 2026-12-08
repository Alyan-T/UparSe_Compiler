from common import tokens as T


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

    # Legacy spellings
    "PROGRAM": T.PROGRAM, "FUNC": T.FUNC, "RETURN": T.RETURN,
    "INT": T.INT, "FLOAT": T.FLOAT, "CHAR": T.CHAR,
    "STRING": T.STRING, "BOOL": T.BOOL,
    "IF": T.IF, "ELSE": T.ELSE, "PRINT": T.PRINT, "READ": T.READ,
}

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

ESCAPES = {
    "n": "\n",
    "t": "\t",
    "\\": "\\",
    "'": "'",
    '"': '"',
}
