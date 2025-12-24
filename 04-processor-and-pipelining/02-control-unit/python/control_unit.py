#!/usr/bin/env python3
"""
控制單元模擬器
Control Unit Simulator

本程式模擬 RISC-V 處理器的控制單元：
- 主控制單元 (Main Control Unit)
- ALU 控制單元 (ALU Control Unit)
- 控制信號產生

This program simulates the control unit of a RISC-V processor.
"""

from dataclasses import dataclass
from typing import Dict, Optional, Tuple
from enum import Enum, IntEnum


class Opcode(IntEnum):
    """RISC-V 主要 Opcode"""
    R_TYPE = 0b0110011    # R-type: add, sub, and, or, xor, sll, srl, sra, slt, sltu
    I_TYPE = 0b0010011    # I-type ALU: addi, andi, ori, xori, slti, sltiu, slli, srli, srai
    LOAD = 0b0000011      # Load: lb, lh, lw, lbu, lhu
    STORE = 0b0100011     # Store: sb, sh, sw
    BRANCH = 0b1100011    # Branch: beq, bne, blt, bge, bltu, bgeu
    JAL = 0b1101111       # Jump and Link
    JALR = 0b1100111      # Jump and Link Register
    LUI = 0b0110111       # Load Upper Immediate
    AUIPC = 0b0010111     # Add Upper Immediate to PC


class ALUOp(IntEnum):
    """ALU 操作類型 (由主控制單元產生)"""
    ADD = 0b00       # 載入/儲存：使用加法計算位址
    BRANCH = 0b01    # 分支：使用減法比較
    R_TYPE = 0b10    # R-type：根據 funct3/funct7 決定
    I_TYPE = 0b11    # I-type ALU：根據 funct3 決定


class ALUControl(IntEnum):
    """ALU 控制信號 (由 ALU 控制單元產生)"""
    ADD = 0b0010
    SUB = 0b0110
    AND = 0b0000
    OR = 0b0001
    XOR = 0b0011
    SLT = 0b0111     # Set Less Than (signed)
    SLTU = 0b1000    # Set Less Than Unsigned
    SLL = 0b0100     # Shift Left Logical
    SRL = 0b0101     # Shift Right Logical
    SRA = 0b1001     # Shift Right Arithmetic


@dataclass
class ControlSignals:
    """控制信號"""
    # 暫存器
    RegWrite: bool = False      # 寫入暫存器
    # 記憶體
    MemRead: bool = False       # 讀取記憶體
    MemWrite: bool = False      # 寫入記憶體
    MemToReg: bool = False      # 記憶體資料寫入暫存器
    # ALU
    ALUSrc: bool = False        # ALU 第二運算元來源 (0: reg, 1: imm)
    ALUOp: int = 0              # ALU 操作類型
    # 分支/跳躍
    Branch: bool = False        # 分支指令
    Jump: bool = False          # 跳躍指令
    # 其他
    PCSrc: int = 0              # PC 來源 (0: PC+4, 1: branch, 2: jal, 3: jalr)

    def __str__(self):
        signals = []
        if self.RegWrite: signals.append("RegWrite")
        if self.MemRead: signals.append("MemRead")
        if self.MemWrite: signals.append("MemWrite")
        if self.MemToReg: signals.append("MemToReg")
        if self.ALUSrc: signals.append("ALUSrc")
        if self.Branch: signals.append("Branch")
        if self.Jump: signals.append("Jump")
        signals.append(f"ALUOp={self.ALUOp:02b}")
        return ", ".join(signals)


class MainControlUnit:
    """
    主控制單元

    根據指令的 opcode 產生控制信號。
    這是單週期或管線處理器的核心控制邏輯。
    """

    def __init__(self):
        # 控制信號真值表
        self.control_table: Dict[int, ControlSignals] = {
            Opcode.R_TYPE: ControlSignals(
                RegWrite=True,
                ALUOp=ALUOp.R_TYPE
            ),
            Opcode.I_TYPE: ControlSignals(
                RegWrite=True,
                ALUSrc=True,
                ALUOp=ALUOp.I_TYPE
            ),
            Opcode.LOAD: ControlSignals(
                RegWrite=True,
                MemRead=True,
                MemToReg=True,
                ALUSrc=True,
                ALUOp=ALUOp.ADD
            ),
            Opcode.STORE: ControlSignals(
                MemWrite=True,
                ALUSrc=True,
                ALUOp=ALUOp.ADD
            ),
            Opcode.BRANCH: ControlSignals(
                Branch=True,
                ALUOp=ALUOp.BRANCH
            ),
            Opcode.JAL: ControlSignals(
                RegWrite=True,
                Jump=True,
                PCSrc=2
            ),
            Opcode.JALR: ControlSignals(
                RegWrite=True,
                Jump=True,
                ALUSrc=True,
                ALUOp=ALUOp.ADD,
                PCSrc=3
            ),
            Opcode.LUI: ControlSignals(
                RegWrite=True,
                ALUSrc=True
            ),
            Opcode.AUIPC: ControlSignals(
                RegWrite=True,
                ALUSrc=True
            ),
        }

    def decode(self, opcode: int) -> ControlSignals:
        """根據 opcode 產生控制信號"""
        return self.control_table.get(opcode, ControlSignals())

    def print_truth_table(self):
        """印出控制信號真值表"""
        print("\n" + "=" * 90)
        print("主控制單元真值表")
        print("=" * 90)

        headers = ["Opcode", "指令類型", "RegWrite", "MemRead", "MemWrite",
                  "MemToReg", "ALUSrc", "Branch", "Jump", "ALUOp"]
        print(f"{'|'.join(h.center(10) for h in headers)}")
        print("-" * 90)

        opcode_names = {
            Opcode.R_TYPE: "R-type",
            Opcode.I_TYPE: "I-type ALU",
            Opcode.LOAD: "Load",
            Opcode.STORE: "Store",
            Opcode.BRANCH: "Branch",
            Opcode.JAL: "JAL",
            Opcode.JALR: "JALR",
            Opcode.LUI: "LUI",
            Opcode.AUIPC: "AUIPC",
        }

        for opcode, signals in self.control_table.items():
            row = [
                f"{opcode:07b}",
                opcode_names.get(opcode, "?"),
                "1" if signals.RegWrite else "0",
                "1" if signals.MemRead else "0",
                "1" if signals.MemWrite else "0",
                "1" if signals.MemToReg else "0",
                "1" if signals.ALUSrc else "0",
                "1" if signals.Branch else "0",
                "1" if signals.Jump else "0",
                f"{signals.ALUOp:02b}",
            ]
            print(f"{'|'.join(v.center(10) for v in row)}")


class ALUControlUnit:
    """
    ALU 控制單元

    根據 ALUOp 和 funct3/funct7 產生 ALU 控制信號。
    """

    def __init__(self):
        # R-type 指令的 ALU 控制對照表
        # key: (funct3, funct7)
        self.r_type_table: Dict[Tuple[int, int], ALUControl] = {
            (0b000, 0b0000000): ALUControl.ADD,   # add
            (0b000, 0b0100000): ALUControl.SUB,   # sub
            (0b111, 0b0000000): ALUControl.AND,   # and
            (0b110, 0b0000000): ALUControl.OR,    # or
            (0b100, 0b0000000): ALUControl.XOR,   # xor
            (0b001, 0b0000000): ALUControl.SLL,   # sll
            (0b101, 0b0000000): ALUControl.SRL,   # srl
            (0b101, 0b0100000): ALUControl.SRA,   # sra
            (0b010, 0b0000000): ALUControl.SLT,   # slt
            (0b011, 0b0000000): ALUControl.SLTU,  # sltu
        }

        # I-type 指令的 ALU 控制對照表
        # key: funct3 (funct7 只用於移位指令)
        self.i_type_table: Dict[int, ALUControl] = {
            0b000: ALUControl.ADD,   # addi
            0b111: ALUControl.AND,   # andi
            0b110: ALUControl.OR,    # ori
            0b100: ALUControl.XOR,   # xori
            0b010: ALUControl.SLT,   # slti
            0b011: ALUControl.SLTU,  # sltiu
            0b001: ALUControl.SLL,   # slli
            0b101: ALUControl.SRL,   # srli (或 srai，需要看 imm[10])
        }

    def decode(self, alu_op: int, funct3: int, funct7: int = 0) -> ALUControl:
        """
        根據 ALUOp 和 funct 欄位產生 ALU 控制信號

        Args:
            alu_op: 來自主控制單元的 ALUOp
            funct3: 指令的 funct3 欄位
            funct7: 指令的 funct7 欄位
        """
        if alu_op == ALUOp.ADD:
            # Load/Store: 固定使用加法
            return ALUControl.ADD

        elif alu_op == ALUOp.BRANCH:
            # Branch: 使用減法進行比較
            return ALUControl.SUB

        elif alu_op == ALUOp.R_TYPE:
            # R-type: 根據 funct3 和 funct7 決定
            return self.r_type_table.get((funct3, funct7), ALUControl.ADD)

        elif alu_op == ALUOp.I_TYPE:
            # I-type: 根據 funct3 決定
            # 注意：srli/srai 需要看 imm[10]（對應 funct7 的位置）
            if funct3 == 0b101 and funct7 == 0b0100000:
                return ALUControl.SRA
            return self.i_type_table.get(funct3, ALUControl.ADD)

        return ALUControl.ADD

    def print_truth_table(self):
        """印出 ALU 控制真值表"""
        print("\n" + "=" * 70)
        print("ALU 控制單元真值表")
        print("=" * 70)

        print("\nR-type 指令 (ALUOp = 10):")
        print("-" * 50)
        print(f"{'funct7':<10}{'funct3':<10}{'ALU Control':<15}{'操作':<15}")
        print("-" * 50)

        alu_names = {
            ALUControl.ADD: "加法",
            ALUControl.SUB: "減法",
            ALUControl.AND: "AND",
            ALUControl.OR: "OR",
            ALUControl.XOR: "XOR",
            ALUControl.SLL: "左移",
            ALUControl.SRL: "邏輯右移",
            ALUControl.SRA: "算術右移",
            ALUControl.SLT: "小於設定",
            ALUControl.SLTU: "無號小於",
        }

        instr_names = {
            (0b000, 0b0000000): "add",
            (0b000, 0b0100000): "sub",
            (0b111, 0b0000000): "and",
            (0b110, 0b0000000): "or",
            (0b100, 0b0000000): "xor",
            (0b001, 0b0000000): "sll",
            (0b101, 0b0000000): "srl",
            (0b101, 0b0100000): "sra",
            (0b010, 0b0000000): "slt",
            (0b011, 0b0000000): "sltu",
        }

        for (funct3, funct7), alu_ctrl in self.r_type_table.items():
            instr = instr_names.get((funct3, funct7), "?")
            print(f"{funct7:07b}   {funct3:03b}       "
                  f"{alu_ctrl:04b} ({instr:<5})  {alu_names[alu_ctrl]}")


class ProcessorDatapath:
    """
    處理器資料路徑模擬

    展示指令如何被解碼和執行。
    """

    def __init__(self):
        self.main_control = MainControlUnit()
        self.alu_control = ALUControlUnit()
        self.registers = [0] * 32
        self.memory = {}
        self.pc = 0

    def decode_instruction(self, instruction: int) -> Dict:
        """解碼指令"""
        # 提取各欄位
        opcode = instruction & 0x7F
        rd = (instruction >> 7) & 0x1F
        funct3 = (instruction >> 12) & 0x7
        rs1 = (instruction >> 15) & 0x1F
        rs2 = (instruction >> 20) & 0x1F
        funct7 = (instruction >> 25) & 0x7F

        # I-type 立即值
        imm_i = (instruction >> 20) & 0xFFF
        if imm_i & 0x800:  # 符號擴展
            imm_i -= 0x1000

        # S-type 立即值
        imm_s = ((instruction >> 25) << 5) | ((instruction >> 7) & 0x1F)
        if imm_s & 0x800:
            imm_s -= 0x1000

        # B-type 立即值
        imm_b = (((instruction >> 31) << 12) |
                 (((instruction >> 7) & 1) << 11) |
                 (((instruction >> 25) & 0x3F) << 5) |
                 (((instruction >> 8) & 0xF) << 1))
        if imm_b & 0x1000:
            imm_b -= 0x2000

        # U-type 立即值
        imm_u = instruction & 0xFFFFF000

        # J-type 立即值
        imm_j = (((instruction >> 31) << 20) |
                 (((instruction >> 12) & 0xFF) << 12) |
                 (((instruction >> 20) & 1) << 11) |
                 (((instruction >> 21) & 0x3FF) << 1))
        if imm_j & 0x100000:
            imm_j -= 0x200000

        return {
            'opcode': opcode,
            'rd': rd,
            'funct3': funct3,
            'rs1': rs1,
            'rs2': rs2,
            'funct7': funct7,
            'imm_i': imm_i,
            'imm_s': imm_s,
            'imm_b': imm_b,
            'imm_u': imm_u,
            'imm_j': imm_j,
        }

    def execute(self, instruction: int) -> str:
        """執行指令並返回說明"""
        decoded = self.decode_instruction(instruction)
        opcode = decoded['opcode']

        # 主控制單元產生控制信號
        ctrl = self.main_control.decode(opcode)

        # ALU 控制單元產生 ALU 控制
        alu_ctrl = self.alu_control.decode(
            ctrl.ALUOp,
            decoded['funct3'],
            decoded['funct7']
        )

        result = []
        result.append(f"\n指令: {instruction:08X}")
        result.append(f"Opcode: {opcode:07b}")
        result.append(f"\n控制信號: {ctrl}")
        result.append(f"ALU Control: {alu_ctrl:04b} ({alu_ctrl.name})")

        return "\n".join(result)


def demo_control_signals():
    """示範控制信號產生"""
    print("=" * 60)
    print("示範 1：各類指令的控制信號")
    print("=" * 60)

    datapath = ProcessorDatapath()

    instructions = [
        # R-type: add x1, x2, x3
        (0x003100B3, "add x1, x2, x3"),
        # I-type: addi x1, x2, 10
        (0x00A10093, "addi x1, x2, 10"),
        # Load: lw x1, 0(x2)
        (0x00012083, "lw x1, 0(x2)"),
        # Store: sw x1, 0(x2)
        (0x00112023, "sw x1, 0(x2)"),
        # Branch: beq x1, x2, offset
        (0x00208463, "beq x1, x2, 8"),
        # JAL: jal x1, offset
        (0x008000EF, "jal x1, 8"),
    ]

    for instr, name in instructions:
        print(f"\n{'─'*50}")
        print(f"指令: {name}")
        print(datapath.execute(instr))


def demo_datapath_flow():
    """展示資料路徑流程"""
    print("\n" + "=" * 60)
    print("示範 2：資料路徑流程")
    print("=" * 60)

    print("""
RISC-V 單週期資料路徑：

                    ┌─────────────────────────────────────────────────────┐
                    │                  Control Unit                       │
                    │   ┌───────────┐      ┌─────────────┐               │
        Instruction─┼──►│   Main    │─────►│    ALU      │               │
           opcode   │   │  Control  │ ALUOp│   Control   │               │
                    │   └───────────┘      └─────────────┘               │
                    │         │                   │                       │
                    │    Control Signals     ALU Control                  │
                    └─────────┼───────────────────┼───────────────────────┘
                              │                   │
    ┌──────────┐         ┌────▼────┐         ┌────▼────┐         ┌──────────┐
    │          │         │         │         │         │         │          │
    │  Instr   │────────►│ Register│────────►│   ALU   │────────►│  Data    │
    │  Memory  │         │  File   │         │         │         │  Memory  │
    │          │         │         │         │         │         │          │
    └──────────┘         └─────────┘         └─────────┘         └──────────┘
         ▲                    ▲                   ▲                    │
         │                    │                   │                    │
         PC ◄─────────────────┴───────────────────┴────────────────────┘
                                    (write back)


R-type 指令流程 (add x1, x2, x3):
─────────────────────────────────
1. IF: 從指令記憶體讀取指令
2. ID: 解碼指令，讀取 x2 和 x3
3. EX: ALU 計算 x2 + x3
4. MEM: (不使用)
5. WB: 結果寫回 x1

控制信號：
- RegWrite = 1 (寫入暫存器)
- ALUSrc = 0 (第二運算元來自暫存器)
- MemRead = 0
- MemWrite = 0
- MemToReg = 0 (ALU 結果寫回)
- Branch = 0


Load 指令流程 (lw x1, 0(x2)):
─────────────────────────────
1. IF: 從指令記憶體讀取指令
2. ID: 解碼指令，讀取 x2
3. EX: ALU 計算 x2 + offset
4. MEM: 從資料記憶體讀取
5. WB: 記憶體資料寫回 x1

控制信號：
- RegWrite = 1
- ALUSrc = 1 (第二運算元來自立即值)
- MemRead = 1
- MemWrite = 0
- MemToReg = 1 (記憶體資料寫回)
- Branch = 0


Store 指令流程 (sw x1, 0(x2)):
─────────────────────────────
1. IF: 從指令記憶體讀取指令
2. ID: 解碼指令，讀取 x1 和 x2
3. EX: ALU 計算 x2 + offset
4. MEM: 將 x1 寫入資料記憶體
5. WB: (不使用)

控制信號：
- RegWrite = 0 (不寫暫存器)
- ALUSrc = 1
- MemRead = 0
- MemWrite = 1
- Branch = 0


Branch 指令流程 (beq x1, x2, offset):
────────────────────────────────────
1. IF: 從指令記憶體讀取指令
2. ID: 解碼指令，讀取 x1 和 x2
3. EX: ALU 計算 x1 - x2，判斷是否相等
4. MEM: (不使用)
5. WB: 更新 PC（如果分支成立）

控制信號：
- RegWrite = 0
- ALUSrc = 0
- MemRead = 0
- MemWrite = 0
- Branch = 1
- ALU 用減法判斷零
""")


def main():
    """主程式"""
    print("=" * 60)
    print("    控制單元模擬器")
    print("    Control Unit Simulator")
    print("=" * 60)

    main_ctrl = MainControlUnit()
    alu_ctrl = ALUControlUnit()

    # 印出真值表
    main_ctrl.print_truth_table()
    alu_ctrl.print_truth_table()

    # 示範
    demo_control_signals()
    demo_datapath_flow()

    print("\n" + "=" * 60)
    print("模擬完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
