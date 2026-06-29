import sys

STACK_LIMIT = 1000
INSTRUCTION_SIZE = 4

def to_int32(value):
    """Simula overflow de inteiro de 32 bits"""
    value &= 0xFFFFFFFF
    if value >= 0x80000000:
        value -= 0x100000000
    return value

def load(source):
    """Tokeniza o código-fonte, separando instruções reais de labels.

    Retorna (instructions, labels), onde:
      - instructions é uma lista de tuplas (op, arg)
      - labels é um dicionário nome -> índice na lista de instructions
    """
    instructions = []
    labels = {}

    for raw_line in source.split("\n"):
        # remove comentário (inclusive quando vem no final da linha, ex: "CALL 12 # destino")
        line = raw_line.split("#", 1)[0].strip()

        if not line:
            continue

        # forma "nome:" ou "nome :" de rótulo
        if line.endswith(":"):
            label_name = line[:-1].strip()
            if " " not in label_name:
                labels[label_name] = len(instructions)
                continue

        # separa opcode e argumento, se houver
        if " " in line:
            op, arg = line.split(" ", 1)
            arg = arg.strip()
        else:
            op, arg = line, None

        # forma "LABEL nome" de rótulo
        if op == "LABEL":
            labels[arg] = len(instructions)
            continue

        instructions.append((op, arg))

    return instructions, labels

def resolve_target(arg, labels):
    """Resolve um destino de salto (label ou número) para um índice de instrução."""
    if arg in labels:
        return labels[arg]
    return int(arg) // INSTRUCTION_SIZE

def run(source):
    instructions, labels = load(source)
    stack = []
    memory = {}
    output = []
    pc = 0

    try:
        while pc < len(instructions):
            op, arg = instructions[pc]
            jumped = False

            if op == "PUSH":
                if len(stack) >= STACK_LIMIT:
                    raise Exception("stack overflow")
                stack.append(to_int32(int(arg)))

            elif op == "POP":
                if not stack:
                    raise Exception("stack underflow")
                stack.pop()

            elif op == "ADD":
                b, a = stack.pop(), stack.pop()
                stack.append(to_int32(a + b))

            elif op == "SUB":
                b, a = stack.pop(), stack.pop()
                stack.append(to_int32(a - b))

            elif op == "MUL":
                b, a = stack.pop(), stack.pop()
                stack.append(to_int32(a * b))

            elif op == "DIV":
                b, a = stack.pop(), stack.pop()
                if b == 0:
                    raise Exception("div by zero")
                stack.append(to_int32(int(a / b)))

            elif op == "MOD":
                b, a = stack.pop(), stack.pop()
                if b == 0:
                    raise Exception("div by zero")
                # resto com o mesmo sinal do dividendo (consistente com a divisão truncada acima),
                # diferente do operador % nativo do Python, que segue o sinal do divisor
                stack.append(to_int32(a - b * int(a / b)))

            elif op == "NEG":
                a = stack.pop()
                stack.append(to_int32(-a))

            elif op == "EQ":
                b, a = stack.pop(), stack.pop()
                stack.append(1 if a == b else 0)

            elif op == "NEQ":
                b, a = stack.pop(), stack.pop()
                stack.append(1 if a != b else 0)

            elif op == "LT":
                b, a = stack.pop(), stack.pop()
                stack.append(1 if a < b else 0)

            elif op == "GT":
                b, a = stack.pop(), stack.pop()
                stack.append(1 if a > b else 0)

            elif op == "LE":
                b, a = stack.pop(), stack.pop()
                stack.append(1 if a <= b else 0)

            elif op == "GE":
                b, a = stack.pop(), stack.pop()
                stack.append(1 if a >= b else 0)

            elif op == "STORE":
                if not stack:
                    raise Exception("stack underflow")
                memory[arg] = stack.pop()

            elif op == "LOAD":
                if arg not in memory:
                    raise Exception(f"undefined variable: {arg}")
                stack.append(memory[arg])

            elif op == "JZ":
                if not stack:
                    raise Exception("stack underflow")
                v = stack.pop()
                if v == 0:
                    pc = resolve_target(arg, labels)
                    jumped = True

            elif op == "JNZ":
                if not stack:
                    raise Exception("stack underflow")
                v = stack.pop()
                if v != 0:
                    pc = resolve_target(arg, labels)
                    jumped = True

            elif op == "JMP":
                pc = resolve_target(arg, labels)
                jumped = True

            elif op == "CALL":
                stack.append(pc + 1)
                pc = resolve_target(arg, labels)
                jumped = True

            elif op == "RET":
                if not stack:
                    raise Exception("stack underflow")
                pc = stack.pop()
                jumped = True

            elif op == "PRINT":
                if stack:
                    output.append(str(stack[-1]))

            elif op == "READ":
                try:
                    line = input()
                except EOFError:
                    raise Exception("read error: unexpected EOF")
                stack.append(to_int32(int(line.strip())))

            elif op == "HALT":
                return "\n".join(output)

            else:
                raise Exception(f"unknown instruction: {op}")

            if not jumped:
                pc += 1
            elif pc < 0 or pc >= len(instructions):
                # endereço de salto fora do range: encerra silenciosamente, sem erro
                return "\n".join(output)

    except Exception as e:
        return f"# error: {e}"

    return "\n".join(output)

def main():
    if len(sys.argv) < 2:
        print("Uso: python interpreter.py <arquivo-fonte>", file=sys.stderr)
        sys.exit(1)

    with open(sys.argv[1]) as f:
        source = f.read()

    print(run(source), end="")

if __name__ == "__main__":
    main()