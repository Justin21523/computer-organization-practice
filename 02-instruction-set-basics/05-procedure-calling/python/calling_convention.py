#!/usr/bin/env python3
"""
程序呼叫慣例模擬器
Procedure Calling Convention Simulator

本程式模擬：
- RISC-V 呼叫慣例 (Calling Convention)
- Stack Frame 管理
- 暫存器保存與恢復
- 遞迴呼叫追蹤

This program simulates procedure calling conventions and stack management.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from enum import Enum


class RegisterType(Enum):
    """暫存器類型分類"""
    ZERO = "zero"           # x0: 常數 0
    RA = "ra"               # x1: 返回位址 (Return Address)
    SP = "sp"               # x2: 堆疊指標 (Stack Pointer)
    GP = "gp"               # x3: 全域指標 (Global Pointer)
    TP = "tp"               # x4: 執行緒指標 (Thread Pointer)
    TEMP = "temp"           # t0-t6: 暫時暫存器 (Caller-saved)
    SAVED = "saved"         # s0-s11: 保存暫存器 (Callee-saved)
    ARG = "arg"             # a0-a7: 參數/返回值


@dataclass
class StackFrame:
    """堆疊框架 (Stack Frame)"""
    function_name: str
    return_address: int
    saved_registers: Dict[str, int] = field(default_factory=dict)
    local_variables: Dict[str, int] = field(default_factory=dict)
    frame_pointer: int = 0
    frame_size: int = 0


@dataclass
class CallRecord:
    """呼叫記錄"""
    caller: str
    callee: str
    arguments: List[int]
    return_value: Optional[int] = None
    depth: int = 0


class RISCVCallingConvention:
    """
    RISC-V 呼叫慣例模擬器

    暫存器使用慣例：
    - x0 (zero): 硬線為 0
    - x1 (ra): 返回位址
    - x2 (sp): 堆疊指標
    - x3 (gp): 全域指標
    - x4 (tp): 執行緒指標
    - x5-x7 (t0-t2): 暫時暫存器
    - x8 (s0/fp): 保存暫存器/框架指標
    - x9 (s1): 保存暫存器
    - x10-x11 (a0-a1): 參數/返回值
    - x12-x17 (a2-a7): 參數
    - x18-x27 (s2-s11): 保存暫存器
    - x28-x31 (t3-t6): 暫時暫存器
    """

    # RISC-V 暫存器名稱對應
    REG_NAMES = {
        0: "zero", 1: "ra", 2: "sp", 3: "gp", 4: "tp",
        5: "t0", 6: "t1", 7: "t2",
        8: "s0", 9: "s1",
        10: "a0", 11: "a1", 12: "a2", 13: "a3",
        14: "a4", 15: "a5", 16: "a6", 17: "a7",
        18: "s2", 19: "s3", 20: "s4", 21: "s5",
        22: "s6", 23: "s7", 24: "s8", 25: "s9",
        26: "s10", 27: "s11",
        28: "t3", 29: "t4", 30: "t5", 31: "t6"
    }

    # Callee-saved 暫存器 (被呼叫者需要保存)
    CALLEE_SAVED = ["s0", "s1", "s2", "s3", "s4", "s5",
                   "s6", "s7", "s8", "s9", "s10", "s11"]

    # Caller-saved 暫存器 (呼叫者需要保存)
    CALLER_SAVED = ["ra", "t0", "t1", "t2", "t3", "t4", "t5", "t6",
                   "a0", "a1", "a2", "a3", "a4", "a5", "a6", "a7"]

    def __init__(self, stack_base: int = 0x7FFFFFF0, stack_size: int = 4096):
        # 初始化暫存器
        self.registers: Dict[str, int] = {name: 0 for name in self.REG_NAMES.values()}
        self.registers["sp"] = stack_base

        # 堆疊記憶體
        self.stack_base = stack_base
        self.stack_size = stack_size
        self.memory: Dict[int, int] = {}

        # 堆疊框架追蹤
        self.stack_frames: List[StackFrame] = []
        self.call_records: List[CallRecord] = []

        # PC 和程式計數
        self.pc = 0x1000
        self.call_depth = 0

    def _push(self, value: int) -> int:
        """將值推入堆疊"""
        self.registers["sp"] -= 4
        addr = self.registers["sp"]
        self.memory[addr] = value & 0xFFFFFFFF
        return addr

    def _pop(self) -> int:
        """從堆疊彈出值"""
        addr = self.registers["sp"]
        value = self.memory.get(addr, 0)
        self.registers["sp"] += 4
        return value

    def _store_word(self, addr: int, value: int):
        """儲存字組到記憶體"""
        self.memory[addr] = value & 0xFFFFFFFF

    def _load_word(self, addr: int) -> int:
        """從記憶體載入字組"""
        return self.memory.get(addr, 0)

    def prologue(self, func_name: str, num_saved_regs: int = 0,
                 local_size: int = 0) -> StackFrame:
        """
        函數序言 (Function Prologue)

        標準序言動作：
        1. 調整 SP 分配空間
        2. 保存 RA (如果會呼叫其他函數)
        3. 保存 FP (s0)
        4. 設定新的 FP
        5. 保存 callee-saved 暫存器

        Args:
            func_name: 函數名稱
            num_saved_regs: 需要保存的 s 暫存器數量
            local_size: 區域變數空間大小
        """
        # 計算框架大小 (需要 16-byte 對齊)
        frame_size = 8  # ra + old fp
        frame_size += num_saved_regs * 4  # saved registers
        frame_size += local_size  # local variables
        frame_size = (frame_size + 15) & ~15  # 16-byte alignment

        print(f"\n{'─'*50}")
        print(f"進入函數: {func_name}")
        print(f"{'─'*50}")

        # 建立堆疊框架記錄
        frame = StackFrame(
            function_name=func_name,
            return_address=self.registers["ra"],
            frame_pointer=self.registers["sp"],
            frame_size=frame_size
        )

        # 1. 調整 SP
        old_sp = self.registers["sp"]
        self.registers["sp"] -= frame_size
        print(f"  addi sp, sp, -{frame_size}")
        print(f"    SP: {old_sp:#x} -> {self.registers['sp']:#x}")

        # 2. 保存 RA
        ra_offset = frame_size - 4
        self._store_word(self.registers["sp"] + ra_offset, self.registers["ra"])
        frame.saved_registers["ra"] = self.registers["ra"]
        print(f"  sw ra, {ra_offset}(sp)")
        print(f"    保存返回位址: {self.registers['ra']:#x}")

        # 3. 保存舊的 FP (s0)
        fp_offset = frame_size - 8
        self._store_word(self.registers["sp"] + fp_offset, self.registers["s0"])
        frame.saved_registers["s0"] = self.registers["s0"]
        print(f"  sw s0, {fp_offset}(sp)")

        # 4. 設定新的 FP
        self.registers["s0"] = self.registers["sp"] + frame_size
        print(f"  addi s0, sp, {frame_size}")
        print(f"    FP (s0) = {self.registers['s0']:#x}")

        # 5. 保存其他 callee-saved 暫存器
        for i in range(num_saved_regs):
            reg_name = f"s{i+1}"
            if i + 1 <= 11:  # s1-s11
                offset = fp_offset - (i + 1) * 4
                self._store_word(self.registers["sp"] + offset,
                               self.registers[reg_name])
                frame.saved_registers[reg_name] = self.registers[reg_name]
                print(f"  sw {reg_name}, {offset}(sp)")

        self.stack_frames.append(frame)
        self.call_depth += 1

        return frame

    def epilogue(self) -> Optional[int]:
        """
        函數尾聲 (Function Epilogue)

        標準尾聲動作：
        1. 恢復 callee-saved 暫存器
        2. 恢復 FP
        3. 恢復 RA
        4. 調整 SP 釋放空間
        5. 返回 (jr ra)
        """
        if not self.stack_frames:
            print("錯誤：沒有對應的堆疊框架")
            return None

        frame = self.stack_frames.pop()

        print(f"\n{'─'*50}")
        print(f"離開函數: {frame.function_name}")
        print(f"{'─'*50}")

        frame_size = frame.frame_size

        # 1. 恢復 callee-saved 暫存器 (逆序)
        fp_offset = frame_size - 8
        for i in range(len(frame.saved_registers) - 2, -1, -1):
            reg_name = f"s{i+1}"
            if reg_name in frame.saved_registers:
                offset = fp_offset - (i + 1) * 4
                self.registers[reg_name] = self._load_word(
                    self.registers["sp"] + offset)
                print(f"  lw {reg_name}, {offset}(sp)")

        # 2. 恢復 FP
        self.registers["s0"] = self._load_word(
            self.registers["sp"] + fp_offset)
        print(f"  lw s0, {fp_offset}(sp)")

        # 3. 恢復 RA
        ra_offset = frame_size - 4
        self.registers["ra"] = self._load_word(
            self.registers["sp"] + ra_offset)
        print(f"  lw ra, {ra_offset}(sp)")
        print(f"    恢復返回位址: {self.registers['ra']:#x}")

        # 4. 調整 SP
        old_sp = self.registers["sp"]
        self.registers["sp"] += frame_size
        print(f"  addi sp, sp, {frame_size}")
        print(f"    SP: {old_sp:#x} -> {self.registers['sp']:#x}")

        # 5. 返回
        print(f"  ret (jr ra)")

        self.call_depth -= 1

        return self.registers["a0"]  # 返回值在 a0

    def call_function(self, caller: str, callee: str,
                     arguments: List[int]) -> int:
        """
        模擬函數呼叫

        Args:
            caller: 呼叫者名稱
            callee: 被呼叫者名稱
            arguments: 參數列表
        """
        print(f"\n{'='*50}")
        print(f"函數呼叫: {caller} -> {callee}")
        print(f"{'='*50}")

        # 記錄呼叫
        record = CallRecord(
            caller=caller,
            callee=callee,
            arguments=arguments,
            depth=self.call_depth
        )

        # 1. 傳遞參數 (前 8 個用暫存器)
        arg_regs = ["a0", "a1", "a2", "a3", "a4", "a5", "a6", "a7"]

        print("傳遞參數:")
        for i, arg in enumerate(arguments):
            if i < 8:
                self.registers[arg_regs[i]] = arg
                print(f"  {arg_regs[i]} = {arg}")
            else:
                # 超過 8 個參數放堆疊
                self._push(arg)
                print(f"  推入堆疊: {arg}")

        # 2. 保存返回位址
        self.registers["ra"] = self.pc + 4  # 假設指令長度為 4
        print(f"設定返回位址: ra = {self.registers['ra']:#x}")

        # 3. 跳轉到被呼叫函數
        # (這裡只是模擬，實際會改變 PC)

        self.call_records.append(record)

        return self.registers["ra"]

    def set_return_value(self, value: int, value2: Optional[int] = None):
        """設定返回值"""
        self.registers["a0"] = value
        print(f"設定返回值: a0 = {value}")

        if value2 is not None:
            self.registers["a1"] = value2
            print(f"設定返回值: a1 = {value2}")

    def print_registers(self):
        """印出暫存器狀態"""
        print(f"\n{'='*60}")
        print("暫存器狀態")
        print(f"{'='*60}")

        # 分組印出
        groups = [
            ("特殊", ["zero", "ra", "sp", "gp", "tp"]),
            ("暫時 (caller-saved)", ["t0", "t1", "t2", "t3", "t4", "t5", "t6"]),
            ("保存 (callee-saved)", ["s0", "s1", "s2", "s3", "s4", "s5",
                                    "s6", "s7", "s8", "s9", "s10", "s11"]),
            ("參數/返回值", ["a0", "a1", "a2", "a3", "a4", "a5", "a6", "a7"]),
        ]

        for group_name, regs in groups:
            print(f"\n{group_name}:")
            for i in range(0, len(regs), 4):
                line = "  "
                for reg in regs[i:i+4]:
                    line += f"{reg:>4}={self.registers[reg]:#010x}  "
                print(line)

    def print_stack(self):
        """印出堆疊內容"""
        print(f"\n{'='*60}")
        print("堆疊內容")
        print(f"{'='*60}")

        if not self.memory:
            print("(堆疊為空)")
            return

        print(f"SP = {self.registers['sp']:#x}")
        print(f"Stack Base = {self.stack_base:#x}")
        print()

        # 從 SP 到 stack base 印出內容
        addr = self.registers["sp"]
        while addr <= self.stack_base:
            if addr in self.memory:
                value = self.memory[addr]
                # 標記特殊位置
                marker = ""
                if addr == self.registers["sp"]:
                    marker = " <- SP"
                if addr == self.registers["s0"]:
                    marker += " <- FP"

                print(f"  {addr:#010x}: {value:#010x}{marker}")
            addr += 4

    def print_call_trace(self):
        """印出呼叫追蹤"""
        print(f"\n{'='*60}")
        print("呼叫追蹤")
        print(f"{'='*60}")

        for record in self.call_records:
            indent = "  " * record.depth
            args_str = ", ".join(str(a) for a in record.arguments)
            ret_str = f" -> {record.return_value}" if record.return_value else ""
            print(f"{indent}{record.caller} -> {record.callee}({args_str}){ret_str}")


def demo_simple_call():
    """示範簡單的函數呼叫"""
    print("=" * 60)
    print("示範 1：簡單函數呼叫")
    print("=" * 60)

    print("""
模擬程式碼:
    int add(int a, int b) {
        return a + b;
    }

    int main() {
        int result = add(3, 5);
        return result;
    }
""")

    sim = RISCVCallingConvention()

    # main 函數
    sim.call_function("_start", "main", [])
    sim.prologue("main", num_saved_regs=0, local_size=4)

    # 呼叫 add(3, 5)
    sim.call_function("main", "add", [3, 5])
    sim.prologue("add", num_saved_regs=0, local_size=0)

    # add 函數內部: return a + b
    result = sim.registers["a0"] + sim.registers["a1"]
    sim.set_return_value(result)

    sim.epilogue()  # 離開 add

    # main 接收返回值
    print(f"\nmain 收到返回值: {sim.registers['a0']}")
    sim.set_return_value(sim.registers["a0"])

    sim.epilogue()  # 離開 main

    sim.print_registers()
    sim.print_stack()


def demo_recursive_call():
    """示範遞迴呼叫"""
    print("\n" + "=" * 60)
    print("示範 2：遞迴函數呼叫 (階乘)")
    print("=" * 60)

    print("""
模擬程式碼:
    int factorial(int n) {
        if (n <= 1) return 1;
        return n * factorial(n - 1);
    }
""")

    sim = RISCVCallingConvention()

    def simulate_factorial(n: int, depth: int = 0):
        """遞迴模擬階乘函數"""
        # 進入函數
        sim.call_function(
            f"factorial({n+1})" if depth > 0 else "main",
            f"factorial({n})",
            [n]
        )
        sim.prologue(f"factorial({n})", num_saved_regs=1, local_size=4)

        # 保存 n 到 s1
        sim.registers["s1"] = n
        print(f"  保存 n={n} 到 s1")

        if n <= 1:
            # 基本情況
            print(f"  基本情況: n={n} <= 1, 返回 1")
            sim.set_return_value(1)
        else:
            # 遞迴呼叫
            result = simulate_factorial(n - 1, depth + 1)

            # 計算 n * factorial(n-1)
            n_value = sim.registers["s1"]  # 從 s1 恢復 n
            final_result = n_value * result
            print(f"  計算: {n_value} * {result} = {final_result}")
            sim.set_return_value(final_result)

        return_value = sim.registers["a0"]
        sim.epilogue()

        return return_value

    # 計算 factorial(5)
    result = simulate_factorial(5)

    print(f"\n最終結果: factorial(5) = {result}")

    sim.print_call_trace()
    sim.print_stack()


def demo_register_saving():
    """示範暫存器保存慣例"""
    print("\n" + "=" * 60)
    print("示範 3：暫存器保存慣例")
    print("=" * 60)

    print("""
RISC-V 暫存器保存慣例:

┌────────────┬─────────────┬───────────────────────────────┐
│ 暫存器     │ ABI 名稱    │ 保存責任                      │
├────────────┼─────────────┼───────────────────────────────┤
│ x0         │ zero        │ 硬線為 0                      │
│ x1         │ ra          │ Caller (呼叫者保存)           │
│ x2         │ sp          │ Callee (被呼叫者保存)         │
│ x3         │ gp          │ 不需保存 (全域)               │
│ x4         │ tp          │ 不需保存 (執行緒)             │
│ x5-x7      │ t0-t2       │ Caller                        │
│ x8         │ s0/fp       │ Callee                        │
│ x9         │ s1          │ Callee                        │
│ x10-x11    │ a0-a1       │ Caller (返回值)               │
│ x12-x17    │ a2-a7       │ Caller (參數)                 │
│ x18-x27    │ s2-s11      │ Callee                        │
│ x28-x31    │ t3-t6       │ Caller                        │
└────────────┴─────────────┴───────────────────────────────┘

Caller-saved: 呼叫其他函數前，呼叫者需自行保存
Callee-saved: 被呼叫函數保證返回時這些暫存器值不變
""")

    sim = RISCVCallingConvention()

    # 設定一些初始值
    sim.registers["s0"] = 0x1000
    sim.registers["s1"] = 0x2000
    sim.registers["s2"] = 0x3000
    sim.registers["t0"] = 0xAAAA
    sim.registers["t1"] = 0xBBBB

    print("呼叫前暫存器狀態:")
    print(f"  s0 = {sim.registers['s0']:#x} (callee-saved)")
    print(f"  s1 = {sim.registers['s1']:#x} (callee-saved)")
    print(f"  s2 = {sim.registers['s2']:#x} (callee-saved)")
    print(f"  t0 = {sim.registers['t0']:#x} (caller-saved)")
    print(f"  t1 = {sim.registers['t1']:#x} (caller-saved)")

    # 模擬呼叫會修改暫存器的函數
    sim.call_function("main", "messy_function", [42])
    sim.prologue("messy_function", num_saved_regs=3, local_size=0)

    # 函數內部修改暫存器
    print("\n函數內部修改暫存器:")
    sim.registers["s1"] = 0xDEAD  # 會被恢復
    sim.registers["s2"] = 0xBEEF  # 會被恢復
    sim.registers["t0"] = 0xCAFE  # caller 的責任，不會恢復
    sim.registers["t1"] = 0xF00D  # caller 的責任，不會恢復
    print(f"  s1 = {sim.registers['s1']:#x}")
    print(f"  s2 = {sim.registers['s2']:#x}")
    print(f"  t0 = {sim.registers['t0']:#x}")
    print(f"  t1 = {sim.registers['t1']:#x}")

    sim.epilogue()

    print("\n呼叫後暫存器狀態:")
    print(f"  s0 = {sim.registers['s0']:#x} (應該恢復)")
    print(f"  s1 = {sim.registers['s1']:#x} (應該恢復)")
    print(f"  s2 = {sim.registers['s2']:#x} (應該恢復)")
    print(f"  t0 = {sim.registers['t0']:#x} (可能被修改)")
    print(f"  t1 = {sim.registers['t1']:#x} (可能被修改)")


def demo_stack_frame_layout():
    """展示堆疊框架佈局"""
    print("\n" + "=" * 60)
    print("示範 4：堆疊框架佈局")
    print("=" * 60)

    print("""
標準堆疊框架佈局 (高位址在上):

        ┌─────────────────────────┐ <- 舊的 SP (呼叫前)
        │  傳入參數 (如果超過8個) │
        ├─────────────────────────┤ <- FP (s0) 指向這裡
        │  返回位址 (ra)          │  [FP-4]
        ├─────────────────────────┤
        │  舊的 FP (s0)           │  [FP-8]
        ├─────────────────────────┤
        │  保存的暫存器 (s1-s11)  │  [FP-12], [FP-16]...
        ├─────────────────────────┤
        │  區域變數               │
        ├─────────────────────────┤
        │  傳出參數空間           │
        └─────────────────────────┘ <- SP (新的)

注意：
- 堆疊向低位址成長
- 需要 16-byte 對齊 (RISC-V)
- FP 可選，有 FP 時除錯更容易
""")

    sim = RISCVCallingConvention()

    # 模擬一個有多個區域變數的函數
    sim.call_function("main", "complex_function", [1, 2, 3, 4, 5])
    frame = sim.prologue("complex_function", num_saved_regs=3, local_size=16)

    # 分配區域變數
    print("\n區域變數分配:")
    local_base = sim.registers["sp"] + 12  # 跳過保存的暫存器

    # int x = 100;
    sim._store_word(local_base, 100)
    print(f"  int x @ {local_base:#x} = 100")

    # int y = 200;
    sim._store_word(local_base + 4, 200)
    print(f"  int y @ {local_base + 4:#x} = 200")

    # int arr[2] = {300, 400};
    sim._store_word(local_base + 8, 300)
    sim._store_word(local_base + 12, 400)
    print(f"  int arr[0] @ {local_base + 8:#x} = 300")
    print(f"  int arr[1] @ {local_base + 12:#x} = 400")

    sim.print_stack()

    sim.set_return_value(0)
    sim.epilogue()


def main():
    """主程式"""
    print("=" * 60)
    print("    程序呼叫慣例模擬器")
    print("    Procedure Calling Convention Simulator")
    print("=" * 60)

    demo_simple_call()
    demo_recursive_call()
    demo_register_saving()
    demo_stack_frame_layout()

    print("\n" + "=" * 60)
    print("模擬完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
