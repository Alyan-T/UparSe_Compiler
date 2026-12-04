"""
PHASE 4 — Symbol table and scope management.

Owner: Member 2. Phases 5-7 only read this table.
A SymbolTable is a stack of Scope objects; lookup walks from the innermost
scope outward. Functions are stored separately because overloading allows
several symbols with the same name.
"""

from dataclasses import dataclass, field


@dataclass
class ParamInfo:
    data_type: str
    is_array: bool = False

    def __str__(self) -> str:
        return f"{self.data_type}{'[]' if self.is_array else ''}"


@dataclass
class Symbol:
    name: str
    kind: str                 # "var", "array", "param", "func"
    data_type: str            # element type for arrays, return type for funcs
    line: int
    column: int
    size: int | None = None
    is_array: bool = False
    params: list[ParamInfo] = field(default_factory=list)
    return_type: str | None = None

    @property
    def signature(self) -> str:
        if self.kind != "func":
            return self.name
        return f"{self.name}({', '.join(str(p) for p in self.params)})"

    def __str__(self) -> str:
        if self.kind == "func":
            return f"{self.signature} -> {self.return_type} @ {self.line}:{self.column}"
        suffix = f"[{self.size}]" if self.size is not None else ""
        return f"{self.name}: {self.kind} {self.data_type}{suffix} @ {self.line}:{self.column}"


class Scope:
    """One lexical scope: a program, function or block."""

    def __init__(self, name: str, parent: "Scope | None" = None, level: int = 0):
        self.name = name
        self.parent = parent
        self.level = level
        self.symbols: dict[str, Symbol] = {}

    def __str__(self) -> str:
        return f"Scope({self.name}, level={self.level})"


class SymbolTable:
    """Stack of scopes plus a function-name index for overload resolution."""

    def __init__(self):
        self.scopes: list[Scope] = []
        self.functions: dict[str, list[Symbol]] = {}
        self.enter_scope("global")

    @property
    def current(self) -> Scope:
        return self.scopes[-1]

    def enter_scope(self, name: str) -> Scope:
        scope = Scope(name, self.current if self.scopes else None, len(self.scopes))
        self.scopes.append(scope)
        return scope

    def exit_scope(self) -> None:
        if len(self.scopes) <= 1:
            raise RuntimeError("cannot exit the global scope")
        self.scopes.pop()

    def declare(self, symbol: Symbol) -> None:
        self.current.symbols[symbol.name] = symbol

    def lookup_local(self, name: str) -> Symbol | None:
        return self.current.symbols.get(name)

    def lookup(self, name: str) -> Symbol | None:
        scope = self.current
        while scope is not None:
            if name in scope.symbols:
                return scope.symbols[name]
            scope = scope.parent
        return None

    def declare_function(self, symbol: Symbol) -> None:
        self.functions.setdefault(symbol.name, []).append(symbol)
        # Keep the name visible in the global namespace for conflict checks.
        if symbol.name not in self.current.symbols:
            self.current.symbols[symbol.name] = symbol

    def resolve_function(self, name: str, arg_types: list[str]):
        """Find a function whose parameter types accept arg_types.

        Returns a Symbol or None. The only implicit conversion allowed is
        INT -> FLOAT, implemented by `accepts()` below.
        """
        candidates = self.functions.get(name, [])
        for symbol in candidates:
            if len(symbol.params) != len(arg_types):
                continue
            if all(self.accepts(actual, param.data_type)
                   for actual, param in zip(arg_types, symbol.params)):
                return symbol
        return None

    @staticmethod
    def accepts(actual: str, expected: str) -> bool:
        if actual == expected:
            return True
        return actual == "INT" and expected == "FLOAT"

    def dump(self) -> str:
        """Deterministic text dump used by semantic test expected files."""
        lines = []
        for scope in self.scopes:
            lines.append(f"SCOPE {scope.name} level={scope.level}")
            for name in sorted(scope.symbols):
                lines.append(f"  {scope.symbols[name]}")
        lines.append("FUNCTIONS")
        for name in sorted(self.functions):
            for symbol in self.functions[name]:
                lines.append(f"  {symbol}")
        return "\n".join(lines) + "\n"
