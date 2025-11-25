"""Duck Machine CPU Part 3: CPU
Author: Brynn Kirkham
Date: 02/18/2025
Credits: TBA"""

"""
Duck Machine model DM2025 CPU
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
        # We need subtraction, multiplication, division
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
        """Executes the corresponding function and wrap in a try/except, returning the tuple
        if there is an exception. If failure, then must choose a different flag.
        """
        try:
            #result = self.ALU_OPS[op](in1, in2)
            result = self.ALU_OPS[op](in1, in2)

            if result == 0:
                return result, CondFlag.Z
            if result < 0:
                return result, CondFlag.M
            else:
                return result, CondFlag.P
        except Exception:
            return 0, CondFlag.V
    
class CPUStep(MVCEvent):
    """CPU is beginning step with PC at a given address"""
    def __init__(self, subject: "CPU", pc_addr: int,
                 instr_word: int, instr: Instruction)-> None:
        self.subject = subject
        self.pc_addr = pc_addr
        self.instr_word = instr_word
        self.instr = instr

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
        self.condition = CondFlag.ALWAYS
        self.halted = False
        self.alu = ALU()
        self.pc = self.registers[15]

    def step(self):
        """One fetch/decode/execute step"""
        # Fetch
        # use get method of Register class
        #instr_addr = self.registers[15].get()
        instr_addr = self.pc.get()
        instr_word = self.memory.get(instr_addr)

        # Decode
        instr = decode(instr_word)
        print(f"PC: {instr_addr}, Fetched: {instr_word}, Decoded: {instr}")  # Debugging
        self.notify_all(CPUStep(self, instr_addr, instr_word, instr))

        # BEFORE executing, increment counter
        self.pc.put(self.pc.get() + 1)  # MAY NEED TO MOVE THIS

        # Execute
        # Check instruction predicate
        if instr.cond == CondFlag.ALWAYS or (self.condition.value & instr.cond.value) != 0:
            left = self.registers[instr.reg_src1].get()
            right = self.registers[instr.reg_src2].get() + instr.offset
            result, new_cond = self.alu.exec(instr.op, left, right)
            #self.condition = new_code
            #self.registers[instr.reg_target].put(result)

            # Handle instructions
            if instr.op == OpCode.LOAD:
                #self.registers[instr.reg_target].put(self.memory.get(result))
                good_add = self.registers[instr.reg_src2].get() + instr.offset
                new_mem_addr = self.memory.get(good_add)
                print(f"LOADING: value {new_mem_addr} from address {good_add} into r{instr.reg_target}")
                self.registers[instr.reg_target].put(new_mem_addr)

            elif instr.op == OpCode.STORE:
                #self.memory.put(result, self.registers[instr.reg_target].get())
                good_add = self.registers[instr.reg_src2].get() + instr.offset
                stored = self.registers[instr.reg_target].get()
                print(f"STORING: value {stored} from r{instr.reg_target} into memory address {good_add}")
                self.memory.put(good_add, stored)

            elif instr.op == OpCode.HALT:
                self.halted = True
                print("CPU halted")
                return
            
            elif instr.op == OpCode.ADD and instr.reg_target == 15:  # Conditional Jump (ADD/MZ)
                if (instr.cond & self.condition) != 0:
                    jump_offset = instr.offset
                    new_pc = self.pc.get() + jump_offset
                    self.pc.put(new_pc)
                    print(f"Jumping to PC={self.pc.get()}")

            else:  # Other Arithmetic Operations
                self.registers[instr.reg_target].put(result)
                self.condition = new_cond

        else:
            print(f"Skipping {instr.op} due to predicate mismatch") # Debugging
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



