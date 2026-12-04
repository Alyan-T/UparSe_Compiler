"""
PHASE 7 — INSTRUCTION SELECTION AND REGISTER ALLOCATION.

Input : optimized TAC from Phase 6 + SymbolTable from Phase 4
Output: list[TargetInstr], name -> register map, total cost

Instruction selection is a direct mapping from each TAC opcode to one custom
ISA instruction. Register allocation is a simple first-free mapping: every
TAC name (source variable, temporary or parameter) receives one register from
R0..R30 in order of first appearance. RRET (R31) is reserved for returns.

If a program needs more than 31 distinct names, code generation raises a
clear error rather than silently producing wrong code. Spilling to memory is
listed as a future improvement in the documentation.
"""

import re

from intermediate.tac import TACInstr, BINARY_OP
from semantic.symbol_table import SymbolTable
from target.isa import (
    COST_TABLE, GENERAL_REGISTERS, RETURN_REGISTER, TargetInstr,
    total_cost,
)


IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
REG_RE = re.compile(r"^R(\d+)$")

BINARY_TARGET = {
    "PLUS": "ADD", "MINUS": "SUB", "STAR": "MUL", "SLASH": "DIV",
    "PERCENT": "MOD", "EQ": "EQ", "NE": "NE", "LT": "LT", "LE": "LE",
    "GT": "GT", "GE": "GE", "AND": "AND", "OR": "OR",
}
UNARY_TARGET = {"NOT": "NOT", "MINUS": "NEG", "PLUS": "MOV"}


class CodeGenError(Exception):
    """Code generation failed (e.g. register pressure)."""


class CodeGenerator:
    def __init__(self, symbols: SymbolTable):
        self.symbols = symbols
        self.code: list[TargetInstr] = []
        self.regs: dict[str, int] = {}
        self.next_reg = 0
        self.array_sizes: dict[str, int] = {}
        self.allocated: set[str] = set()
        self.pending_params: list[str] = []

        for scope in symbols.scopes:
            for name, symbol in scope.symbols.items():
                if symbol.is_array and symbol.size is not None:
                    self.array_sizes[name] = symbol.size

    # ------------------------------------------------------------------
    # Register helpers
    # ------------------------------------------------------------------
    def reg(self, name: str) -> str:
        if name not in self.regs:
            if self.next_reg >= GENERAL_REGISTERS:
                raise CodeGenError(
                    f"register pressure: more than {GENERAL_REGISTERS} live names "
                    f"(spilling is not implemented)"
                )
            self.regs[name] = self.next_reg
            self.next_reg += 1
        return f"R{self.regs[name]}"

    @staticmethod
    def return_reg() -> str:
        return f"R{RETURN_REGISTER}"

    def operand(self, value) -> str:
        """Return a register for a TAC name, or the literal text unchanged."""
        if value is None:
            return ""
        if isinstance(value, str) and IDENT_RE.fullmatch(value) \
                and value not in ("true", "false"):
            return self.reg(value)
        return str(value)

    def emit(self, op: str, *args) -> TargetInstr:
        instr = TargetInstr(op, tuple(str(a) for a in args))
        self.code.append(instr)
        return instr

    def ensure_array(self, name: str) -> None:
        if name in self.allocated:
            return
        size = self.array_sizes.get(name)
        if size is not None:
            self.emit("ALLOC", self.reg(name), size)
            self.allocated.add(name)

    # ------------------------------------------------------------------
    # Instruction selection
    # ------------------------------------------------------------------
    def generate(self, tac: list[TACInstr]) -> list[TargetInstr]:
        for instr in tac:
            op = instr.op

            if op == "PARAM":
                self.pending_params.append(self.operand(instr.arg1))
                continue

            if op == "CALL":
                # Push in reverse so the callee pops arguments in source order.
                for value in reversed(self.pending_params):
                    self.emit("PUSH", value)
                self.pending_params.clear()
                self.emit("CALL", instr.arg1)
                self.emit("MOV", self.operand(instr.result), self.return_reg())
                continue

            if self.pending_params:
                self.pending_params.clear()      # defensive: malformed TAC

            if op == "LABEL":
                self.emit("LABEL", instr.result)
            elif op == "GOTO":
                self.emit("JMP", instr.result)
            elif op == "IF_FALSE":
                self.emit("JZ", self.operand(instr.arg1), instr.result)
            elif op == "ASSIGN":
                arg1 = self.operand(instr.arg1)
                result = self.operand(instr.result)
                if arg1.startswith("R") and REG_RE.fullmatch(arg1):
                    self.emit("MOV", result, arg1)
                else:
                    self.emit("LOAD_CONST", result, arg1)
            elif op in BINARY_TARGET:
                self.emit(
                    BINARY_TARGET[op], self.operand(instr.result),
                    self.operand(instr.arg1), self.operand(instr.arg2),
                )
            elif op in UNARY_TARGET:
                target = UNARY_TARGET[op]
                self.emit(target, self.operand(instr.result),
                          self.operand(instr.arg1))
            elif op == "CAST_FLOAT":
                self.emit("FLOAT", self.operand(instr.result),
                          self.operand(instr.arg1))
            elif op == "PARAM_DECL":
                self.emit("POP", self.operand(instr.result))
            elif op == "RETURN":
                if instr.arg1 is None:
                    self.emit("RET")
                else:
                    self.emit("RET", self.operand(instr.arg1))
            elif op == "PRINT":
                self.emit("PRINT", self.operand(instr.arg1))
            elif op == "READ":
                self.emit("READ", self.operand(instr.result))
            elif op == "INDEX_GET":
                self.ensure_array(instr.arg1)
                self.emit("INDEX_GET", self.operand(instr.result),
                          self.reg(instr.arg1), self.operand(instr.arg2))
            elif op == "ARRAY_SET":
                self.ensure_array(instr.arg1)
                self.emit("ARRAY_SET", self.reg(instr.arg1),
                          self.operand(instr.arg2), self.operand(instr.result))
            else:
                raise CodeGenError(f"no instruction selection rule for {op}")

        return self.code


def generate_target(tac: list[TACInstr], symbols: SymbolTable):
    """Convenience wrapper: (code, register_map, cost)."""
    generator = CodeGenerator(symbols)
    code = generator.generate(tac)
    return code, dict(generator.regs), total_cost(code)
