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
    """The arithmetic logic unit (ALU) executes arithmetic and memory address calculations."""

    ALU_OPS = {
        OpCode.ADD: lambda x, y: x + y,
        OpCode.SUB: lambda x, y: x - y,
        OpCode.MUL: lambda x, y: x * y,
        OpCode.DIV: lambda x, y: x // y if y != 0 else 0,  # Prevent division by zero
        OpCode.LOAD: lambda x, y: x + y,  # Address calculation
        OpCode.STORE: lambda x, y: x + y,  # Address calculation
        OpCode.HALT: lambda x, y: 0,  # No operation
    }

    def exec(self, op: OpCode, in1: int, in2: int) -> tuple[int, CondFlag]:
        """Executes an operation and returns the result and condition flags."""
        try:
            result = ALU.ALU_OPS[op](in1, in2)
            if result == 0:
                return result, CondFlag.Z
            elif result < 0:
                return result, CondFlag.M
            else:
                return result, CondFlag.P
        except Exception:
            return 0, CondFlag.V  # Handle exceptions like division by zero


class CPUStep(MVCEvent):
    """CPU is beginning step with PC at a given address."""

    def __init__(self, subject: "CPU", pc_addr: int, instr_word: int, instr: Instruction):
        self.subject = subject
        self.pc_addr = pc_addr
        self.instr_word = instr_word
        self.instr = instr


class CPU(MVCListenable):
    """Duck Machine Central Processing Unit (CPU)."""

    def __init__(self, memory: Memory):
        super().__init__()
        self.memory = memory  # Memory connection
        self.registers = [ZeroRegister()] + [Register() for _ in range(15)]
        self.condition = CondFlag.ALWAYS
        self.halted = False
        self.alu = ALU()
        self.pc = self.registers[15]  # Alias for the program counter

    def step(self):
        """One fetch/decode/execute step."""

        # FETCH
        instr_addr = self.pc.get()
        if instr_addr >= len(self.memory) or instr_addr < 0:
            print(f"Memory address {instr_addr} out of bounds")  # Prevents SegFaults

        instr_word = self.memory.get(instr_addr)

        # DECODE
        instr = decode(instr_word)
        print(f"PC: {instr_addr}, Fetched: {instr_word}, Decoded: {instr}")  # Debugging
        self.notify_all(CPUStep(self, instr_addr, instr_word, instr))

        # INCREMENT PC BEFORE EXECUTION
        self.pc.put(self.pc.get() + 1)

        # EXECUTE
        predicate = self.condition.value & instr.cond.value
        if predicate != 0:
            left = self.registers[instr.reg_src1].get()
            right = self.registers[instr.reg_src2].get() + instr.offset
            result, new_cond = self.alu.exec(instr.op, left, right)

            # HANDLE INSTRUCTIONS
            if instr.op == OpCode.LOAD:
                effective_address = self.registers[instr.reg_src2].get() + instr.offset
                if not (0 <= effective_address < len(self.memory)):  # Memory boundary check
                    raise print(f"Memory address {effective_address} out of bounds")

                new_mem_value = self.memory.get(effective_address)
                print(f"LOADING: value {new_mem_value} from address {effective_address} into r{instr.reg_target}")
                self.registers[instr.reg_target].put(new_mem_value)

            elif instr.op == OpCode.STORE:
                effective_address = self.registers[instr.reg_src2].get() + instr.offset
                if not (0 <= effective_address < len(self.memory)):
                    raise print(f"Memory address {effective_address} out of bounds")

                stored_value = self.registers[instr.reg_target].get()
                print(f"STORING: value {stored_value} from r{instr.reg_target} into memory address {effective_address}")
                self.memory.put(effective_address, stored_value)

            elif instr.op == OpCode.HALT:
                self.halted = True
                print("CPU halted")
                return

            elif instr.op == OpCode.ADD and instr.reg_target == 15:  # Conditional Jump (ADD/MZ)
                if (instr.cond & self.condition) != 0:
                    jump_offset = instr.offset
                    new_pc = self.pc.get() + jump_offset
                    if not (0 <= new_pc < len(self.memory)):  # Validate jump target
                       print(f"Jumping to out-of-bounds PC={new_pc}")

                    self.pc.put(new_pc)
                    print(f"Jumping to PC={self.pc.get()}")

            else:  # Other Arithmetic Operations
                self.registers[instr.reg_target].put(result)
                self.condition = new_cond

        else:
            print(f"Skipping {instr.op} due to predicate mismatch")
            self.pc.put(self.pc.get() + 4)  # Ensure correct PC step

    def run(self, from_addr=0, single_step=False):
        """Execute instructions until a HALT is encountered."""
        self.halted = False
        self.pc.put(from_addr)
        step_count = 0

        while not self.halted:
            if single_step:
                input(f"Step {step_count}; press enter")
            self.step()
            step_count += 1
