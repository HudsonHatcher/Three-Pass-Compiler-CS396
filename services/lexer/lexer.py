from __future__ import annotations
import re
from dataclasses import dataclass, asdict
from typing import List, Optional, Tuple
from pydantic import BaseModel
from fastapi import FastAPI, HTTPException

#----Token model-----

@dataclass
class Token:
    type: str
    value: str
    line: int
    col: int


class SourceRequest(BaseModel):
    source: str


#---Token Specification-----
KEYWORDS = {"fn", "let", "if", "else", "while", "return", "print"}

#Order matters: Longest operator first to avoid partial matches
TOKEN_SPEC: List[Tuple[str, str]] = [
    ("COMMENT_BLOCK", r"/\*[\s\S]*?\*/"),
    ("COMMENT_LINE", r"//[^\n]*"),
    ("WHITESPACE",    r"[ \t\r]+"),
    ("NEWLINE",       r"\n"),
    ("EQEQ",          r"=="),
    ("NEQ",           r"!="),
    ("LE",            r"<="),
    ("GE",            r">="),
    ("ASSIGN",        r"="),
    ("LT",            r"<"),
    ("GT",            r">"),
    ("PLUS",          r"\+"),
    ("MINUS",         r"-"),
    ("STAR",          r"\*"),
    ("SLASH",         r"/"),
    ("LPAREN",        r"\("),
    ("RPAREN",        r"\)"),
    ("LBRACE",        r"\{"),
    ("RBRACE",        r"\}"),
    ("COMMA",         r","),
    ("SEMICOLON",     r";"),
    ("NUMBER",        r"\d+"),
    ("IDENT",         r"[A-Za-z_][A-Za-z0-9_]*"),
]

#Build one big alternation with named groups
MASTER_REGEX = re.compile(
    "|".join(f"(?P<{name}>{pattern})" for name, pattern in TOKEN_SPEC),
    re.MULTILINE,
)

#---LEXER----

class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.pos = 0
        self.line = 1
        self.col = 0
        self.length = len(source)
    
    def _advance(self, text: str):
        #update line / col for consumed text
        lines = text.split("\n")
        if len(lines) == 1:
            self.col += len(text)
        else:
            self.line +=len(lines) - 1
            self.col = len(lines[-1]) + 1
        self.pos +=len(text)

    def tokenize(self) -> List[Token]:
        tokens: List[Token] = []
        while self.pos < self.length:
            m = MASTER_REGEX.match(self.source, self.pos)
            if not m:
                snippet = self.source[self.pos:self.pos+20].replace("\n", "\\n")
                raise LexError(
                    f"Unexpected character '{self.source[self.pos]}' at {self.line}:{self.col}. "
                    f"Context: '{snippet}...'")
            
            kind = m.lastgroup
            value = m.group()
            start_line = self.line
            start_col = self.col
            self._advance(value)
            
            if kind in ("COMMENT_BLOCK", "COMMENT_LINE", "WHITESPACE", "NEWLINE"):
                continue

            if kind == "IDENT":
                tok_type = "KEYWORD" if value in KEYWORDS else "IDENTIFIER"
                tokens.append(Token(tok_type, value, start_line, start_col))
            elif kind == "NUMBER":
                tokens.append(Token("NUMBER", value, start_line, start_col))
            else:
                # map symbolic kinds to more readable types if you want
                SYM_MAP = {
                    "EQEQ": "EQEQ", "NEQ": "NEQ", "LE": "LE", "GE": "GE",
                    "ASSIGN": "ASSIGN", "LT": "LT", "GT": "GT",
                    "PLUS": "PLUS", "MINUS": "MINUS", "STAR": "STAR", "SLASH": "SLASH",
                    "LPAREN": "LPAREN", "RPAREN": "RPAREN",
                    "LBRACE": "LBRACE", "RBRACE": "RBRACE",
                    "COMMA": "COMMA", "SEMICOLON": "SEMICOLON",
                }
                tokens.append(Token(SYM_MAP[kind], value, start_line, start_col))
        tokens.append(Token("EOF", "", self.line, self.col))
        return tokens

class LexError(Exception):
    pass

# ---------- API ----------
app = FastAPI(title="Lexer Service", version="0.1.0")

@app.post("/tokenize")
def tokenize_endpoint(req: SourceRequest):
    try:
        lexer = Lexer(req.source)
        tokens = [asdict(t) for t in lexer.tokenize()]
        # optional: write to shared contracts file if mounted
        try:
            import json, os
            os.makedirs("/app/contracts", exist_ok=True)
            with open("/app/contracts/tokens.json", "w", encoding="utf-8") as f:
                json.dump({"tokens": tokens}, f, indent=2)
        except Exception:
            # non-fatal if contracts dir isn’t mounted
            pass

        return {"tokens": tokens}
    except LexError as e:
        raise HTTPException(status_code=400, detail=str(e))
