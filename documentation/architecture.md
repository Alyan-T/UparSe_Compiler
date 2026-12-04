# UparSe Compiler — Architecture

## Design goal
The compiler is organized as a sequence of independent transformations. Each phase accepts a well-defined representation and returns the representation needed by the next phase. The user interface and command line do not contain compiler algorithms.

## New high-level structure

```text
Source (.upr)
   |
   v
Lexer package ----------------------> Token stream
   |
   v
Parser package ---------------------> Abstract Syntax Tree (AST)
   |
   v
Semantic package -------------------> Checked AST + Symbol Table
   |
   v
Intermediate package --------------> Original Three-Address Code
   |
   v
Optimizer package -----------------> Optimized Three-Address Code
   |
   v
Target package --------------------> UparSe VM instructions
   |
   v
Virtual Machine -------------------> Program output
```

`compiler/pipeline.py` is the orchestration layer. It coordinates phases and stores every intermediate result. It does not implement token recognition, parsing, type checking, optimization, or instruction execution itself.

`main.py` is only a command-line adapter. `ui/app.py` is only a user interface. Both call the same pipeline, so compiler behaviour is not duplicated.

## Package responsibilities

| Package | Responsibility | Main representation |
|---|---|---|
| `language/` | Keywords and formal grammar | Language rules |
| `common/` | Shared token definitions and errors | Token, compiler errors |
| `lexer/` | Character scanning and tokenization | `Token` list |
| `parser/` | Recursive-descent parsing and AST nodes | AST |
| `semantic/` | Scope, symbol and type validation; expression DAG | Checked AST, symbol table |
| `intermediate/` | Three-address code generation | `TACInstr` list |
| `optimizer/` | Basic blocks, CFG and optimization passes | Optimized TAC |
| `target/` | Custom instruction selection, registers and VM | `TargetInstr` list |
| `compiler/` | Orchestration and compilation result | `CompilationResult` |

## Why this is a different architecture
The old command-line driver directly imported and called every compiler phase, and returned a loosely structured dictionary. The redesigned driver delegates the entire compilation to `CompilerPipeline`. The pipeline returns a `CompilationResult` object that keeps both original and optimized TAC, symbol information, target instructions, register assignments, cost and execution output. The UI and CLI are therefore clients of one compiler service.

This is a separation-of-concerns change, not a renaming of phase files. It also makes it possible to add a second interface or test an individual phase without changing the pipeline's presentation code.

## Error flow
Each phase raises its own compiler error (`LexerError`, `ParserError`, `SemanticError`, or target/runtime errors). The pipeline does not silently continue after an invalid program. The CLI catches known compiler errors and prints a concise diagnostic.

## Running the pipeline
From the project root:

```bash
python main.py tests/valid_programs/vm_valid_01.upr --tokens --ast --symbols --compare-tac --target
```

To bypass optimization and compare runtime behaviour:

```bash
python main.py tests/valid_programs/vm_valid_01.upr --no-opt
```
