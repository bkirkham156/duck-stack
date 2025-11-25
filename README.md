# 🦆 Duck Stack — A Stack-Based Toy Language, Compiler, and Virtual Machine

Duck Stack is a custom-built mini programming language featuring its own compiler,
parser, bytecode instructions, and stack-based virtual machine. The project demonstrates
systems-level thinking and low-level execution models in Python.

## 🚀 Features
- Lexer & parser for the Duck Stack language  
- Abstract syntax tree (AST) construction  
- Bytecode generation and assembly  
- Custom instruction set  
- Stack-based virtual machine  
- Tests and example programs  

## 🗂 Project Structure
```
duck-stack/
├── asm/                # Assembler components
├── compiler/           # Parser, AST, codegen
├── cpu/                # VM CPU-level logic
├── instruction_set/    # Instruction encodings & opcodes
├── programs/           # Example user programs
├── tests/              # Automated tests
├── run/                # Runtime helpers
├── graphics/           # Optional UI/graphics parts
├── context.py          # Shared context utilities
├── LICENSE
└── .gitignore
```

## ▶️ Running the Compiler & VM
Commands may vary depending on program:

```
python compiler/compile.py programs/example.duck
python run/run.py programs/example.duckbc
```

*(Adjust based on your file layout.)*

## 📄 License
MIT License (included)
