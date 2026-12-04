# Seven-Phase Demonstration Guide

This guide explains what to show and what to say in a viva. Start with one short `.upr` program and follow the same source through all phases.

## Phase 1 — Language specification
**Show:** `language/grammar.txt`.

Explain that UparSe is the group's designed language. Its grammar defines keywords, identifiers, literals, declarations, statements, functions, arrays and expressions. The syntax grammar is context-free (Type 2): productions have one nonterminal on the left and nested blocks/parentheses require a stack. Lexical token patterns are regular (Type 3).

**Viva point:** precedence is encoded by expression levels. Multiplication is parsed below unary expressions but above addition; assignment is right-associative. Braced IF branches avoid dangling-else ambiguity.

## Phase 2 — Lexical analysis
**Show:** `lexer/lexer.py`, `lexer/source_buffer.py`, and `--tokens`.

Explain: the scanner reads characters, skips whitespace/comments, recognizes the longest valid operator, distinguishes reserved words from identifiers, creates tokens with line/column positions and appends EOF. A lexeme is the actual character sequence; a token is its category/type. Invalid character sequences produce a lexical error.

Command:
```bash
python main.py tests/valid_programs/vm_valid_01.upr --tokens
```

## Phase 3 — Syntax analysis
**Show:** `parser/parser.py`, `parser/ast.py`, and `--ast`.

Explain: recursive-descent parsing has a method for each grammar level. It consumes tokens and creates AST nodes. The AST removes unnecessary punctuation and represents program structure. A syntax error is reported when the current token cannot continue the expected production.

Command:
```bash
python main.py tests/valid_programs/parser_valid_01.upr --ast
```

**Important distinction:** the runnable parser is recursive descent. LR(0), SLR(1), CLR(1), LALR(1), FIRST/FOLLOW and full LL(1) table construction are not alternate parser modes in this codebase. Prepare those as separate paper/table demonstrations if your instructor expects them.

## Phase 4 — Semantic analysis and syntax-directed translation
**Show:** `semantic/semantic.py`, `semantic/symbol_table.py`, `semantic/dag.py`, and `--symbols`.

Explain: parsing checks grammatical structure, while semantic analysis checks meaning. The symbol table records names, kinds, types and scope. The analyzer detects undeclared/redeclared identifiers, invalid operations, incompatible types, invalid function calls/returns and invalid control statements. The checked AST is passed to TAC generation.

Command:
```bash
python main.py tests/valid_programs/semantic_valid_01.upr --symbols --ast
```

**Attribute example to explain:** for `x = a + 4`, the expression's type is computed from the types of `a` and `4`; the assignment then checks whether that expression type can be assigned to `x`. This is a conceptual attribute-rule explanation, not a claim that a separate SDD/SDT interpreter is implemented.

## Phase 5 — Intermediate code generation
**Show:** `intermediate/tac.py` and `--compare-tac`.

Explain: complex expressions are broken into simple instructions with temporary names. Labels and conditional/unconditional jumps represent control flow. TAC is independent of the final target instruction set.

Command:
```bash
python main.py tests/valid_programs/tac_valid_01.upr --compare-tac
```

## Phase 6 — Code optimization
**Show:** `optimizer/basic_blocks.py`, `optimizer/optimizer.py`, `optimizer/dag_opt.py`, and before/after TAC.

Explain: leaders divide TAC into basic blocks. The CFG connects blocks. Constant folding evaluates constant expressions at compile time; propagation replaces known values; CSE reuses repeated expressions; dead-code elimination removes unused pure calculations. Optimization should preserve program output.

Command:
```bash
python main.py tests/valid_programs/opt_valid_01.upr --compare-tac
```

Then run the same source with `--no-opt` and compare output.

## Phase 7 — Target code generation
**Show:** `target/isa.py`, `target/codegen.py`, `target/vm.py`, and `--target`.

Explain: each TAC operation is selected/mapped to a custom VM instruction. The generator assigns registers and estimates instruction cost. The VM executes the target instructions, so the compiler demonstrates an end-to-end translation rather than stopping at printed TAC.

Command:
```bash
python main.py tests/valid_programs/vm_valid_01.upr --target
```

## Suggested 5-minute live demo
1. Compile a valid program with `--tokens --ast --symbols --compare-tac --target`.
2. Point out one token, one AST node, one symbol, one TAC temporary and its target register.
3. Compile a lexical-invalid program and show the scanner error.
4. Compile a semantic-invalid program and show the type/name error.
5. Run an input example with `--input` to demonstrate READ.
6. Explain one optimization by comparing TAC before and after.
