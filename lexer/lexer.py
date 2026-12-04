"""
PHASE 2 — LEXICAL ANALYSER for UparSe.

Purpose in simple words:
    Read the .upr source file character by character and group characters into
    tokens (keywords, identifiers, numbers, strings, operators, delimiters).

Input : source code as one Python str
Output: list[Token], ending with an EOF token

Implemented by the group with guidance. Every method is documented so it can
be explained line by line in the viva.
"""

from common.errors import LexerError
from common.tokens import EOF, Token
from language.keywords import (
    DELIMITER_TOKENS,
    ESCAPES,
    KEYWORDS,
    OPERATORS_BY_LENGTH,
    OPERATOR_TOKENS,
)
from lexer.source_buffer import SourceBuffer


class Lexer:
    """Handwritten scanner using maximal-munch and a buffered input window."""

    def __init__(self, source: str):
        self.buffer = SourceBuffer(source)
        self.tokens: list[Token] = []

    # ------------------------------------------------------------------
    # Main driver
    # ------------------------------------------------------------------
    def tokenize(self) -> list[Token]:
        """Scan the whole source and return the complete token list."""
        while not self.buffer.eof():
            self._skip_whitespace()

            if self.buffer.eof():
                break

            # Comments are ignored (no token produced).
            if self._skip_comment():
                continue

            self._scan_token()

        line, column = self.buffer.position()
        self.tokens.append(Token(EOF, "", "", line, column))
        return self.tokens

    # ------------------------------------------------------------------
    # Small helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _is_letter(ch: str) -> bool:
        """Letters and underscore can start / continue an identifier."""
        return ch.isalpha() or ch == "_"

    @staticmethod
    def _is_digit(ch: str) -> bool:
        return ch.isdigit()

    def _match(self, expected: str) -> bool:
        """Consume expected text if it is next in input; return success.

        Uses peek(), so nothing is consumed unless the WHOLE string matches.
        This is what makes longest-operator matching safe.
        """
        for i, ch in enumerate(expected):
            if self.buffer.peek(i) != ch:
                return False
        for _ in expected:
            self.buffer.advance()
        return True

    def _add_token(self, token_type: str, value, lexeme: str,
                   line: int, column: int) -> None:
        """Create one Token and append it to the output list."""
        self.tokens.append(Token(token_type, lexeme, value, line, column))

    def _error(self, message: str, line: int, column: int) -> None:
        """Stop immediately with a positioned lexical error."""
        raise LexerError(message, line, column)

    def _skip_whitespace(self) -> None:
        """Consume spaces, tabs, carriage returns and newlines."""
        while self.buffer.peek() in (" ", "\t", "\r", "\n"):
            self.buffer.advance()

    # ------------------------------------------------------------------
    # Token scanning
    # ------------------------------------------------------------------
    def _scan_token(self) -> None:
        """Dispatch one token based on the current character."""
        line, column = self.buffer.position()
        ch = self.buffer.peek()
        eof = SourceBuffer.EOF_CHAR

        if self._is_letter(ch):
            self._scan_identifier_or_keyword(line, column)
            return

        if self._is_digit(ch):
            self._scan_number(line, column)
            return

        if ch == '"':
            self._scan_string(line, column)
            return

        if ch == "'":
            self._scan_char(line, column)
            return

        # Longest operators first: ">=" before ">", "+=" before "+", etc.
        for text in OPERATORS_BY_LENGTH:
            if self._match(text):
                token_type = OPERATOR_TOKENS[text]
                self._add_token(token_type, text, text, line, column)
                return

        if ch in DELIMITER_TOKENS:
            self.buffer.advance()
            token_type = DELIMITER_TOKENS[ch]
            self._add_token(token_type, ch, ch, line, column)
            return

        if ch != eof:
            self._error(f"unexpected character '{ch}'", line, column)

    def _scan_identifier_or_keyword(self, line: int, column: int) -> None:
        """Scan [A-Za-z_][A-Za-z0-9_]* then classify as keyword or ID."""
        text = ""
        while self._is_letter(self.buffer.peek()) or self._is_digit(self.buffer.peek()):
            text += self.buffer.advance()

        token_type = KEYWORDS.get(text, "ID")
        self._add_token(token_type, text, text, line, column)

    def _scan_number(self, line: int, column: int) -> None:
        """Scan INTLIT or FLOATLIT using maximal munch."""
        text = ""
        while self._is_digit(self.buffer.peek()):
            text += self.buffer.advance()

        if self.buffer.peek() == ".":
            dot_line, dot_column = self.buffer.position()
            text += self.buffer.advance()

            if not self._is_digit(self.buffer.peek()):
                # "3." is not a valid UparSe float. Report at the dot.
                self._error("unexpected character '.'", dot_line, dot_column)

            while self._is_digit(self.buffer.peek()):
                text += self.buffer.advance()

            self._add_token("FLOATLIT", float(text), text, line, column)
            return

        self._add_token("INTLIT", int(text), text, line, column)

    def _scan_string(self, line: int, column: int) -> None:
        """Scan a double-quoted STRINGLIT and decode escape sequences."""
        raw = self.buffer.advance()  # opening quote
        decoded = ""
        eof = SourceBuffer.EOF_CHAR

        while True:
            ch = self.buffer.peek()

            if ch == eof or ch == "\n":
                self._error("unterminated string literal", line, column)

            if ch == '"':
                raw += self.buffer.advance()
                break

            if ch == "\\":
                escape_line, escape_column = self.buffer.position()
                raw += self.buffer.advance()  # backslash
                nxt = self.buffer.peek()

                if nxt == eof or nxt == "\n":
                    self._error("unterminated string literal", line, column)

                if nxt not in ESCAPES:
                    self._error(f"unknown escape '\\{nxt}'", escape_line, escape_column)

                raw += self.buffer.advance()
                decoded += ESCAPES[nxt]
                continue

            raw += self.buffer.advance()
            decoded += ch

        self._add_token("STRINGLIT", decoded, raw, line, column)

    def _scan_char(self, line: int, column: int) -> None:
        """Scan a single-quoted CHARLIT."""
        raw = self.buffer.advance()  # opening quote
        eof = SourceBuffer.EOF_CHAR

        if self.buffer.peek() in (eof, "\n"):
            self._error("unterminated character literal", line, column)

        if self.buffer.peek() == "\\":
            raw += self.buffer.advance()
            nxt = self.buffer.peek()
            if nxt in (eof, "\n"):
                self._error("unterminated character literal", line, column)
            if nxt not in ESCAPES:
                self._error(f"unknown escape '\\{nxt}'", line, column)
            decoded = ESCAPES[nxt]
            raw += self.buffer.advance()
        else:
            decoded = self.buffer.peek()
            raw += self.buffer.advance()

        if self.buffer.peek() != "'":
            self._error("unterminated character literal", line, column)

        raw += self.buffer.advance()  # closing quote
        self._add_token("CHARLIT", decoded, raw, line, column)

    def _skip_comment(self) -> bool:
        """Skip // or /* */ comments. Return True only if one was consumed."""
        if self.buffer.peek(0) != "/" or self.buffer.peek(1) not in ("/", "*"):
            return False

        start_line, start_column = self.buffer.position()
        kind = self.buffer.peek(1)
        self.buffer.advance()  # '/'
        self.buffer.advance()  # '/' or '*'

        if kind == "/":
            # Line comment: stop before newline; _skip_whitespace eats it.
            while self.buffer.peek() not in (SourceBuffer.EOF_CHAR, "\n"):
                self.buffer.advance()
            return True

        # Block comment: look for the closing '*/'.
        while True:
            if self.buffer.eof():
                self._error("unterminated block comment", start_line, start_column)
            if self.buffer.peek(0) == "*" and self.buffer.peek(1) == "/":
                self.buffer.advance()
                self.buffer.advance()
                return True
            self.buffer.advance()


def tokenize(source: str) -> list[Token]:
    """Convenience function used by main.py and the test runner."""
    return Lexer(source).tokenize()
