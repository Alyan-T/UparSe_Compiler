# UparSe — Undergraduate Compiler Construction Project

**Current interface version: 1.1**

UparSe is a small programming language and a seven-phase compiler written in Python. It compiles `.upr` source programs into a custom register-machine instruction set and executes those instructions in a Python virtual machine.

## Architecture

```text
.upr source -> Lexer -> Parser/AST -> Semantic Analysis
            -> TAC -> Optimizer -> Target Code Generator -> UparSe VM
```

The `compiler/` package coordinates the phases and retains each intermediate representation. `main.py` is only a CLI adapter; `ui/app.py` is only an optional interface. Phase algorithms remain in their own packages.

## Run

Requires Python 3.10 or later. The compiler uses only the Python standard library.

```bash
python --version
python main.py tests/valid_programs/new_syntax_demo.upr
```

## Inspect compiler phases

```bash
python main.py tests/valid_programs/new_syntax_demo.upr --tokens --ast --symbols --compare-tac --target
python main.py tests/valid_programs/vm_valid_04.upr --input 10
python main.py tests/valid_programs/new_syntax_demo.upr --no-opt
```

Available options:
- `--tokens`: lexical token stream
- `--ast`: abstract syntax tree
- `--symbols`: symbol table
- `--tac`: optimized Three-Address Code
- `--compare-tac`: original and optimized TAC
- `--target`: custom target instructions
- `--no-opt`: skip optimization
- `--input`: values supplied to INPUT/READ statements
- `--version`: display the compiler version

## Run tests

```bash
python run_all.py
```

Or run one phase test file, for example `python tests/test_lexer.py`.

## Project structure

| Folder | Purpose |
|---|---|
| `compiler/` | Pipeline orchestration and compilation result |
| `language/` | UparSe keywords and BNF grammar |
| `common/` | Shared tokens and compiler errors |
| `lexer/` | Scanner and source buffer |
| `parser/` | Recursive-descent parser and AST |
| `semantic/` | Symbol table, scope/type checks and AST DAG |
| `intermediate/` | Three-Address Code |
| `optimizer/` | Basic blocks, CFG and optimization passes |
| `target/` | Target instruction set, code generation and VM |
| `tests/` | Valid/invalid source programs and phase tests |
| `documentation/` | Architecture, phase guide, coverage and viva notes |
| `ui/` | Optional Streamlit interface |

## Documentation order

1. `documentation/architecture.md`
2. `documentation/language_specification.md`
3. `language/grammar.txt`
4. `documentation/requirement_checklist.md`
5. `documentation/phase_guide.md`
6. `documentation/viva_questions.md`

## Important academic note

The university assignment includes theory and demonstration requirements beyond the compiler's current executable path. The coverage checklist explicitly marks which features are implemented and which topics still need separate demonstrations or further implementation. In particular, the runnable parser is recursive descent; LR-family parsing tables and a general SDD/SDT engine are not runtime features of this version. Review the checklist before the viva and do not claim an unimplemented feature.

All three group members should understand the complete project, contribute to implementation/testing/documentation, and be ready to demonstrate the complete pipeline. External tools/libraries must be acknowledged as required by the course instructions.

## Updated UparSe syntax (preferred)

The lexer now accepts a slightly revised set of source keywords: `START`,
`INTEGER`, `DECIMAL`, `CHARACTER`, `TEXT`, `BOOLEAN`, `FUNCTION`,
`GIVEBACK`, `WHEN`, `OTHERWISE`, `SHOW`, and `INPUT`. The previous spellings
remain accepted for compatibility. Both forms produce the same internal tokens,
so the parser and remaining compiler phases do not need a risky rewrite.

Example program: `tests/valid_programs/new_syntax_demo.upr`

Run it with:

```bash
python main.py tests/valid_programs/new_syntax_demo.upr --tokens --ast --compare-tac --target
```

See `documentation/language_specification.md` and `language/grammar.txt` for
the keyword mapping and formal grammar.


## Version 1.1 output improvements

The command-line interface now uses consistent report sections, identifies the compiler phase for each report, shows whether optimization is enabled, and ends with a compilation summary. The Streamlit interface uses the revised START/INTEGER/SHOW syntax in its starter example and includes separate tabs for tokens, AST, symbol table, optimized TAC, before/after optimization, target instructions, registers, and program output. These are presentation changes; the compiler's underlying phase algorithms remain unchanged.

Check the version with `python main.py --version`.
