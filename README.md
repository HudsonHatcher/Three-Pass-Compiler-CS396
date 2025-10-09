# Three-Pass-Compiler-CS396
This project is a modular, containerized implementation of a basic three-pass compiler. Each compilation phase—lexical analysis, parsing, and code generation—is encapsulated as a separate microservice, communicating via HTTP over TCP within Docker containers.

🚀 Features

Compiler split into three isolated microservices:

Lexer (tokenizes source code)

Parser (builds abstract syntax tree)

Code Generator (produces machine code / IR)

Containerized with Docker and orchestrated via Docker Compose

Clean API contracts (JSON) between each phase

User-facing gateway to submit code and retrieve output

Infrastructure as Code (IaC) for reproducible deployment

🧱 Architecture

source_code → [Lexer] → tokens → [Parser] → AST → [CodeGen] → machine code

Each service runs in its own Docker container and communicates via HTTP:

Lexer: http://lexer:8080/lexer/tokenize

Parser: http://parser:8080/parser/parse

CodeGen: http://codegen:8080/codegen/compile

Gateway: http://localhost:8080/compile

📦 Project Structure

.
├── contracts/ # JSON schemas for API contracts
├── services/
│ ├── lexer/ # Lexical analyzer microservice
│ ├── parser/ # Syntax parser microservice
│ ├── codegen/ # Code generator microservice
│ └── gateway/ # Gateway API for end-to-end compilation
├── ops/
│ ├── Dockerfile.* # One per service
│ ├── docker-compose.yml
│ └── terraform/ # (Optional) Terraform config
├── tests/ # Unit & integration tests
└── README.md

📥 Example Input

Source code (example.cmp):

fn main() {
let x = 5;
print(x + 2);
}

📤 Output

Assembly-like output:

PUSH 5
STORE x
LOAD x
PUSH 2
ADD
PRINT
HALT

🧪 Usage (Local Dev)

Clone the repo:

git clone https://github.com/your-org/three-pass-compiler.git

cd three-pass-compiler

Start services:

docker-compose up --build

Send a compile request:

curl -X POST http://localhost:8080/compile

-H "Content-Type: application/json"
-d '{"source": "fn main() { let x = 5; print(x + 2); }"}'

Download output artifact:

Visit http://localhost:8080/compile/{jobId}/artifact
 in your browser.

🛠️ Tech Stack

Python + FastAPI (for all microservices)

Docker + Compose

JSON for service contracts

Terraform / Ansible (optional IaC layer)

OpenTelemetry (for tracing, optional)

⚙️ API Overview

Service	Endpoint	Description
Lexer	POST /lexer/tokenize	Tokenize source code
Parser	POST /parser/parse	Generate AST from tokens
CodeGen	POST /codegen/compile	Generate machine code from AST
Gateway	POST /compile	Full pipeline: source → machine code

📈 Non-Functional Goals

Compiles programs of 50–500 LOC in under 5s

Clear error reporting (with line/column)

Containerized and portable (runs anywhere with Docker)

Automated provisioning using IaC

📄 License

MIT License. See LICENSE for details.