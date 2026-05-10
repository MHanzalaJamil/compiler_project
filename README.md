# NovaLang Compiler

A complete compiler for the NovaLang language, implemented in Python.
All six compilation phases are implemented as standalone, independently runnable scripts.

## Project Structure

```
Compiler_Project/
├── Phase1_Lexical/
│   └── lexer.py
├── Phase2_Syntax/
│   └── parser.py
├── Phase3_Semantic/
│   └── semantic.py
├── Phase4_ICG/
│   └── icg.py
├── Phase5_Optimization/
│   └── optimizer.py
├── Phase6_CodeGeneration/
│   └── codegen.py
├── TestCases/
│   ├── test_main.txt
│   ├── test_arithmetic.txt
│   ├── test_loop.txt
│   └── test_errors.txt
├── Documentation/
│   ├── Grammar.txt
│   └── Documentation.txt
└── README.md
```

## How to Run

Each phase takes a source file as input:

```bash
python Phase1_Lexical/lexer.py          TestCases/test_main.txt
python Phase2_Syntax/parser.py          TestCases/test_main.txt
python Phase3_Semantic/semantic.py      TestCases/test_main.txt
python Phase4_ICG/icg.py               TestCases/test_main.txt
python Phase5_Optimization/optimizer.py TestCases/test_main.txt
python Phase6_CodeGeneration/codegen.py TestCases/test_main.txt
```

Requirements: Python 3.6+

## Language Features

- Variable declarations: `let:int x = 5`
- Constants: `const PI = 3.14`
- Types: `int`, `float`, `string`, `bool`
- Conditions: `if ... { } else { }`
- Loops: `loop condition { }`
- Built-ins: `put()`, `len()`, `toInt()`, `toFloat()`, `input()`
- Control flow: `break`, `continue`

## Phases

| Phase | Script | Description |
|-------|--------|-------------|
| 1 | lexer.py | Tokenizes source code |
| 2 | parser.py | RDP syntax validation |
| 3 | semantic.py | Type checking + symbol table |
| 4 | icg.py | Three Address Code generation |
| 5 | optimizer.py | Constant folding, copy propagation, CSE, dead code elimination |
| 6 | codegen.py | x86-style assembly output |
