"""
Duck Machine model DM2022 CPU

Max Brooks, 2025-02-16, CS 211
Credits: 
N/A
"""

import context  #  Python import search from project root
from instruction_set.instr_format import Instruction, OpCode, CondFlag, decode

from cpu.memory import Memory
from cpu.register import Register, ZeroRegister
from cpu.mvc import MVCEvent, MVCListenable

import logging
logging.basicConfig()
log = logging.getLogger(__name__)
log.setLevel(logging.INFO)


# Class for the arithmetic logic unit (ALU)

class ALU(object):
    """The arithmetic logic unit (also called a "functional unit"
    in a modern CPU) executes a selected function but does not
    otherwise manage CPU state. A modern CPU core may have several
    ALUs to boost performance by performing multiple operatons
    in parallel, but the Duck Machine has just one ALU in one core.
    """
    # The ALU chooses one operation to apply based on a provided
    # operation code.  These are just simple functions of two arguments;
    # in hardware we would use a multiplexer circuit to connect the
    # inputs and output to the selected circuitry for each operation.
    ALU_OPS = {
        OpCode.ADD: lambda x, y: x + y,
        OpCode.SUB: lambda x, y: x - y,
        OpCode.MUL: lambda x, y: x * y,
        OpCode.DIV: lambda x, y: x // y,
        # For memory access operations load, store, the ALU
        # performs the address calculation
        OpCode.LOAD: lambda x, y: x + y,
        OpCode.STORE: lambda x, y: x + y,
        # Some operations perform no operation
        OpCode.HALT: lambda x, y: 0
    }

    def exec(self, op: OpCode, in1: int, in2: int) -> tuple[int, CondFlag]:
        """ Look up the input OpCode in the ALU_OPS table and apply the corresponding function to in1 and in2 """
        try:
            operation = self.ALU_OPS[op]
            result = operation(in1, in2)
        except:
            return (0, CondFlag.V)
        else:
            if result == 0:
                return (result, CondFlag.Z)
            elif result < 0:
                return (result, CondFlag.M)
            elif result > 0:
                return (result, CondFlag.P)
            else:
                return f"Exception case did not catch failed operation"


# Class for notifying the view component of CPU "step" events

class CPUStep(MVCEvent):
    """CPU is beginning step with PC at a given address"""
    def __init__(self, subject: "CPU", pc_addr: int,
                instr_word: int, instr: Instruction)-> None:
        self.subject = subject
        self.pc_addr = pc_addr
        self.instr_word = instr_word
        self.instr = instr


# Class for the central processing unit (CPU)

class CPU(MVCListenable):
    """Duck Machine central processing unit (CPU)
    has 16 registers (including r0 that always holds zero
    and r15 that holds the program counter), a few
    flag registers (condition codes, halted state),
    and some logic for sequencing execution.  The CPU
    does not contain the main memory but has a bus connecting
    it to a separate memory.
    """
    def __init__(self, memory: Memory):
        super().__init__()
        self.memory = memory  # Not part of CPU; what we really have is a connection
        self.registers = [ ZeroRegister(), Register(), Register(), Register(),
                            Register(), Register(), Register(), Register(),
                            Register(), Register(), Register(), Register(),
                            Register(), Register(), Register(), Register() ]
        self.pc = self.registers[15]
        self.condition = CondFlag.ALWAYS
        self.halted = False
        self.alu = ALU()
    
    def step(self):
        """One fetch/decode/execute step"""
        # Fetch
        instr_addr = self.pc.get()
        instr_word = self.memory.get(instr_addr)
        # Decode
        instr = decode(instr_word)
        # Display the CPU state when we have decoded the instruction,
        # before we have executed it
        self.notify_all(CPUStep(self, instr_addr, instr_word, instr))
        # Execute
        predicate = self.condition.value & instr.cond.value
        if predicate != CondFlag.NEVER:
        #if instr.cond == CondFlag.ALWAYS or (self.condition.value & instr.cond.value) != 0:
            # Set value of the left operand
            src1_reg = self.registers[instr.reg_src1]
            left_oper = src1_reg.get()
            # Set value of the right operand
            src2_reg = self.registers[instr.reg_src2]
            right_oper = instr.offset + src2_reg.get()
            # Calculate result value and new condition code
            result, new_cond = self.alu.exec(instr.op, left_oper, right_oper)
            # Increment the program counter
            self.pc.put(self.pc.get() + 1)
            # Complete the operation
            if instr.op == OpCode.STORE:
                # Use the result of the calculation as a memory address
                store_memory_addr = result
                # Save the value of the target register to that location in memory
                store_target_reg = self.registers[instr.reg_target]
                store_val = store_target_reg.get()
                self.memory.put(store_memory_addr, store_val)
            elif instr.op == OpCode.LOAD:
                # Use the result of the calculation as a memory address
                load_memory_addr = result
                # Fetch the value of that location in memory and store it in the target register
                load_target_reg = self.registers[instr.reg_target]
                load_val = self.memory.get(load_memory_addr)
                load_target_reg.put(load_val)
            elif instr.op == OpCode.HALT:
                # Set the halt flag to True
                self.halted = True
                return
            else:
                # Store the result of the calculation in the target register
                calc_target_reg = self.registers[instr.reg_target]
                calc_target_reg.put(result)
                # Store the new condition code in the CPU condiion field
                self.condition = new_cond
        else:
            # Increment the program counter
            self.pc.put(self.pc.get() + 1)

    def run(self, from_addr=0,  single_step=False) -> None:
        """Step the CPU until it executes a HALT"""
        self.halted = False
        self.registers[15].put(from_addr)
        step_count = 0
        while not self.halted:
            if single_step:
                input(f"Step {step_count}; press enter")
            self.step()
            step_count += 1