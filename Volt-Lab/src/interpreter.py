from environment import Environment, VoltRuntimeError
from expr import Assign, Binary, Call, Grouping, Literal, Unary, Variable
from stmt import Block, Expression, Function, If, Let, Print, Return, While
from tokens import TokenType

class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value

class VoltFunction:
    def __init__(self, declaration, closure):
        self.declaration = declaration
        self.closure = closure

    def __str__(self):
        return f"<fun {self.declaration.name.lexeme}>"

class Interpreter:
    def __init__(self):
        self.environment = Environment()
        self.number_check = self.is_number
        self.environment.values["isNumber"] = self.number_check

    def interpret(self, statements):
        for statement in statements:
            self.execute(statement)

    def execute(self, statement):
        if isinstance(statement, Print):
            value = self.evaluate(statement.expression)
            print(self.stringify(value))
        elif isinstance(statement, Expression):
            self.evaluate(statement.expression)
        elif isinstance(statement, Let):
            value = None
            if statement.initializer is not None:
                value = self.evaluate(statement.initializer)
            self.environment.define(statement.name, value)
        elif isinstance(statement, If):
            if self.is_truthy(self.evaluate(statement.condition)):
                self.execute(statement.then_branch)
            elif statement.else_branch is not None:
                self.execute(statement.else_branch)
        elif isinstance(statement, While):
            while self.is_truthy(self.evaluate(statement.condition)):
                self.execute(statement.body)
        elif isinstance(statement, Block):
            self.execute_block(statement.statements, Environment(self.environment))
        elif isinstance(statement, Function):
            function = VoltFunction(statement, self.environment)
            self.environment.define(statement.name, function)
        elif isinstance(statement, Return):
            value = None
            if statement.value is not None:
                value = self.evaluate(statement.value)
            raise ReturnSignal(value)

    def execute_block(self, statements, environment):
        outer = self.environment
        self.environment = environment
        try:
            self.interpret(statements)
        finally:
            self.environment = outer

    def call_function(self, expression):
        function = self.evaluate(expression.callee)
        arguments = []
        for argument in expression.arguments:
            arguments.append(self.evaluate(argument))

        if function is self.number_check:
            if len(arguments) != 1:
                raise VoltRuntimeError(expression.paren, "isNumber expects one argument.")
            return self.is_number(arguments[0])

        if not isinstance(function, VoltFunction):
            raise VoltRuntimeError(expression.paren, "Can only call functions.")
        params = function.declaration.params
        if len(arguments) != len(params):
            raise VoltRuntimeError(expression.paren,
                                   f"Expected {len(params)} arguments but got {len(arguments)}.")

        local = Environment(function.closure)
        for param, value in zip(params, arguments):
            local.define(param, value)
        try:
            self.execute_block(function.declaration.body, local)
        except ReturnSignal as result:
            return result.value
        return None

    def evaluate(self, expression):
        if isinstance(expression, Call):
            return self.call_function(expression)

        if isinstance(expression, Literal):
            return expression.value

        if isinstance(expression, Variable):
            return self.environment.get(expression.name)

        if isinstance(expression, Assign):
            value = self.evaluate(expression.value)
            self.environment.assign(expression.name, value)
            return value

        if isinstance(expression, Grouping):
            return self.evaluate(expression.expression)

        if isinstance(expression, Unary):
            right = self.evaluate(expression.right)
            operator = expression.operator

            if operator.type == TokenType.BANG:
                return not self.is_truthy(right)
            if operator.type == TokenType.MINUS:
                if not self.is_number(right):
                    raise VoltRuntimeError(operator, "Operand must be a number.")
                return -right

        if isinstance(expression, Binary):
            left = self.evaluate(expression.left)
            if expression.operator.type == TokenType.OR:
                if self.is_truthy(left):
                    return left
                return self.evaluate(expression.right)
            if expression.operator.type == TokenType.AND:
                if not self.is_truthy(left):
                    return left
                return self.evaluate(expression.right)
            right = self.evaluate(expression.right)
            operator = expression.operator
            token_type = operator.type

            if token_type == TokenType.EQUAL_EQUAL:
                return self.is_equal(left, right)
            if token_type == TokenType.BANG_EQUAL:
                return not self.is_equal(left, right)

            if token_type == TokenType.PLUS:
                if self.is_number(left) and self.is_number(right):
                    return left + right
                if isinstance(left, str) and isinstance(right, str):
                    return left + right
                raise VoltRuntimeError(
                    operator, "Operands must be two numbers or two strings."
                )

            if not self.is_number(left) or not self.is_number(right):
                raise VoltRuntimeError(operator, "Operands must be numbers.")

            if token_type == TokenType.MINUS:
                return left - right
            if token_type == TokenType.STAR:
                return left * right
            if token_type == TokenType.SLASH:
                if right == 0:
                    raise VoltRuntimeError(operator, "Cannot divide by zero.")
                return left / right
            if token_type == TokenType.PERCENT:
                if right == 0:
                    raise VoltRuntimeError(operator, "Cannot take remainder with zero.")
                return left % right
            if token_type == TokenType.GREATER:
                return left > right
            if token_type == TokenType.GREATER_EQUAL:
                return left >= right
            if token_type == TokenType.LESS:
                return left < right
            if token_type == TokenType.LESS_EQUAL:
                return left <= right

        raise TypeError("Unknown expression type.")

    def is_number(self, value):
        return type(value) in (int, float)

    def is_truthy(self, value):
        return value is not None and value is not False

    def is_equal(self, left, right):
        if self.is_number(left) and self.is_number(right):
            return left == right
        if type(left) is not type(right):
            return False
        return left == right

    def stringify(self, value):
        if value is self.number_check:
            return "<native isNumber>"
        if value is None:
            return "nil"
        if value is True:
            return "true"
        if value is False:
            return "false"

        text = str(value)
        if isinstance(value, float) and text.endswith(".0"):
            return text[:-2]
        return text