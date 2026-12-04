"""
PHASE 6 — BASIC BLOCKS AND CONTROL-FLOW GRAPH.

Input : list[TACInstr] from Phase 5
Output: list[BasicBlock] with successor/predecessor edges, plus a label index.

A basic block is a maximal sequence of instructions with:
  * one entry point (the first instruction), and
  * one exit point (the last instruction).

Leaders (block starts) are:
  1. the first instruction;
  2. any LABEL (jump target);
  3. any instruction following GOTO / IF_FALSE / RETURN;
  4. any label referenced by CALL (function entry points).
"""

from dataclasses import dataclass, field

from intermediate.tac import TACInstr, format_instr


TERMINATORS = {"GOTO", "IF_FALSE", "RETURN"}


@dataclass
class BasicBlock:
    id: int
    start: int                       # inclusive instruction index
    end: int                         # inclusive instruction index
    successors: list[int] = field(default_factory=list)
    predecessors: list[int] = field(default_factory=list)

    def summary(self, code: list[TACInstr]) -> str:
        first = format_instr(code[self.start]).replace("\n", " ")
        last = format_instr(code[self.end]).replace("\n", " ")
        return f"B{self.id}: [{self.start}..{self.end}] {first!r} .. {last!r}"


@dataclass
class CFG:
    blocks: list[BasicBlock]
    label_to_block: dict[str, int]


def build_cfg(code: list[TACInstr]) -> CFG:
    """Partition code into basic blocks and connect them with CFG edges."""
    if not code:
        return CFG([], {})

    label_to_index = {
        instr.result: i for i, instr in enumerate(code) if instr.op == "LABEL"
    }
    leaders = {0}
    for i, instr in enumerate(code):
        if instr.op == "LABEL":
            leaders.add(i)
        if instr.op in TERMINATORS and i + 1 < len(code):
            leaders.add(i + 1)
        if instr.op in {"GOTO", "IF_FALSE"} and instr.result in label_to_index:
            leaders.add(label_to_index[instr.result])
        if instr.op == "CALL" and instr.arg1 in label_to_index:
            leaders.add(label_to_index[instr.arg1])

    starts = sorted(leaders)
    blocks: list[BasicBlock] = []
    label_to_block: dict[str, int] = {}

    for n, start in enumerate(starts):
        end = starts[n + 1] - 1 if n + 1 < len(starts) else len(code) - 1
        block = BasicBlock(n, start, end)
        blocks.append(block)
        instr = code[start]
        if instr.op == "LABEL":
            label_to_block[instr.result] = n

    index_to_id = {b.start: b.id for b in blocks}

    for block in blocks:
        last = code[block.end]
        targets: list[int] = []

        if last.op == "GOTO":
            target = label_to_block.get(last.result)
            if target is not None:
                targets.append(target)
        elif last.op == "IF_FALSE":
            if block.id + 1 < len(blocks):
                targets.append(block.id + 1)       # fall-through
            target = label_to_block.get(last.result)
            if target is not None:
                targets.append(target)
        elif last.op == "RETURN":
            pass                                    # no successor
        elif block.id + 1 < len(blocks):
            targets.append(block.id + 1)            # fall-through

        for target in dict.fromkeys(targets):
            if target in index_to_id.values():
                block.successors.append(target)
                blocks[target].predecessors.append(block.id)

    return CFG(blocks, label_to_block)


def reachable_blocks(cfg: CFG, code: list[TACInstr]) -> set[int]:
    """BFS from the entry block and every CALL target (function entry)."""
    roots = {0}
    for instr in code:
        if instr.op == "CALL" and instr.arg1 in cfg.label_to_block:
            roots.add(cfg.label_to_block[instr.arg1])

    seen: set[int] = set()
    stack = list(roots)
    while stack:
        block_id = stack.pop()
        if block_id in seen or block_id < 0 or block_id >= len(cfg.blocks):
            continue
        seen.add(block_id)
        stack.extend(cfg.blocks[block_id].successors)
    return seen


def dump_cfg(cfg: CFG, code: list[TACInstr]) -> str:
    """Text form used in before/after reports and viva demonstrations."""
    lines = []
    for block in cfg.blocks:
        succ = ",".join(f"B{s}" for s in block.successors) or "-"
        lines.append(f"{block.summary(code)} succ={succ}")
        for i in range(block.start, block.end + 1):
            lines.append(f"    {format_instr(code[i])}")
    return "\n".join(lines) + "\n"
