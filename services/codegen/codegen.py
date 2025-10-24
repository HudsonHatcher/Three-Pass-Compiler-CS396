from __future__ import annotations
import os
import json
from typing import Dict, Any
from pydantic import BaseModel
from fastapi import FastAPI, HTTPException

class ASTRequest(BaseModel):
    ast: Dict[str, Any]

class CompileResponse(BaseModel):
    assembly: str
    message: str

app = FastAPI(title="Code Generator Service", version="0.1.0")

def generate_assembly(ast: Dict[str, Any]) -> str:
    """Generate assembly-like code from AST"""
    if ast["type"] != "Program":
        raise ValueError("Expected Program AST node")
    
    assembly_lines = []
    
    for function in ast["functions"]:
        if function["type"] != "Function":
            continue
            
        function_name = function["name"]
        if function_name != "main":
            continue
            
        # Process function body
        for statement in function["body"]:
            if statement["type"] == "VariableDeclaration":
                # Generate code for variable assignment
                value = statement["value"]
                if value["type"] == "NumberLiteral":
                    assembly_lines.append(f"PUSH {value['value']}")
                    assembly_lines.append(f"STORE {statement['name']}")
                    
            elif statement["type"] == "PrintStatement":
                # Generate code for print statement
                expr = statement["value"]
                if expr["type"] == "BinaryExpression":
                    # Handle binary expression
                    if expr["operator"] == "PLUS":
                        # Load left operand
                        if expr["left"]["type"] == "Identifier":
                            assembly_lines.append(f"LOAD {expr['left']['name']}")
                        elif expr["left"]["type"] == "NumberLiteral":
                            assembly_lines.append(f"PUSH {expr['left']['value']}")
                        
                        # Add right operand
                        if expr["right"]["type"] == "NumberLiteral":
                            assembly_lines.append(f"PUSH {expr['right']['value']}")
                        elif expr["right"]["type"] == "Identifier":
                            assembly_lines.append(f"LOAD {expr['right']['name']}")
                        
                        assembly_lines.append("ADD")
                        assembly_lines.append("PRINT")
                elif expr["type"] == "Identifier":
                    assembly_lines.append(f"LOAD {expr['name']}")
                    assembly_lines.append("PRINT")
                elif expr["type"] == "NumberLiteral":
                    assembly_lines.append(f"PUSH {expr['value']}")
                    assembly_lines.append("PRINT")
    
    assembly_lines.append("HALT")
    return "\n".join(assembly_lines)

@app.post("/compile", response_model=CompileResponse)
def compile_ast(request: ASTRequest):
    """Generate assembly code from AST"""
    try:
        assembly = generate_assembly(request.ast)
        
        # Write to contracts file if mounted
        try:
            os.makedirs("/app/contracts", exist_ok=True)
            with open("/app/contracts/assembly.txt", "w", encoding="utf-8") as f:
                f.write(assembly)
        except Exception:
            # Non-fatal if contracts dir isn't mounted
            pass
        
        return CompileResponse(
            assembly=assembly,
            message="Code generation successful"
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Code generation failed: {str(e)}"
        )

@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "codegen"}

@app.get("/")
def root():
    """Root endpoint with service information"""
    return {
        "service": "Code Generator",
        "version": "0.1.0",
        "endpoints": {
            "compile": "POST /compile",
            "health": "GET /health"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
