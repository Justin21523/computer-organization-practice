#!/usr/bin/env python3
"""
DMA 與中斷模擬器
DMA and Interrupt Simulator

本程式模擬：
- DMA (Direct Memory Access) 傳輸
- 中斷處理機制
- 程式化 I/O vs DMA 比較

This program simulates DMA transfers and interrupt handling mechanisms.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Callable
from enum import Enum
import random


class IOMode(Enum):
    """I/O 模式"""
    PROGRAMMED_IO = "Programmed I/O"      # 程式化 I/O
    INTERRUPT_DRIVEN = "Interrupt-Driven"  # 中斷驅動 I/O
    DMA = "DMA"                            # 直接記憶體存取


class DMAMode(Enum):
    """DMA 傳輸模式"""
    BURST = "Burst"           # 突發模式：一次傳完整個區塊
    CYCLE_STEALING = "Cycle Stealing"  # 週期竊取：每次傳一個字


class InterruptType(Enum):
    """中斷類型"""
    IO_COMPLETE = "I/O Complete"      # I/O 完成
    DMA_COMPLETE = "DMA Complete"     # DMA 傳輸完成
    TIMER = "Timer"                   # 計時器中斷
    ERROR = "Error"                   # 錯誤中斷


@dataclass
class DMARequest:
    """DMA 傳輸請求"""
    source_addr: int          # 來源位址
    dest_addr: int            # 目的位址
    transfer_size: int        # 傳輸大小 (bytes)
    direction: str            # "read" (device->memory) or "write" (memory->device)
    device_id: int            # 裝置 ID


@dataclass
class Interrupt:
    """中斷"""
    type: InterruptType
    device_id: int
    priority: int
    data: Dict = field(default_factory=dict)


@dataclass
class TransferStats:
    """傳輸統計"""
    total_bytes: int = 0
    cpu_cycles_used: int = 0
    bus_cycles_used: int = 0
    interrupts_generated: int = 0
    cpu_utilization: float = 0.0


class CPUSimulator:
    """CPU 模擬器"""

    def __init__(self, clock_speed_mhz: int = 1000):
        self.clock_speed = clock_speed_mhz * 1_000_000  # Hz
        self.cycle_count = 0
        self.busy = False

        # 中斷相關
        self.interrupt_enabled = True
        self.interrupt_queue: List[Interrupt] = []
        self.interrupt_handlers: Dict[InterruptType, Callable] = {}

    def execute_cycles(self, cycles: int):
        """執行指定週期數"""
        self.cycle_count += cycles

    def handle_interrupt(self, interrupt: Interrupt) -> int:
        """
        處理中斷

        Returns:
            處理中斷所花費的週期數
        """
        # 中斷處理開銷
        context_switch_cycles = 100  # 上下文切換
        handler_cycles = 50          # 中斷處理程序

        self.cycle_count += context_switch_cycles
        self.cycle_count += handler_cycles

        return context_switch_cycles + handler_cycles


class DMAController:
    """
    DMA 控制器

    負責在記憶體和 I/O 裝置之間傳輸資料，
    不需要 CPU 介入每個位元組的傳輸。
    """

    def __init__(self, bus_width: int = 4, bus_speed_mhz: int = 100):
        self.bus_width = bus_width  # bytes per transfer
        self.bus_speed = bus_speed_mhz * 1_000_000

        # DMA 暫存器
        self.source_addr = 0
        self.dest_addr = 0
        self.transfer_count = 0
        self.control = 0

        # 狀態
        self.active = False
        self.current_request: Optional[DMARequest] = None

    def setup_transfer(self, request: DMARequest):
        """設定 DMA 傳輸"""
        self.source_addr = request.source_addr
        self.dest_addr = request.dest_addr
        self.transfer_count = request.transfer_size
        self.current_request = request
        self.active = True

    def transfer_burst(self) -> TransferStats:
        """
        突發模式傳輸

        一次傳輸整個區塊，DMA 控制器佔用匯流排直到完成。
        優點：傳輸速度快
        缺點：CPU 無法存取記憶體
        """
        if not self.active or not self.current_request:
            return TransferStats()

        stats = TransferStats()
        request = self.current_request

        # 計算傳輸週期
        transfers = (request.transfer_size + self.bus_width - 1) // self.bus_width
        bus_cycles = transfers  # 每次傳輸一個匯流排週期

        stats.total_bytes = request.transfer_size
        stats.bus_cycles_used = bus_cycles
        stats.cpu_cycles_used = 50  # 設定 DMA 的 CPU 開銷
        stats.interrupts_generated = 1  # 完成時產生一個中斷

        self.active = False
        self.current_request = None

        return stats

    def transfer_cycle_stealing(self, max_cycles: int = 100) -> TransferStats:
        """
        週期竊取模式傳輸

        每次只傳輸一個字，讓 CPU 有機會存取匯流排。
        優點：CPU 可以繼續工作
        缺點：傳輸速度較慢
        """
        if not self.active or not self.current_request:
            return TransferStats()

        stats = TransferStats()
        request = self.current_request

        # 模擬週期竊取
        remaining = request.transfer_size
        cycles_used = 0
        cpu_available_cycles = 0

        while remaining > 0 and cycles_used < max_cycles:
            # DMA 竊取一個週期
            transfer_amount = min(self.bus_width, remaining)
            remaining -= transfer_amount
            cycles_used += 1
            stats.bus_cycles_used += 1

            # CPU 可以在其他週期工作
            cpu_available_cycles += 1  # 假設 50% 時間 CPU 可用

        stats.total_bytes = request.transfer_size - remaining
        stats.cpu_cycles_used = 50 + cycles_used // 10  # 設定 + 少量監控
        stats.interrupts_generated = 1 if remaining == 0 else 0

        if remaining == 0:
            self.active = False
            self.current_request = None

        return stats


class IOSimulator:
    """
    I/O 模擬器

    比較不同 I/O 模式的效能
    """

    def __init__(self):
        self.cpu = CPUSimulator()
        self.dma = DMAController()

        # 系統參數
        self.memory: Dict[int, int] = {}
        self.io_buffer: List[int] = []

    def programmed_io_transfer(self, size: int) -> TransferStats:
        """
        程式化 I/O 傳輸

        CPU 負責每個位元組的傳輸：
        1. CPU 發出讀取命令
        2. 等待裝置就緒（忙碌等待）
        3. 讀取資料到暫存器
        4. 將資料寫入記憶體
        5. 重複直到完成
        """
        stats = TransferStats()

        print(f"\n程式化 I/O 傳輸 {size} bytes:")
        print("-" * 50)

        # 每個位元組的傳輸
        cycles_per_byte = 100  # 假設每個位元組需要 100 週期
        total_cycles = size * cycles_per_byte

        stats.total_bytes = size
        stats.cpu_cycles_used = total_cycles
        stats.bus_cycles_used = size * 2  # 讀取 + 寫入
        stats.cpu_utilization = 1.0  # CPU 100% 忙碌

        print(f"  每位元組週期: {cycles_per_byte}")
        print(f"  總 CPU 週期: {total_cycles}")
        print(f"  CPU 使用率: 100%")

        return stats

    def interrupt_driven_io_transfer(self, size: int,
                                    bytes_per_interrupt: int = 64) -> TransferStats:
        """
        中斷驅動 I/O 傳輸

        1. CPU 發出讀取命令
        2. CPU 做其他事
        3. 裝置就緒時產生中斷
        4. CPU 處理中斷，傳輸資料
        5. 重複直到完成
        """
        stats = TransferStats()

        print(f"\n中斷驅動 I/O 傳輸 {size} bytes:")
        print("-" * 50)

        # 計算中斷次數
        num_interrupts = (size + bytes_per_interrupt - 1) // bytes_per_interrupt

        # 每次中斷的開銷
        interrupt_overhead = 150  # 週期
        data_transfer_cycles = bytes_per_interrupt * 10  # 傳輸資料

        total_interrupt_cycles = num_interrupts * (interrupt_overhead + data_transfer_cycles)

        # CPU 可以在中斷之間做其他事
        # 假設裝置傳輸時間遠大於 CPU 處理時間
        useful_work_cycles = size * 50  # 假設可以做的有用工作

        stats.total_bytes = size
        stats.cpu_cycles_used = total_interrupt_cycles
        stats.bus_cycles_used = size * 2
        stats.interrupts_generated = num_interrupts
        stats.cpu_utilization = total_interrupt_cycles / (total_interrupt_cycles + useful_work_cycles)

        print(f"  中斷次數: {num_interrupts}")
        print(f"  每次中斷開銷: {interrupt_overhead} 週期")
        print(f"  中斷處理總週期: {total_interrupt_cycles}")
        print(f"  CPU 使用率: {stats.cpu_utilization:.1%}")

        return stats

    def dma_transfer(self, size: int, mode: DMAMode = DMAMode.BURST) -> TransferStats:
        """
        DMA 傳輸

        1. CPU 設定 DMA 控制器
        2. DMA 控制器處理傳輸
        3. 傳輸完成時產生中斷
        4. CPU 處理完成中斷
        """
        print(f"\nDMA 傳輸 ({mode.value}) {size} bytes:")
        print("-" * 50)

        # 設定 DMA
        request = DMARequest(
            source_addr=0x1000,
            dest_addr=0x2000,
            transfer_size=size,
            direction="read",
            device_id=0
        )
        self.dma.setup_transfer(request)

        # 執行傳輸
        if mode == DMAMode.BURST:
            stats = self.dma.transfer_burst()
        else:
            stats = self.dma.transfer_cycle_stealing()

        # DMA 設定開銷
        setup_cycles = 100
        # 完成中斷處理
        completion_cycles = 150

        total_cpu_cycles = setup_cycles + completion_cycles

        # CPU 可以在 DMA 傳輸期間做其他事
        dma_transfer_time = stats.bus_cycles_used
        useful_work_cycles = dma_transfer_time * 0.9  # 90% 時間可用

        stats.cpu_cycles_used = total_cpu_cycles
        stats.cpu_utilization = total_cpu_cycles / (total_cpu_cycles + useful_work_cycles)

        print(f"  設定週期: {setup_cycles}")
        print(f"  匯流排週期: {stats.bus_cycles_used}")
        print(f"  完成中斷週期: {completion_cycles}")
        print(f"  CPU 總週期: {total_cpu_cycles}")
        print(f"  CPU 使用率: {stats.cpu_utilization:.1%}")

        return stats


def compare_io_modes():
    """比較不同 I/O 模式"""
    print("=" * 70)
    print("I/O 模式比較")
    print("=" * 70)

    sim = IOSimulator()
    transfer_sizes = [64, 1024, 4096, 65536]

    print(f"\n{'傳輸大小':<12}{'程式化 I/O':<20}{'中斷驅動':<20}{'DMA':<20}")
    print(f"{'(bytes)':<12}{'(CPU 週期)':<20}{'(CPU 週期)':<20}{'(CPU 週期)':<20}")
    print("-" * 72)

    for size in transfer_sizes:
        pio_stats = sim.programmed_io_transfer(size)
        int_stats = sim.interrupt_driven_io_transfer(size)
        dma_stats = sim.dma_transfer(size)

        # 只印出摘要行
        print(f"{size:<12}{pio_stats.cpu_cycles_used:<20}"
              f"{int_stats.cpu_cycles_used:<20}{dma_stats.cpu_cycles_used:<20}")


def demo_dma_operation():
    """展示 DMA 運作"""
    print("\n" + "=" * 70)
    print("DMA 運作示範")
    print("=" * 70)

    print("""
DMA (Direct Memory Access) 直接記憶體存取：
──────────────────────────────────────────

DMA 控制器暫存器：
┌─────────────────────────────────────────────────────────────────┐
│ Source Address Register     │ 來源位址                         │
├─────────────────────────────────────────────────────────────────┤
│ Destination Address Register│ 目的位址                         │
├─────────────────────────────────────────────────────────────────┤
│ Transfer Count Register     │ 傳輸位元組數                     │
├─────────────────────────────────────────────────────────────────┤
│ Control Register            │ 方向、模式、中斷啟用等           │
├─────────────────────────────────────────────────────────────────┤
│ Status Register             │ 忙碌、完成、錯誤等               │
└─────────────────────────────────────────────────────────────────┘


DMA 傳輸流程：
─────────────

1. CPU 設定 DMA 控制器
   ┌─────┐    設定暫存器    ┌─────────────┐
   │ CPU │ ───────────────► │ DMA 控制器  │
   └─────┘                  └─────────────┘

2. DMA 控制器取得匯流排控制權
   ┌─────┐    匯流排請求    ┌─────────────┐
   │ CPU │ ◄─────────────── │ DMA 控制器  │
   └─────┘    匯流排授權    └─────────────┘
              ───────────────►

3. DMA 控制器執行傳輸
                           ┌─────────────┐
        ┌─────────────────►│   記憶體    │
        │    讀取/寫入     └─────────────┘
   ┌─────────────┐              ▲
   │ DMA 控制器  │              │
   └─────────────┘              │
        │                       │
        │    讀取/寫入     ┌─────────────┐
        └─────────────────►│  I/O 裝置   │
                           └─────────────┘

4. 傳輸完成，產生中斷
   ┌─────┐      中斷       ┌─────────────┐
   │ CPU │ ◄─────────────── │ DMA 控制器  │
   └─────┘                  └─────────────┘
""")


def demo_interrupt_handling():
    """展示中斷處理"""
    print("\n" + "=" * 70)
    print("中斷處理機制")
    print("=" * 70)

    print("""
中斷處理流程：
─────────────

1. 裝置產生中斷請求 (IRQ)
2. CPU 完成目前指令
3. CPU 確認中斷
4. 儲存目前狀態 (PC, PSW, 暫存器)
5. 載入中斷向量，跳轉到中斷處理程序
6. 執行中斷處理程序 (ISR)
7. 恢復儲存的狀態
8. 返回原程式繼續執行


中斷向量表：
───────────
┌────────┬─────────────────────────────────┐
│ 向量   │ 處理程序位址                    │
├────────┼─────────────────────────────────┤
│ 0      │ 除法錯誤                        │
│ 1      │ 除錯                            │
│ ...    │ ...                             │
│ 32     │ 計時器中斷                      │
│ 33     │ 鍵盤中斷                        │
│ 34     │ 磁碟中斷                        │
│ ...    │ ...                             │
└────────┴─────────────────────────────────┘


中斷優先級：
───────────
高優先級可以打斷低優先級的中斷處理

    優先級 0 (最高): 重置、機器檢查
    優先級 1: 不可遮罩中斷 (NMI)
    優先級 2: 計時器
    優先級 3: I/O 裝置
    優先級 4: 軟體中斷
    ...
    優先級 n (最低): 一般程式


中斷與輪詢比較：
───────────────
┌─────────────┬─────────────────────┬─────────────────────┐
│             │ 輪詢 (Polling)      │ 中斷 (Interrupt)    │
├─────────────┼─────────────────────┼─────────────────────┤
│ CPU 使用率  │ 高（持續檢查）      │ 低（只在事件時）    │
│ 反應時間    │ 取決於輪詢頻率      │ 幾乎即時            │
│ 複雜度      │ 簡單                │ 較複雜              │
│ 適用場景    │ 高頻率事件          │ 不頻繁事件          │
└─────────────┴─────────────────────┴─────────────────────┘
""")


def calculate_io_overhead():
    """計算 I/O 開銷"""
    print("\n" + "=" * 70)
    print("I/O 開銷計算範例")
    print("=" * 70)

    print("""
範例：傳輸 4KB 資料的 CPU 開銷比較

假設：
- CPU 時脈：1 GHz
- 匯流排寬度：4 bytes
- I/O 裝置傳輸速率：10 MB/s
- 中斷處理時間：2 μs
- DMA 設定時間：1 μs


1. 程式化 I/O (Programmed I/O):
   ─────────────────────────────
   每個位元組需要 CPU：
   - 發出命令：10 週期
   - 等待就緒：~100 週期 (忙碌等待)
   - 讀取資料：5 週期
   - 儲存到記憶體：5 週期
   每位元組：~120 週期

   總 CPU 週期 = 4096 × 120 = 491,520 週期
   傳輸時間 = 491,520 / 1GHz = 491.52 μs
   CPU 使用率 = 100%


2. 中斷驅動 I/O (Interrupt-Driven I/O):
   ────────────────────────────────────
   假設每 64 bytes 產生一次中斷

   中斷次數 = 4096 / 64 = 64 次
   每次中斷開銷：
   - 上下文切換：100 週期
   - 傳輸 64 bytes：640 週期
   - 返回：50 週期
   每次中斷：~790 週期

   總 CPU 週期 = 64 × 790 = 50,560 週期
   傳輸時間 = 4096 / 10MB/s = 409.6 μs
   CPU 使用率 = 50,560 / 409,600 = 12.3%


3. DMA:
   ────
   CPU 工作：
   - 設定 DMA：~1000 週期
   - 處理完成中斷：~200 週期
   總 CPU 週期 = 1,200 週期

   傳輸時間 = 4096 / 10MB/s = 409.6 μs
   CPU 使用率 = 1,200 / 409,600 = 0.3%


結論：
─────
┌─────────────────┬───────────────┬──────────────┐
│ 方式            │ CPU 週期      │ CPU 使用率   │
├─────────────────┼───────────────┼──────────────┤
│ 程式化 I/O      │ 491,520       │ 100%         │
│ 中斷驅動        │ 50,560        │ 12.3%        │
│ DMA             │ 1,200         │ 0.3%         │
└─────────────────┴───────────────┴──────────────┘

DMA 的 CPU 使用率只有程式化 I/O 的 0.3%！
""")


def main():
    """主程式"""
    print("=" * 70)
    print("    DMA 與中斷模擬器")
    print("    DMA and Interrupt Simulator")
    print("=" * 70)

    demo_dma_operation()
    demo_interrupt_handling()
    compare_io_modes()
    calculate_io_overhead()

    print("\n" + "=" * 70)
    print("模擬完成！")
    print("=" * 70)


if __name__ == "__main__":
    main()
