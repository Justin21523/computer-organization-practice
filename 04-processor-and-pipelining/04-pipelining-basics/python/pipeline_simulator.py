#!/usr/bin/env python3
"""
五階段管線模擬器 (Five-Stage Pipeline Simulator)

本程式模擬 RISC-V 風格的五階段管線：
- IF: Instruction Fetch（取指令）
- ID: Instruction Decode（指令解碼）
- EX: Execute（執行）
- MEM: Memory Access（記憶體存取）
- WB: Write Back（寫回）

包含危障偵測與處理：
- Data Hazard（資料危障）
- Control Hazard（控制危障）
- Structural Hazard（結構危障）

This program simulates a RISC-V style five-stage pipeline with hazard detection.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Tuple
from enum import Enum, auto
import copy


class InstructionType(Enum):
    """指令類型 (Instruction Types)"""
    R_TYPE = auto()    # ADD, SUB, AND, OR, etc.
    I_TYPE = auto()    # ADDI, LW, etc.
    S_TYPE = auto()    # SW
    B_TYPE = auto()    # BEQ, BNE, etc.
    NOP = auto()       # No operation


@dataclass
class Instruction:
    """表示一條指令 (Represents an instruction)"""
    name: str                       # 助憶碼
    inst_type: InstructionType      # 指令類型
    rd: Optional[int] = None        # 目的暫存器
    rs1: Optional[int] = None       # 來源暫存器 1
    rs2: Optional[int] = None       # 來源暫存器 2
    imm: Optional[int] = None       # 立即值
    pc: int = 0                     # 程式計數器
    branch_target: Optional[int] = None  # 分支目標
    branch_taken: bool = False      # 分支是否發生

    def __str__(self):
        if self.inst_type == InstructionType.NOP:
            return "NOP"
        elif self.inst_type == InstructionType.R_TYPE:
            return f"{self.name} x{self.rd}, x{self.rs1}, x{self.rs2}"
        elif self.inst_type == InstructionType.I_TYPE:
            if self.name == "LW":
                return f"{self.name} x{self.rd}, {self.imm}(x{self.rs1})"
            return f"{self.name} x{self.rd}, x{self.rs1}, {self.imm}"
        elif self.inst_type == InstructionType.S_TYPE:
            return f"{self.name} x{self.rs2}, {self.imm}(x{self.rs1})"
        elif self.inst_type == InstructionType.B_TYPE:
            return f"{self.name} x{self.rs1}, x{self.rs2}, {self.branch_target}"
        return self.name


@dataclass
class PipelineRegister:
    """管線暫存器 (Pipeline Register)"""
    instruction: Optional[Instruction] = None
    valid: bool = False

    # 用於轉發的值
    alu_result: int = 0
    mem_data: int = 0
    rd_value: int = 0


@dataclass
class HazardInfo:
    """危障資訊 (Hazard Information)"""
    has_hazard: bool = False
    hazard_type: str = ""
    stall_cycles: int = 0
    forward_from: Optional[str] = None
    forward_value: int = 0


class PipelineSimulator:
    """
    五階段管線模擬器
    Five-Stage Pipeline Simulator
    """

    def __init__(self, enable_forwarding: bool = True,
                 enable_branch_prediction: bool = False):
        """
        初始化模擬器

        Args:
            enable_forwarding: 是否啟用轉發 (forwarding/bypassing)
            enable_branch_prediction: 是否啟用分支預測
        """
        self.enable_forwarding = enable_forwarding
        self.enable_branch_prediction = enable_branch_prediction

        # 管線暫存器 (Pipeline Registers)
        self.IF_ID = PipelineRegister()
        self.ID_EX = PipelineRegister()
        self.EX_MEM = PipelineRegister()
        self.MEM_WB = PipelineRegister()

        # 暫存器檔 (Register File)
        self.registers: List[int] = [0] * 32

        # 記憶體 (簡化版)
        self.memory: Dict[int, int] = {}

        # 程式計數器
        self.pc: int = 0

        # 統計資訊
        self.cycle_count: int = 0
        self.instruction_count: int = 0
        self.stall_count: int = 0
        self.forward_count: int = 0
        self.branch_count: int = 0
        self.branch_misprediction_count: int = 0

        # 程式
        self.program: List[Instruction] = []

        # 執行歷史
        self.history: List[Dict] = []

        # 管線停頓
        self.stall: bool = False
        self.flush: bool = False

    def load_program(self, instructions: List[Instruction]):
        """載入程式 (Load program)"""
        self.program = instructions
        for i, inst in enumerate(instructions):
            inst.pc = i * 4

    def reset(self):
        """重置模擬器 (Reset simulator)"""
        self.IF_ID = PipelineRegister()
        self.ID_EX = PipelineRegister()
        self.EX_MEM = PipelineRegister()
        self.MEM_WB = PipelineRegister()
        self.registers = [0] * 32
        self.memory = {}
        self.pc = 0
        self.cycle_count = 0
        self.instruction_count = 0
        self.stall_count = 0
        self.forward_count = 0
        self.history = []
        self.stall = False
        self.flush = False

    def fetch_instruction(self) -> Optional[Instruction]:
        """
        IF 階段：取指令
        IF Stage: Instruction Fetch
        """
        index = self.pc // 4
        if index < len(self.program):
            inst = copy.copy(self.program[index])
            return inst
        return None

    def detect_data_hazard(self, inst: Instruction) -> HazardInfo:
        """
        偵測資料危障
        Detect data hazards

        RAW (Read After Write) 危障:
        - 當前指令讀取的暫存器是前面指令要寫入的
        """
        hazard = HazardInfo()

        if inst is None or inst.inst_type == InstructionType.NOP:
            return hazard

        # 檢查 EX/MEM 階段的指令 (1 cycle ago)
        if self.ID_EX.valid and self.ID_EX.instruction:
            prev_inst = self.ID_EX.instruction
            if prev_inst.rd and prev_inst.rd != 0:
                # Load-Use Hazard: LW 後面緊接著使用該暫存器
                if prev_inst.name == "LW":
                    if inst.rs1 == prev_inst.rd or inst.rs2 == prev_inst.rd:
                        hazard.has_hazard = True
                        hazard.hazard_type = "Load-Use Hazard"
                        hazard.stall_cycles = 1
                        return hazard

                # 可轉發的危障
                if self.enable_forwarding:
                    if inst.rs1 == prev_inst.rd:
                        hazard.forward_from = "EX/MEM"
                        self.forward_count += 1
                    if inst.rs2 == prev_inst.rd:
                        hazard.forward_from = "EX/MEM"
                        self.forward_count += 1
                else:
                    if inst.rs1 == prev_inst.rd or inst.rs2 == prev_inst.rd:
                        hazard.has_hazard = True
                        hazard.hazard_type = "RAW Hazard (no forwarding)"
                        hazard.stall_cycles = 2
                        return hazard

        # 檢查 MEM/WB 階段的指令 (2 cycles ago)
        if self.EX_MEM.valid and self.EX_MEM.instruction:
            prev_inst = self.EX_MEM.instruction
            if prev_inst.rd and prev_inst.rd != 0:
                if self.enable_forwarding:
                    if inst.rs1 == prev_inst.rd:
                        hazard.forward_from = "MEM/WB"
                        self.forward_count += 1
                    if inst.rs2 == prev_inst.rd:
                        hazard.forward_from = "MEM/WB"
                        self.forward_count += 1
                else:
                    if inst.rs1 == prev_inst.rd or inst.rs2 == prev_inst.rd:
                        hazard.has_hazard = True
                        hazard.hazard_type = "RAW Hazard (no forwarding)"
                        hazard.stall_cycles = 1
                        return hazard

        return hazard

    def detect_control_hazard(self, inst: Instruction) -> HazardInfo:
        """
        偵測控制危障
        Detect control hazards (branch/jump)
        """
        hazard = HazardInfo()

        if inst is None:
            return hazard

        if inst.inst_type == InstructionType.B_TYPE:
            self.branch_count += 1

            # 簡化：假設分支總是在 EX 階段解決
            # 需要 flush 2 條指令
            if inst.branch_taken:
                hazard.has_hazard = True
                hazard.hazard_type = "Control Hazard (Branch Taken)"
                hazard.stall_cycles = 2  # Flush 2 instructions
                self.branch_misprediction_count += 1

        return hazard

    def execute_cycle(self) -> bool:
        """
        執行一個週期
        Execute one cycle

        Returns:
            True if there are more instructions to execute
        """
        self.cycle_count += 1

        # 記錄當前週期狀態
        cycle_state = {
            'cycle': self.cycle_count,
            'IF': None,
            'ID': None,
            'EX': None,
            'MEM': None,
            'WB': None,
            'stall': False,
            'flush': False,
            'forward': None
        }

        # ========== WB Stage ==========
        if self.MEM_WB.valid and self.MEM_WB.instruction:
            inst = self.MEM_WB.instruction
            cycle_state['WB'] = str(inst)

            if inst.rd and inst.rd != 0:
                self.registers[inst.rd] = self.MEM_WB.rd_value

            self.instruction_count += 1

        # ========== MEM Stage ==========
        new_MEM_WB = PipelineRegister()
        if self.EX_MEM.valid and self.EX_MEM.instruction:
            inst = self.EX_MEM.instruction
            cycle_state['MEM'] = str(inst)

            new_MEM_WB.instruction = inst
            new_MEM_WB.valid = True
            new_MEM_WB.alu_result = self.EX_MEM.alu_result

            if inst.name == "LW":
                addr = self.EX_MEM.alu_result
                new_MEM_WB.rd_value = self.memory.get(addr, 0)
            elif inst.name == "SW":
                addr = self.EX_MEM.alu_result
                self.memory[addr] = self.registers[inst.rs2] if inst.rs2 else 0
                new_MEM_WB.valid = False  # SW 沒有 WB
            else:
                new_MEM_WB.rd_value = self.EX_MEM.alu_result

        # ========== EX Stage ==========
        new_EX_MEM = PipelineRegister()
        if self.ID_EX.valid and self.ID_EX.instruction and not self.flush:
            inst = self.ID_EX.instruction
            cycle_state['EX'] = str(inst)

            new_EX_MEM.instruction = inst
            new_EX_MEM.valid = True

            # 取得運算元（考慮轉發）
            rs1_val = self.get_register_value(inst.rs1)
            rs2_val = self.get_register_value(inst.rs2)

            # ALU 運算
            if inst.inst_type == InstructionType.R_TYPE:
                if inst.name == "ADD":
                    new_EX_MEM.alu_result = rs1_val + rs2_val
                elif inst.name == "SUB":
                    new_EX_MEM.alu_result = rs1_val - rs2_val
                elif inst.name == "AND":
                    new_EX_MEM.alu_result = rs1_val & rs2_val
                elif inst.name == "OR":
                    new_EX_MEM.alu_result = rs1_val | rs2_val

            elif inst.inst_type == InstructionType.I_TYPE:
                if inst.name == "ADDI":
                    new_EX_MEM.alu_result = rs1_val + (inst.imm or 0)
                elif inst.name == "LW":
                    new_EX_MEM.alu_result = rs1_val + (inst.imm or 0)

            elif inst.inst_type == InstructionType.S_TYPE:
                new_EX_MEM.alu_result = rs1_val + (inst.imm or 0)

            elif inst.inst_type == InstructionType.B_TYPE:
                # 分支判斷
                if inst.name == "BEQ":
                    inst.branch_taken = (rs1_val == rs2_val)
                elif inst.name == "BNE":
                    inst.branch_taken = (rs1_val != rs2_val)

                if inst.branch_taken and inst.branch_target is not None:
                    self.pc = inst.branch_target
                    self.flush = True
                    cycle_state['flush'] = True

        # ========== ID Stage ==========
        new_ID_EX = PipelineRegister()
        if self.IF_ID.valid and self.IF_ID.instruction and not self.stall and not self.flush:
            inst = self.IF_ID.instruction
            cycle_state['ID'] = str(inst)

            # 危障偵測
            hazard = self.detect_data_hazard(inst)

            if hazard.has_hazard and hazard.stall_cycles > 0:
                # 插入 bubble (stall)
                self.stall = True
                self.stall_count += hazard.stall_cycles
                cycle_state['stall'] = True
                new_ID_EX.valid = False  # Insert bubble
            else:
                new_ID_EX.instruction = inst
                new_ID_EX.valid = True

                if hazard.forward_from:
                    cycle_state['forward'] = hazard.forward_from

        # ========== IF Stage ==========
        new_IF_ID = PipelineRegister()
        if not self.stall and not self.flush:
            inst = self.fetch_instruction()
            if inst:
                cycle_state['IF'] = str(inst)
                new_IF_ID.instruction = inst
                new_IF_ID.valid = True
                self.pc += 4

        # 更新管線暫存器
        self.MEM_WB = new_MEM_WB
        self.EX_MEM = new_EX_MEM

        if not self.stall:
            self.ID_EX = new_ID_EX
            self.IF_ID = new_IF_ID
        else:
            # 保持 IF/ID 不變，ID/EX 插入 bubble
            self.ID_EX = PipelineRegister()
            self.stall = False

        if self.flush:
            # 清除 IF/ID 和 ID/EX
            self.IF_ID = PipelineRegister()
            self.ID_EX = PipelineRegister()
            self.flush = False

        self.history.append(cycle_state)

        # 檢查是否還有指令在管線中
        return (self.IF_ID.valid or self.ID_EX.valid or
                self.EX_MEM.valid or self.MEM_WB.valid or
                self.pc // 4 < len(self.program))

    def get_register_value(self, reg: Optional[int]) -> int:
        """取得暫存器值（考慮轉發）"""
        if reg is None or reg == 0:
            return 0

        # 轉發從 EX/MEM
        if (self.enable_forwarding and self.EX_MEM.valid and
            self.EX_MEM.instruction and self.EX_MEM.instruction.rd == reg):
            return self.EX_MEM.alu_result

        # 轉發從 MEM/WB
        if (self.enable_forwarding and self.MEM_WB.valid and
            self.MEM_WB.instruction and self.MEM_WB.instruction.rd == reg):
            return self.MEM_WB.rd_value

        return self.registers[reg]

    def run(self, max_cycles: int = 100):
        """
        執行程式
        Run the program
        """
        while self.cycle_count < max_cycles:
            if not self.execute_cycle():
                # 等待管線清空
                empty_cycles = 0
                while (self.IF_ID.valid or self.ID_EX.valid or
                       self.EX_MEM.valid or self.MEM_WB.valid):
                    self.execute_cycle()
                    empty_cycles += 1
                    if empty_cycles > 10:
                        break
                break

    def print_pipeline_diagram(self):
        """
        印出管線時序圖
        Print pipeline timing diagram
        """
        print("\n管線時序圖 (Pipeline Timing Diagram):")
        print("=" * 70)

        # 找出所有不同的指令
        instructions_seen = []
        for state in self.history:
            for stage in ['IF', 'ID', 'EX', 'MEM', 'WB']:
                if state[stage] and state[stage] not in instructions_seen:
                    if state[stage] != 'NOP':
                        instructions_seen.append(state[stage])

        # 印出表頭
        print(f"{'指令':<25}", end="")
        for i in range(1, min(len(self.history) + 1, 20)):
            print(f"{i:>3}", end="")
        print()
        print("-" * 70)

        # 為每個指令印出其在各週期的階段
        for inst_str in instructions_seen[:10]:  # 最多顯示 10 條指令
            print(f"{inst_str:<25}", end="")

            for state in self.history[:19]:
                stage_found = ""
                for stage in ['IF', 'ID', 'EX', 'MEM', 'WB']:
                    if state[stage] == inst_str:
                        stage_found = stage[0] if stage != 'MEM' else 'M'
                        break

                if state['stall'] and stage_found == 'D':
                    print(f"{'*':>3}", end="")  # Stall
                else:
                    print(f"{stage_found:>3}", end="")
            print()

        print()
        print("圖例: I=IF, D=ID, E=EX, M=MEM, W=WB, *=Stall")

    def print_statistics(self):
        """印出統計資訊 (Print statistics)"""
        print("\n執行統計 (Execution Statistics):")
        print("=" * 40)
        print(f"總週期數 (Cycles):        {self.cycle_count}")
        print(f"完成指令數 (Instructions): {self.instruction_count}")
        print(f"Stall 週期數:             {self.stall_count}")
        print(f"轉發次數 (Forwards):       {self.forward_count}")

        if self.instruction_count > 0:
            cpi = self.cycle_count / self.instruction_count
            print(f"CPI:                      {cpi:.2f}")

            ideal_cycles = self.instruction_count + 4  # 理想: 每指令 1 週期 + 4 週期管線填充
            speedup_loss = (self.cycle_count - ideal_cycles) / ideal_cycles * 100
            print(f"效能損失:                 {speedup_loss:.1f}%")

        if self.branch_count > 0:
            print(f"分支指令數:               {self.branch_count}")
            print(f"分支誤預測:               {self.branch_misprediction_count}")


def demo_no_hazard():
    """示範：無危障的管線執行"""
    print("\n" + "=" * 60)
    print("示範 1：無危障的管線執行")
    print("=" * 60)

    instructions = [
        Instruction("ADD", InstructionType.R_TYPE, rd=1, rs1=2, rs2=3),
        Instruction("SUB", InstructionType.R_TYPE, rd=4, rs1=5, rs2=6),
        Instruction("AND", InstructionType.R_TYPE, rd=7, rs1=8, rs2=9),
        Instruction("OR", InstructionType.R_TYPE, rd=10, rs1=11, rs2=12),
    ]

    sim = PipelineSimulator(enable_forwarding=True)
    sim.load_program(instructions)
    sim.run()
    sim.print_pipeline_diagram()
    sim.print_statistics()


def demo_data_hazard_with_forwarding():
    """示範：資料危障 + 轉發"""
    print("\n" + "=" * 60)
    print("示範 2：資料危障（RAW）+ 轉發解決")
    print("=" * 60)

    instructions = [
        Instruction("ADD", InstructionType.R_TYPE, rd=1, rs1=2, rs2=3),
        Instruction("SUB", InstructionType.R_TYPE, rd=4, rs1=1, rs2=5),  # 使用 x1
        Instruction("AND", InstructionType.R_TYPE, rd=6, rs1=4, rs2=7),  # 使用 x4
    ]

    print("指令序列：")
    for i, inst in enumerate(instructions):
        print(f"  {i}: {inst}")
    print("\n注意：每條指令都使用前一條的結果（RAW 危障）")
    print("使用 Forwarding 可以避免 Stall\n")

    sim = PipelineSimulator(enable_forwarding=True)
    sim.load_program(instructions)
    sim.run()
    sim.print_pipeline_diagram()
    sim.print_statistics()


def demo_load_use_hazard():
    """示範：Load-Use 危障"""
    print("\n" + "=" * 60)
    print("示範 3：Load-Use 危障（必須 Stall）")
    print("=" * 60)

    instructions = [
        Instruction("LW", InstructionType.I_TYPE, rd=1, rs1=0, imm=100),
        Instruction("ADD", InstructionType.R_TYPE, rd=2, rs1=1, rs2=3),  # 使用 LW 結果
        Instruction("SUB", InstructionType.R_TYPE, rd=4, rs1=5, rs2=6),
    ]

    print("指令序列：")
    for i, inst in enumerate(instructions):
        print(f"  {i}: {inst}")
    print("\nLW 後緊接著使用其結果，即使有 Forwarding 也必須 Stall 1 週期")
    print("因為 LW 在 MEM 階段才取得資料\n")

    sim = PipelineSimulator(enable_forwarding=True)
    sim.memory[100] = 42  # 預設記憶體值
    sim.load_program(instructions)
    sim.run()
    sim.print_pipeline_diagram()
    sim.print_statistics()


def demo_no_forwarding():
    """示範：無轉發的管線"""
    print("\n" + "=" * 60)
    print("示範 4：無轉發（全部 Stall）")
    print("=" * 60)

    instructions = [
        Instruction("ADD", InstructionType.R_TYPE, rd=1, rs1=2, rs2=3),
        Instruction("SUB", InstructionType.R_TYPE, rd=4, rs1=1, rs2=5),  # 使用 x1
    ]

    print("指令序列：")
    for i, inst in enumerate(instructions):
        print(f"  {i}: {inst}")
    print("\n無 Forwarding，必須等到 WB 完成才能讀取暫存器\n")

    sim = PipelineSimulator(enable_forwarding=False)
    sim.load_program(instructions)
    sim.run()
    sim.print_pipeline_diagram()
    sim.print_statistics()


def main():
    """主程式"""
    print("=" * 60)
    print("    五階段管線模擬器")
    print("    Five-Stage Pipeline Simulator")
    print("=" * 60)

    demo_no_hazard()
    demo_data_hazard_with_forwarding()
    demo_load_use_hazard()
    demo_no_forwarding()

    print("\n" + "=" * 60)
    print("模擬完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
