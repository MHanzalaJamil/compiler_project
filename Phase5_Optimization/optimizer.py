import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Phase1_Lexical'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Phase4_ICG'))
from lexer import tokenize
from icg import TACGenerator

def is_number(val):
    if val is None:
        return False
    try:
        float(str(val))
        return True
    except (ValueError, TypeError):
        return False

def to_number(val):
    try:
        f = float(str(val))
        return int(f) if f == int(f) else f
    except (ValueError, TypeError):
        return None

def constant_folding(instructions):
    optimized = []
    count = 0
    for instr in instructions:
        op = instr['op']
        a1 = instr['arg1']
        a2 = instr['arg2']
        res = instr['result']

        if op in ('+', '-', '*', '/') and is_number(a1) and is_number(a2):
            n1 = to_number(a1)
            n2 = to_number(a2)
            if n2 == 0 and op == '/':
                optimized.append(instr)
                continue
            if op == '+':
                result_val = n1 + n2
            elif op == '-':
                result_val = n1 - n2
            elif op == '*':
                result_val = n1 * n2
            else:
                result_val = n1 / n2
                if result_val == int(result_val):
                    result_val = int(result_val)
            optimized.append({'op': 'ASSIGN', 'arg1': result_val, 'arg2': None, 'result': res})
            count += 1
        elif op in ('==', '!=', '<', '>', '<=', '>=') and is_number(a1) and is_number(a2):
            n1 = to_number(a1)
            n2 = to_number(a2)
            if op == '==':
                result_val = 'true' if n1 == n2 else 'false'
            elif op == '!=':
                result_val = 'true' if n1 != n2 else 'false'
            elif op == '<':
                result_val = 'true' if n1 < n2 else 'false'
            elif op == '>':
                result_val = 'true' if n1 > n2 else 'false'
            elif op == '<=':
                result_val = 'true' if n1 <= n2 else 'false'
            else:
                result_val = 'true' if n1 >= n2 else 'false'
            optimized.append({'op': 'ASSIGN', 'arg1': result_val, 'arg2': None, 'result': res})
            count += 1
        else:
            optimized.append(instr)

    return optimized, count

def copy_propagation(instructions):
    copies = {}
    optimized = []
    count = 0

    for instr in instructions:
        op = instr['op']
        a1 = instr['arg1']
        a2 = instr['arg2']
        res = instr['result']

        if a1 is not None and str(a1) in copies:
            a1 = copies[str(a1)]
            count += 1
        if a2 is not None and str(a2) in copies:
            a2 = copies[str(a2)]
            count += 1

        if op == 'ASSIGN' and a1 is not None and res is not None:
            copies[str(res)] = a1

        if op == 'ASSIGN' and res is not None and res in copies and str(copies[res]) != str(a1):
            del copies[str(res)]

        optimized.append({'op': op, 'arg1': a1, 'arg2': a2, 'result': res})

    return optimized, count

def dead_code_elimination(instructions):
    used = set()
    for instr in instructions:
        if instr['arg1'] is not None:
            used.add(str(instr['arg1']))
        if instr['arg2'] is not None:
            used.add(str(instr['arg2']))
        if instr['op'] in ('PRINT', 'PARAM', 'GOTO', 'IF_FALSE', 'IF_TRUE', 'LABEL'):
            if instr['result'] is not None:
                used.add(str(instr['result']))
            if instr['arg1'] is not None:
                used.add(str(instr['arg1']))

    optimized = []
    count = 0
    for instr in instructions:
        op = instr['op']
        res = instr['result']

        if op == 'ASSIGN' and res is not None and str(res) not in used:
            count += 1
            continue

        optimized.append(instr)

    return optimized, count

def common_subexpression_elimination(instructions):
    expr_map = {}
    optimized = []
    count = 0

    for instr in instructions:
        op = instr['op']
        a1 = instr['arg1']
        a2 = instr['arg2']
        res = instr['result']

        if op in ('+', '-', '*', '/') and a1 is not None and a2 is not None:
            key = (op, str(a1), str(a2))
            if key in expr_map:
                optimized.append({'op': 'ASSIGN', 'arg1': expr_map[key], 'arg2': None, 'result': res})
                count += 1
                continue
            else:
                expr_map[key] = res

        optimized.append({'op': op, 'arg1': a1, 'arg2': a2, 'result': res})

    return optimized, count

def format_instr(instr):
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

def main():
    if len(sys.argv) != 2:
        print('Usage: python optimizer.py <input_file>')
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
    gen.generate_program()
    instructions = gen.instructions

    print('=' * 55)
    print('CODE OPTIMIZATION PHASE')
    print('=' * 55)
    print(f'Instructions before optimization: {len(instructions)}')
    print()

    total_changes = 0

    instructions, c1 = constant_folding(instructions)
    total_changes += c1
    print(f'[1] Constant Folding       : {c1} optimization(s) applied')

    instructions, c2 = copy_propagation(instructions)
    total_changes += c2
    print(f'[2] Copy Propagation       : {c2} optimization(s) applied')

    instructions, c3 = common_subexpression_elimination(instructions)
    total_changes += c3
    print(f'[3] Common Subexpression   : {c3} optimization(s) applied')

    instructions, c4 = dead_code_elimination(instructions)
    total_changes += c4
    print(f'[4] Dead Code Elimination  : {c4} optimization(s) applied')

    print()
    print(f'Instructions after optimization: {len(instructions)}')
    print(f'Total optimizations applied: {total_changes}')

    print()
    print('=' * 55)
    print('OPTIMIZED THREE ADDRESS CODE')
    print('=' * 55)
    for instr in instructions:
        print(format_instr(instr))

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'optimized_tac.txt')
    with open(out_path, 'w') as f:
        for instr in instructions:
            f.write(format_instr(instr) + '\n')

    print(f'\nOptimized TAC saved to: {out_path}')

if __name__ == '__main__':
    main()
