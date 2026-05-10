import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Phase1_Lexical'))
from lexer import tokenize

class TACGenerator:

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self.temp_count = 0
        self.label_count = 0
        self.instructions = []

    def new_temp(self):
        self.temp_count += 1
        return f't{self.temp_count}'

    def new_label(self):
        self.label_count += 1
        return f'L{self.label_count}'

    def emit(self, op, arg1=None, arg2=None, result=None):
        self.instructions.append({
            'op': op,
            'arg1': arg1,
            'arg2': arg2,
            'result': result
        })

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

    def generate(self):
        self.generate_program()
        self.display()

    def display(self):
        print('=' * 55)
        print('INTERMEDIATE CODE GENERATION (Three Address Code)')
        print('=' * 55)
        print(f'{"#":<5} {"OP":<15} {"ARG1":<15} {"ARG2":<15} {"RESULT":<10}')
        print('-' * 55)
        for i, instr in enumerate(self.instructions):
            op = instr['op'] or ''
            arg1 = str(instr['arg1']) if instr['arg1'] is not None else '-'
            arg2 = str(instr['arg2']) if instr['arg2'] is not None else '-'
            result = str(instr['result']) if instr['result'] is not None else '-'
            print(f'{i+1:<5} {op:<15} {arg1:<15} {arg2:<15} {result:<10}')
        print('-' * 55)
        print(f'Total Instructions: {len(self.instructions)}')
        print()
        print('TAC (Readable Form):')
        print('-' * 40)
        for instr in self.instructions:
            print(self.format_instr(instr))

    def format_instr(self, instr):
        op = instr['op']
        a1 = instr['arg1']
        a2 = instr['arg2']
        res = instr['result']

        if op == 'LABEL':
            return f'{res}:'
        elif op == 'GOTO':
            return f'    goto {res}'
        elif op == 'IF_FALSE':
            return f'    if_false {a1} goto {res}'
        elif op == 'IF_TRUE':
            return f'    if_true {a1} goto {res}'
        elif op == 'ASSIGN':
            return f'    {res} = {a1}'
        elif op in ('+', '-', '*', '/'):
            return f'    {res} = {a1} {op} {a2}'
        elif op in ('==', '!=', '<', '>', '<=', '>='):
            return f'    {res} = {a1} {op} {a2}'
        elif op == 'CALL':
            return f'    {res} = call {a1}({a2})'
        elif op == 'PARAM':
            return f'    param {a1}'
        elif op == 'PRINT':
            return f'    print {a1}'
        elif op == 'DECL':
            return f'    decl {res} : {a1}'
        else:
            return f'    {op} {a1} {a2} -> {res}'

    def generate_program(self):
        while self.peek_type() != 'EOF':
            self.generate_statement()

    def generate_statement(self):
        t = self.peek_type()
        v = self.peek_value()

        if t == 'KEYWORD' and v == 'let':
            self.generate_declaration()
        elif t == 'KEYWORD' and v == 'const':
            self.generate_const()
        elif t == 'KEYWORD' and v == 'if':
            self.generate_if()
        elif t == 'KEYWORD' and v == 'loop':
            self.generate_loop()
        elif t == 'FUNCTION' and v == 'put':
            self.generate_put()
        elif t == 'FUNCTION':
            self.generate_expr()
        elif t == 'KEYWORD' and v == 'break':
            self.consume()
            self.emit('GOTO', result='BREAK_TARGET')
        elif t == 'KEYWORD' and v == 'continue':
            self.consume()
            self.emit('GOTO', result='CONTINUE_TARGET')
        elif t == 'IDENTIFIER':
            self.generate_assignment()
        else:
            self.consume()

    def generate_declaration(self):
        self.consume()
        self.consume()
        type_tok = self.consume()
        dtype = type_tok[1]
        name_tok = self.consume()
        name = name_tok[1]
        self.consume()
        val = self.generate_expr()
        self.emit('DECL', arg1=dtype, result=name)
        self.emit('ASSIGN', arg1=val, result=name)

    def generate_const(self):
        self.consume()
        name_tok = self.consume()
        name = name_tok[1]
        self.consume()
        val = self.generate_expr()
        self.emit('DECL', arg1='const', result=name)
        self.emit('ASSIGN', arg1=val, result=name)

    def generate_assignment(self):
        name_tok = self.consume()
        name = name_tok[1]
        self.consume()
        val = self.generate_expr()
        self.emit('ASSIGN', arg1=val, result=name)

    def generate_put(self):
        self.consume()
        self.consume()
        val = self.generate_expr()
        self.consume()
        self.emit('PARAM', arg1=val)
        self.emit('PRINT', arg1=val)

    def generate_if(self):
        self.consume()
        cond = self.generate_condition()
        false_label = self.new_label()
        end_label = self.new_label()
        self.emit('IF_FALSE', arg1=cond, result=false_label)
        self.consume()
        while self.peek_type() not in ('RBRACE', 'EOF'):
            self.generate_statement()
        self.consume()
        self.emit('GOTO', result=end_label)
        self.emit('LABEL', result=false_label)

        if self.peek_type() == 'KEYWORD' and self.peek_value() == 'else':
            self.consume()
            self.consume()
            while self.peek_type() not in ('RBRACE', 'EOF'):
                self.generate_statement()
            self.consume()

        self.emit('LABEL', result=end_label)

    def generate_loop(self):
        self.consume()
        start_label = self.new_label()
        end_label = self.new_label()
        self.emit('LABEL', result=start_label)
        cond = self.generate_condition()
        self.emit('IF_FALSE', arg1=cond, result=end_label)
        self.consume()
        while self.peek_type() not in ('RBRACE', 'EOF'):
            self.generate_statement()
        self.consume()
        self.emit('GOTO', result=start_label)
        self.emit('LABEL', result=end_label)

    def generate_condition(self):
        left = self.generate_expr()
        op_tok = self.consume('REL_OP')
        op = op_tok[1]
        right = self.generate_expr()
        temp = self.new_temp()
        self.emit(op, arg1=left, arg2=right, result=temp)
        return temp

    def generate_expr(self):
        left = self.generate_term()
        while self.peek_type() == 'ARITH_OP' and self.peek_value() in ('+', '-'):
            op_tok = self.consume()
            op = op_tok[1]
            right = self.generate_term()
            temp = self.new_temp()
            self.emit(op, arg1=left, arg2=right, result=temp)
            left = temp
        return left

    def generate_term(self):
        left = self.generate_factor()
        while self.peek_type() == 'ARITH_OP' and self.peek_value() in ('*', '/'):
            op_tok = self.consume()
            op = op_tok[1]
            right = self.generate_factor()
            temp = self.new_temp()
            self.emit(op, arg1=left, arg2=right, result=temp)
            left = temp
        return left

    def generate_factor(self):
        t = self.peek_type()
        v = self.peek_value()

        if t in ('IDENTIFIER', 'INTEGER', 'FLOAT', 'STRING', 'BOOLEAN'):
            self.consume()
            return v
        elif t == 'FUNCTION':
            name = v
            self.consume()
            self.consume()
            arg = None
            if self.peek_type() != 'RPAREN':
                arg = self.generate_expr()
            self.consume()
            temp = self.new_temp()
            self.emit('CALL', arg1=name, arg2=arg, result=temp)
            return temp
        elif t == 'LPAREN':
            self.consume()
            val = self.generate_expr()
            self.consume()
            return val
        else:
            self.consume()
            return v


def main():
    if len(sys.argv) != 2:
        print('Usage: python icg.py <input_file>')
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

    gen = TACGenerator(tokens)
    gen.generate()


if __name__ == '__main__':
    main()
