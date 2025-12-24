#!/usr/bin/env python3
"""
定址模式模擬器
Addressing Modes Simulator

本程式模擬各種指令集架構的定址模式：
- 立即定址 (Immediate)
- 暫存器定址 (Register)
- 直接定址 (Direct)
- 間接定址 (Indirect)
- 基底位移定址 (Base + Displacement)
- 索引定址 (Indexed)
- 相對定址 (PC-Relative)

This program simulates various addressing modes in instruction set architectures.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from enum import Enum


class AddressingMode(Enum):
    """定址模式類型"""
    IMMEDIATE = "Immediate"          # 立即定址：運算元直接在指令中
    REGISTER = "Register"            # 暫存器定址：運算元在暫存器中
    DIRECT = "Direct"                # 直接定址：指令包含記憶體位址
    INDIRECT = "Indirect"            # 間接定址：暫存器包含記憶體位址
    BASE_DISP = "Base+Displacement"  # 基底位移：基底暫存器 + 偏移量
    INDEXED = "Indexed"              # 索引定址：基底 + 索引暫存器
    PC_RELATIVE = "PC-Relative"      # PC 相對定址：PC + 偏移量
    SCALED_INDEX = "Scaled Index"    # 比例索引：基底 + 索引*比例 + 偏移


@dataclass
class EffectiveAddress:
    """有效位址計算結果"""
    mode: AddressingMode
    base: Optional[int] = None
    index: Optional[int] = None
    scale: int = 1
    displacement: int = 0
    effective_address: int = 0
    value: int = 0
    calculation: str = ""


class AddressingModeSimulator:
    """
    定址模式模擬器

    模擬 CPU 如何根據不同的定址模式計算有效位址 (Effective Address)
    """

    def __init__(self):
        # 32 個通用暫存器
        self.registers: Dict[str, int] = {
            f"r{i}": 0 for i in range(32)
        }
        # 設定一些常用別名
        self.registers["sp"] = 0x7FFF0000  # Stack pointer
        self.registers["fp"] = 0x7FFF1000  # Frame pointer
        self.registers["pc"] = 0x00001000  # Program counter

        # 記憶體 (使用字典模擬)
        self.memory: Dict[int, int] = {}

        # 初始化一些測試資料
        self._init_test_data()

    def _init_test_data(self):
        """初始化測試資料"""
        # 設定暫存器值
        self.registers["r1"] = 0x1000
        self.registers["r2"] = 0x2000
        self.registers["r3"] = 4       # 索引
        self.registers["r4"] = 0x3000
        self.registers["r5"] = 100

        # 設定記憶體內容
        # 陣列 arr 從 0x1000 開始
        for i in range(10):
            self.memory[0x1000 + i * 4] = 100 + i

        # 指標鏈
        self.memory[0x2000] = 0x3000  # ptr1 -> ptr2
        self.memory[0x3000] = 0x4000  # ptr2 -> data
        self.memory[0x4000] = 12345   # data

        # 結構體 (假設在 0x5000)
        self.memory[0x5000] = 1       # field1
        self.memory[0x5004] = 2       # field2
        self.memory[0x5008] = 3       # field3

    def _read_memory(self, addr: int) -> int:
        """讀取記憶體"""
        # 對齊到 4 bytes
        aligned_addr = addr & ~3
        return self.memory.get(aligned_addr, 0)

    def _write_memory(self, addr: int, value: int):
        """寫入記憶體"""
        aligned_addr = addr & ~3
        self.memory[aligned_addr] = value & 0xFFFFFFFF

    def immediate(self, value: int) -> EffectiveAddress:
        """
        立即定址 (Immediate Addressing)

        運算元直接編碼在指令中，不需要存取記憶體。

        範例：
        - RISC-V: addi x1, x2, 100   # x1 = x2 + 100
        - x86: mov eax, 42          # eax = 42
        - ARM: mov r0, #255         # r0 = 255

        優點：
        - 速度最快，不需要額外的記憶體存取
        - 適合小常數

        缺點：
        - 數值範圍受限於指令編碼長度
        - RISC-V I-type: 12-bit signed (-2048 to 2047)
        """
        result = EffectiveAddress(
            mode=AddressingMode.IMMEDIATE,
            displacement=value,
            value=value,
            calculation=f"value = {value}"
        )

        return result

    def register(self, reg_name: str) -> EffectiveAddress:
        """
        暫存器定址 (Register Addressing)

        運算元在暫存器中，不需要存取記憶體。

        範例：
        - RISC-V: add x1, x2, x3    # x1 = x2 + x3
        - x86: add eax, ebx        # eax = eax + ebx
        - ARM: add r0, r1, r2      # r0 = r1 + r2

        優點：
        - 速度快，暫存器存取比記憶體快得多
        - 指令編碼緊湊

        缺點：
        - 暫存器數量有限
        """
        value = self.registers.get(reg_name, 0)

        result = EffectiveAddress(
            mode=AddressingMode.REGISTER,
            value=value,
            calculation=f"{reg_name} = {value:#x}"
        )

        return result

    def direct(self, address: int) -> EffectiveAddress:
        """
        直接定址 (Direct / Absolute Addressing)

        指令直接包含記憶體位址。

        範例：
        - x86: mov eax, [0x1000]   # eax = mem[0x1000]
        - 早期 MIPS: lw $t0, 0x1000 # (實際用 lui + lw)

        優點：
        - 簡單直觀
        - 適合存取全域變數

        缺點：
        - 需要較長的指令編碼（完整位址）
        - 不適合 RISC 架構
        - 程式重定位困難
        """
        value = self._read_memory(address)

        result = EffectiveAddress(
            mode=AddressingMode.DIRECT,
            effective_address=address,
            value=value,
            calculation=f"EA = {address:#x}, value = mem[{address:#x}] = {value}"
        )

        return result

    def indirect(self, reg_name: str) -> EffectiveAddress:
        """
        間接定址 (Register Indirect Addressing)

        暫存器包含記憶體位址。

        範例：
        - RISC-V: lw x1, 0(x2)     # x1 = mem[x2]
        - x86: mov eax, [ebx]     # eax = mem[ebx]
        - ARM: ldr r0, [r1]       # r0 = mem[r1]

        優點：
        - 支援指標操作
        - 支援動態計算的位址

        缺點：
        - 需要先把位址載入暫存器
        """
        address = self.registers.get(reg_name, 0)
        value = self._read_memory(address)

        result = EffectiveAddress(
            mode=AddressingMode.INDIRECT,
            base=self.registers.get(reg_name, 0),
            effective_address=address,
            value=value,
            calculation=f"EA = {reg_name} = {address:#x}, value = mem[{address:#x}] = {value}"
        )

        return result

    def base_displacement(self, base_reg: str, displacement: int) -> EffectiveAddress:
        """
        基底位移定址 (Base + Displacement Addressing)

        有效位址 = 基底暫存器 + 位移量

        範例：
        - RISC-V: lw x1, 8(x2)     # x1 = mem[x2 + 8]
        - x86: mov eax, [ebp-4]   # 區域變數存取
        - ARM: ldr r0, [r1, #4]   # r0 = mem[r1 + 4]

        用途：
        - 存取結構體欄位: struct->field
        - 存取堆疊上的區域變數
        - 存取陣列元素（固定索引時）

        優點：
        - 非常靈活實用
        - RISC-V 只有這種載入/儲存模式
        """
        base = self.registers.get(base_reg, 0)
        address = base + displacement
        value = self._read_memory(address)

        result = EffectiveAddress(
            mode=AddressingMode.BASE_DISP,
            base=base,
            displacement=displacement,
            effective_address=address,
            value=value,
            calculation=f"EA = {base_reg}({base:#x}) + {displacement} = {address:#x}, value = {value}"
        )

        return result

    def indexed(self, base_reg: str, index_reg: str) -> EffectiveAddress:
        """
        索引定址 (Indexed Addressing)

        有效位址 = 基底暫存器 + 索引暫存器

        範例：
        - x86: mov eax, [ebx + ecx]
        - ARM: ldr r0, [r1, r2]

        用途：
        - 陣列存取：array[i]

        注意：RISC-V 沒有這種模式，需要先計算位址
        """
        base = self.registers.get(base_reg, 0)
        index = self.registers.get(index_reg, 0)
        address = base + index
        value = self._read_memory(address)

        result = EffectiveAddress(
            mode=AddressingMode.INDEXED,
            base=base,
            index=index,
            effective_address=address,
            value=value,
            calculation=f"EA = {base_reg}({base:#x}) + {index_reg}({index}) = {address:#x}, value = {value}"
        )

        return result

    def scaled_indexed(self, base_reg: str, index_reg: str,
                       scale: int, displacement: int = 0) -> EffectiveAddress:
        """
        比例索引定址 (Scaled Index Addressing)

        有效位址 = 基底 + (索引 × 比例) + 位移

        範例 (x86):
        - mov eax, [ebx + ecx*4 + 8]

        用途：
        - 陣列存取：array[i] 當元素大小為 1, 2, 4, 或 8 bytes

        注意：這是 x86 的複雜定址模式，RISC 架構通常不支援
        """
        base = self.registers.get(base_reg, 0)
        index = self.registers.get(index_reg, 0)
        address = base + (index * scale) + displacement
        value = self._read_memory(address)

        result = EffectiveAddress(
            mode=AddressingMode.SCALED_INDEX,
            base=base,
            index=index,
            scale=scale,
            displacement=displacement,
            effective_address=address,
            value=value,
            calculation=f"EA = {base_reg}({base:#x}) + {index_reg}({index}) × {scale} + {displacement} = {address:#x}"
        )

        return result

    def pc_relative(self, offset: int) -> EffectiveAddress:
        """
        PC 相對定址 (PC-Relative Addressing)

        有效位址 = PC + 偏移量

        範例：
        - RISC-V: auipc x1, offset  # x1 = PC + offset
        - x86: call +100           # 呼叫 PC+100 的函數
        - ARM: b label             # 分支到相對位置

        用途：
        - 分支指令 (branch)
        - 跳躍指令 (jump)
        - 位置獨立程式碼 (PIC)

        優點：
        - 支援位置獨立程式碼
        - 指令編碼較短（相對位移比絕對位址短）
        """
        pc = self.registers["pc"]
        address = pc + offset

        result = EffectiveAddress(
            mode=AddressingMode.PC_RELATIVE,
            base=pc,
            displacement=offset,
            effective_address=address,
            value=address,  # 通常是目標位址本身
            calculation=f"EA = PC({pc:#x}) + {offset} = {address:#x}"
        )

        return result

    def print_result(self, result: EffectiveAddress):
        """印出計算結果"""
        print(f"  定址模式: {result.mode.value}")
        print(f"  計算過程: {result.calculation}")
        if result.effective_address:
            print(f"  有效位址: {result.effective_address:#x}")
        print(f"  取得的值: {result.value}")


def demo_basic_modes():
    """示範基本定址模式"""
    print("=" * 60)
    print("示範 1：基本定址模式")
    print("=" * 60)

    sim = AddressingModeSimulator()

    print("\n1. 立即定址 (Immediate)")
    print("   指令: addi x1, x0, 100")
    result = sim.immediate(100)
    sim.print_result(result)

    print("\n2. 暫存器定址 (Register)")
    print("   指令: add x1, x2, r1")
    result = sim.register("r1")
    sim.print_result(result)

    print("\n3. 間接定址 (Register Indirect)")
    print("   指令: lw x1, 0(r1)  # r1 = 0x1000")
    result = sim.indirect("r1")
    sim.print_result(result)

    print("\n4. 基底位移定址 (Base + Displacement)")
    print("   指令: lw x1, 8(r1)  # 存取 arr[2]")
    result = sim.base_displacement("r1", 8)
    sim.print_result(result)


def demo_array_access():
    """示範陣列存取"""
    print("\n" + "=" * 60)
    print("示範 2：陣列存取的定址模式")
    print("=" * 60)

    print("""
C 程式碼:
    int arr[10];  // 位於 0x1000
    int i = 3;    // r3 = 3

    x = arr[2];   // 固定索引
    y = arr[i];   // 變數索引
""")

    sim = AddressingModeSimulator()

    print("\n存取 arr[2] (固定索引):")
    print("  RISC-V: lw x1, 8(r1)    # r1 = arr 基底位址")
    result = sim.base_displacement("r1", 8)  # 2 * 4 = 8
    sim.print_result(result)

    print("\n存取 arr[i] (變數索引):")
    print("  RISC-V 需要先計算偏移量:")
    print("    slli t0, r3, 2    # t0 = i * 4")
    print("    add  t1, r1, t0   # t1 = arr + i*4")
    print("    lw   x1, 0(t1)    # x1 = arr[i]")

    # 模擬計算
    sim.registers["t0"] = sim.registers["r3"] * 4  # i * 4
    sim.registers["t1"] = sim.registers["r1"] + sim.registers["t0"]
    result = sim.indirect("t1")
    sim.print_result(result)

    print("\n  x86 可以用比例索引一步完成:")
    print("    mov eax, [ebx + ecx*4]  # ebx=arr, ecx=i")
    result = sim.scaled_indexed("r1", "r3", scale=4)
    sim.print_result(result)


def demo_struct_access():
    """示範結構體存取"""
    print("\n" + "=" * 60)
    print("示範 3：結構體存取的定址模式")
    print("=" * 60)

    print("""
C 程式碼:
    struct Point {
        int x;      // offset 0
        int y;      // offset 4
        int z;      // offset 8
    };

    struct Point *p = 0x5000;

    a = p->x;   // 存取 x 欄位
    b = p->y;   // 存取 y 欄位
    c = p->z;   // 存取 z 欄位
""")

    sim = AddressingModeSimulator()
    sim.registers["r1"] = 0x5000  # p 指標

    print("\n存取 p->x (offset = 0):")
    result = sim.base_displacement("r1", 0)
    sim.print_result(result)

    print("\n存取 p->y (offset = 4):")
    result = sim.base_displacement("r1", 4)
    sim.print_result(result)

    print("\n存取 p->z (offset = 8):")
    result = sim.base_displacement("r1", 8)
    sim.print_result(result)


def demo_stack_access():
    """示範堆疊存取"""
    print("\n" + "=" * 60)
    print("示範 4：堆疊區域變數存取")
    print("=" * 60)

    print("""
C 程式碼:
    void foo() {
        int a;      // fp - 4
        int b;      // fp - 8
        int arr[3]; // fp - 20
    }

堆疊框架 (使用 FP):
    ┌──────────────┐
    │   返回位址   │  [fp + 4]
    ├──────────────┤
    │   舊的 FP    │  [fp]
    ├──────────────┤
    │      a       │  [fp - 4]
    ├──────────────┤
    │      b       │  [fp - 8]
    ├──────────────┤
    │   arr[2]     │  [fp - 12]
    ├──────────────┤
    │   arr[1]     │  [fp - 16]
    ├──────────────┤
    │   arr[0]     │  [fp - 20]
    └──────────────┘  <- SP
""")

    sim = AddressingModeSimulator()
    # 設定 FP
    sim.registers["fp"] = 0x7FFF1000

    # 在堆疊上放置資料
    sim._write_memory(0x7FFF1000 - 4, 100)   # a
    sim._write_memory(0x7FFF1000 - 8, 200)   # b
    sim._write_memory(0x7FFF1000 - 12, 30)   # arr[2]
    sim._write_memory(0x7FFF1000 - 16, 20)   # arr[1]
    sim._write_memory(0x7FFF1000 - 20, 10)   # arr[0]

    print("存取區域變數 a:")
    print("  lw x1, -4(fp)")
    result = sim.base_displacement("fp", -4)
    sim.print_result(result)

    print("\n存取區域變數 b:")
    print("  lw x1, -8(fp)")
    result = sim.base_displacement("fp", -8)
    sim.print_result(result)

    print("\n存取 arr[1]:")
    print("  lw x1, -16(fp)")
    result = sim.base_displacement("fp", -16)
    sim.print_result(result)


def demo_pc_relative():
    """示範 PC 相對定址"""
    print("\n" + "=" * 60)
    print("示範 5：PC 相對定址")
    print("=" * 60)

    print("""
PC 相對定址用於：
1. 條件分支 (beq, bne, etc.)
2. 無條件跳躍 (jal)
3. 位置獨立程式碼 (PIC)

RISC-V 分支指令格式:
    beq rs1, rs2, offset  # if (rs1 == rs2) PC += offset

優點：
- 指令編碼較短（相對偏移比絕對位址短）
- 支援位置獨立程式碼
- 程式可載入到任何記憶體位置
""")

    sim = AddressingModeSimulator()
    sim.registers["pc"] = 0x1000

    print(f"\n當前 PC = {sim.registers['pc']:#x}")

    print("\n向前跳躍 (beq x1, x2, +100):")
    result = sim.pc_relative(100)
    sim.print_result(result)

    print("\n向後跳躍 (bne x1, x2, -20) 用於迴圈:")
    result = sim.pc_relative(-20)
    sim.print_result(result)


def demo_pointer_chain():
    """示範指標鏈存取"""
    print("\n" + "=" * 60)
    print("示範 6：指標鏈存取 (多重間接)")
    print("=" * 60)

    print("""
C 程式碼:
    int ***ppp;  // 三重指標

    ppp = 0x2000;
    **ppp = ?;

記憶體佈局:
    0x2000: 0x3000  (ppp 指向 pp)
    0x3000: 0x4000  (pp 指向 p)
    0x4000: 12345   (p 指向的值)
""")

    sim = AddressingModeSimulator()
    sim.registers["r1"] = 0x2000

    print("\n第一層解參考 (*ppp):")
    print("  lw r2, 0(r1)  # r2 = mem[r1]")
    result = sim.indirect("r1")
    sim.print_result(result)
    sim.registers["r2"] = result.value

    print("\n第二層解參考 (**ppp):")
    print("  lw r3, 0(r2)  # r3 = mem[r2]")
    result = sim.indirect("r2")
    sim.print_result(result)
    sim.registers["r3"] = result.value

    print("\n第三層解參考 (***ppp):")
    print("  lw r4, 0(r3)  # r4 = mem[r3]")
    result = sim.indirect("r3")
    sim.print_result(result)


def print_addressing_mode_comparison():
    """印出定址模式比較表"""
    print("\n" + "=" * 60)
    print("定址模式比較表")
    print("=" * 60)

    print("""
┌─────────────────┬────────────────────┬─────────────────────────┬───────────┐
│ 定址模式        │ 有效位址計算       │ 典型用途                │ RISC-V    │
├─────────────────┼────────────────────┼─────────────────────────┼───────────┤
│ Immediate       │ value 在指令中     │ 常數運算                │ ✓ I-type  │
├─────────────────┼────────────────────┼─────────────────────────┼───────────┤
│ Register        │ value 在暫存器中   │ 暫存器間運算            │ ✓ R-type  │
├─────────────────┼────────────────────┼─────────────────────────┼───────────┤
│ Direct          │ EA = address       │ 全域變數                │ ✗         │
├─────────────────┼────────────────────┼─────────────────────────┼───────────┤
│ Indirect        │ EA = (reg)         │ 指標存取                │ ✓ (偏移=0)│
├─────────────────┼────────────────────┼─────────────────────────┼───────────┤
│ Base+Disp       │ EA = reg + offset  │ 結構體、堆疊            │ ✓ 主要模式│
├─────────────────┼────────────────────┼─────────────────────────┼───────────┤
│ Indexed         │ EA = reg1 + reg2   │ 陣列存取                │ ✗         │
├─────────────────┼────────────────────┼─────────────────────────┼───────────┤
│ Scaled Index    │ EA = r1 + r2*s + d │ 陣列（元素大小>1）      │ ✗         │
├─────────────────┼────────────────────┼─────────────────────────┼───────────┤
│ PC-Relative     │ EA = PC + offset   │ 分支、PIC               │ ✓ B/J-type│
└─────────────────┴────────────────────┴─────────────────────────┴───────────┘

RISC vs CISC 定址模式：
- RISC (如 RISC-V): 定址模式簡單，只有 Base+Displacement
- CISC (如 x86): 支援複雜定址模式，如 Scaled Index

RISC-V 載入/儲存指令只支援 Base+Displacement：
  lw rd, offset(rs1)   # rd = mem[rs1 + offset]
  sw rs2, offset(rs1)  # mem[rs1 + offset] = rs2
""")


def main():
    """主程式"""
    print("=" * 60)
    print("    定址模式模擬器")
    print("    Addressing Modes Simulator")
    print("=" * 60)

    demo_basic_modes()
    demo_array_access()
    demo_struct_access()
    demo_stack_access()
    demo_pc_relative()
    demo_pointer_chain()
    print_addressing_mode_comparison()

    print("\n" + "=" * 60)
    print("模擬完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
