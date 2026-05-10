import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Phase1_Lexical'))
from lexer import tokenize

class SymbolTable:

    def __init__(self):
        self.scopes = [{}]

    def enter_scope(self):
        self.scopes.append({})

    def exit_scope(self):
        if len(self.scopes) > 1:
            self.scopes.pop()

    def declare(self, name, dtype, line, is_const=False):
        current = self.scopes[-1]
        if name in current:
            return False, f'Semantic Error at line {line}: Variable "{name}" already declared in this scope.'
        current[name] = {'type': dtype, 'line': line, 'const': is_const, 'initialized': True}
        return True, None

    def lookup(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    def is_const(self, name):
        info = self.lookup(name)
        return info and info.get('const', False)

    def display(self):
        lines = []
        lines.append('\n' + '=' * 50)
        lines.append('SYMBOL TABLE')
        lines.append('=' * 50)
        for i, scope in enumerate(self.scopes):
            lines.append(f'Scope Level {i}:')
            if not scope:
                lines.append('  (empty)')
            for name, info in scope.items():
                const_tag = ' [CONST]' if info['const'] else ''
                lines.append(f'  {name:<15} Type: {info["type"]:<8} Declared at line: {info["line"]}{const_tag}')
        return '\n'.join(lines)


class SemanticAnalyzer:

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self.symbol_table = SymbolTable()
        self.errors = []
        self.warnings = []

    def current(self):
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return ('EOF', 'EOF', self.tokens[-1][2] if self.tokens else 0)

    def peek_type(self):
        return self.current()[0]

    def peek_value(self):
        return self.current()[1]

    def consume(self, expected_type=None, expected_value=None):
        tok = self.current()
        self.pos += 1
        return tok

    def error(self, msg):
        self.errors.append(msg)

    def analyze(self):
        self.analyze_program()
        print(self.symbol_table.display())
        print('\n' + '=' * 50)
        print('SEMANTIC ANALYSIS RESULTS')
        print('=' * 50)
        if self.errors:
            for e in self.errors:
                print(e)
            print(f'\nSemantic Analysis Failed: {len(self.errors)} error(s) found.')
        else:
            print('Semantic Analysis Successful: No Semantic Errors Found.')

    def analyze_program(self):
        while self.peek_type() != 'EOF':
            self.analyze_statement()

    def analyze_statement(self):
        t = self.peek_type()
        v = self.peek_value()

        if t == 'KEYWORD' and v == 'let':
            self.analyze_declaration()
        elif t == 'KEYWORD' and v == 'const':
            self.analyze_const()
        elif t == 'KEYWORD' and v == 'if':
            self.analyze_if()
        elif t == 'KEYWORD' and v == 'loop':
            self.analyze_loop()
        elif t == 'FUNCTION' and v == 'put':
            self.analyze_put()
        elif t == 'FUNCTION':
            self.analyze_builtin_expr()
        elif t == 'KEYWORD' and v in ('break', 'continue'):
            self.consume()
        elif t == 'IDENTIFIER':
            self.analyze_assignment()
        else:
            tok = self.current()
            self.error(f'Semantic Error at line {tok[2]}: Unexpected token "{v}"')
            self.consume()

    def analyze_declaration(self):
        self.consume('KEYWORD', 'let')
        self.consume('COLON')
        type_tok = self.consume('TYPE')
        declared_type = type_tok[1]
        name_tok = self.consume('IDENTIFIER')
        name = name_tok[1]
        line = name_tok[2]
        self.consume('ASSIGN')
        expr_type = self.analyze_expression()

        ok, err = self.symbol_table.declare(name, declared_type, line)
        if not ok:
            self.error(err)
            return

        if expr_type and declared_type != expr_type:
            if not (declared_type == 'float' and expr_type == 'int'):
                self.error(
                    f'Semantic Error at line {line}: Type mismatch: '
                    f'variable "{name}" declared as "{declared_type}" '
                    f'but assigned "{expr_type}".'
                )

    def analyze_const(self):
        self.consume('KEYWORD', 'const')
        name_tok = self.consume('IDENTIFIER')
        name = name_tok[1]
        line = name_tok[2]
        self.consume('ASSIGN')
        expr_type = self.analyze_expression()
        ok, err = self.symbol_table.declare(name, expr_type or 'unknown', line, is_const=True)
        if not ok:
            self.error(err)

    def analyze_assignment(self):
        name_tok = self.consume('IDENTIFIER')
        name = name_tok[1]
        line = name_tok[2]
        self.consume('ASSIGN')
        expr_type = self.analyze_expression()

        info = self.symbol_table.lookup(name)
        if info is None:
            self.error(f'Semantic Error at line {line}: Variable "{name}" used before declaration.')
            return

        if info.get('const'):
            self.error(f'Semantic Error at line {line}: Cannot reassign constant "{name}".')
            return

        if expr_type and info['type'] != expr_type:
            if not (info['type'] == 'float' and expr_type == 'int'):
                self.error(
                    f'Semantic Error at line {line}: Type mismatch in assignment to '
                    f'"{name}": expected "{info["type"]}", got "{expr_type}".'
                )

    def analyze_put(self):
        self.consume('FUNCTION', 'put')
        self.consume('LPAREN')
        self.analyze_expression()
        self.consume('RPAREN')

    def analyze_builtin_expr(self):
        self.consume('FUNCTION')
        self.consume('LPAREN')
        if self.peek_type() != 'RPAREN':
            self.analyze_expression()
        self.consume('RPAREN')

    def analyze_if(self):
        self.consume('KEYWORD', 'if')
        self.analyze_condition()
        self.consume('LBRACE')
        self.symbol_table.enter_scope()
        while self.peek_type() not in ('RBRACE', 'EOF'):
            self.analyze_statement()
        self.symbol_table.exit_scope()
        if self.peek_type() == 'RBRACE':
            self.consume()

        if self.peek_type() == 'KEYWORD' and self.peek_value() == 'else':
            self.consume()
            self.consume('LBRACE')
            self.symbol_table.enter_scope()
            while self.peek_type() not in ('RBRACE', 'EOF'):
                self.analyze_statement()
            self.symbol_table.exit_scope()
            if self.peek_type() == 'RBRACE':
                self.consume()

    def analyze_loop(self):
        self.consume('KEYWORD', 'loop')
        self.analyze_condition()
        self.consume('LBRACE')
        self.symbol_table.enter_scope()
        while self.peek_type() not in ('RBRACE', 'EOF'):
            self.analyze_statement()
        self.symbol_table.exit_scope()
        if self.peek_type() == 'RBRACE':
            self.consume()

    def analyze_condition(self):
        self.analyze_expression()
        self.consume('REL_OP')
        self.analyze_expression()

    def analyze_expression(self):
        left_type = self.analyze_term()
        while self.peek_type() == 'ARITH_OP' and self.peek_value() in ('+', '-'):
            self.consume()
            right_type = self.analyze_term()
            if left_type == 'string' or right_type == 'string':
                if self.peek_value() != '+':
                    pass
                left_type = 'string'
            elif left_type == 'float' or right_type == 'float':
                left_type = 'float'
        return left_type

    def analyze_term(self):
        left_type = self.analyze_factor()
        while self.peek_type() == 'ARITH_OP' and self.peek_value() in ('*', '/'):
            self.consume()
            right_type = self.analyze_factor()
            if left_type == 'float' or right_type == 'float':
                left_type = 'float'
        return left_type

    def analyze_factor(self):
        t = self.peek_type()
        v = self.peek_value()

        if t == 'INTEGER':
            self.consume()
            return 'int'
        elif t == 'FLOAT':
            self.consume()
            return 'float'
        elif t == 'STRING':
            self.consume()
            return 'string'
        elif t == 'BOOLEAN':
            self.consume()
            return 'bool'
        elif t == 'IDENTIFIER':
            tok = self.consume()
            name = tok[1]
            line = tok[2]
            info = self.symbol_table.lookup(name)
            if info is None:
                self.error(f'Semantic Error at line {line}: Variable "{name}" used before declaration.')
                return None
            return info['type']
        elif t == 'FUNCTION':
            name = v
            self.consume()
            self.consume('LPAREN')
            if self.peek_type() != 'RPAREN':
                self.analyze_expression()
            self.consume('RPAREN')
            if name in ('toInt',):
                return 'int'
            elif name in ('toFloat',):
                return 'float'
            elif name in ('len',):
                return 'int'
            elif name in ('input',):
                return 'string'
            return None
        elif t == 'LPAREN':
            self.consume()
            expr_type = self.analyze_expression()
            self.consume('RPAREN')
            return expr_type
        else:
            tok = self.current()
            self.error(f'Semantic Error at line {tok[2]}: Unexpected token "{v}" in expression.')
            self.consume()
            return None


def main():
    if len(sys.argv) != 2:
        print('Usage: python semantic.py <input_file>')
        sys.exit(1)

    input_file = sys.argv[1]
    try:
        with open(input_file, 'r') as f:
            source = f.read()
    except FileNotFoundError:
        print(f'Error: File "{input_file}" not found.')
        sys.exit(1)

    tokens, lex_errors = tokenize(source)

    if lex_errors:
        for e in lex_errors:
            print(e)
        sys.exit(1)

    analyzer = SemanticAnalyzer(tokens)
    analyzer.analyze()


if __name__ == '__main__':
    main()
