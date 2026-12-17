from expr import Assign, Binary, Call, Grouping, Literal, Unary, Variable
from stmt import Block, Expression, Function, If, Let, Print, Return, While
from tokens import TokenType

class ParseError(Exception):
    pass

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.current = 0
        self.errors = []
        self.function_depth = 0

    def parse(self):
        return self.statement_list(in_block=False)

    def statement_list(self, in_block):
        statements = []
        while not self.check(TokenType.EOF):
            if self.check(TokenType.RIGHT_BRACE):
                if in_block:
                    break
                self.errors.append(self.error(self.advance(), "Unmatched '}'."))
                continue
            try:
                statements.append(self.declaration())
            except ParseError as error:
                self.errors.append(error)
                self.synchronize()
        return statements

    def declaration(self):
        if self.match(TokenType.FUN):
            return self.function_declaration()
        if self.match(TokenType.LET):
            name = self.consume(TokenType.IDENTIFIER, "Expected a variable name after 'let'.")
            initializer = None
            if self.match(TokenType.EQUAL):
                initializer = self.expression()
            self.consume(TokenType.SEMICOLON, "Expected ';' after variable declaration.")
            return Let(name, initializer)
        return self.statement()

    def statement(self):
        if self.match(TokenType.RETURN):
            return self.return_statement()
        if self.match(TokenType.IF):
            return self.if_statement()
        if self.match(TokenType.WHILE):
            return self.while_statement()
        if self.match(TokenType.FOR):
            return self.for_statement()
        if self.check(TokenType.LET):
            raise self.error(self.peek(), "Wrap a variable declaration in braces.")
        if self.match(TokenType.LEFT_BRACE):
            statements = self.statement_list(in_block=True)
            self.consume(TokenType.RIGHT_BRACE, "Expected '}' after block.")
            return Block(statements)
        if self.match(TokenType.SAY):
            return self.print_statement()
        return self.expression_statement()

    def function_declaration(self):
        name = self.consume(TokenType.IDENTIFIER, "Expected a function name.")
        self.consume(TokenType.LEFT_PAREN, "Expected '(' after function name.")
        params = []
        if not self.check(TokenType.RIGHT_PAREN):
            while True:
                params.append(self.consume(TokenType.IDENTIFIER, "Expected a parameter name."))
                if not self.match(TokenType.COMMA):
                    break
        self.consume(TokenType.RIGHT_PAREN, "Expected ')' after parameters.")
        self.consume(TokenType.LEFT_BRACE, "Expected '{' before function body.")
        self.function_depth += 1
        try:
            body = self.statement_list(in_block=True)
            self.consume(TokenType.RIGHT_BRACE, "Expected '}' after function body.")
        finally:
            self.function_depth -= 1
        return Function(name, params, body)

    def return_statement(self):
        keyword = self.previous()
        if self.function_depth == 0:
            raise self.error(keyword, "Cannot return outside a function.")
        value = None
        if not self.check(TokenType.SEMICOLON):
            value = self.expression()
        self.consume(TokenType.SEMICOLON, "Expected ';' after return value.")
        return Return(keyword, value)

    def if_statement(self):
        self.consume(TokenType.LEFT_PAREN, "Expected '(' after 'if'.")
        condition = self.expression()
        self.consume(TokenType.RIGHT_PAREN, "Expected ')' after condition.")
        then_branch = self.statement()
        else_branch = None
        if self.match(TokenType.ELSE):
            else_branch = self.statement()
        return If(condition, then_branch, else_branch)

    def while_statement(self):
        self.consume(TokenType.LEFT_PAREN, "Expected '(' after 'while'.")
        condition = self.expression()
        self.consume(TokenType.RIGHT_PAREN, "Expected ')' after condition.")
        return While(condition, self.statement())

    def for_statement(self):
        self.consume(TokenType.LEFT_PAREN, "Expected '(' after 'for'.")
        initializer = None
        if not self.match(TokenType.SEMICOLON):
            if self.check(TokenType.LET):
                initializer = self.declaration()
            else:
                initializer = self.expression_statement()

        condition = Literal(True)
        if not self.check(TokenType.SEMICOLON):
            condition = self.expression()
        self.consume(TokenType.SEMICOLON, "Expected ';' after loop condition.")

        increment = None
        if not self.check(TokenType.RIGHT_PAREN):
            increment = self.expression()
        self.consume(TokenType.RIGHT_PAREN, "Expected ')' after for clauses.")

        body = self.statement()
        if increment is not None:
            body = Block([body, Expression(increment)])
        loop = While(condition, body)
        if initializer is not None:
            return Block([initializer, loop])
        return loop

    def print_statement(self):
        expression = self.expression()
        self.consume(TokenType.SEMICOLON, "Expected ';' after value.")
        return Print(expression)

    def expression_statement(self):
        expression = self.expression()
        self.consume(TokenType.SEMICOLON, "Expected ';' after expression.")
        return Expression(expression)

    def synchronize(self):
        while not self.check(TokenType.EOF):
            if self.match(TokenType.SEMICOLON):
                return
            if self.peek().type in (TokenType.FUN, TokenType.RETURN):
                return
            if self.peek().type in (TokenType.LET, TokenType.SAY, TokenType.IF,
                                    TokenType.WHILE, TokenType.FOR,
                                    TokenType.LEFT_BRACE, TokenType.RIGHT_BRACE):
                return
            self.advance()

    def expression(self):
        return self.assignment()

    def assignment(self):
        left = self.logical_or()
        if self.match(TokenType.EQUAL):
            equals = self.previous()
            value = self.assignment()
            if not isinstance(left, Variable):
                raise self.error(equals, "Invalid assignment target.")
            return Assign(left.name, value)
        return left

    def logical_or(self):
        expression = self.logical_and()
        while self.match(TokenType.OR):
            operator = self.previous()
            right = self.logical_and()
            expression = Binary(expression, operator, right)
        return expression

    def logical_and(self):
        expression = self.equality()
        while self.match(TokenType.AND):
            operator = self.previous()
            right = self.equality()
            expression = Binary(expression, operator, right)
        return expression

    def equality(self):
        expression = self.comparison()
        while self.match(TokenType.BANG_EQUAL, TokenType.EQUAL_EQUAL):
            operator = self.previous()
            right = self.comparison()
            expression = Binary(expression, operator, right)
        return expression

    def comparison(self):
        expression = self.term()
        while self.match(TokenType.GREATER, TokenType.GREATER_EQUAL,
                         TokenType.LESS, TokenType.LESS_EQUAL):
            operator = self.previous()
            right = self.term()
            expression = Binary(expression, operator, right)
        return expression

    def term(self):
        expression = self.factor()
        while self.match(TokenType.MINUS, TokenType.PLUS):
            operator = self.previous()
            right = self.factor()
            expression = Binary(expression, operator, right)
        return expression

    def factor(self):
        expression = self.unary()
        while self.match(TokenType.SLASH, TokenType.STAR, TokenType.PERCENT):
            operator = self.previous()
            right = self.unary()
            expression = Binary(expression, operator, right)
        return expression

    def unary(self):
        if self.match(TokenType.BANG, TokenType.MINUS):
            operator = self.previous()
            right = self.unary()
            return Unary(operator, right)
        return self.call()

    def call(self):
        expression = self.primary()
        while self.match(TokenType.LEFT_PAREN):
            arguments = []
            if not self.check(TokenType.RIGHT_PAREN):
                while True:
                    arguments.append(self.expression())
                    if not self.match(TokenType.COMMA):
                        break
            paren = self.consume(TokenType.RIGHT_PAREN, "Expected ')' after arguments.")
            expression = Call(expression, paren, arguments)
        return expression

    def primary(self):
        if self.match(TokenType.IDENTIFIER):
            return Variable(self.previous())
        if self.match(TokenType.FALSE):
            return Literal(False)
        if self.match(TokenType.TRUE):
            return Literal(True)
        if self.match(TokenType.NIL):
            return Literal(None)
        if self.match(TokenType.NUMBER, TokenType.STRING):
            return Literal(self.previous().literal)
        if self.match(TokenType.LEFT_PAREN):
            expression = self.expression()
            self.consume(TokenType.RIGHT_PAREN, "Expected ')' after expression.")
            return Grouping(expression)
        raise self.error(self.peek(), "Expected an expression.")

    def match(self, *types):
        for token_type in types:
            if self.check(token_type):
                self.advance()
                return True
        return False

    def consume(self, token_type, message):
        if self.check(token_type):
            return self.advance()
        raise self.error(self.peek(), message)

    def check(self, token_type):
        return self.peek().type == token_type

    def advance(self):
        if not self.check(TokenType.EOF):
            self.current += 1
        return self.previous()

    def peek(self):
        return self.tokens[self.current]

    def previous(self):
        return self.tokens[self.current - 1]

    def error(self, token, message):
        location = "at end" if token.type == TokenType.EOF else f"at {token.lexeme!r}"
        return ParseError(f"[line {token.line}] Error {location}: {message}")