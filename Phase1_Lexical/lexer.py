import re
import sys
import os

KEYWORDS = {'let', 'if', 'else', 'loop', 'const', 'break', 'continue'}
TYPES = {'int', 'float', 'string', 'bool'}
FUNCTIONS = {'put', 'input', 'len', 'toInt', 'toFloat'}
BOOLEAN_LITERALS = {'true', 'false'}

TOKEN_SPECIFICATION = [
    ('FLOAT',      r'\d+\.\d+'),
    ('INTEGER',    r'\d+'),
    ('STRING',     r'".*?"'),
    ('REL_OP',     r'==|!=|<=|>=|<|>'),
    ('ARITH_OP',   r'[+\-*/]'),
    ('ASSIGN',     r'='),
    ('LBRACE',     r'\{'),
    ('RBRACE',     r'\}'),
    ('LPAREN',     r'\('),
    ('RPAREN',     r'\)'),
    ('COLON',      r':'),
    ('COMMA',      r','),
    ('IDENTIFIER', r'[A-Za-z_][A-Za-z0-9_]*'),
    ('NEWLINE',    r'\n'),
    ('SKIP',       r'[ \t\r]+'),
    ('MISMATCH',   r'.'),
]

master_pattern = '|'.join(f'(?P<{name}>{pattern})' for name, pattern in TOKEN_SPECIFICATION)

def tokenize(code):
    tokens = []
    errors = []
    line_number = 1

    for match in re.finditer(master_pattern, code):
        token_type = match.lastgroup
        value = match.group()

        if token_type == 'NEWLINE':
            line_number += 1
            continue
        elif token_type == 'SKIP':
            continue
        elif token_type == 'IDENTIFIER':
            if value in KEYWORDS:
                token_type = 'KEYWORD'
            elif value in TYPES:
                token_type = 'TYPE'
            elif value in FUNCTIONS:
                token_type = 'FUNCTION'
            elif value in BOOLEAN_LITERALS:
                token_type = 'BOOLEAN'
        elif token_type == 'MISMATCH':
            errors.append(f'Lexical Error at line {line_number}: Invalid character "{value}"')
            continue

        tokens.append((token_type, value, line_number))

    return tokens, errors

def main():
    if len(sys.argv) != 2:
        print('Usage: python lexer.py <input_file>')
        sys.exit(1)

    input_file = sys.argv[1]
    try:
        with open(input_file, 'r') as f:
            source_code = f.read()
    except FileNotFoundError:
        print(f'Error: File "{input_file}" not found.')
        sys.exit(1)

    tokens, errors = tokenize(source_code)

    if errors:
        for err in errors:
            print(err)

    output_lines = []
    output_lines.append('=' * 50)
    output_lines.append('LEXICAL ANALYSIS OUTPUT')
    output_lines.append('=' * 50)
    for token_type, value, line in tokens:
        output_lines.append(f'Line {line:<3} -> {token_type:<12} : {value}')

    output_lines.append('')
    output_lines.append(f'Total Tokens: {len(tokens)}')
    if errors:
        output_lines.append(f'Lexical Errors: {len(errors)}')
        for e in errors:
            output_lines.append(e)
    else:
        output_lines.append('No Lexical Errors Found.')

    output = '\n'.join(output_lines)
    print(output)

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lex_output.txt')
    with open(out_path, 'w') as f:
        for token_type, value, line in tokens:
            f.write(f'Line {line:<3} -> {token_type:<12} : {value}\n')

    print(f'\nToken list saved to: {out_path}')

if __name__ == '__main__':
    main()
