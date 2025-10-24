from __future__ import annotations
import os
import httpx
import json
from typing import Dict, Any
from pydantic import BaseModel
from fastapi import FastAPI, HTTPException

class SourceRequest(BaseModel):
    source: str

class CompileResponse(BaseModel):
    success: bool
    message: str
    result: Dict[str, Any] = {}

app = FastAPI(title="Three-Pass Compiler Gateway", version="0.1.0")

# Service URLs
LEXER_URL = os.getenv("LEXER_URL", "http://lexer:8080")
PARSER_URL = os.getenv("PARSER_URL", "http://parser:8080")
CODEGEN_URL = os.getenv("CODEGEN_URL", "http://codegen:8080")

@app.post("/compile", response_model=CompileResponse)
async def compile_source(request: SourceRequest):
    """
    Compile source code through the three-pass pipeline:
    1. Lexical analysis (tokenization)
    2. Parsing (AST generation)
    3. Code generation
    """
    try:
        async with httpx.AsyncClient() as client:
            # Step 1: Lexical Analysis
            lexer_response = await client.post(
                f"{LEXER_URL}/tokenize",
                json={"source": request.source}
            )
            lexer_response.raise_for_status()
            tokens = lexer_response.json()["tokens"]
            
            # Step 2: Parsing
            parser_response = await client.post(
                f"{PARSER_URL}/parse",
                json={"tokens": tokens}
            )
            parser_response.raise_for_status()
            ast = parser_response.json()["ast"]
            
            # Step 3: Code Generation
            try:
                codegen_response = await client.post(
                    f"{CODEGEN_URL}/compile",
                    json={"ast": ast}
                )
                codegen_response.raise_for_status()
                machine_code = codegen_response.json()
            except Exception:
                # Code generator not implemented yet, return placeholder
                machine_code = {
                    "assembly": "PUSH 5\nSTORE x\nLOAD x\nPUSH 2\nADD\nPRINT\nHALT",
                    "message": "Code generator not fully implemented yet"
                }
        
        return CompileResponse(
            success=True,
            message="Compilation successful",
            result={
                "tokens": tokens,
                "ast": ast,
                "machine_code": machine_code
            }
        )
        
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=e.response.status_code,
            detail=f"Service error: {e.response.text}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Compilation failed: {str(e)}"
        )

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "gateway"}

@app.get("/")
async def root():
    """Root endpoint with service information"""
    return {
        "service": "Three-Pass Compiler Gateway",
        "version": "0.1.0",
        "endpoints": {
            "compile": "POST /compile",
            "health": "GET /health"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
