"""Command-line interface for the UparSe compiler (v1.1)."""
import argparse
import sys
from pathlib import Path

from common.errors import CompilerError
from compiler.pipeline import CompilerPipeline
from target.codegen import CodeGenError
from target.vm import VMError



def compile_source(source: str, inputs=None, use_optimizer: bool = True) -> dict:
    """Compile source and return display-ready results for the optional UI."""
    result = CompilerPipeline(optimize_code=use_optimizer).compile(source, inputs)
    return result.as_dict()


def print_section(title: str, content: str) -> None:
    """Print one consistently formatted compiler report."""
    print(f"\n┌─ {title} " + "─" * max(2, 66 - len(title)))
    if content and content.strip():
        print(content.rstrip())
    else:
        print("(no data)")
    print("└" + "─" * 70)


def main(argv=None) -> int:
    cli = argparse.ArgumentParser(
        description=f"UparSe Compiler — compile, inspect and run .upr programs."
    )
    cli.add_argument("source", help="path to a .upr source file")
    cli.add_argument("--tokens", action="store_true", help="show lexical tokens")
    cli.add_argument("--ast", action="store_true", help="show the abstract syntax tree")
    cli.add_argument("--symbols", action="store_true", help="show the symbol table")
    cli.add_argument("--tac", action="store_true", help="show optimized three-address code")
    cli.add_argument("--compare-tac", action="store_true", help="compare TAC before and after optimization")
    cli.add_argument("--target", action="store_true", help="show target instructions and cost")
    cli.add_argument("--no-opt", action="store_true", help="disable Phase 6 optimization")
    cli.add_argument("--input", nargs="*", default=[], help="values supplied to INPUT statements")
    args = cli.parse_args(argv)

    path = Path(args.source)
    if not path.is_file():
        print(f"[ERROR] source file not found: {path}", file=sys.stderr)
        return 1

    print("=" * 50)
    print(f" U P A R S E   C O M P I L E R ")
    print("=" * 50)
    print(f" Source : {path}")
    print(f" Mode   : {'Optimization enabled' if not args.no_opt else 'Optimization disabled'}")
    print(" Pipeline: Scanner > Parser > Semantic Analysis > TAC > Optimizer > Target Code > VM")

    try:
        result = CompilerPipeline(optimize_code=not args.no_opt).compile(
            path.read_text(encoding="utf-8"), inputs=args.input
        )
        data = result.as_dict()
    except (CompilerError, CodeGenError, VMError) as error:
        print(f"\n[COMPILATION FAILED] {error}", file=sys.stderr)
        return 1

    reports = [
        (args.tokens, "PHASE 2 | LEXICAL ANALYSIS — TOKENS", data["tokens"]),
        (args.ast, "PHASE 3 | SYNTAX ANALYSIS — ABSTRACT SYNTAX TREE", data["ast"]),
        (args.symbols, "PHASE 4 | SEMANTIC ANALYSIS — SYMBOL TABLE", data["symbols"]),
        (args.tac, "PHASE 5/6 | OPTIMIZED THREE-ADDRESS CODE", data["tac"]),
        (args.target, "PHASE 7 | TARGET INSTRUCTIONS", data["target"]),
    ]
    for enabled, title, content in reports:
        if enabled:
            print_section(title, content)

    if args.compare_tac:
        print_section("PHASE 5 | THREE-ADDRESS CODE BEFORE OPTIMIZATION", data["original_tac"])
        print_section("PHASE 6 | THREE-ADDRESS CODE AFTER OPTIMIZATION", data["tac"])

    print_section("PROGRAM EXECUTION OUTPUT", "\n".join(data["output"]) if data["output"] else "Program completed without PRINT/SHOW output.")
    print_section(
        "COMPILATION SUMMARY",
        "Status                 : SUCCESS\n"
        f"Optimization           : {'ON' if not args.no_opt else 'OFF'}\n"
        f"Generated TAC lines    : {len(data['tac'].splitlines())}\n"
        f"Generated instructions : {len(data['target'].splitlines())}\n"
        f"Allocated registers    : {len(data['registers'])}\n"
        f"Instruction cost       : {data['cost']}"
    )
    print("\nCompilation and execution finished successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
