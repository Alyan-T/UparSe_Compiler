"""
Input buffering for the scanner.

Owner: Member 1.

Why a buffer instead of source[pos]?
  * It demonstrates the "input buffering" requirement in a visible way.
  * peek() can look ahead 1-2 characters without consuming them, which is
    needed for operators like ">=" and for comments "//" and "/*".
  * Line and column are updated in one place, so every token gets correct
    position information.

The buffer is a small sliding window of 64 characters over the source string.
"""


class SourceBuffer:
    """A sliding window over the source text with line/column tracking."""

    BUFFER_SIZE = 64
    EOF_CHAR = "\0"  # sentinel; UparSe source files never contain NUL

    def __init__(self, source: str):
        self.source = source
        self.pos = 0          # absolute index of next character
        self.line = 1
        self.column = 1
        self._buffer = ""
        self._buffer_start = 0
        self._fill_buffer()

    def _fill_buffer(self) -> None:
        """Reload the window starting at the current absolute position."""
        self._buffer_start = self.pos
        self._buffer = self.source[self.pos:self.pos + self.BUFFER_SIZE]

    def peek(self, offset: int = 0) -> str:
        """Return the character at pos+offset without consuming it.

        Returns EOF_CHAR when past the end of the file.
        """
        index = self.pos - self._buffer_start + offset
        if index < 0 or index >= len(self._buffer):
            self._fill_buffer()
            index = self.pos - self._buffer_start + offset
        if 0 <= index < len(self._buffer):
            return self._buffer[index]
        return self.EOF_CHAR

    def advance(self) -> str:
        """Consume and return the current character, updating line/column."""
        ch = self.peek()
        if ch == self.EOF_CHAR:
            return ch

        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1

        # Refill early so peek(1) always has data available.
        if self.pos - self._buffer_start >= len(self._buffer) - 1:
            self._fill_buffer()
        return ch

    def eof(self) -> bool:
        return self.peek() == self.EOF_CHAR

    def position(self) -> tuple[int, int]:
        """Current (line, column) snapshot, used as a token start position."""
        return self.line, self.column
