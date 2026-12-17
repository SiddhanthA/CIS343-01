from expr import Assign, Binary, Call, Grouping, Literal, Unary, Variable
from stmt import Block, Expression, Function, If, Let, Print, Return, While

class AstPrinter:
    def print(self, expression):
        if isinstance(expression, Variable):
            return f"(Variable {expression.name.lexeme})"
        if isinstance(expression, Assign):
            return f"(Assign {expression.name.lexeme} {self.print(expression.value)})"
        if isinstance(expression, Let):
            value = self.print(expression.initializer) if expression.initializer is not None else "nil"
            return f"(Let {expression.name.lexeme} {value})"
        if isinstance(expression, Expression):
            return f"(Expression {self.print(expression.expression)})"
        if isinstance(expression, Print):
            return f"(Print {self.print(expression.expression)})"
        if isinstance(expression, Block):
            return "(Block " + " ".join(self.print(s) for s in expression.statements) + ")"
        if isinstance(expression, If):
            text = f"(If {self.print(expression.condition)} {self.print(expression.then_branch)}"
            if expression.else_branch is not None:
                text += " " + self.print(expression.else_branch)
            return text + ")"
        if isinstance(expression, While):
            return f"(While {self.print(expression.condition)} {self.print(expression.body)})"
        if isinstance(expression, Function):
            names = " ".join(param.lexeme for param in expression.params)
            body = " ".join(self.print(s) for s in expression.body)
            return f"(Function {expression.name.lexeme} ({names}) {body})"
        if isinstance(expression, Return):
            if expression.value is None:
                return "(Return)"
            return f"(Return {self.print(expression.value)})"
        if isinstance(expression, Call):
            parts = [self.print(expression.callee)]
            for arg in expression.arguments:
                parts.append(self.print(arg))
            return "(Call " + " ".join(parts) + ")"

        if isinstance(expression, Binary):
            left = self.print(expression.left)
            right = self.print(expression.right)
            return f"({expression.operator.lexeme} {left} {right})"

        elif isinstance(expression, Grouping):
            inside = self.print(expression.expression)
            return f"(group {inside})"

        elif isinstance(expression, Unary):
            right = self.print(expression.right)
            return f"({expression.operator.lexeme} {right})"

        elif isinstance(expression, Literal):
            value = expression.value

            if value is None:
                return "nil"
            if value is True:
                return "true"
            if value is False:
                return "false"
            if isinstance(value, str):
                return repr(value)
        
            return str(value)

        else:
            raise TypeError("Unknown expression type.")