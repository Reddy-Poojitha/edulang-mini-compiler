# EduLang Mini Compiler (Python)

This project implements a **Mini Compiler and Execution Engine** for a custom educational programming language called **EduLang** using Python.

The compiler demonstrates all major phases of a classical compiler pipeline including:

- Lexical Analysis
- Syntax Analysis (Recursive Descent Parser)
- Abstract Syntax Tree (AST) Generation
- Semantic Analysis
- Three Address Code (TAC) Generation
- Code Optimization
- Target Code Generation
- Execution Engine (Interpreter)

This project is designed for academic learning of **Compiler Design concepts**.

---

## EduLang Language Rules

EduLang is a simple keyword-based structured programming language.

### General Rules

- Each statement must be written on a new line
- Variables must be declared before use
- Only numeric variables (int / float) are supported
- Blocks must start with `START` and end with `STOP`
- Keywords are case-sensitive
- Expressions support arithmetic and relational operators
- Nested conditions and loops are supported

---

## Simplified Grammar


program → statement*

statement → var_decl
| display_stmt
| check_stmt
| repeat_stmt

var_decl → VAR identifier = expression

display_stmt → DISPLAY expression

check_stmt → CHECK condition START statement* STOP
OTHERWISE START statement* STOP

repeat_stmt → REPEAT condition START statement* STOP

condition → expression relational_operator expression

expression → term ((+ | -) term)*

term → factor ((* | /) factor)*

factor → NUMBER | IDENTIFIER | (expression)


---

## Supported Operators

### Arithmetic Operators

/

### Relational Operators


< > == != <= >=


---

## EduLang Example Programs

### Variable Declaration


VAR x = 5
VAR y = 10


### Arithmetic Expression


VAR z = x + y * 2


### Display Output


DISPLAY z


### Conditional Statement


CHECK x < y

START

VAR z = x + y

DISPLAY z

STOP

OTHERWISE

START

VAR z = x - y

DISPLAY z

STOP


### Loop Statement


REPEAT x < 5

START

VAR x = x + 1

STOP


---

## Compiler Phases Implemented

### Phase 1: Lexical Analysis

Tokenizes source code into:

- KEYWORD
- IDENTIFIER
- NUMBER
- OPERATOR
- SYMBOL

---

### Phase 2: Syntax Analysis

Builds an **Abstract Syntax Tree (AST)** using recursive descent parsing.

Supports:

- variable declarations
- expressions
- conditions
- loops
- nested blocks

---

### Phase 3: Semantic Analysis

Performs:

- symbol table generation
- undeclared variable detection
- duplicate declaration warnings
- division-by-zero detection (constant expressions)

---

### Phase 4: Intermediate Code Generation

Generates **Three Address Code (TAC)**.

Example:


VAR c = a + b * 2


Converted to:


t1 = b * 2

t2 = a + t1

c = t2


---

### Phase 5: Code Optimization

Implements:

**Constant Folding**


VAR x = 5 + 3


becomes


VAR x = 8


**Copy Propagation**


t1 = 5

x = t1


becomes


x = 5


**Dead Temporary Variable Elimination**

Removes unused temporary variables.

---

### Phase 6: Target Code Generation

Generates pseudo assembly instructions:


LOAD
STORE
ADD
SUB
MUL
DIV
CMP_LT
CMP_GT
CMP_EQ
CMP_NEQ
CMP_LE
CMP_GE
JMP
JZ
LABEL
PRINT


---

### Phase 7: Execution Engine

Executes optimized Three Address Code and produces final output.

Supports:

- expression evaluation
- conditional execution
- loop execution
- variable updates
- DISPLAY output

---

## How to Run the Compiler

### Method 1: Run Using File Input

Create:


program.txt


Example:


VAR a = 5

VAR b = 10

VAR c = a + b * 2

DISPLAY c


Run:


python edulang_compiler.py program.txt


---

### Method 2: Run Using Keyboard Input

Run:


python edulang_compiler.py


Enter EduLang program and press ENTER on an empty line to execute.

---

## Compiler Output Includes

For each input program:


TOKENS
AST
SYMBOL TABLE
THREE ADDRESS CODE
OPTIMIZED CODE
TARGET CODE
PROGRAM OUTPUT
FINAL MEMORY STATE


---

## Example Execution

### Input
VAR i = 0

VAR sum = 0

REPEAT i < 5

START

VAR i = i + 1

VAR sum = sum + i

STOP

DISPLAY sum


### Output
<img src="images/output_1.jpeg" width="600">
<img src="images/output_2.jpeg" width="600">
<img src="images/output_3.jpeg" width="500">
<img src="images/output_4.jpeg" width="550">



---
### Input 
# Student Result with Error

VAR marks = 65

DISPLAY marks

DISPLAY grade

### Output
<img src="images/output_5.jpeg" width="600">

## Project Structure


edulang-mini-compiler/
│
├── edulang_compiler.py
├── program.txt
└── README.md


---

## Technologies Used

- Python
- Regular Expressions
- Compiler Design Concepts
- Abstract Syntax Trees (AST)
- Three Address Code (TAC)

---
