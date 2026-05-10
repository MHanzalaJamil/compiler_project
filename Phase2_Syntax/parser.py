import re
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Phase1_Lexical'))
from lexer import tokenize

class Parser:

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self.output = []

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
        t, v, line = tok

        if expected_type and t != expected_type:
            self.error(f'Expected token type "{expected_type}" but got "{t}" ("{v}")', line)

        if expected_value and v != expected_value:
            self.error(f'Expected "{expected_value}" but got "{v}"', line)

        self.pos += 1
        return tok

    def error(self, msg, line):
        print(f'\nSyntax Error at line {line}: {msg}')
        sys.exit(1)

    def log(self, msg):
        self.output.append(msg)

    def parse(self):
        self.log('Starting Syntax Analysis (Recursive Descent Parser)')
        self.log('=' * 50)
        self.parse_program()
        self.log('=' * 50)
        self.log('Syntax Analysis Successful: No Syntax Errors Found.')
        for line in self.output:
            print(line)

    def parse_program(self):
        self.log('Rule: program -> statements')
        while self.peek_type() != 'EOF':
            self.parse_statement()

    def parse_statement(self):
        t = self.peek_type()
        v = self.peek_value()

        if t == 'KEYWORD' and v == 'let':
            self.parse_declaration()
        elif t == 'KEYWORD' and v == 'const':
            self.parse_const()
        elif t == 'KEYWORD' and v == 'if':
            self.parse_if()
        elif t == 'KEYWORD' and v == 'loop':
            self.parse_loop()
        elif t == 'FUNCTION' and v == 'put':
            self.parse_put()
        elif t == 'FUNCTION' and v in ('len', 'toInt', 'toFloat', 'input'):
            self.parse_builtin_call()
        elif t == 'KEYWORD' and v == 'break':
            self.log('Rule: statement -> break')
            self.consume('KEYWORD', 'break')
        elif t == 'KEYWORD' and v == 'continue':
            self.log('Rule: statement -> continue')
            self.consume('KEYWORD', 'continue')
        elif t == 'IDENTIFIER':
            self.parse_assignment()
        else:
            self.error(f'Unexpected token "{v}"', self.current()[2])

    def parse_declaration(self):
        self.log('Rule: declaration -> let : TYPE IDENTIFIER = expression')
        self.consume('KEYWORD', 'let')
        self.consume('COLON')
        self.consume('TYPE')
        self.consume('IDENTIFIER')
        self.consume('ASSIGN')
        self.parse_expression()

    def parse_const(self):
        self.log('Rule: declaration -> const IDENTIFIER = expression')
        self.consume('KEYWORD', 'const')
        self.consume('IDENTIFIER')
        self.consume('ASSIGN')
        self.parse_expression()

    def parse_assignment(self):
        self.log('Rule: assignment -> IDENTIFIER = expression')
        self.consume('IDENTIFIER')
        self.consume('ASSIGN')
        self.parse_expression()

    def parse_put(self):
        self.log('Rule: put_statement -> put ( expression )')
        self.consume('FUNCTION', 'put')
        self.consume('LPAREN')
        self.parse_expression()
        self.consume('RPAREN')

    def parse_builtin_call(self):
        name = self.peek_value()
        self.log(f'Rule: builtin_call -> {name} ( expression )')
        self.consume('FUNCTION')
        self.consume('LPAREN')
        if self.peek_type() != 'RPAREN':
            self.parse_expression()
        self.consume('RPAREN')

    def parse_if(self):
        self.log('Rule: if_statement -> if condition { statements }')
        self.consume('KEYWORD', 'if')
        self.parse_condition()
        self.consume('LBRACE')
        while self.peek_type() not in ('RBRACE', 'EOF'):
            self.parse_statement()
        if self.peek_type() == 'EOF':
            self.error('Missing closing "}"', self.current()[2])
        self.consume('RBRACE')

        if self.peek_type() == 'KEYWORD' and self.peek_value() == 'else':
            self.log('Rule: else_statement -> else { statements }')
            self.consume('KEYWORD', 'else')
            self.consume('LBRACE')
            while self.peek_type() not in ('RBRACE', 'EOF'):
                self.parse_statement()
            if self.peek_type() == 'EOF':
                self.error('Missing closing "}" for else block', self.current()[2])
            self.consume('RBRACE')

    def parse_loop(self):
        self.log('Rule: loop_statement -> loop condition { statements }')
        self.consume('KEYWORD', 'loop')
        self.parse_condition()
        self.consume('LBRACE')
        while self.peek_type() not in ('RBRACE', 'EOF'):
            self.parse_statement()
        if self.peek_type() == 'EOF':
            self.error('Missing closing "}" for loop', self.current()[2])
        self.consume('RBRACE')

    def parse_condition(self):
        self.log('Rule: condition -> expression REL_OP expression')
        self.parse_expression()
        self.consume('REL_OP')
        self.parse_expression()

    def parse_expression(self):
        self.log('Rule: expression -> term expression_prime')
        self.parse_term()
        while self.peek_type() == 'ARITH_OP' and self.peek_value() in ('+', '-'):
            self.log('Rule: expression_prime -> ARITH_OP term expression_prime')
            self.consume('ARITH_OP')
            self.parse_term()

    def parse_term(self):
        self.log('Rule: term -> factor term_prime')
        self.parse_factor()
        while self.peek_type() == 'ARITH_OP' and self.peek_value() in ('*', '/'):
            self.log('Rule: term_prime -> ARITH_OP factor term_prime')
            self.consume('ARITH_OP')
            self.parse_factor()

    def parse_factor(self):
        t = self.peek_type()
        v = self.peek_value()

        if t == 'IDENTIFIER':
            self.log(f'Rule: factor -> IDENTIFIER ({v})')
            self.consume('IDENTIFIER')
        elif t == 'INTEGER':
            self.log(f'Rule: factor -> INTEGER ({v})')
            self.consume('INTEGER')
        elif t == 'FLOAT':
            self.log(f'Rule: factor -> FLOAT ({v})')
            self.consume('FLOAT')
        elif t == 'STRING':
            self.log(f'Rule: factor -> STRING ({v})')
            self.consume('STRING')
        elif t == 'BOOLEAN':
            self.log(f'Rule: factor -> BOOLEAN ({v})')
            self.consume('BOOLEAN')
        elif t == 'FUNCTION':
            name = v
            self.log(f'Rule: factor -> FUNCTION_CALL {name}()')
            self.consume('FUNCTION')
            self.consume('LPAREN')
            if self.peek_type() != 'RPAREN':
                self.parse_expression()
            self.consume('RPAREN')
        elif t == 'LPAREN':
            self.log('Rule: factor -> ( expression )')
            self.consume('LPAREN')
            self.parse_expression()
            self.consume('RPAREN')
        else:
            self.error(f'Unexpected token "{v}" in expression', self.current()[2])


def main():
    if len(sys.argv) != 2:
        print('Usage: python parser.py <input_file>')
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

    parser = Parser(tokens)
    parser.parse()


if __name__ == '__main__':
    main()
