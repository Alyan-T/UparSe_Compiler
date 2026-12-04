# UparSe Language Specification (Updated Syntax)

UparSe uses a readable, keyword-based syntax. The preferred spellings below
are recognized by the lexer and mapped to the compiler's existing token types.
Legacy spellings are also accepted to avoid breaking existing examples.

## Program form
A program begins with `START`, its identifier, and a braced body.

```text
START Demo {
    INTEGER age = 20;
    WHEN (age >= 18) {
        SHOW("Eligible");
    } OTHERWISE {
        SHOW("Not eligible");
    }
}
```

## Preferred keywords

| Purpose | Preferred UparSe spelling | Previous spelling (also accepted) |
|---|---|---|
| Program start | `START` | `PROGRAM` |
| Integer | `INTEGER` | `INT` |
| Floating point | `DECIMAL` | `FLOAT` |
| Character | `CHARACTER` | `CHAR` |
| String | `TEXT` | `STRING` |
| Boolean | `BOOLEAN` | `BOOL` |
| Function | `FUNCTION` | `FUNC` |
| Return | `GIVEBACK` | `RETURN` |
| If | `WHEN` | `IF` |
| Else | `OTHERWISE` | `ELSE` |
| Output | `SHOW` | `PRINT` |
| Input | `INPUT` | `READ` |

## Other constructs
`SWITCH`, `CASE`, `DEFAULT`, `FOR`, `WHILE`, `DO`, `BREAK`, `CONTINUE`,
`AND`, `OR`, and `NOT` retain their existing spellings. Arithmetic, relational,
assignment operators, arrays, function parameters, and punctuation are unchanged.

## Compatibility note
The parser uses stable internal token names. For example, `WHEN` is emitted as
the existing `IF` token, and `INTEGER` as the existing `INT` token. This keeps
the change small and avoids rewriting AST, semantic analysis, TAC, optimization,
or target-code generation. The full BNF terminal list and productions remain in
`../language/grammar.txt`; see its preferred-lexeme mapping section.
