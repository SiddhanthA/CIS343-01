import sys
from ast_printer import AstPrinter
from interpreter import Interpreter, VoltRuntimeError
from parser import Parser
from scanner import Scanner

class Volt:
    def __init__(self, scan_only=False, show_ast=False):
        self.show_ast = show_ast
        self.had_error = False
        self.had_runtime_error = False
        self.scan_only = scan_only
        self.interpreter = Interpreter()

    def run(self, source):
        self.had_error = False
        self.had_runtime_error = False
        scanner = Scanner(source)
        tokens = scanner.scan_tokens()

        if self.scan_only:
            for token in tokens:
                print(token)

        if scanner.errors:
            for line, message in scanner.errors:
                print(f"[line {line}] Error: {message}", file=sys.stderr)
            self.had_error = True
            return

        if self.scan_only:
            return

        parser = Parser(tokens)
        try:
            statements = parser.parse()
        except RecursionError:
            parser.errors.append(
                parser.error(parser.peek(), "Expression is nested too deeply.")
            )

        if parser.errors:
            for error in parser.errors:
                print(error, file=sys.stderr)
            self.had_error = True
            return

        try:
            if self.show_ast:
                printer = AstPrinter()
                for statement in statements:
                    print(printer.print(statement))
                return
            self.interpreter.interpret(statements)
        except VoltRuntimeError as error:
            print(error, file=sys.stderr)
            self.had_runtime_error = True
        except RecursionError:
            print("Runtime error: Expression is nested too deeply.", file=sys.stderr)
            self.had_runtime_error = True

    def run_file(self, path):
        try:
            with open(path, "r", encoding="utf-8", newline="") as source_file:
                source = source_file.read()
        except (OSError, UnicodeError):
            print(f"Cannot read file: {path}", file=sys.stderr)
            return 74

        self.run(source)
        if self.had_error:
            return 65
        if self.had_runtime_error:
            return 70
        return 0

    def run_prompt(self):
        mode = "scanner" if self.scan_only else "interpreter"
        if self.show_ast:
            mode = "AST printer"
        print(f"Volt {mode}. Press Ctrl+C to exit.")
        while True:
            try:
                source = input("volt> ")
            except (EOFError, KeyboardInterrupt):
                print()
                return 0
            if self.scan_only or source.strip():
                self.run(source)

def main():
    arguments = sys.argv[1:]
    mode = None
    if arguments and arguments[0] in ("--scan", "--ast"):
        mode = arguments[0]
        arguments = arguments[1:]

    if len(arguments) > 1:
        print("Usage: python src/main.py [--scan | --ast] [source-file]", file=sys.stderr)
        return 64

    language = Volt(scan_only=(mode == "--scan"), show_ast=(mode == "--ast"))
    if arguments:
        return language.run_file(arguments[0])
    return language.run_prompt()

if __name__ == "__main__":
    sys.exit(main())