"""
PHASE 7 — CUSTOM TARGET INSTRUCTION SET (UparSe-VM).

A small register machine. Each instruction has an opcode and 0-3 operands.
An operand is either a register (R0..R30, RRET=R31) or a literal:

    5, 2.5, 'A', "hi", true, false

Registers R0..R30 are general purpose. R31 (printed as RRET) is reserved for
function return values. Arrays are register-held lists, allocated with ALLOC.

Instruction set:

    LOAD_CONST Rdst, value     load a literal
    MOV Rdst, src              copy
    ADD Rdst, a, b             a + b       (b may be a literal)
    SUB / MUL / DIV / MOD      same shape
    NEG Rdst, a                unary minus
    NOT Rdst, a                logical NOT
    EQ / NE / LT / LE / GT / GE  comparison -> BOOL
    AND / OR Rdst, a, b        logical ops
    FLOAT Rdst, a              INT -> FLOAT conversion
    ALLOC Rdst, size           create array of `size` empty slots
    INDEX_GET Rdst, arr, idx   read arr[idx]
    ARRAY_SET arr, idx, val    write arr[idx]
    LABEL name:                jump target (not executed)
    JMP label                  unconditional jump
    JZ cond, label             jump when cond is false/zero
    PUSH value                 push call argument
    POP Rdst                   pop call argument into parameter register
    CALL label                 call function (push return address)
    RET [value]                return (optional value)
    PRINT value                output one value
    READ Rdst                  input one value

Cost model (used by instruction selection reports):

    1 : LOAD_CONST, MOV, arithmetic, comparisons, NOT, FLOAT, JMP, JZ
    2 : ALLOC, INDEX_GET, ARRAY_SET, PUSH, POP, CALL, RET, PRINT, READ
"""

from dataclasses import dataclass


COST_TABLE = {
    "LOAD_CONST": 1, "MOV": 1, "ADD": 1, "SUB": 1, "MUL": 1, "DIV": 1,
    "MOD": 1, "NEG": 1, "NOT": 1, "EQ": 1, "NE": 1, "LT": 1, "LE": 1,
    "GT": 1, "GE": 1, "AND": 1, "OR": 1, "FLOAT": 1, "JMP": 1, "JZ": 1,
    "ALLOC": 2, "INDEX_GET": 2, "ARRAY_SET": 2, "PUSH": 2, "POP": 2,
    "CALL": 2, "RET": 2, "PRINT": 2, "READ": 2,
}

GENERAL_REGISTERS = 31          # R0..R30; R31 (RRET) is the return register
RETURN_REGISTER = 31


@dataclass
class TargetInstr:
    op: str
    args: tuple = ()


def format_target(instr: TargetInstr) -> str:
    if instr.op == "LABEL":
        return f"{instr.args[0]}:"
    if not instr.args:
        return instr.op
    return f"{instr.op} {', '.join(str(a) for a in instr.args)}"


def dump_target(code: list[TargetInstr]) -> str:
    return "".join(format_target(i) + "\n" for i in code)


def cost_of(instr: TargetInstr) -> int:
    return COST_TABLE.get(instr.op, 1)


def total_cost(code: list[TargetInstr]) -> int:
    return sum(cost_of(i) for i in code)
