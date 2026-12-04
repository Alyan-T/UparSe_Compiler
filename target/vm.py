"""
PHASE 7 — PYTHON VIRTUAL MACHINE FOR THE UparSe-VM INSTRUCTION SET.

Executes the list[TargetInstr] produced by target/codegen.py.

Features:
  * 32 registers (R0..R30 general, R31 = RRET)
  * arrays as allocated lists with bounds checking
  * call stack + argument stack for functions
  * deterministic input queue for READ
  * runtime errors: division by zero, bad index, uninitialised element,
    stack underflow, unknown label, infinite-loop guard

The VM does not know anything about the AST or TAC — it only interprets the
custom instruction set. This makes it a genuine simulated target machine.
"""

import re

from target.isa import RETURN_REGISTER, TargetInstr


INT_RE = re.compile(r"^-?\d+$")
FLOAT_RE = re.compile(r"^-?\d+\.\d*$")
REG_RE = re.compile(r"^R(\d+)$")
MAX_STEPS = 200_000


class VMError(Exception):
    """Runtime error detected while executing target instructions."""


class VM:
    def __init__(self, code: list[TargetInstr], inputs=None):
        self.code = code
        self.labels = {
            instr.args[0]: i for i, instr in enumerate(code)
            if instr.op == "LABEL"
        }
        self.regs = [None] * (RETURN_REGISTER + 1)
        self.output: list[str] = []
        self.inputs = list(inputs or [])
        self.arg_stack: list = []
        self.call_stack: list[int] = []
        self.pc = 0
        self.steps = 0

    # ------------------------------------------------------------------
    # Operand handling
    # ------------------------------------------------------------------
    def value(self, operand):
        if operand is None:
            raise VMError("missing operand")
        if isinstance(operand, (int, float, bool)):
            return operand
        text = str(operand)

        if text == "RRET":
            return self.regs[RETURN_REGISTER]
        match = REG_RE.fullmatch(text)
        if match:
            index = int(match.group(1))
            if index > RETURN_REGISTER:
                raise VMError(f"invalid register {text}")
            return self.regs[index]

        if text == "true":
            return True
        if text == "false":
            return False
        if len(text) >= 2 and text[0] in ("'", '"') and text[-1] == text[0]:
            return text[1:-1]
        if INT_RE.fullmatch(text):
            return int(text)
        if FLOAT_RE.fullmatch(text):
            return float(text)
        raise VMError(f"unknown operand {text!r}")

    def register_index(self, operand) -> int:
        text = str(operand)
        if text == "RRET":
            return RETURN_REGISTER
        match = REG_RE.fullmatch(text)
        if not match:
            raise VMError(f"expected a register, found {text!r}")
        return int(match.group(1))

    @staticmethod
    def display(value) -> str:
        if isinstance(value, bool):
            return "true" if value else "false"
        return str(value)

    # ------------------------------------------------------------------
    # Execution
    # ------------------------------------------------------------------
    def run(self) -> list[str]:
        while self.pc < len(self.code):
            self.steps += 1
            if self.steps > MAX_STEPS:
                raise VMError(f"execution limit exceeded ({MAX_STEPS} steps)")
            instr = self.code[self.pc]
            self.execute(instr)
        return self.output

    def execute(self, instr: TargetInstr) -> None:
        op = instr.op
        args = instr.args
        pc = self.pc + 1

        if op == "LABEL":
            pass

        elif op == "LOAD_CONST":
            self.regs[self.register_index(args[0])] = self.value(args[1])

        elif op == "MOV":
            self.regs[self.register_index(args[0])] = self.value(args[1])

        elif op in {"ADD", "SUB", "MUL", "DIV", "MOD"}:
            left = self.value(args[1])
            right = self.value(args[2])
            if op in {"DIV", "MOD"} and right == 0:
                raise VMError(
                    f"division by zero at instruction {self.pc}"
                )
            if op == "ADD":
                result = left + right
            elif op == "SUB":
                result = left - right
            elif op == "MUL":
                result = left * right
            elif op == "DIV":
                result = int(left / right) if (
                    isinstance(left, int) and isinstance(right, int)
                ) else left / right
            else:
                result = left % right
            self.regs[self.register_index(args[0])] = result

        elif op == "NEG":
            self.regs[self.register_index(args[0])] = -self.value(args[1])

        elif op == "NOT":
            self.regs[self.register_index(args[0])] = not self.value(args[1])

        elif op in {"EQ", "NE", "LT", "LE", "GT", "GE"}:
            left = self.value(args[1])
            right = self.value(args[2])
            result = {
                "EQ": left == right, "NE": left != right, "LT": left < right,
                "LE": left <= right, "GT": left > right, "GE": left >= right,
            }[op]
            self.regs[self.register_index(args[0])] = result

        elif op in {"AND", "OR"}:
            left = self.value(args[1])
            right = self.value(args[2])
            result = (left and right) if op == "AND" else (left or right)
            self.regs[self.register_index(args[0])] = result

        elif op == "FLOAT":
            self.regs[self.register_index(args[0])] = float(self.value(args[1]))

        elif op == "ALLOC":
            size = self.value(args[1])
            if not isinstance(size, int) or size <= 0:
                raise VMError(f"invalid array size {size!r}")
            self.regs[self.register_index(args[0])] = [None] * size

        elif op == "INDEX_GET":
            array = self.value(args[1])
            index = self.value(args[2])
            if not isinstance(array, list):
                raise VMError("index applied to a non-array value")
            if not isinstance(index, int) or not 0 <= index < len(array):
                raise VMError(f"array index {index!r} out of bounds")
            element = array[index]
            if element is None:
                raise VMError(f"array element {index} is uninitialised")
            self.regs[self.register_index(args[0])] = element

        elif op == "ARRAY_SET":
            array = self.value(args[0])
            index = self.value(args[1])
            value = self.value(args[2])
            if not isinstance(array, list):
                raise VMError("index applied to a non-array value")
            if not isinstance(index, int) or not 0 <= index < len(array):
                raise VMError(f"array index {index!r} out of bounds")
            array[index] = value

        elif op == "JMP":
            pc = self.label(args[0])

        elif op == "JZ":
            if not self.value(args[0]):
                pc = self.label(args[1])

        elif op == "PUSH":
            self.arg_stack.append(self.value(args[0]))

        elif op == "POP":
            if not self.arg_stack:
                raise VMError("argument stack underflow")
            self.regs[self.register_index(args[0])] = self.arg_stack.pop()

        elif op == "CALL":
            self.call_stack.append(self.pc + 1)
            pc = self.label(args[0])

        elif op == "RET":
            if args:
                self.regs[RETURN_REGISTER] = self.value(args[0])
            pc = self.call_stack.pop() if self.call_stack else len(self.code)

        elif op == "PRINT":
            self.output.append(self.display(self.value(args[0])))

        elif op == "READ":
            if not self.inputs:
                raise VMError("no input value available for READ")
            # Parse command-line strings the same way as TAC literals.
            self.regs[self.register_index(args[0])] = self.value(self.inputs.pop(0))

        else:
            raise VMError(f"unknown instruction {op!r} at {self.pc}")

        self.pc = pc

    def label(self, name: str) -> int:
        if name not in self.labels:
            raise VMError(f"unknown label {name!r}")
        return self.labels[name]


def execute(code: list[TargetInstr], inputs=None) -> list[str]:
    """Convenience wrapper used by main.py and the test runner."""
    return VM(code, inputs).run()
