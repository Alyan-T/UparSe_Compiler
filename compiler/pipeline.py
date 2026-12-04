"""Coordinates the seven compiler phases without mixing their logic.

Each phase remains independently testable in its own package. This module
defines the public end-to-end workflow and keeps intermediate results so
students can inspect every representation during a viva.
"""
from dataclasses import dataclass
from typing import Any

from lexer.lexer import tokenize
from lexer.token_dump import dump_tokens
from parser.parser import parse
from parser.ast import dump_ast
from semantic.semantic import analyze
from intermediate.tac import generate, dump_tac
from optimizer.optimizer import optimize
from target.codegen import generate_target, CodeGenError
from target.isa import dump_target
from target.vm import VM


@dataclass
class CompilationResult:
    """All important outputs produced during one compilation."""
    tokens: list
    syntax_tree: Any
    symbol_table: Any
    original_tac: list
    final_tac: list
    target_code: list
    registers: dict
    instruction_cost: int
    program_output: list[str]

    def as_dict(self) -> dict:
        """Compatibility-friendly representation used by the CLI/UI."""
        return {
            "tokens": dump_tokens(self.tokens),
            "ast": dump_ast(self.syntax_tree),
            "symbols": self.symbol_table.dump(),
            "original_tac": dump_tac(self.original_tac),
            "tac": dump_tac(self.final_tac),
            "target": dump_target(self.target_code),
            "registers": self.registers,
            "cost": self.instruction_cost,
            "output": self.program_output,
        }


class CompilerPipeline:
    """Run source code through lexical, syntax, semantic and code phases."""

    def __init__(self, optimize_code: bool = True):
        self.optimize_code = optimize_code

    def compile(self, source: str, inputs=None) -> CompilationResult:
        # Phase 2: characters -> tokens
        tokens = tokenize(source)

        # Phase 3: tokens -> abstract syntax tree
        syntax_tree = parse(tokens)

        # Phase 4: validate declarations/types/scopes and annotate the AST
        checked_tree, symbols = analyze(syntax_tree)

        # Phase 5: AST -> unoptimized three-address code
        original_tac = generate(checked_tree, symbols)

        # Phase 6: optimize a separate copy of the intermediate program.
        # Keeping original_tac lets the user compare before and after.
        if self.optimize_code:
            final_tac = optimize(list(original_tac))
        else:
            final_tac = list(original_tac)

        # Phase 7: select target instructions, allocate registers, execute.
        target_code, registers, cost = generate_target(final_tac, symbols)
        output = VM(target_code, inputs).run()

        return CompilationResult(
            tokens=tokens,
            syntax_tree=checked_tree,
            symbol_table=symbols,
            original_tac=original_tac,
            final_tac=final_tac,
            target_code=target_code,
            registers=registers,
            instruction_cost=cost,
            program_output=output,
        )
