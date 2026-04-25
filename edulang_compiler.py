#!/usr/bin/env python3
"""
EduLang Compiler & Executor
A complete educational compiler implementing all 7 phases:
  Phase 1: Lexical Analysis
  Phase 2: Syntax Analysis (AST)
  Phase 3: Semantic Analysis
  Phase 4: Intermediate Code Generation (TAC)
  Phase 5: Code Optimization
  Phase 6: Target Code Generation (Pseudo Assembly)
  Phase 7: Execution Engine
"""

import sys
import re

# ─────────────────────────────────────────────
# PHASE 1 — LEXICAL ANALYSIS
# ─────────────────────────────────────────────

KEYWORDS = {'VAR', 'DISPLAY', 'CHECK', 'START', 'STOP', 'OTHERWISE', 'REPEAT'}

TOKEN_PATTERNS = [
    ('COMMENT',    r'#.*'),   # <-- added line (handles comments)
    ('NUMBER',     r'\d+(\.\d+)?'),
    ('OPERATOR',   r'<=|>=|==|!=|[+\-*/=<>]'),
    ('SYMBOL',     r'[()]'),
    ('IDENTIFIER', r'[A-Za-z_]\w*'),
    ('SKIP',       r'[ \t]+'),
    ('NEWLINE',    r'\n'),
    ('MISMATCH',   r'.'),
]

MASTER_RE = re.compile('|'.join(f'(?P<{name}>{pat})' for name, pat in TOKEN_PATTERNS))


class Token:
    def __init__(self, kind, value, line):
        self.kind  = kind
        self.value = value
        self.line  = line

    def __repr__(self):
        return f'({self.kind}, {self.value})'


def tokenize(source: str) -> list:
    """Phase 1: Scan source text into a flat list of Token objects."""
    tokens   = []
    line_num = 1
    for mo in MASTER_RE.finditer(source):
        kind  = mo.lastgroup
        value = mo.group()
        if kind == 'SKIP' or kind=='COMMENT':
            continue
        elif kind == 'NEWLINE':
            line_num += 1
            continue
        elif kind == 'MISMATCH':
            raise SyntaxError(f'Unexpected character {value!r} on line {line_num}')
        elif kind == 'IDENTIFIER' and value in KEYWORDS:
            kind = 'KEYWORD'
        tokens.append(Token(kind, value, line_num))
    return tokens


# ─────────────────────────────────────────────
# PHASE 2 — SYNTAX ANALYSIS  (Recursive Descent → AST)
# ─────────────────────────────────────────────

class ASTNode:
    """Base class for all AST nodes."""
    pass


class ProgramNode(ASTNode):
    def __init__(self, statements):
        self.statements = statements

    def __repr__(self, indent=0):
        pad  = '  ' * indent
        body = '\n'.join(s.__repr__(indent + 1) for s in self.statements)
        return f'{pad}Program\n{body}'


class VarDeclNode(ASTNode):
    def __init__(self, name, expr):
        self.name = name
        self.expr = expr

    def __repr__(self, indent=0):
        pad = '  ' * indent
        return f'{pad}VarDecl({self.name})\n{self.expr.__repr__(indent + 1)}'


class DisplayNode(ASTNode):
    def __init__(self, expr):
        self.expr = expr

    def __repr__(self, indent=0):
        pad = '  ' * indent
        return f'{pad}Display\n{self.expr.__repr__(indent + 1)}'


class CheckNode(ASTNode):
    def __init__(self, condition, then_block, else_block):
        self.condition  = condition
        self.then_block = then_block
        self.else_block = else_block

    def __repr__(self, indent=0):
        pad      = '  ' * indent
        then_str = '\n'.join(s.__repr__(indent + 2) for s in self.then_block)
        else_str = ('\n'.join(s.__repr__(indent + 2) for s in self.else_block)
                    if self.else_block else f'{"  " * (indent + 2)}(none)')
        return (f'{pad}Check\n'
                f'{"  " * (indent + 1)}Condition:\n{self.condition.__repr__(indent + 2)}\n'
                f'{"  " * (indent + 1)}Then:\n{then_str}\n'
                f'{"  " * (indent + 1)}Else:\n{else_str}')


class RepeatNode(ASTNode):
    def __init__(self, condition, body):
        self.condition = condition
        self.body      = body

    def __repr__(self, indent=0):
        pad      = '  ' * indent
        body_str = '\n'.join(s.__repr__(indent + 2) for s in self.body)
        return (f'{pad}Repeat\n'
                f'{"  " * (indent + 1)}Condition:\n{self.condition.__repr__(indent + 2)}\n'
                f'{"  " * (indent + 1)}Body:\n{body_str}')


class BinOpNode(ASTNode):
    def __init__(self, op, left, right):
        self.op    = op
        self.left  = left
        self.right = right

    def __repr__(self, indent=0):
        pad = '  ' * indent
        return (f'{pad}BinOp({self.op})\n'
                f'{self.left.__repr__(indent + 1)}\n'
                f'{self.right.__repr__(indent + 1)}')


class NumberNode(ASTNode):
    def __init__(self, value):
        self.value = value

    def __repr__(self, indent=0):
        return '  ' * indent + f'Number({self.value})'


class IdentNode(ASTNode):
    def __init__(self, name):
        self.name = name

    def __repr__(self, indent=0):
        return '  ' * indent + f'Ident({self.name})'


class Parser:
    """Recursive-descent parser: token stream → AST."""

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos    = 0

    # ── helpers ──────────────────────────────
    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def consume(self, kind=None, value=None):
        tok = self.peek()
        if tok is None:
            raise SyntaxError('Unexpected end of input')
        if kind and tok.kind != kind:
            raise SyntaxError(
                f'Expected kind {kind}, got {tok.kind} ({tok.value!r}) on line {tok.line}')
        if value and tok.value != value:
            raise SyntaxError(
                f'Expected {value!r}, got {tok.value!r} on line {tok.line}')
        self.pos += 1
        return tok

    # ── grammar rules ────────────────────────
    def parse(self):
        stmts = []
        while self.peek() is not None:
            stmts.append(self.parse_statement())
        return ProgramNode(stmts)

    def parse_block(self):
        """Parse  START  <stmts>  STOP  block."""
        self.consume('KEYWORD', 'START')
        stmts = []
        while not (self.peek() and
                   self.peek().kind == 'KEYWORD' and
                   self.peek().value == 'STOP'):
            if self.peek() is None:
                raise SyntaxError('Unclosed START block — missing STOP')
            stmts.append(self.parse_statement())
        self.consume('KEYWORD', 'STOP')
        return stmts

    def parse_statement(self):
        tok = self.peek()
        if tok is None:
            raise SyntaxError('Unexpected end of input')
        if tok.kind == 'KEYWORD':
            if tok.value == 'VAR':       return self.parse_var_decl()
            if tok.value == 'DISPLAY':   return self.parse_display()
            if tok.value == 'CHECK':     return self.parse_check()
            if tok.value == 'REPEAT':    return self.parse_repeat()
        raise SyntaxError(f'Unexpected token {tok.value!r} on line {tok.line}')

    def parse_var_decl(self):
        self.consume('KEYWORD', 'VAR')
        name = self.consume('IDENTIFIER').value
        self.consume('OPERATOR', '=')
        expr = self.parse_expr()
        return VarDeclNode(name, expr)

    def parse_display(self):
        self.consume('KEYWORD', 'DISPLAY')
        return DisplayNode(self.parse_expr())

    def parse_check(self):
        self.consume('KEYWORD', 'CHECK')
        cond       = self.parse_expr()
        then_block = self.parse_block()
        else_block = None
        if (self.peek() and
                self.peek().kind == 'KEYWORD' and
                self.peek().value == 'OTHERWISE'):
            self.consume('KEYWORD', 'OTHERWISE')
            else_block = self.parse_block()
        return CheckNode(cond, then_block, else_block)

    def parse_repeat(self):
        self.consume('KEYWORD', 'REPEAT')
        cond = self.parse_expr()
        body = self.parse_block()
        return RepeatNode(cond, body)

    # ── expression grammar (precedence climbing) ──
    def parse_expr(self):
        return self.parse_relational()

    def parse_relational(self):
        left = self.parse_additive()
        tok  = self.peek()
        if tok and tok.kind == 'OPERATOR' and tok.value in ('<', '>', '==', '!=', '<=', '>='):
            op    = self.consume().value
            right = self.parse_additive()
            return BinOpNode(op, left, right)
        return left

    def parse_additive(self):
        left = self.parse_multiplicative()
        while True:
            tok = self.peek()
            if tok and tok.kind == 'OPERATOR' and tok.value in ('+', '-'):
                op    = self.consume().value
                right = self.parse_multiplicative()
                left  = BinOpNode(op, left, right)
            else:
                break
        return left

    def parse_multiplicative(self):
        left = self.parse_unary()
        while True:
            tok = self.peek()
            if tok and tok.kind == 'OPERATOR' and tok.value in ('*', '/'):
                op    = self.consume().value
                right = self.parse_unary()
                left  = BinOpNode(op, left, right)
            else:
                break
        return left

    def parse_unary(self):
        tok = self.peek()
        if tok and tok.kind == 'SYMBOL' and tok.value == '(':
            self.consume('SYMBOL', '(')
            expr = self.parse_expr()
            self.consume('SYMBOL', ')')
            return expr
        if tok and tok.kind == 'NUMBER':
            self.consume()
            v = float(tok.value) if '.' in tok.value else int(tok.value)
            return NumberNode(v)
        if tok and tok.kind == 'IDENTIFIER':
            self.consume()
            return IdentNode(tok.value)
        raise SyntaxError(f'Unexpected token {tok.value!r} on line {tok.line}')


# ─────────────────────────────────────────────
# PHASE 3 — SEMANTIC ANALYSIS
# ─────────────────────────────────────────────

class SemanticAnalyzer:
    """Walk the AST, build symbol table, and detect common errors."""

    def __init__(self):
        self.symbol_table = {}   # name → 'int' | 'float'
        self.errors       = []
        self.warnings     = []

    def analyze(self, node):
        if isinstance(node, ProgramNode):
            for s in node.statements:
                self.analyze(s)

        elif isinstance(node, VarDeclNode):
            if node.name in self.symbol_table:
                self.warnings.append(
                    f'Warning: Variable "{node.name}" redeclared (shadowing previous value)')
            self.analyze(node.expr)
            self._check_div_zero(node.expr)
            self.symbol_table[node.name] = (
                'float' if self._is_float_expr(node.expr) else 'int')

        elif isinstance(node, DisplayNode):
            self.analyze(node.expr)

        elif isinstance(node, CheckNode):
            self.analyze(node.condition)
            for s in node.then_block:
                self.analyze(s)
            if node.else_block:
                for s in node.else_block:
                    self.analyze(s)

        elif isinstance(node, RepeatNode):
            self.analyze(node.condition)
            for s in node.body:
                self.analyze(s)

        elif isinstance(node, BinOpNode):
            self.analyze(node.left)
            self.analyze(node.right)

        elif isinstance(node, IdentNode):
            if node.name not in self.symbol_table:
                self.errors.append(
                    f'Error: Variable "{node.name}" used before declaration')

    def _check_div_zero(self, node):
        if isinstance(node, BinOpNode):
            if (node.op == '/' and
                    isinstance(node.right, NumberNode) and
                    node.right.value == 0):
                self.errors.append(
                    'Error: Division by zero detected in constant expression')
            self._check_div_zero(node.left)
            self._check_div_zero(node.right)

    def _is_float_expr(self, node):
        if isinstance(node, NumberNode):
            return isinstance(node.value, float)
        if isinstance(node, BinOpNode):
            return (self._is_float_expr(node.left) or
                    self._is_float_expr(node.right))
        return False


# ─────────────────────────────────────────────
# PHASE 4 — INTERMEDIATE CODE GENERATION (TAC)
# ─────────────────────────────────────────────

class TACGenerator:
    """Walk the AST and emit Three-Address Code instructions."""

    def __init__(self):
        self.instructions = []
        self._temp_count  = 0
        self._label_count = 0

    def new_temp(self):
        self._temp_count += 1
        return f't{self._temp_count}'

    def new_label(self):
        self._label_count += 1
        return f'L{self._label_count}'

    def emit(self, instr):
        self.instructions.append(instr)

    def generate(self, node):
        if isinstance(node, ProgramNode):
            for s in node.statements:
                self.generate(s)

        elif isinstance(node, VarDeclNode):
            result = self.gen_expr(node.expr)
            self.emit(f'{node.name} = {result}')

        elif isinstance(node, DisplayNode):
            result = self.gen_expr(node.expr)
            self.emit(f'PRINT {result}')

        elif isinstance(node, CheckNode):
            cond     = self.gen_expr(node.condition)
            else_lbl = self.new_label()
            end_lbl  = self.new_label()
            self.emit(f'JZ {cond} {else_lbl}')
            for s in node.then_block:
                self.generate(s)
            self.emit(f'JMP {end_lbl}')
            self.emit(f'LABEL {else_lbl}')
            if node.else_block:
                for s in node.else_block:
                    self.generate(s)
            self.emit(f'LABEL {end_lbl}')

        elif isinstance(node, RepeatNode):
            start_lbl = self.new_label()
            end_lbl   = self.new_label()
            self.emit(f'LABEL {start_lbl}')
            cond = self.gen_expr(node.condition)
            self.emit(f'JZ {cond} {end_lbl}')
            for s in node.body:
                self.generate(s)
            self.emit(f'JMP {start_lbl}')
            self.emit(f'LABEL {end_lbl}')

    def gen_expr(self, node):
        if isinstance(node, NumberNode):
            return str(node.value)
        if isinstance(node, IdentNode):
            return node.name
        if isinstance(node, BinOpNode):
            left  = self.gen_expr(node.left)
            right = self.gen_expr(node.right)
            tmp   = self.new_temp()
            self.emit(f'{tmp} = {left} {node.op} {right}')
            return tmp
        raise ValueError(f'Unknown expr node: {node}')


# ─────────────────────────────────────────────
# PHASE 5 — CODE OPTIMIZATION
# ─────────────────────────────────────────────

def _is_number(s):
    """Return True if string s represents a numeric literal."""
    try:
        float(s)
        return True
    except (ValueError, TypeError):
        return False


def _num(s):
    """Parse s as a number; return int when possible."""
    v = float(s)
    return int(v) if v == int(v) else v


def constant_folding(instructions):
    """
    Constant Folding: replace  dst = num OP num  with the precomputed value.
    Only applied to arithmetic operators (+  -  *  /).
    """
    result = []
    for instr in instructions:
        m = re.match(r'^(\w+)\s*=\s*([\d.]+)\s*([+\-*/])\s*([\d.]+)$', instr)
        if m:
            dst, a, op, b = m.group(1), m.group(2), m.group(3), m.group(4)
            a, b = float(a), float(b)
            if   op == '+': val = a + b
            elif op == '-': val = a - b
            elif op == '*': val = a * b
            elif op == '/':
                if b == 0:                    # keep for runtime error
                    result.append(instr)
                    continue
                val = a / b
            val = int(val) if val == int(val) else val
            result.append(f'{dst} = {val}')
        else:
            result.append(instr)
    return result


def _collect_assigned_vars(instructions):
    """Return the set of variable names that are assigned anywhere in the TAC."""
    assigned = set()
    for instr in instructions:
        m = re.match(r'^(\w+)\s*=', instr)
        if m:
            assigned.add(m.group(1))
    return assigned


def copy_propagation(instructions):
    """
    Copy Propagation: when  dst = src  where src is a literal or a variable
    that is NEVER reassigned anywhere in the code, replace later uses of dst
    with src.

    We intentionally skip propagation for user variables that get re-assigned
    (e.g. loop counters), which prevents breaking REPEAT loops.
    """
    # Variables re-assigned more than once must not be propagated
    assign_count = {}
    for instr in instructions:
        m = re.match(r'^(\w+)\s*=', instr)
        if m:
            v = m.group(1)
            assign_count[v] = assign_count.get(v, 0) + 1

    copies  = {}   # tmp → propagated value
    result  = []
    for instr in instructions:
        # Check for simple copy: dst = src  (no operator)
        m = re.match(r'^(\w+)\s*=\s*([\w.]+)$', instr)
        if m:
            dst, src = m.group(1), m.group(2)
            # Follow any existing chain
            src = copies.get(src, src)
            # Only record copy if dst is assigned exactly once (safe to propagate)
            if assign_count.get(dst, 0) == 1:
                copies[dst] = src
            result.append(f'{dst} = {src}')
            continue

        # Substitute known copies in the rest of the instruction
        new_instr = instr
        for tmp, val in copies.items():
            new_instr = re.sub(rf'\b{re.escape(tmp)}\b', val, new_instr)
        result.append(new_instr)
    return result


def dead_temp_elimination(instructions):
    """
    Dead Temporary Elimination: remove  tN = …  instructions whose result
    is never read by any subsequent instruction.
    """
    temp_re = re.compile(r'\bt\d+\b')

    # Count how many times each tN appears as an operand (i.e. is READ)
    read_count = {}
    for instr in instructions:
        # The LHS of an assignment is a definition, not a read
        m = re.match(r'^(t\d+)\s*=', instr)
        rhs_start = m.end() if m else 0
        for t in temp_re.findall(instr[rhs_start:]):
            read_count[t] = read_count.get(t, 0) + 1

    result = []
    for instr in instructions:
        m = re.match(r'^(t\d+)\s*=', instr)
        if m and read_count.get(m.group(1), 0) == 0:
            continue   # dead — drop this instruction
        result.append(instr)
    return result


def optimize(instructions):
    """Apply all three optimisation passes in sequence."""
    instrs = constant_folding(instructions)
    instrs = copy_propagation(instrs)
    instrs = dead_temp_elimination(instrs)
    return instrs


# ─────────────────────────────────────────────
# PHASE 6 — TARGET CODE GENERATION (Pseudo Assembly)
# ─────────────────────────────────────────────

OP_TO_CMP   = {'<':  'CMP_LT', '>':  'CMP_GT', '==': 'CMP_EQ',
               '!=': 'CMP_NEQ', '<=': 'CMP_LE', '>=': 'CMP_GE'}
OP_TO_ARITH = {'+': 'ADD', '-': 'SUB', '*': 'MUL', '/': 'DIV'}


def generate_target(instructions):
    """
    Phase 6: Translate optimised TAC into pseudo-assembly instructions using
    a simple accumulator model (LOAD / STORE / ADD / SUB / MUL / DIV /
    CMP_* / JMP / JZ / LABEL / PRINT).
    """
    asm = []
    for instr in instructions:
        if instr.startswith('LABEL '):
            asm.append(instr)
            continue
        if instr.startswith('JMP '):
            asm.append(instr)
            continue
        if instr.startswith('JZ '):
            parts = instr.split()
            asm.append(f'LOAD {parts[1]}')
            asm.append(f'JZ {parts[2]}')
            continue
        if instr.startswith('PRINT '):
            asm.append(f'LOAD {instr[6:]}')
            asm.append('PRINT')
            continue

        # dst = a OP b
        m2 = re.match(r'^(\w+)\s*=\s*(\S+)\s*([+\-*/]|<=|>=|==|!=|<|>)\s*(\S+)$', instr)
        if m2:
            dst, a, op, b = m2.group(1), m2.group(2), m2.group(3), m2.group(4)
            asm.append(f'LOAD {a}')
            if op in OP_TO_ARITH:
                asm.append(f'{OP_TO_ARITH[op]} {b}')
            else:
                asm.append(f'{OP_TO_CMP[op]} {b}')
            asm.append(f'STORE {dst}')
            continue

        # dst = src  (simple copy)
        m1 = re.match(r'^(\w+)\s*=\s*(\S+)$', instr)
        if m1:
            dst, src = m1.group(1), m1.group(2)
            asm.append(f'LOAD {src}')
            asm.append(f'STORE {dst}')
            continue

        asm.append(f'; unhandled: {instr}')
    return asm


# ─────────────────────────────────────────────
# PHASE 7 — EXECUTION ENGINE
# ─────────────────────────────────────────────

class ExecutionEngine:
    """Execute optimised TAC directly, maintaining a runtime memory dictionary."""

    def __init__(self):
        self.memory = {}   # variable name → numeric value
        self.output = []   # collected PRINT output lines

    def _val(self, s):
        """Resolve a token string to its current numeric value."""
        if _is_number(s):
            return _num(s)
        if s in self.memory:
            return self.memory[s]
        raise NameError(f'Undefined variable at runtime: {s}')

    def _eval(self, a, op, b):
        """Evaluate a binary operation between two operand strings."""
        av, bv = self._val(a), self._val(b)
        if op == '+':  return av + bv
        if op == '-':  return av - bv
        if op == '*':  return av * bv
        if op == '/':
            if bv == 0:
                raise ZeroDivisionError('Runtime division by zero')
            result = av / bv
            return int(result) if result == int(result) else result
        if op == '<':  return int(av < bv)
        if op == '>':  return int(av > bv)
        if op == '==': return int(av == bv)
        if op == '!=': return int(av != bv)
        if op == '<=': return int(av <= bv)
        if op == '>=': return int(av >= bv)
        raise ValueError(f'Unknown operator: {op}')

    def execute(self, instructions):
        """Run the instruction list with a simple program-counter loop."""
        # Pre-pass: build label → instruction index map
        label_map = {}
        for i, instr in enumerate(instructions):
            if instr.startswith('LABEL '):
                label_map[instr.split()[1]] = i

        pc            = 0
        MAX_ITERS     = 1_000_000
        iteration     = 0

        while pc < len(instructions):
            if iteration > MAX_ITERS:
                raise RuntimeError(
                    'Exceeded maximum iteration limit — possible infinite loop')
            iteration += 1
            instr = instructions[pc]

            # ── LABEL (no-op at runtime) ─────────────
            if instr.startswith('LABEL '):
                pc += 1
                continue

            # ── Unconditional jump ───────────────────
            if instr.startswith('JMP '):
                pc = label_map[instr.split()[1]]
                continue

            # ── Conditional jump (jump if zero/false) ─
            if instr.startswith('JZ '):
                parts = instr.split()
                cond  = self._val(parts[1])
                if cond == 0:
                    pc = label_map[parts[2]]
                else:
                    pc += 1
                continue

            # ── Print ────────────────────────────────
            if instr.startswith('PRINT '):
                val  = self._val(instr[6:])
                disp = int(val) if isinstance(val, float) and val == int(val) else val
                self.output.append(str(disp))
                pc += 1
                continue

            # ── Binary assignment: dst = a OP b ─────
            m2 = re.match(
                r'^(\w+)\s*=\s*(\S+)\s*([+\-*/]|<=|>=|==|!=|<|>)\s*(\S+)$',
                instr)
            if m2:
                dst, a, op, b = m2.group(1), m2.group(2), m2.group(3), m2.group(4)
                self.memory[dst] = self._eval(a, op, b)
                pc += 1
                continue

            # ── Simple copy: dst = src ───────────────
            m1 = re.match(r'^(\w+)\s*=\s*(\S+)$', instr)
            if m1:
                dst, src = m1.group(1), m1.group(2)
                self.memory[dst] = self._val(src)
                pc += 1
                continue

            raise RuntimeError(f'Cannot execute instruction: {instr!r}')


# ─────────────────────────────────────────────
# MAIN — orchestrate all phases
# ─────────────────────────────────────────────

def run_compiler(source: str):
    # ══ Phase 1: Lexical Analysis ══════════════════════
    print('\n--- TOKENS ---')
    tokens = tokenize(source)

    # Print tokens in tabular format
    print(f'{"TOKEN TYPE":<15} {"VALUE":<15}')
    print('-' * 30)
    for tok in tokens:
        print(f'{tok.kind:<15} {tok.value:<15}')

    # ══ Phase 2: Syntax Analysis ═══════════════════════
    print('\n--- AST ---')
    parser = Parser(tokens)
    ast    = parser.parse()
    print(ast.__repr__())

    # ══ Phase 3: Semantic Analysis ══════════════════════
    print('\n--- SYMBOL TABLE ---')
    sem = SemanticAnalyzer()
    sem.analyze(ast)
    for w in sem.warnings:
        print(w)
    for e in sem.errors:
        print(e)
    if sem.symbol_table:
        for name, typ in sem.symbol_table.items():
            print(f'{name} : {typ}')
    else:
        print('(empty)')

    if any(s.startswith('Error') for s in sem.errors):
        print('\nCompilation aborted due to semantic errors.')
        return

    # ══ Phase 4: Three-Address Code Generation ══════════
    print('\n--- THREE ADDRESS CODE ---')
    tac_gen = TACGenerator()
    tac_gen.generate(ast)
    tac = tac_gen.instructions
    for line in tac:
        print(line)

    # ══ Phase 5: Optimisation ═══════════════════════════
    print('\n--- OPTIMIZED CODE ---')
    opt_tac = optimize(list(tac))
    for line in opt_tac:
        print(line)

    # ══ Phase 6: Target Code Generation ═════════════════
    print('\n--- TARGET CODE ---')
    asm = generate_target(opt_tac)
    for line in asm:
        print(line)

    # ══ Phase 7: Execution ══════════════════════════════
    print('\n--- PROGRAM OUTPUT ---')
    engine = ExecutionEngine()
    try:
        engine.execute(opt_tac)
    except Exception as ex:
        print(f'Runtime error: {ex}')
    for line in engine.output:
        print(line)

    print('\n--- FINAL MEMORY STATE ---')
    # Display only user-declared variables (not compiler temporaries)
    user_vars = {k: v for k, v in engine.memory.items()
                 if not re.match(r'^t\d+$', k)}
    if user_vars:
        for k, v in user_vars.items():
            disp = int(v) if isinstance(v, float) and v == int(v) else v
            print(f'{k} = {disp}')
    else:
        print('(empty)')


def main():
    if len(sys.argv) > 1:
        # Mode 1: read from file argument
        fname = sys.argv[1]
        try:
            with open(fname, 'r') as f:
                source = f.read()
        except FileNotFoundError:
            print(f'Error: File not found — {fname}')
            sys.exit(1)
    else:
        # Mode 2: interactive keyboard input
        print('Enter EduLang program (blank line to finish):')
        lines = []
        while True:
            try:
                line = input()
                if line == '':
                    break
                lines.append(line)
            except EOFError:
                break
        source = '\n'.join(lines)

    if not source.strip():
        print('No input provided.')
        sys.exit(1)

    run_compiler(source)


if __name__ == '__main__':
    main()
