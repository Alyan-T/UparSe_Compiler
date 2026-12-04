# UparSe Viva Preparation

## Core questions

**1. What is a compiler?**  
A compiler translates a program from a source language into another target representation while detecting errors.

**2. What is the difference between a token and a lexeme?**  
A lexeme is the actual text, such as `count`; a token is its category, such as `ID`.

**3. Why is a symbol table needed?**  
It stores identifier information such as name, type, scope and function details so semantic checks can be performed.

**4. What is an AST?**  
An abstract syntax tree represents the meaningful structure of a program without retaining every grammar punctuation token.

**5. Why use intermediate code?**  
TAC separates source-language parsing from target-machine instruction generation and makes optimization easier.

**6. What is a basic block?**  
A maximal straight-line instruction sequence with one entry and one exit.

**7. What does constant folding do?**  
It evaluates a constant expression during compilation, for example `3 * 4` becomes `12`.

**8. What is common subexpression elimination?**  
It avoids calculating the same expression more than once when its operands have not changed.

**9. What is register allocation?**  
It maps program values/temporaries to available machine registers.

**10. Why does UparSe use a virtual machine?**  
It provides a small, controlled target instruction set that can be executed and demonstrated without depending on a real CPU assembler.

## Questions about design decisions

**Why recursive descent?**  
It is readable, maps naturally to grammar nonterminals and is suitable for an LL(1)-style grammar.

**How is dangling else avoided?**  
The grammar requires each IF branch to be a brace-delimited block.

**Why is assignment right-associative?**  
The assignment production recurses on its right side, so `a = b = 5` groups as `a = (b = 5)`.

**What is the difference between syntax and semantic errors?**  
A syntax error violates grammar; a semantic error may be grammatically valid but violates language rules, such as using an undeclared variable.

**Does optimization change program output?**  
It should not. It changes the intermediate instructions while preserving observable behaviour.

**What is the limitation of register allocation?**  
The current allocator assigns first-free registers and reports an error when the register limit is exceeded; spilling is not implemented.

## Be precise about topics not implemented as runtime features
The current runnable parser is recursive descent; it does not switch among LR(0), SLR(1), CLR(1), and LALR(1). The current semantic analyzer does not run a general SDD/SDT attribute engine. Do not claim machine-dependent optimization or polymorphism unless you add and test those features. Prepare FIRST/FOLLOW and parsing-table examples separately if required by the instructor.
