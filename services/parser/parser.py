from __future__ import annotations
import json
import os
from dataclasses import dataclass, asdict
from typing import List, Optional, Union, Dict, Any
from pydantic import BaseModel
from fastapi import FastAPI, HTTPException

# ---- AST Node Definitions ----

@dataclass
class ASTNode:
    """Base class for all AST nodes"""
    pass

@dataclass
class Program(ASTNode):
    functions: List[Function]

@dataclass
class Function(ASTNode):
    name: str
    body: List[Statement]
    line: int
    col: int

@dataclass
class Statement(ASTNode):
    """Base class for statements"""
    pass

@dataclass
class VariableDeclaration(Statement):
    name: str
    value: Expression
    line: int
    col: int

@dataclass
class PrintStatement(Statement):
    value: Expression
    line: int
    col: int

@dataclass
class Expression(ASTNode):
    """Base class for expressions"""
    pass

@dataclass
class BinaryExpression(Expression):
    left: Expression
    operator: str
    right: Expression
    line: int
    col: int

@dataclass
class Identifier(Expression):
    name: str
    line: int
    col: int

@dataclass
class NumberLiteral(Expression):
    value: int
    line: int
    col: int

# ---- Token and Request Models ----

@dataclass
class Token:
    type: str
    value: str
    line: int
    col: int

class TokenizeRequest(BaseModel):
    tokens: List[Dict[str, Any]]

# ---- Parser Implementation ----

class ParseError(Exception):
    pass

class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0
        self.length = len(tokens)
    
    def current(self) -> Optional[Token]:
        if self.pos >= self.length:
            return None
        return self.tokens[self.pos]
    
    def peek(self, offset: int = 1) -> Optional[Token]:
        if self.pos + offset >= self.length:
            return None
        return self.tokens[self.pos + offset]
    
    def advance(self) -> Optional[Token]:
        if self.pos < self.length:
            token = self.tokens[self.pos]
            self.pos += 1
            return token
        return None
    
    def expect(self, token_type: str) -> Token:
        token = self.current()
        if not token or token.type != token_type:
            expected = f"expected '{token_type}'"
            if token:
                raise ParseError(f"Syntax error at {token.line}:{token.col}. {expected}, got '{token.type}'")
            else:
                raise ParseError(f"Syntax error: {expected}, but reached end of input")
        return self.advance()
    
    def parse(self) -> Program:
        functions = []
        
        while self.current() and self.current().type != "EOF":
            if self.current().type == "KEYWORD" and self.current().value == "fn":
                functions.append(self.parse_function())
            else:
                raise ParseError(f"Unexpected token '{self.current().type}' at {self.current().line}:{self.current().col}")
        
        return Program(functions)
    
    def parse_function(self) -> Function:
        # fn main() { ... }
        fn_token = self.expect("KEYWORD")
        if fn_token.value != "fn":
            raise ParseError(f"Expected 'fn' at {fn_token.line}:{fn_token.col}")
        
        name_token = self.expect("IDENTIFIER")
        self.expect("LPAREN")
        self.expect("RPAREN")
        self.expect("LBRACE")
        
        body = []
        while self.current() and self.current().type != "RBRACE":
            body.append(self.parse_statement())
        
        self.expect("RBRACE")
        
        return Function(name_token.value, body, fn_token.line, fn_token.col)
    
    def parse_statement(self) -> Statement:
        token = self.current()
        if not token:
            raise ParseError("Unexpected end of input")
        
        if token.type == "KEYWORD" and token.value == "let":
            return self.parse_variable_declaration()
        elif (token.type == "KEYWORD" and token.value == "print") or (token.type == "IDENTIFIER" and token.value == "print"):
            return self.parse_print_statement()
        else:
            raise ParseError(f"Unexpected statement type '{token.type}' at {token.line}:{token.col}")
    
    def parse_variable_declaration(self) -> VariableDeclaration:
        # let x = 5;
        let_token = self.expect("KEYWORD")
        if let_token.value != "let":
            raise ParseError(f"Expected 'let' at {let_token.line}:{let_token.col}")
        
        name_token = self.expect("IDENTIFIER")
        self.expect("ASSIGN")
        value = self.parse_expression()
        self.expect("SEMICOLON")
        
        return VariableDeclaration(name_token.value, value, let_token.line, let_token.col)
    
    def parse_print_statement(self) -> PrintStatement:
        # print(x + 2);
        print_token = self.advance()  # consume the print token (either KEYWORD or IDENTIFIER)
        if print_token.value != "print":
            raise ParseError(f"Expected 'print' at {print_token.line}:{print_token.col}")
        
        self.expect("LPAREN")
        value = self.parse_expression()
        self.expect("RPAREN")
        self.expect("SEMICOLON")
        
        return PrintStatement(value, print_token.line, print_token.col)
    
    def parse_expression(self) -> Expression:
        return self.parse_addition()
    
    def parse_addition(self) -> Expression:
        left = self.parse_multiplication()
        
        while self.current() and self.current().type in ["PLUS", "MINUS"]:
            operator_token = self.advance()
            right = self.parse_multiplication()
            left = BinaryExpression(left, operator_token.type, right, operator_token.line, operator_token.col)
        
        return left
    
    def parse_multiplication(self) -> Expression:
        left = self.parse_primary()
        
        while self.current() and self.current().type in ["STAR", "SLASH"]:
            operator_token = self.advance()
            right = self.parse_primary()
            left = BinaryExpression(left, operator_token.type, right, operator_token.line, operator_token.col)
        
        return left
    
    def parse_primary(self) -> Expression:
        token = self.current()
        if not token:
            raise ParseError("Unexpected end of input")
        
        if token.type == "NUMBER":
            self.advance()
            return NumberLiteral(int(token.value), token.line, token.col)
        elif token.type == "IDENTIFIER":
            self.advance()
            return Identifier(token.value, token.line, token.col)
        elif token.type == "LPAREN":
            self.advance()  # consume '('
            expr = self.parse_expression()
            self.expect("RPAREN")
            return expr
        else:
            raise ParseError(f"Unexpected expression token '{token.type}' at {token.line}:{token.col}")

def ast_to_dict(node: ASTNode) -> Dict[str, Any]:
    """Convert AST nodes to dictionary representation"""
    if isinstance(node, Program):
        return {
            "type": "Program",
            "functions": [ast_to_dict(func) for func in node.functions]
        }
    elif isinstance(node, Function):
        return {
            "type": "Function",
            "name": node.name,
            "body": [ast_to_dict(stmt) for stmt in node.body],
            "line": node.line,
            "col": node.col
        }
    elif isinstance(node, VariableDeclaration):
        return {
            "type": "VariableDeclaration",
            "name": node.name,
            "value": ast_to_dict(node.value),
            "line": node.line,
            "col": node.col
        }
    elif isinstance(node, PrintStatement):
        return {
            "type": "PrintStatement",
            "value": ast_to_dict(node.value),
            "line": node.line,
            "col": node.col
        }
    elif isinstance(node, BinaryExpression):
        return {
            "type": "BinaryExpression",
            "left": ast_to_dict(node.left),
            "operator": node.operator,
            "right": ast_to_dict(node.right),
            "line": node.line,
            "col": node.col
        }
    elif isinstance(node, Identifier):
        return {
            "type": "Identifier",
            "name": node.name,
            "line": node.line,
            "col": node.col
        }
    elif isinstance(node, NumberLiteral):
        return {
            "type": "NumberLiteral",
            "value": node.value,
            "line": node.line,
            "col": node.col
        }
    else:
        raise ValueError(f"Unknown AST node type: {type(node)}")

# ---- API ----

app = FastAPI(title="Parser Service", version="0.1.0")

@app.post("/parse")
def parse_endpoint(req: TokenizeRequest):
    try:
        # Convert dict tokens to Token objects
        tokens = [
            Token(
                type=token_dict["type"],
                value=token_dict["value"],
                line=token_dict["line"],
                col=token_dict["col"]
            )
            for token_dict in req.tokens
        ]
        
        # Parse tokens into AST
        parser = Parser(tokens)
        ast = parser.parse()
        
        # Convert AST to dictionary
        ast_dict = ast_to_dict(ast)
        
        # Write to contracts file if mounted
        try:
            os.makedirs("/app/contracts", exist_ok=True)
            with open("/app/contracts/AST.json", "w", encoding="utf-8") as f:
                json.dump(ast_dict, f, indent=2)
        except Exception:
            # Non-fatal if contracts dir isn't mounted
            pass
        
        return {"ast": ast_dict}
    
    except ParseError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal parser error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
