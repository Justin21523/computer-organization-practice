#!/usr/bin/env python3
"""
RISC-V 指令集模擬器 (RISC-V Instruction Set Simulator)

本程式實作一個簡化的 RISC-V (RV32I) 模擬器，包含：
- 32 個暫存器 (x0-x31)
- 基本整數指令 (R-type, I-type, S-type, B-type, U-type, J-type)
- 記憶體存取
- 指令解碼與執行

This program implements a simplified RISC-V (RV32I) simulator including:
- 32 registers (x0-x31)
- Basic integer instructions
- Memory access
- Instruction decoding and execution
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Callable
from enum import Enum, auto
import struct


class Opcode(Enum):
    """RISC-V 操作碼 (RISC-V Opcodes)"""
    LUI = 0b0110111      # Load Upper Immediate
    AUIPC = 0b0010111    # Add Upper Immediate to PC
    JAL = 0b1101111      # Jump and Link
    JALR = 0b1100111     # Jump and Link Register
    BRANCH = 0b1100011   # Branch instructions
    LOAD = 0b0000011     # Load instructions
    STORE = 0b0100011    # Store instructions
    OP_IMM = 0b0010011   # Immediate arithmetic
    OP = 0b0110011       # Register arithmetic
    SYSTEM = 0b1110011   # System instructions


class Funct3(Enum):
    """Funct3 欄位值 (Funct3 field values)"""
    # Branch
    BEQ = 0b000
    BNE = 0b001
    BLT = 0b100
    BGE = 0b101
    BLTU = 0b110
    BGEU = 0b111
    # Load/Store
    BYTE = 0b000
    HALF = 0b001
    WORD = 0b010
    # ALU
    ADD_SUB = 0b000
    SLL = 0b001
    SLT = 0b010
    SLTU = 0b011
    XOR = 0b100
    SRL_SRA = 0b101
    OR = 0b110
    AND = 0b111


# RISC-V 暫存器名稱對應 (RISC-V Register ABI Names)
REG_NAMES = {
    0: "zero", 1: "ra", 2: "sp", 3: "gp", 4: "tp",
    5: "t0", 6: "t1", 7: "t2",
    8: "s0/fp", 9: "s1",
    10: "a0", 11: "a1", 12: "a2", 13: "a3",
    14: "a4", 15: "a5", 16: "a6", 17: "a7",
    18: "s2", 19: "s3", 20: "s4", 21: "s5",
    22: "s6", 23: "s7", 24: "s8", 25: "s9",
    26: "s10", 27: "s11",
    28: "t3", 29: "t4", 30: "t5", 31: "t6"
}


@dataclass
class DecodedInstruction:
    """解碼後的指令結構 (Decoded instruction structure)"""
    raw: int                    # 原始指令
    opcode: int                 # 操作碼
    rd: int = 0                 # 目的暫存器
    rs1: int = 0                # 來源暫存器 1
    rs2: int = 0                # 來源暫存器 2
    funct3: int = 0             # 功能碼 3
    funct7: int = 0             # 功能碼 7
    imm: int = 0                # 立即值
    inst_type: str = ""         # 指令類型


class RISCVSimulator:
    """
    RISC-V RV32I 模擬器
    RISC-V RV32I Simulator
    """

    def __init__(self, memory_size: int = 4096):
        """
        初始化模擬器
        Initialize the simulator

        Args:
            memory_size: 記憶體大小（bytes）
        """
        # 32 個 32-bit 暫存器 (32 registers, each 32-bit)
        self.registers: List[int] = [0] * 32

        # 程式計數器 (Program Counter)
        self.pc: int = 0

        # 記憶體 (Memory) - byte addressable
        self.memory: bytearray = bytearray(memory_size)

        # 執行統計 (Execution statistics)
        self.instruction_count: int = 0
        self.cycle_count: int = 0

        # 執行歷史 (Execution history)
        self.execution_log: List[str] = []

    def reset(self):
        """重置模擬器狀態 (Reset simulator state)"""
        self.registers = [0] * 32
        self.pc = 0
        self.instruction_count = 0
        self.cycle_count = 0
        self.execution_log = []

    def get_register(self, reg: int) -> int:
        """
        讀取暫存器 (Read register)
        x0 永遠為 0 (x0 is always 0)
        """
        if reg == 0:
            return 0
        return self.registers[reg] & 0xFFFFFFFF

    def set_register(self, reg: int, value: int):
        """
        寫入暫存器 (Write register)
        x0 不可寫入 (x0 cannot be written)
        """
        if reg != 0:
            # 確保值為 32-bit (Ensure 32-bit value)
            self.registers[reg] = value & 0xFFFFFFFF

    def sign_extend(self, value: int, bits: int) -> int:
        """
        符號擴展 (Sign extension)

        Args:
            value: 原始值
            bits: 原始位元數

        Returns:
            符號擴展後的 32-bit 值
        """
        sign_bit = 1 << (bits - 1)
        if value & sign_bit:
            # 負數：擴展為 1
            value |= ~((1 << bits) - 1)
        return value & 0xFFFFFFFF

    def to_signed(self, value: int) -> int:
        """轉換為有號數 (Convert to signed)"""
        if value & 0x80000000:
            return value - 0x100000000
        return value

    def load_word(self, address: int) -> int:
        """
        從記憶體載入一個 word (32-bit)
        Load a word (32-bit) from memory
        """
        if address + 4 > len(self.memory):
            raise ValueError(f"Memory access out of bounds: {address:#x}")
        return struct.unpack('<I', self.memory[address:address+4])[0]

    def store_word(self, address: int, value: int):
        """
        儲存一個 word 到記憶體
        Store a word to memory
        """
        if address + 4 > len(self.memory):
            raise ValueError(f"Memory access out of bounds: {address:#x}")
        self.memory[address:address+4] = struct.pack('<I', value & 0xFFFFFFFF)

    def load_program(self, instructions: List[int], start_address: int = 0):
        """
        載入程式到記憶體
        Load program into memory

        Args:
            instructions: 指令列表（每個為 32-bit 整數）
            start_address: 起始位址
        """
        self.pc = start_address
        for i, inst in enumerate(instructions):
            self.store_word(start_address + i * 4, inst)

    def decode(self, instruction: int) -> DecodedInstruction:
        """
        解碼指令 (Decode instruction)

        RISC-V 指令格式：
        - R-type: funct7 | rs2 | rs1 | funct3 | rd | opcode
        - I-type: imm[11:0] | rs1 | funct3 | rd | opcode
        - S-type: imm[11:5] | rs2 | rs1 | funct3 | imm[4:0] | opcode
        - B-type: imm[12|10:5] | rs2 | rs1 | funct3 | imm[4:1|11] | opcode
        - U-type: imm[31:12] | rd | opcode
        - J-type: imm[20|10:1|11|19:12] | rd | opcode
        """
        decoded = DecodedInstruction(raw=instruction, opcode=instruction & 0x7F)

        # 提取共同欄位 (Extract common fields)
        decoded.rd = (instruction >> 7) & 0x1F
        decoded.funct3 = (instruction >> 12) & 0x7
        decoded.rs1 = (instruction >> 15) & 0x1F
        decoded.rs2 = (instruction >> 20) & 0x1F
        decoded.funct7 = (instruction >> 25) & 0x7F

        opcode = decoded.opcode

        # 根據 opcode 決定指令類型和立即值解碼
        # Determine instruction type and decode immediate based on opcode

        if opcode == Opcode.OP.value:
            # R-type: 無立即值
            decoded.inst_type = "R"

        elif opcode in [Opcode.OP_IMM.value, Opcode.LOAD.value, Opcode.JALR.value]:
            # I-type: imm[11:0]
            decoded.inst_type = "I"
            imm = (instruction >> 20) & 0xFFF
            decoded.imm = self.sign_extend(imm, 12)

        elif opcode == Opcode.STORE.value:
            # S-type: imm[11:5] | imm[4:0]
            decoded.inst_type = "S"
            imm = ((instruction >> 25) << 5) | ((instruction >> 7) & 0x1F)
            decoded.imm = self.sign_extend(imm, 12)

        elif opcode == Opcode.BRANCH.value:
            # B-type: imm[12|10:5] | imm[4:1|11]
            decoded.inst_type = "B"
            imm = (
                (((instruction >> 31) & 0x1) << 12) |
                (((instruction >> 7) & 0x1) << 11) |
                (((instruction >> 25) & 0x3F) << 5) |
                (((instruction >> 8) & 0xF) << 1)
            )
            decoded.imm = self.sign_extend(imm, 13)

        elif opcode in [Opcode.LUI.value, Opcode.AUIPC.value]:
            # U-type: imm[31:12]
            decoded.inst_type = "U"
            decoded.imm = instruction & 0xFFFFF000

        elif opcode == Opcode.JAL.value:
            # J-type: imm[20|10:1|11|19:12]
            decoded.inst_type = "J"
            imm = (
                (((instruction >> 31) & 0x1) << 20) |
                (((instruction >> 12) & 0xFF) << 12) |
                (((instruction >> 20) & 0x1) << 11) |
                (((instruction >> 21) & 0x3FF) << 1)
            )
            decoded.imm = self.sign_extend(imm, 21)

        return decoded

    def execute(self, decoded: DecodedInstruction) -> bool:
        """
        執行指令 (Execute instruction)

        Returns:
            True if execution should continue, False to halt
        """
        opcode = decoded.opcode
        rd, rs1, rs2 = decoded.rd, decoded.rs1, decoded.rs2
        funct3, funct7 = decoded.funct3, decoded.funct7
        imm = decoded.imm

        # 取得暫存器值 (Get register values)
        rs1_val = self.get_register(rs1)
        rs2_val = self.get_register(rs2)

        next_pc = self.pc + 4
        log_msg = f"PC={self.pc:#06x}: "

        # ========== R-type 指令 ==========
        if opcode == Opcode.OP.value:
            if funct3 == Funct3.ADD_SUB.value:
                if funct7 == 0:
                    # ADD
                    result = (rs1_val + rs2_val) & 0xFFFFFFFF
                    log_msg += f"ADD x{rd}, x{rs1}, x{rs2}  # {result}"
                else:
                    # SUB
                    result = (rs1_val - rs2_val) & 0xFFFFFFFF
                    log_msg += f"SUB x{rd}, x{rs1}, x{rs2}  # {result}"
            elif funct3 == Funct3.AND.value:
                result = rs1_val & rs2_val
                log_msg += f"AND x{rd}, x{rs1}, x{rs2}  # {result}"
            elif funct3 == Funct3.OR.value:
                result = rs1_val | rs2_val
                log_msg += f"OR x{rd}, x{rs1}, x{rs2}  # {result}"
            elif funct3 == Funct3.XOR.value:
                result = rs1_val ^ rs2_val
                log_msg += f"XOR x{rd}, x{rs1}, x{rs2}  # {result}"
            elif funct3 == Funct3.SLL.value:
                result = (rs1_val << (rs2_val & 0x1F)) & 0xFFFFFFFF
                log_msg += f"SLL x{rd}, x{rs1}, x{rs2}  # {result}"
            elif funct3 == Funct3.SRL_SRA.value:
                if funct7 == 0:
                    result = rs1_val >> (rs2_val & 0x1F)
                    log_msg += f"SRL x{rd}, x{rs1}, x{rs2}  # {result}"
                else:
                    # SRA (arithmetic shift)
                    shift = rs2_val & 0x1F
                    result = self.to_signed(rs1_val) >> shift
                    result = result & 0xFFFFFFFF
                    log_msg += f"SRA x{rd}, x{rs1}, x{rs2}  # {result}"
            elif funct3 == Funct3.SLT.value:
                result = 1 if self.to_signed(rs1_val) < self.to_signed(rs2_val) else 0
                log_msg += f"SLT x{rd}, x{rs1}, x{rs2}  # {result}"
            elif funct3 == Funct3.SLTU.value:
                result = 1 if rs1_val < rs2_val else 0
                log_msg += f"SLTU x{rd}, x{rs1}, x{rs2}  # {result}"
            else:
                raise ValueError(f"Unknown R-type funct3: {funct3}")

            self.set_register(rd, result)

        # ========== I-type 算術指令 ==========
        elif opcode == Opcode.OP_IMM.value:
            if funct3 == Funct3.ADD_SUB.value:
                result = (rs1_val + imm) & 0xFFFFFFFF
                log_msg += f"ADDI x{rd}, x{rs1}, {self.to_signed(imm)}  # {result}"
            elif funct3 == Funct3.AND.value:
                result = rs1_val & imm
                log_msg += f"ANDI x{rd}, x{rs1}, {imm}  # {result}"
            elif funct3 == Funct3.OR.value:
                result = rs1_val | imm
                log_msg += f"ORI x{rd}, x{rs1}, {imm}  # {result}"
            elif funct3 == Funct3.XOR.value:
                result = rs1_val ^ imm
                log_msg += f"XORI x{rd}, x{rs1}, {imm}  # {result}"
            elif funct3 == Funct3.SLL.value:
                shamt = imm & 0x1F
                result = (rs1_val << shamt) & 0xFFFFFFFF
                log_msg += f"SLLI x{rd}, x{rs1}, {shamt}  # {result}"
            elif funct3 == Funct3.SRL_SRA.value:
                shamt = imm & 0x1F
                if (imm >> 10) & 1:  # SRAI
                    result = self.to_signed(rs1_val) >> shamt
                    result = result & 0xFFFFFFFF
                    log_msg += f"SRAI x{rd}, x{rs1}, {shamt}  # {result}"
                else:  # SRLI
                    result = rs1_val >> shamt
                    log_msg += f"SRLI x{rd}, x{rs1}, {shamt}  # {result}"
            elif funct3 == Funct3.SLT.value:
                result = 1 if self.to_signed(rs1_val) < self.to_signed(imm) else 0
                log_msg += f"SLTI x{rd}, x{rs1}, {self.to_signed(imm)}  # {result}"
            elif funct3 == Funct3.SLTU.value:
                result = 1 if rs1_val < (imm & 0xFFFFFFFF) else 0
                log_msg += f"SLTIU x{rd}, x{rs1}, {imm}  # {result}"
            else:
                raise ValueError(f"Unknown I-type funct3: {funct3}")

            self.set_register(rd, result)

        # ========== Load 指令 ==========
        elif opcode == Opcode.LOAD.value:
            addr = (rs1_val + imm) & 0xFFFFFFFF
            if funct3 == Funct3.WORD.value:
                result = self.load_word(addr)
                log_msg += f"LW x{rd}, {self.to_signed(imm)}(x{rs1})  # addr={addr:#x}, val={result}"
            else:
                raise ValueError(f"Unsupported load funct3: {funct3}")

            self.set_register(rd, result)

        # ========== Store 指令 ==========
        elif opcode == Opcode.STORE.value:
            addr = (rs1_val + imm) & 0xFFFFFFFF
            if funct3 == Funct3.WORD.value:
                self.store_word(addr, rs2_val)
                log_msg += f"SW x{rs2}, {self.to_signed(imm)}(x{rs1})  # addr={addr:#x}, val={rs2_val}"
            else:
                raise ValueError(f"Unsupported store funct3: {funct3}")

        # ========== Branch 指令 ==========
        elif opcode == Opcode.BRANCH.value:
            branch_taken = False

            if funct3 == Funct3.BEQ.value:
                branch_taken = rs1_val == rs2_val
                log_msg += f"BEQ x{rs1}, x{rs2}, {imm}"
            elif funct3 == Funct3.BNE.value:
                branch_taken = rs1_val != rs2_val
                log_msg += f"BNE x{rs1}, x{rs2}, {imm}"
            elif funct3 == Funct3.BLT.value:
                branch_taken = self.to_signed(rs1_val) < self.to_signed(rs2_val)
                log_msg += f"BLT x{rs1}, x{rs2}, {imm}"
            elif funct3 == Funct3.BGE.value:
                branch_taken = self.to_signed(rs1_val) >= self.to_signed(rs2_val)
                log_msg += f"BGE x{rs1}, x{rs2}, {imm}"
            elif funct3 == Funct3.BLTU.value:
                branch_taken = rs1_val < rs2_val
                log_msg += f"BLTU x{rs1}, x{rs2}, {imm}"
            elif funct3 == Funct3.BGEU.value:
                branch_taken = rs1_val >= rs2_val
                log_msg += f"BGEU x{rs1}, x{rs2}, {imm}"
            else:
                raise ValueError(f"Unknown branch funct3: {funct3}")

            if branch_taken:
                next_pc = (self.pc + imm) & 0xFFFFFFFF
                log_msg += f"  # taken -> {next_pc:#x}"
            else:
                log_msg += f"  # not taken"

        # ========== LUI ==========
        elif opcode == Opcode.LUI.value:
            self.set_register(rd, imm)
            log_msg += f"LUI x{rd}, {imm >> 12}  # {imm:#x}"

        # ========== AUIPC ==========
        elif opcode == Opcode.AUIPC.value:
            result = (self.pc + imm) & 0xFFFFFFFF
            self.set_register(rd, result)
            log_msg += f"AUIPC x{rd}, {imm >> 12}  # {result:#x}"

        # ========== JAL ==========
        elif opcode == Opcode.JAL.value:
            self.set_register(rd, self.pc + 4)
            next_pc = (self.pc + imm) & 0xFFFFFFFF
            log_msg += f"JAL x{rd}, {imm}  # -> {next_pc:#x}"

        # ========== JALR ==========
        elif opcode == Opcode.JALR.value:
            self.set_register(rd, self.pc + 4)
            next_pc = (rs1_val + imm) & 0xFFFFFFFE
            log_msg += f"JALR x{rd}, x{rs1}, {imm}  # -> {next_pc:#x}"

        # ========== ECALL (系統呼叫/停止) ==========
        elif opcode == Opcode.SYSTEM.value:
            log_msg += "ECALL  # halt"
            self.execution_log.append(log_msg)
            return False

        else:
            raise ValueError(f"Unknown opcode: {opcode:#x}")

        self.execution_log.append(log_msg)
        self.pc = next_pc
        self.instruction_count += 1

        return True

    def run(self, max_instructions: int = 1000) -> int:
        """
        執行程式直到停止或達到上限
        Run program until halt or max instructions reached

        Returns:
            執行的指令數
        """
        count = 0
        while count < max_instructions:
            # 取指令 (Fetch)
            instruction = self.load_word(self.pc)

            # 解碼 (Decode)
            decoded = self.decode(instruction)

            # 執行 (Execute)
            if not self.execute(decoded):
                break

            count += 1

        return count

    def dump_registers(self):
        """印出所有暫存器值 (Print all register values)"""
        print("\n暫存器狀態 (Register State):")
        print("-" * 50)
        for i in range(32):
            val = self.get_register(i)
            name = REG_NAMES[i]
            print(f"x{i:2d} ({name:>6s}): {val:10d} ({val:#010x})")

    def dump_execution_log(self):
        """印出執行歷史 (Print execution log)"""
        print("\n執行歷史 (Execution Log):")
        print("-" * 60)
        for log in self.execution_log:
            print(log)


def assemble_instruction(mnemonic: str, *args) -> int:
    """
    簡單組譯器：將組合語言轉為機器碼
    Simple assembler: convert assembly to machine code

    支援的指令 (Supported instructions):
    - ADDI rd, rs1, imm
    - ADD rd, rs1, rs2
    - SUB rd, rs1, rs2
    - AND, OR, XOR, SLL, SRL, SRA
    - LW rd, offset(rs1)
    - SW rs2, offset(rs1)
    - BEQ, BNE, BLT, BGE rs1, rs2, offset
    - LUI rd, imm
    - JAL rd, offset
    - JALR rd, rs1, offset
    - ECALL
    """
    mnemonic = mnemonic.upper()

    # R-type instructions
    r_type = {
        'ADD': (0b0110011, 0b000, 0b0000000),
        'SUB': (0b0110011, 0b000, 0b0100000),
        'AND': (0b0110011, 0b111, 0b0000000),
        'OR':  (0b0110011, 0b110, 0b0000000),
        'XOR': (0b0110011, 0b100, 0b0000000),
        'SLL': (0b0110011, 0b001, 0b0000000),
        'SRL': (0b0110011, 0b101, 0b0000000),
        'SRA': (0b0110011, 0b101, 0b0100000),
        'SLT': (0b0110011, 0b010, 0b0000000),
        'SLTU': (0b0110011, 0b011, 0b0000000),
    }

    # I-type instructions
    i_type = {
        'ADDI': (0b0010011, 0b000),
        'ANDI': (0b0010011, 0b111),
        'ORI':  (0b0010011, 0b110),
        'XORI': (0b0010011, 0b100),
        'SLTI': (0b0010011, 0b010),
        'SLTIU': (0b0010011, 0b011),
        'SLLI': (0b0010011, 0b001),
        'SRLI': (0b0010011, 0b101),
        'SRAI': (0b0010011, 0b101),
        'LW':   (0b0000011, 0b010),
        'JALR': (0b1100111, 0b000),
    }

    # B-type instructions
    b_type = {
        'BEQ': (0b1100011, 0b000),
        'BNE': (0b1100011, 0b001),
        'BLT': (0b1100011, 0b100),
        'BGE': (0b1100011, 0b101),
        'BLTU': (0b1100011, 0b110),
        'BGEU': (0b1100011, 0b111),
    }

    if mnemonic in r_type:
        rd, rs1, rs2 = args
        opcode, funct3, funct7 = r_type[mnemonic]
        return (funct7 << 25) | (rs2 << 20) | (rs1 << 15) | (funct3 << 12) | (rd << 7) | opcode

    elif mnemonic in i_type:
        if mnemonic in ['LW']:
            rd, offset, rs1 = args
            imm = offset
        else:
            rd, rs1, imm = args
        opcode, funct3 = i_type[mnemonic]
        if mnemonic == 'SRAI':
            imm |= 0x400  # Set bit 10 for SRAI
        return ((imm & 0xFFF) << 20) | (rs1 << 15) | (funct3 << 12) | (rd << 7) | opcode

    elif mnemonic == 'SW':
        rs2, offset, rs1 = args
        imm = offset
        opcode, funct3 = 0b0100011, 0b010
        return ((imm >> 5) << 25) | (rs2 << 20) | (rs1 << 15) | (funct3 << 12) | ((imm & 0x1F) << 7) | opcode

    elif mnemonic in b_type:
        rs1, rs2, imm = args
        opcode, funct3 = b_type[mnemonic]
        return (
            (((imm >> 12) & 0x1) << 31) |
            (((imm >> 5) & 0x3F) << 25) |
            (rs2 << 20) |
            (rs1 << 15) |
            (funct3 << 12) |
            (((imm >> 1) & 0xF) << 8) |
            (((imm >> 11) & 0x1) << 7) |
            opcode
        )

    elif mnemonic == 'LUI':
        rd, imm = args
        return (imm << 12) | (rd << 7) | 0b0110111

    elif mnemonic == 'JAL':
        rd, imm = args
        return (
            (((imm >> 20) & 0x1) << 31) |
            (((imm >> 1) & 0x3FF) << 21) |
            (((imm >> 11) & 0x1) << 20) |
            (((imm >> 12) & 0xFF) << 12) |
            (rd << 7) |
            0b1101111
        )

    elif mnemonic == 'ECALL':
        return 0b00000000000000000000000001110011

    else:
        raise ValueError(f"Unknown mnemonic: {mnemonic}")


def demo_factorial():
    """
    示範程式：計算階乘
    Demo program: calculate factorial

    計算 5! = 120

    偽代碼 (Pseudocode):
    n = 5
    result = 1
    while n > 0:
        result = result * n
        n = n - 1
    # result = 120
    """
    print("=" * 60)
    print("示範：階乘計算 (Demo: Factorial Calculation)")
    print("計算 5! = 120")
    print("=" * 60)

    # 使用簡化版本：用加法模擬乘法（因為 RV32I 沒有 MUL）
    # 實際實作會使用 M 擴展的 MUL 指令
    # 這裡展示基本迴圈結構

    # 計算 1+2+3+4+5 = 15 作為替代示範
    print("\n計算 1+2+3+4+5 = 15")

    program = [
        # x1 = 5 (計數器)
        assemble_instruction('ADDI', 1, 0, 5),     # x1 = 5

        # x2 = 0 (累加器)
        assemble_instruction('ADDI', 2, 0, 0),     # x2 = 0

        # loop: (offset = 0x08)
        # x2 = x2 + x1
        assemble_instruction('ADD', 2, 2, 1),      # x2 = x2 + x1

        # x1 = x1 - 1
        assemble_instruction('ADDI', 1, 1, -1),    # x1 = x1 - 1

        # if x1 > 0, goto loop
        assemble_instruction('BNE', 1, 0, -8),     # if x1 != 0, jump back 8 bytes

        # 結束
        assemble_instruction('ECALL'),
    ]

    sim = RISCVSimulator()
    sim.load_program(program)

    print("\n執行中...")
    sim.run()

    print("\n結果:")
    print(f"x2 (結果) = {sim.get_register(2)}")

    sim.dump_execution_log()


def demo_memory_operations():
    """
    示範：記憶體操作
    Demo: Memory operations
    """
    print("\n" + "=" * 60)
    print("示範：記憶體操作 (Demo: Memory Operations)")
    print("=" * 60)

    program = [
        # 設定基底位址 x10 = 0x100
        assemble_instruction('ADDI', 10, 0, 0x100),

        # 設定要存的值 x11 = 42
        assemble_instruction('ADDI', 11, 0, 42),

        # 存到記憶體 [0x100] = 42
        assemble_instruction('SW', 11, 0, 10),

        # 從記憶體讀取到 x12
        assemble_instruction('LW', 12, 0, 10),

        # x12 = x12 * 2 (用加法)
        assemble_instruction('ADD', 12, 12, 12),

        # 存回記憶體 [0x104] = 84
        assemble_instruction('SW', 12, 4, 10),

        assemble_instruction('ECALL'),
    ]

    sim = RISCVSimulator()
    sim.load_program(program)

    print("\n執行中...")
    sim.run()

    print("\n結果:")
    print(f"x12 = {sim.get_register(12)}")
    print(f"Memory[0x100] = {sim.load_word(0x100)}")
    print(f"Memory[0x104] = {sim.load_word(0x104)}")

    sim.dump_execution_log()


def main():
    """主程式 (Main program)"""
    print("=" * 60)
    print("    RISC-V RV32I 指令集模擬器")
    print("    RISC-V RV32I Instruction Set Simulator")
    print("=" * 60)

    # 示範 1：基本運算
    demo_factorial()

    # 示範 2：記憶體操作
    demo_memory_operations()

    print("\n" + "=" * 60)
    print("模擬完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
