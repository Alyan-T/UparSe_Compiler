"""
PHASE 6 — LOCAL AND GLOBAL OPTIMIZATION PASSES ON TAC.

Implemented (real code, testable):
  * constant folding
  * constant propagation + copy propagation
  * local common subexpression elimination (CSE)
  * dead code elimination
  * unreachable block elimination (CFG based)
  * loop-invariant code motion
  * repeated fixed-point application = global simplification

Paper/study demonstration only (documented in phase6_optimizer.md):
  * strength reduction / addressing-mode tricks (machine-dependent)
  * jump-table translation of dense SWITCH labels

Passes never change program meaning; they only rewrite the TAC list.
"""

import re

from intermediate.tac import TACInstr, BINARY_OP, UNARY_OP, dump_tac
from optimizer.basic_blocks import build_cfg, reachable_blocks


TEMP_RE = re.compile(r"^t\d+$")
INT_RE = re.compile(r"^-?\d+$")
FLOAT_RE = re.compile(r"^-?\d+\.\d*$")

PURE_OPS = set(BINARY_OP) | set(UNARY_OP) | {"CAST_FLOAT", "INDEX_GET"}
SIDE_EFFECT_OPS = {
    "LABEL", "GOTO", "IF_FALSE", "CALL", "PARAM", "PARAM_DECL",
    "RETURN", "PRINT", "READ", "ARRAY_SET",
}
ARITHMETIC = {"PLUS", "MINUS", "STAR", "SLASH", "PERCENT"}
COMPARISONS = {"EQ", "NE", "LT", "LE", "GT", "GE"}
LOGICAL = {"AND", "OR", "NOT"}


# ---------------------------------------------------------------------------
# Literal helpers
# ---------------------------------------------------------------------------
def literal_value(operand):
    """Return the Python value of a TAC literal operand, else None."""
    if operand is None:
        return None
    if isinstance(operand, bool):
        return operand
    if INT_RE.fullmatch(str(operand)):
        return int(operand)
    if FLOAT_RE.fullmatch(str(operand)):
        return float(operand)
    if operand == "true":
        return True
    if operand == "false":
        return False
    return None


def format_value(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def is_temp(name) -> bool:
    return isinstance(name, str) and bool(TEMP_RE.fullmatch(name))


# ---------------------------------------------------------------------------
# Pass 1 — constant folding
# ---------------------------------------------------------------------------
def _compute(op: str, left, right):
    """Evaluate a pure TAC operation; return None when it cannot be folded."""
    if op == "NOT":
        if isinstance(left, bool):
            return not left
        return None

    if op in LOGICAL:
        if isinstance(left, bool) and isinstance(right, bool):
            return (left and right) if op == "AND" else (left or right)
        return None

    numeric_left = isinstance(left, (int, float)) and not isinstance(left, bool)
    numeric_right = isinstance(right, (int, float)) and not isinstance(right, bool)

    if op in COMPARISONS:
        if numeric_left and numeric_right:
            return {
                "EQ": left == right, "NE": left != right, "LT": left < right,
                "LE": left <= right, "GT": left > right, "GE": left >= right,
            }[op]
        if isinstance(left, bool) and isinstance(right, bool) and op in ("EQ", "NE"):
            return (left == right) if op == "EQ" else (left != right)
        return None

    if op in ARITHMETIC and numeric_left and numeric_right:
        if op == "PLUS":
            return left + right
        if op == "MINUS":
            return left - right
        if op == "STAR":
            return left * right
        if op in ("SLASH", "PERCENT") and right == 0:
            return None                       # runtime error stays in the VM
        if op == "SLASH":
            # UparSe semantics: INT / INT is integer division. Python's `/`
            # would silently produce a float, changing the program's type.
            if isinstance(left, int) and isinstance(right, int):
                return int(left / right)
            return left / right
        if op == "PERCENT":
            return left % right
    return None


def fold_instruction(instr: TACInstr) -> list[TACInstr] | None:
    """Fold one instruction. None means 'unchanged'; [] means 'delete'."""
    if instr.op == "IF_FALSE":
        condition = literal_value(instr.arg1)
        if condition is True:
            return []                         # branch never taken
        if condition is False:
            return [TACInstr("GOTO", result=instr.result)]
        return None

    if instr.op == "CAST_FLOAT":
        value = literal_value(instr.arg1)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return [TACInstr("ASSIGN", format_value(float(value)),
                             result=instr.result)]
        return None

    # PLUS/MINUS are valid as both binary and unary operators. Check the
    # binary form first; a unary instruction has no arg2.
    if instr.op in BINARY_OP and instr.arg2 is not None:
        left = literal_value(instr.arg1)
        right = literal_value(instr.arg2)
        result = _compute(instr.op, left, right)
        if result is not None:
            return [TACInstr("ASSIGN", format_value(result), result=instr.result)]
        return None

    if instr.op in UNARY_OP:
        value = literal_value(instr.arg1)
        result = _compute(instr.op, value, None)
        if result is not None:
            return [TACInstr("ASSIGN", format_value(result), result=instr.result)]
        return None

    return None


def constant_folding(code: list[TACInstr]) -> list[TACInstr]:
    output: list[TACInstr] = []
    for instr in code:
        folded = fold_instruction(instr)
        if folded is None:
            output.append(instr)
        else:
            output.extend(folded)
    return output


# ---------------------------------------------------------------------------
# Pass 2 — constant + copy propagation (combined, local to a basic block)
# ---------------------------------------------------------------------------
def _resolve(name, env: dict, limit: int = 12):
    seen = set()
    for _ in range(limit):
        if name not in env or name in seen:
            return name
        seen.add(name)
        name = env[name]
    return name


def propagation(code: list[TACInstr]) -> list[TACInstr]:
    """Replace uses of names whose current value is known, then refresh env."""
    output: list[TACInstr] = []
    env: dict[str, str] = {}

    for instr in code:
        if instr.op == "LABEL":
            env.clear()                       # start a fresh basic block

        arg1 = _resolve(instr.arg1, env)
        arg2 = _resolve(instr.arg2, env)
        new = TACInstr(instr.op, arg1, arg2, instr.result)
        output.append(new)

        result = instr.result
        if result is not None:
            env.pop(result, None)
            for key in [k for k, v in env.items() if v == result]:
                del env[key]
            if instr.op == "ASSIGN":
                env[result] = arg1
            elif instr.op == "CAST_FLOAT":
                value = literal_value(arg1)
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    env[result] = format_value(float(value))
                else:
                    env[result] = arg1
            elif instr.op in {"PARAM_DECL", "LABEL"}:
                pass
            else:
                env.pop(result, None)

    return output


# ---------------------------------------------------------------------------
# Pass 3 — local common subexpression elimination via available expressions
# ---------------------------------------------------------------------------
def local_cse(code: list[TACInstr]) -> list[TACInstr]:
    """Remove repeated pure expressions inside the same basic block."""
    cfg = build_cfg(code)
    rename: dict[str, str] = {}
    removed: set[int] = set()

    for block in cfg.blocks:
        available: dict[tuple, str] = {}

        for i in range(block.start, block.end + 1):
            instr = code[i]
            arg1 = _resolve(instr.arg1, rename)
            arg2 = _resolve(instr.arg2, rename)
            result = instr.result

            if instr.op in PURE_OPS and result is not None and is_temp(result):
                key = (instr.op, arg1, arg2)
                if key in available:
                    rename[result] = available[key]
                    removed.add(i)
                    continue
                available[key] = result

            # A redefinition invalidates every expression using that name.
            if result is not None:
                for key in [k for k in available
                            if k[1] == result or k[2] == result]:
                    del available[key]

    output = []
    for i, instr in enumerate(code):
        if i in removed:
            continue
        arg1 = _resolve(instr.arg1, rename)
        arg2 = _resolve(instr.arg2, rename)
        output.append(TACInstr(instr.op, arg1, arg2, instr.result))
    return output


# ---------------------------------------------------------------------------
# Pass 4 — dead code elimination
# ---------------------------------------------------------------------------
def dead_code_elimination(code: list[TACInstr]) -> list[TACInstr]:
    """Drop pure instructions whose temporary result is never used."""
    current = code
    while True:
        used = set()
        for instr in current:
            if instr.arg1 is not None:
                used.add(instr.arg1)
            if instr.arg2 is not None:
                used.add(instr.arg2)

        kept = [
            instr for instr in current
            if not (
                instr.result is not None
                and is_temp(instr.result)
                and instr.result not in used
                and instr.op not in SIDE_EFFECT_OPS
            )
        ]
        if len(kept) == len(current):
            return kept
        current = kept


# ---------------------------------------------------------------------------
# Pass 5 — unreachable block elimination (uses the CFG)
# ---------------------------------------------------------------------------
def unreachable_block_elimination(code: list[TACInstr]) -> list[TACInstr]:
    """Remove instructions in blocks unreachable from main or a CALL target."""
    if not code:
        return code
    cfg = build_cfg(code)
    reachable = reachable_blocks(cfg, code)
    kept = []
    for block in cfg.blocks:
        if block.id in reachable:
            kept.extend(code[block.start:block.end + 1])
    return kept


# ---------------------------------------------------------------------------
# Pass 6 — loop-invariant code motion
# ---------------------------------------------------------------------------
def loop_invariant_motion(code: list[TACInstr]) -> list[TACInstr]:
    """Hoist pure instructions that do not depend on anything inside a loop."""
    cfg = build_cfg(code)
    moved: set[int] = set()
    insertions: dict[int, list[TACInstr]] = {}
    processed: set[tuple[int, int]] = set()

    for block in cfg.blocks:
        for header in set(block.successors):
            if header > block.id or header >= len(cfg.blocks):
                continue                      # only real back edges
            if (header, block.id) in processed:
                continue
            processed.add((header, block.id))

            header_start = cfg.blocks[header].start
            if header_start >= len(code) or code[header_start].op != "LABEL":
                continue
            body_end = cfg.blocks[block.id].end
            if body_end < header_start:
                continue

            defined_before = {
                code[i].result for i in range(0, header_start)
                if code[i].result is not None
            }
            # A variable reassigned anywhere in the loop is NOT invariant,
            # even if it was initialised before the loop.
            redefined_inside = {
                code[i].result for i in range(header_start, body_end + 1)
                if code[i].result is not None
            }

            for i in range(header_start + 1, body_end + 1):
                if i in moved:
                    continue
                instr = code[i]
                if instr.op not in PURE_OPS or not is_temp(instr.result):
                    continue
                operands = [x for x in (instr.arg1, instr.arg2) if x is not None]
                if not operands:
                    continue
                invariant = all(
                    literal_value(x) is not None
                    or (x in defined_before and x not in redefined_inside)
                    for x in operands
                )
                if invariant:
                    moved.add(i)
                    insertions.setdefault(header_start, []).append(code[i])

    if not moved:
        return code
    output: list[TACInstr] = []
    for i, instr in enumerate(code):
        if i in insertions:
            output.extend(insertions[i])      # just before the loop's LABEL
        if i not in moved:
            output.append(instr)
    return output


# ---------------------------------------------------------------------------
# Driver — repeated application until a fixed point (global simplification)
# ---------------------------------------------------------------------------
def one_round(code: list[TACInstr]) -> list[TACInstr]:
    result = constant_folding(code)
    result = propagation(result)
    result = constant_folding(result)
    result = local_cse(result)
    result = dead_code_elimination(result)
    result = loop_invariant_motion(result)
    result = unreachable_block_elimination(result)
    result = dead_code_elimination(result)
    return result


def optimize(code: list[TACInstr], max_rounds: int = 6) -> list[TACInstr]:
    """Run all passes to a fixed point; guarantees termination."""
    current = list(code)
    for _ in range(max_rounds):
        nxt = one_round(current)
        if [dump_tac([i]) for i in nxt] == [dump_tac([i]) for i in current]:
            return nxt
        current = nxt
    return current


def before_after(code: list[TACInstr]) -> str:
    """Report used by tests and documentation: original, CFG, optimized TAC."""
    cfg = build_cfg(code)
    from optimizer.basic_blocks import dump_cfg

    optimized = optimize(code)
    return (
        "=== BEFORE ===\n" + dump_tac(code)
        + "=== CFG ===\n" + dump_cfg(cfg, code)
        + "=== AFTER ===\n" + dump_tac(optimized)
    )
