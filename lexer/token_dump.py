"""
Human-readable token formatting used by expected-output files and viva demos.

Format (pipe separated so it is easy to diff):
    TYPE|value_repr|lexeme_repr|line:column|CATEGORY

Example:
    INTLIT|20|'20'|2:13|NUMBER
"""


def format_token(token) -> str:
    return (
        f"{token.type}|{token.value!r}|{token.lexeme!r}|"
        f"{token.line}:{token.column}|{token.category}"
    )


def dump_tokens(tokens) -> str:
    """Return a newline-terminated dump of all tokens."""
    return "".join(format_token(t) + "\n" for t in tokens)
