#!/usr/bin/env python3
"""
資料轉發與暫停單元模擬器
Data Forwarding and Stalling Unit Simulator

本程式模擬管線處理器中的危害處理：
- 資料轉發 (Data Forwarding / Bypassing)
- 暫停控制 (Stall Control)
- 危害偵測 (Hazard Detection)

This program simulates data forwarding and hazard handling in pipelined processors.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from enum import Enum


class ForwardingSource(Enum):
    """轉發來源"""
    NO_FORWARD = 0      # 不轉發，使用暫存器值
    EX_MEM = 1          # 從 EX/MEM 管線暫存器轉發
    MEM_WB = 2          # 從 MEM/WB 管線暫存器轉發


class HazardType(Enum):
    """危害類型"""
    NO_HAZARD = "No Hazard"
    RAW_HAZARD = "RAW (Read After Write)"
    LOAD_USE = "Load-Use Hazard"
    CONTROL_HAZARD = "Control Hazard"


@dataclass
class PipelineRegister:
    """管線暫存器"""
    # 指令資訊
    instruction: str = ""
    pc: int = 0

    # 暫存器
    rs1: int = 0
    rs2: int = 0
    rd: int = 0

    # 控制信號
    RegWrite: bool = False
    MemRead: bool = False
    MemWrite: bool = False
    Branch: bool = False

    # 資料
    alu_result: int = 0
    mem_data: int = 0


@dataclass
class ForwardingDecision:
    """轉發決策"""
    forward_A: ForwardingSource = ForwardingSource.NO_FORWARD
    forward_B: ForwardingSource = ForwardingSource.NO_FORWARD
    reason_A: str = ""
    reason_B: str = ""


@dataclass
class HazardDetection:
    """危害偵測結果"""
    hazard_type: HazardType = HazardType.NO_HAZARD
    stall_needed: bool = False
    flush_needed: bool = False
    description: str = ""


class ForwardingUnit:
    """
    資料轉發單元

    偵測 RAW (Read After Write) 危害並決定轉發路徑。

    轉發條件：
    1. EX/MEM 轉發：
       - EX/MEM.RegWrite = 1
       - EX/MEM.rd != 0
       - EX/MEM.rd == ID/EX.rs1 或 ID/EX.rs2

    2. MEM/WB 轉發：
       - MEM/WB.RegWrite = 1
       - MEM/WB.rd != 0
       - MEM/WB.rd == ID/EX.rs1 或 ID/EX.rs2
       - 且沒有 EX/MEM 轉發（EX/MEM 優先）
    """

    def detect_forwarding(self,
                         id_ex: PipelineRegister,
                         ex_mem: PipelineRegister,
                         mem_wb: PipelineRegister) -> ForwardingDecision:
        """
        偵測是否需要轉發，決定轉發來源

        Args:
            id_ex: ID/EX 管線暫存器（目前在 EX 階段的指令）
            ex_mem: EX/MEM 管線暫存器
            mem_wb: MEM/WB 管線暫存器

        Returns:
            ForwardingDecision: 轉發決策
        """
        decision = ForwardingDecision()

        # === 檢查 RS1 的轉發 ===
        if id_ex.rs1 != 0:
            # 檢查 EX/MEM 轉發（優先）
            if (ex_mem.RegWrite and
                ex_mem.rd != 0 and
                ex_mem.rd == id_ex.rs1):
                decision.forward_A = ForwardingSource.EX_MEM
                decision.reason_A = f"EX/MEM.rd({ex_mem.rd}) == ID/EX.rs1({id_ex.rs1})"

            # 檢查 MEM/WB 轉發
            elif (mem_wb.RegWrite and
                  mem_wb.rd != 0 and
                  mem_wb.rd == id_ex.rs1 and
                  not (ex_mem.RegWrite and ex_mem.rd != 0 and
                       ex_mem.rd == id_ex.rs1)):
                decision.forward_A = ForwardingSource.MEM_WB
                decision.reason_A = f"MEM/WB.rd({mem_wb.rd}) == ID/EX.rs1({id_ex.rs1})"

        # === 檢查 RS2 的轉發 ===
        if id_ex.rs2 != 0:
            # 檢查 EX/MEM 轉發（優先）
            if (ex_mem.RegWrite and
                ex_mem.rd != 0 and
                ex_mem.rd == id_ex.rs2):
                decision.forward_B = ForwardingSource.EX_MEM
                decision.reason_B = f"EX/MEM.rd({ex_mem.rd}) == ID/EX.rs2({id_ex.rs2})"

            # 檢查 MEM/WB 轉發
            elif (mem_wb.RegWrite and
                  mem_wb.rd != 0 and
                  mem_wb.rd == id_ex.rs2 and
                  not (ex_mem.RegWrite and ex_mem.rd != 0 and
                       ex_mem.rd == id_ex.rs2)):
                decision.forward_B = ForwardingSource.MEM_WB
                decision.reason_B = f"MEM/WB.rd({mem_wb.rd}) == ID/EX.rs2({id_ex.rs2})"

        return decision


class HazardDetectionUnit:
    """
    危害偵測單元

    偵測需要暫停 (stall) 的情況：
    1. Load-Use 危害：Load 指令後緊接著使用該暫存器的指令
    2. 控制危害：分支指令
    """

    def detect_hazard(self,
                      if_id: PipelineRegister,
                      id_ex: PipelineRegister) -> HazardDetection:
        """
        偵測危害

        Load-Use 危害條件：
        - ID/EX.MemRead = 1（前一個是 Load 指令）
        - ID/EX.rd == IF/ID.rs1 或 IF/ID.rs2

        Args:
            if_id: IF/ID 管線暫存器（目前在 ID 階段的指令）
            id_ex: ID/EX 管線暫存器

        Returns:
            HazardDetection: 危害偵測結果
        """
        result = HazardDetection()

        # === 檢查 Load-Use 危害 ===
        if id_ex.MemRead:  # 前一個是 Load 指令
            if (id_ex.rd != 0 and
                (id_ex.rd == if_id.rs1 or id_ex.rd == if_id.rs2)):
                result.hazard_type = HazardType.LOAD_USE
                result.stall_needed = True
                result.description = (
                    f"Load-Use: Load x{id_ex.rd} 後立即使用 "
                    f"(rs1={if_id.rs1}, rs2={if_id.rs2})"
                )

        # === 檢查控制危害 ===
        if if_id.Branch:
            result.hazard_type = HazardType.CONTROL_HAZARD
            result.flush_needed = True
            result.description = "Control: 分支指令需要解決"

        return result


class PipelineSimulator:
    """
    管線模擬器

    模擬 5 階段管線處理器的危害處理
    """

    def __init__(self):
        self.forwarding_unit = ForwardingUnit()
        self.hazard_unit = HazardDetectionUnit()

        # 管線暫存器
        self.if_id = PipelineRegister()
        self.id_ex = PipelineRegister()
        self.ex_mem = PipelineRegister()
        self.mem_wb = PipelineRegister()

        # 統計
        self.cycles = 0
        self.stalls = 0
        self.forwards = 0

    def simulate_sequence(self, instructions: List[Tuple[str, int, int, int, bool, bool]]):
        """
        模擬指令序列

        Args:
            instructions: [(指令名, rs1, rs2, rd, RegWrite, MemRead), ...]
        """
        print("\n" + "=" * 80)
        print("管線模擬開始")
        print("=" * 80)

        for i, (name, rs1, rs2, rd, reg_write, mem_read) in enumerate(instructions):
            self.cycles += 1

            print(f"\n{'─'*80}")
            print(f"週期 {self.cycles}: 發射指令 '{name}'")
            print(f"{'─'*80}")

            # 移動管線暫存器
            self.mem_wb = self.ex_mem
            self.ex_mem = self.id_ex
            self.id_ex = self.if_id

            # 新指令進入 IF/ID
            self.if_id = PipelineRegister(
                instruction=name,
                rs1=rs1,
                rs2=rs2,
                rd=rd,
                RegWrite=reg_write,
                MemRead=mem_read
            )

            # 危害偵測
            hazard = self.hazard_unit.detect_hazard(self.if_id, self.id_ex)
            if hazard.stall_needed:
                self.stalls += 1
                print(f"  ⚠️  危害偵測: {hazard.description}")
                print(f"  ⏸️  插入氣泡 (stall)")

            # 轉發偵測
            forward = self.forwarding_unit.detect_forwarding(
                self.id_ex, self.ex_mem, self.mem_wb
            )

            if forward.forward_A != ForwardingSource.NO_FORWARD:
                self.forwards += 1
                print(f"  ➡️  轉發 A: {forward.forward_A.name}")
                print(f"      原因: {forward.reason_A}")

            if forward.forward_B != ForwardingSource.NO_FORWARD:
                self.forwards += 1
                print(f"  ➡️  轉發 B: {forward.forward_B.name}")
                print(f"      原因: {forward.reason_B}")

            # 印出管線狀態
            self.print_pipeline_state()

        print(f"\n{'='*80}")
        print(f"模擬結束")
        print(f"總週期: {self.cycles}")
        print(f"暫停次數: {self.stalls}")
        print(f"轉發次數: {self.forwards}")
        print(f"{'='*80}")

    def print_pipeline_state(self):
        """印出管線狀態"""
        print("\n  管線狀態:")
        stages = [
            ("IF/ID", self.if_id),
            ("ID/EX", self.id_ex),
            ("EX/MEM", self.ex_mem),
            ("MEM/WB", self.mem_wb),
        ]

        for name, reg in stages:
            instr = reg.instruction if reg.instruction else "(empty)"
            print(f"    {name}: {instr:<20} "
                  f"rs1=x{reg.rs1:<2} rs2=x{reg.rs2:<2} rd=x{reg.rd:<2}")


def demo_raw_hazard():
    """示範 RAW 危害與轉發"""
    print("=" * 80)
    print("示範 1：RAW 危害與資料轉發")
    print("=" * 80)

    print("""
指令序列：
    add x1, x2, x3    # 寫入 x1
    sub x4, x1, x5    # 讀取 x1 (RAW 危害!)
    and x6, x1, x7    # 讀取 x1 (RAW 危害!)
    or  x8, x9, x10   # 無危害

沒有轉發時：
    需要插入 2 個氣泡，等待 x1 寫回

有轉發時：
    - sub 從 EX/MEM 轉發 (add 剛算完)
    - and 從 MEM/WB 轉發 (add 在 MEM 階段)
""")

    sim = PipelineSimulator()

    instructions = [
        # (名稱, rs1, rs2, rd, RegWrite, MemRead)
        ("add x1, x2, x3", 2, 3, 1, True, False),
        ("sub x4, x1, x5", 1, 5, 4, True, False),
        ("and x6, x1, x7", 1, 7, 6, True, False),
        ("or x8, x9, x10", 9, 10, 8, True, False),
    ]

    sim.simulate_sequence(instructions)


def demo_load_use_hazard():
    """示範 Load-Use 危害"""
    print("\n" + "=" * 80)
    print("示範 2：Load-Use 危害 (需要暫停)")
    print("=" * 80)

    print("""
指令序列：
    lw  x1, 0(x2)     # 載入 x1
    add x3, x1, x4    # 使用 x1 (Load-Use 危害!)

問題：
    - Load 在 MEM 階段才取得資料
    - add 在 EX 階段就需要 x1
    - 即使有轉發，也還差一個週期
    - 必須插入一個氣泡！

解決：
    lw  x1, 0(x2)
    <bubble>          # 硬體插入的氣泡
    add x3, x1, x4    # 現在可以從 MEM/WB 轉發
""")

    sim = PipelineSimulator()

    instructions = [
        ("lw x1, 0(x2)", 2, 0, 1, True, True),   # Load
        ("add x3, x1, x4", 1, 4, 3, True, False),  # Use
        ("sub x5, x6, x7", 6, 7, 5, True, False),
    ]

    sim.simulate_sequence(instructions)


def demo_double_hazard():
    """示範雙重危害"""
    print("\n" + "=" * 80)
    print("示範 3：雙重資料危害")
    print("=" * 80)

    print("""
指令序列：
    add x1, x2, x3    # 寫入 x1 (第一次)
    add x1, x1, x4    # 讀寫 x1 (第二次)
    add x1, x1, x5    # 讀寫 x1 (第三次)

這個情況需要正確處理轉發優先級：
    - 第二個 add: 從 EX/MEM 轉發 (最新的 x1)
    - 第三個 add: 也要從 EX/MEM 轉發

重點：當 EX/MEM 和 MEM/WB 都可以轉發時，
      應該優先選擇 EX/MEM（更新的值）
""")

    sim = PipelineSimulator()

    instructions = [
        ("add x1, x2, x3", 2, 3, 1, True, False),
        ("add x1, x1, x4", 1, 4, 1, True, False),
        ("add x1, x1, x5", 1, 5, 1, True, False),
    ]

    sim.simulate_sequence(instructions)


def print_forwarding_logic():
    """印出轉發邏輯"""
    print("\n" + "=" * 80)
    print("轉發邏輯 (Verilog 風格虛擬碼)")
    print("=" * 80)

    print("""
// 轉發來源編碼
localparam NO_FWD  = 2'b00;  // 不轉發，使用暫存器
localparam EX_FWD  = 2'b01;  // 從 EX/MEM 轉發
localparam MEM_FWD = 2'b10;  // 從 MEM/WB 轉發

// 轉發單元
module ForwardingUnit (
    // 來自 ID/EX
    input [4:0] ID_EX_Rs1,
    input [4:0] ID_EX_Rs2,

    // 來自 EX/MEM
    input       EX_MEM_RegWrite,
    input [4:0] EX_MEM_Rd,

    // 來自 MEM/WB
    input       MEM_WB_RegWrite,
    input [4:0] MEM_WB_Rd,

    // 輸出
    output reg [1:0] ForwardA,
    output reg [1:0] ForwardB
);

always @(*) begin
    // === ForwardA (RS1) ===
    if (EX_MEM_RegWrite &&
        EX_MEM_Rd != 0 &&
        EX_MEM_Rd == ID_EX_Rs1)
        ForwardA = EX_FWD;
    else if (MEM_WB_RegWrite &&
             MEM_WB_Rd != 0 &&
             MEM_WB_Rd == ID_EX_Rs1 &&
             !(EX_MEM_RegWrite && EX_MEM_Rd != 0 &&
               EX_MEM_Rd == ID_EX_Rs1))
        ForwardA = MEM_FWD;
    else
        ForwardA = NO_FWD;

    // === ForwardB (RS2) ===
    // 類似邏輯...
end
endmodule

// 危害偵測單元
module HazardDetectionUnit (
    // 來自 IF/ID
    input [4:0] IF_ID_Rs1,
    input [4:0] IF_ID_Rs2,

    // 來自 ID/EX
    input       ID_EX_MemRead,
    input [4:0] ID_EX_Rd,

    // 輸出
    output reg  Stall
);

always @(*) begin
    // Load-Use 危害偵測
    if (ID_EX_MemRead &&
        ID_EX_Rd != 0 &&
        (ID_EX_Rd == IF_ID_Rs1 || ID_EX_Rd == IF_ID_Rs2))
        Stall = 1;
    else
        Stall = 0;
end
endmodule
""")


def print_performance_impact():
    """印出效能影響分析"""
    print("\n" + "=" * 80)
    print("危害處理的效能影響")
    print("=" * 80)

    print("""
┌─────────────────────────────────────────────────────────────────────────────┐
│                           管線危害處理效能分析                              │
├────────────────────────┬───────────────────┬────────────────────────────────┤
│ 危害類型               │ 無轉發            │ 有轉發                         │
├────────────────────────┼───────────────────┼────────────────────────────────┤
│ RAW (EX 使用)          │ 暫停 2 週期       │ 從 EX/MEM 轉發，無暫停         │
│ RAW (MEM 使用)         │ 暫停 1 週期       │ 從 MEM/WB 轉發，無暫停         │
│ Load-Use               │ 暫停 2 週期       │ 暫停 1 週期 + 從 MEM/WB 轉發   │
│ 控制危害               │ 暫停 1-3 週期     │ 分支預測 + 投機執行            │
└────────────────────────┴───────────────────┴────────────────────────────────┘

典型 CPI 影響 (RISC-V 5-stage pipeline):
─────────────────────────────────────────
基本 CPI = 1 (理想情況)

危害造成的額外週期:
- Load-Use:     約 20% 的 Load 會遇到，每次 +1 週期
- 控制危害:     約 20% 是分支，預測錯誤率 10%，每次 +2 週期

估計實際 CPI:
  CPI = 1 + 0.2 × 1 × 0.2 + 0.2 × 0.1 × 2
      = 1 + 0.04 + 0.04
      ≈ 1.08

軟體最佳化技巧:
───────────────
1. 指令排程 (Instruction Scheduling):
   重新排列指令，在 Load 後插入無關指令

   // 原本 (有 Load-Use)
   lw  x1, 0(x2)
   add x3, x1, x4    // 必須暫停

   // 排程後 (無 Load-Use)
   lw  x1, 0(x2)
   add x5, x6, x7    // 插入無關指令
   add x3, x1, x4    // x1 已經準備好

2. 迴圈展開 (Loop Unrolling):
   減少分支指令的比例

3. 條件移動 (Conditional Move):
   用條件移動取代分支，避免控制危害
""")


def main():
    """主程式"""
    print("=" * 80)
    print("    資料轉發與暫停單元模擬器")
    print("    Data Forwarding and Stalling Unit Simulator")
    print("=" * 80)

    demo_raw_hazard()
    demo_load_use_hazard()
    demo_double_hazard()
    print_forwarding_logic()
    print_performance_impact()

    print("\n" + "=" * 80)
    print("模擬完成！")
    print("=" * 80)


if __name__ == "__main__":
    main()
