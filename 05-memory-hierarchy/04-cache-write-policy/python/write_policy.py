#!/usr/bin/env python3
"""
快取寫入策略模擬器
Cache Write Policy Simulator

本程式模擬各種快取寫入策略：
- Write-Through (直寫)
- Write-Back (回寫)
- Write-Allocate (寫入分配)
- No-Write-Allocate (非寫入分配)

This program simulates cache write policies and their performance implications.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from enum import Enum


class WriteHitPolicy(Enum):
    """寫入命中策略"""
    WRITE_THROUGH = "Write-Through"  # 直寫：同時更新快取和記憶體
    WRITE_BACK = "Write-Back"        # 回寫：只更新快取，標記為髒


class WriteMissPolicy(Enum):
    """寫入未命中策略"""
    WRITE_ALLOCATE = "Write-Allocate"      # 寫入分配：載入區塊後再寫入
    NO_WRITE_ALLOCATE = "No-Write-Allocate"  # 非寫入分配：直接寫入記憶體


@dataclass
class CacheLine:
    """快取行"""
    valid: bool = False
    dirty: bool = False   # 用於 Write-Back
    tag: int = 0
    data: List[int] = field(default_factory=lambda: [0] * 4)  # 假設 4 words per line


@dataclass
class AccessResult:
    """存取結果"""
    address: int
    operation: str      # "read" or "write"
    hit: bool
    dirty_eviction: bool = False  # 是否有髒資料被逐出
    memory_reads: int = 0         # 記憶體讀取次數
    memory_writes: int = 0        # 記憶體寫入次數
    description: str = ""


class CacheSimulator:
    """
    快取模擬器

    支援不同的寫入策略組合
    """

    def __init__(self,
                 cache_size: int = 256,
                 line_size: int = 16,
                 write_hit_policy: WriteHitPolicy = WriteHitPolicy.WRITE_BACK,
                 write_miss_policy: WriteMissPolicy = WriteMissPolicy.WRITE_ALLOCATE):
        """
        初始化快取

        Args:
            cache_size: 快取大小 (bytes)
            line_size: 區塊大小 (bytes)
            write_hit_policy: 寫入命中策略
            write_miss_policy: 寫入未命中策略
        """
        self.cache_size = cache_size
        self.line_size = line_size
        self.num_lines = cache_size // line_size
        self.write_hit_policy = write_hit_policy
        self.write_miss_policy = write_miss_policy

        # 直接映射快取
        self.cache: List[CacheLine] = [CacheLine() for _ in range(self.num_lines)]

        # 主記憶體（模擬）
        self.memory: Dict[int, int] = {}

        # 統計
        self.stats = {
            'reads': 0,
            'writes': 0,
            'read_hits': 0,
            'read_misses': 0,
            'write_hits': 0,
            'write_misses': 0,
            'memory_reads': 0,      # 從記憶體讀取次數
            'memory_writes': 0,     # 寫入記憶體次數
            'dirty_evictions': 0,   # 髒資料逐出次數
        }

        # 位元計算
        self.offset_bits = (line_size - 1).bit_length()
        self.index_bits = (self.num_lines - 1).bit_length()

        # 寫入緩衝區（用於 Write-Through）
        self.write_buffer: List[Tuple[int, int]] = []

    def _get_index(self, address: int) -> int:
        """取得 index"""
        return (address >> self.offset_bits) & ((1 << self.index_bits) - 1)

    def _get_tag(self, address: int) -> int:
        """取得 tag"""
        return address >> (self.offset_bits + self.index_bits)

    def _get_block_address(self, address: int) -> int:
        """取得區塊對齊的位址"""
        return (address >> self.offset_bits) << self.offset_bits

    def read(self, address: int) -> AccessResult:
        """
        讀取操作

        讀取不受寫入策略影響，只有 hit/miss
        """
        self.stats['reads'] += 1
        index = self._get_index(address)
        tag = self._get_tag(address)
        line = self.cache[index]

        result = AccessResult(address=address, operation="read")

        if line.valid and line.tag == tag:
            # Cache Hit
            self.stats['read_hits'] += 1
            result.hit = True
            result.description = f"讀取命中: addr={address:#x}, index={index}, tag={tag}"
        else:
            # Cache Miss
            self.stats['read_misses'] += 1
            result.hit = False

            # 檢查是否需要 writeback
            if line.valid and line.dirty:
                self.stats['dirty_evictions'] += 1
                self.stats['memory_writes'] += 1
                result.dirty_eviction = True
                result.memory_writes = 1

            # 從記憶體載入
            self.stats['memory_reads'] += 1
            result.memory_reads = 1
            line.valid = True
            line.dirty = False
            line.tag = tag

            result.description = (
                f"讀取未命中: addr={address:#x}, "
                f"{'有髒資料寫回' if result.dirty_eviction else '無髒資料'}"
            )

        return result

    def write(self, address: int, data: int) -> AccessResult:
        """
        寫入操作

        根據設定的寫入策略處理
        """
        self.stats['writes'] += 1
        index = self._get_index(address)
        tag = self._get_tag(address)
        line = self.cache[index]

        result = AccessResult(address=address, operation="write")

        if line.valid and line.tag == tag:
            # === Write Hit ===
            self.stats['write_hits'] += 1
            result.hit = True

            if self.write_hit_policy == WriteHitPolicy.WRITE_THROUGH:
                # Write-Through: 同時寫入快取和記憶體
                self.stats['memory_writes'] += 1
                result.memory_writes = 1
                self.memory[address] = data
                result.description = f"寫入命中 (Write-Through): 同時更新快取和記憶體"

            else:  # Write-Back
                # Write-Back: 只更新快取，標記為髒
                line.dirty = True
                result.description = f"寫入命中 (Write-Back): 只更新快取，標記 dirty"

        else:
            # === Write Miss ===
            self.stats['write_misses'] += 1
            result.hit = False

            if self.write_miss_policy == WriteMissPolicy.WRITE_ALLOCATE:
                # Write-Allocate: 先載入區塊，再寫入

                # 檢查是否需要 writeback
                if line.valid and line.dirty:
                    self.stats['dirty_evictions'] += 1
                    self.stats['memory_writes'] += 1
                    result.dirty_eviction = True
                    result.memory_writes += 1

                # 從記憶體載入區塊
                self.stats['memory_reads'] += 1
                result.memory_reads = 1
                line.valid = True
                line.tag = tag

                if self.write_hit_policy == WriteHitPolicy.WRITE_THROUGH:
                    # Write-Through + Write-Allocate
                    self.stats['memory_writes'] += 1
                    result.memory_writes += 1
                    line.dirty = False
                    result.description = (
                        f"寫入未命中 (Write-Allocate + Write-Through): "
                        f"載入區塊後同時寫入記憶體"
                    )
                else:
                    # Write-Back + Write-Allocate (最常見組合)
                    line.dirty = True
                    result.description = (
                        f"寫入未命中 (Write-Allocate + Write-Back): "
                        f"載入區塊後標記 dirty"
                    )

            else:  # No-Write-Allocate
                # No-Write-Allocate: 直接寫入記憶體，不載入
                self.stats['memory_writes'] += 1
                result.memory_writes = 1
                self.memory[address] = data
                result.description = (
                    f"寫入未命中 (No-Write-Allocate): "
                    f"直接寫入記憶體，不載入快取"
                )

        return result

    def flush(self):
        """
        清空快取（寫回所有髒資料）
        """
        writebacks = 0
        for line in self.cache:
            if line.valid and line.dirty:
                self.stats['memory_writes'] += 1
                writebacks += 1
                line.dirty = False

        return writebacks

    def print_stats(self):
        """印出統計資訊"""
        print(f"\n{'='*60}")
        print(f"快取統計 ({self.write_hit_policy.value} + {self.write_miss_policy.value})")
        print(f"{'='*60}")

        total_reads = self.stats['read_hits'] + self.stats['read_misses']
        total_writes = self.stats['write_hits'] + self.stats['write_misses']
        total_accesses = total_reads + total_writes

        if total_reads > 0:
            read_hit_rate = self.stats['read_hits'] / total_reads
            print(f"讀取: {total_reads} (命中: {self.stats['read_hits']}, "
                  f"未命中: {self.stats['read_misses']}) = {read_hit_rate:.1%}")

        if total_writes > 0:
            write_hit_rate = self.stats['write_hits'] / total_writes
            print(f"寫入: {total_writes} (命中: {self.stats['write_hits']}, "
                  f"未命中: {self.stats['write_misses']}) = {write_hit_rate:.1%}")

        print(f"\n記憶體存取:")
        print(f"  讀取: {self.stats['memory_reads']} 次")
        print(f"  寫入: {self.stats['memory_writes']} 次")
        print(f"  髒資料逐出: {self.stats['dirty_evictions']} 次")
        print(f"  總記憶體流量: {self.stats['memory_reads'] + self.stats['memory_writes']} 次")

    def print_cache_state(self):
        """印出快取狀態"""
        print(f"\n{'='*60}")
        print("快取狀態")
        print(f"{'='*60}")
        print(f"{'Index':<8}{'Valid':<8}{'Dirty':<8}{'Tag':<12}")
        print("-" * 36)

        for i, line in enumerate(self.cache):
            if line.valid:
                print(f"{i:<8}{'Y':<8}{'Y' if line.dirty else 'N':<8}{line.tag:#08x}")


def compare_policies():
    """比較不同寫入策略"""
    print("=" * 70)
    print("寫入策略比較")
    print("=" * 70)

    # 測試存取序列
    accesses = [
        ('W', 0x100),   # Write miss
        ('W', 0x100),   # Write hit
        ('R', 0x100),   # Read hit
        ('W', 0x200),   # Write miss (same index, different tag)
        ('R', 0x100),   # Read miss (evicted)
        ('W', 0x100),   # Write miss
    ]

    policies = [
        (WriteHitPolicy.WRITE_THROUGH, WriteMissPolicy.NO_WRITE_ALLOCATE),
        (WriteHitPolicy.WRITE_THROUGH, WriteMissPolicy.WRITE_ALLOCATE),
        (WriteHitPolicy.WRITE_BACK, WriteMissPolicy.WRITE_ALLOCATE),
    ]

    for hit_policy, miss_policy in policies:
        print(f"\n{'─'*70}")
        print(f"策略: {hit_policy.value} + {miss_policy.value}")
        print(f"{'─'*70}")

        cache = CacheSimulator(
            cache_size=64,
            line_size=16,
            write_hit_policy=hit_policy,
            write_miss_policy=miss_policy
        )

        for op, addr in accesses:
            if op == 'R':
                result = cache.read(addr)
            else:
                result = cache.write(addr, 0)

            status = "命中" if result.hit else "未命中"
            print(f"  {op} {addr:#x}: {status:<8} "
                  f"mem_read={result.memory_reads} "
                  f"mem_write={result.memory_writes}")

        cache.print_stats()


def demo_write_through():
    """展示 Write-Through 策略"""
    print("\n" + "=" * 70)
    print("示範 1：Write-Through 策略")
    print("=" * 70)

    print("""
Write-Through (直寫) 策略：
──────────────────────────
- 寫入命中時：同時更新快取和記憶體
- 優點：快取和記憶體永遠一致，系統簡單
- 缺點：每次寫入都要存取記憶體，頻寬消耗大

常見搭配：Write-Through + No-Write-Allocate
- 寫入未命中時：直接寫入記憶體，不載入快取
- 適用場景：寫入後不會再讀取的資料

改進：使用 Write Buffer
- 寫入先放入緩衝區
- CPU 繼續執行，不需等待
- 緩衝區滿了才需要暫停
""")

    cache = CacheSimulator(
        cache_size=64,
        line_size=16,
        write_hit_policy=WriteHitPolicy.WRITE_THROUGH,
        write_miss_policy=WriteMissPolicy.NO_WRITE_ALLOCATE
    )

    print("\n模擬存取序列:")
    operations = [
        ('W', 0x100, "寫入 - Miss, 直接寫記憶體"),
        ('R', 0x100, "讀取 - Miss, 載入快取"),
        ('W', 0x100, "寫入 - Hit, 同時寫快取和記憶體"),
        ('W', 0x104, "寫入 - Hit (同區塊), 同時寫"),
    ]

    for op, addr, desc in operations:
        if op == 'R':
            result = cache.read(addr)
        else:
            result = cache.write(addr, 42)

        print(f"  {desc}")
        print(f"    {result.description}")

    cache.print_stats()


def demo_write_back():
    """展示 Write-Back 策略"""
    print("\n" + "=" * 70)
    print("示範 2：Write-Back 策略")
    print("=" * 70)

    print("""
Write-Back (回寫) 策略：
──────────────────────────
- 寫入命中時：只更新快取，標記為 "dirty"
- 寫入未命中時：通常搭配 Write-Allocate
- 優點：減少記憶體寫入，較佳頻寬利用
- 缺點：快取和記憶體不一致，系統較複雜

何時寫回記憶體：
1. 髒區塊被逐出時
2. 快取清空時 (flush)
3. 多核心時需要一致性協定

常見搭配：Write-Back + Write-Allocate
- 寫入未命中時：先載入區塊，再寫入快取
- 理由：程式通常會重複寫入相同位置
""")

    cache = CacheSimulator(
        cache_size=64,
        line_size=16,
        write_hit_policy=WriteHitPolicy.WRITE_BACK,
        write_miss_policy=WriteMissPolicy.WRITE_ALLOCATE
    )

    print("\n模擬存取序列:")
    operations = [
        ('W', 0x100, "寫入 - Miss, 載入後標記 dirty"),
        ('W', 0x100, "寫入 - Hit, 只更新快取"),
        ('W', 0x104, "寫入 - Hit (同區塊), 只更新快取"),
        ('R', 0x200, "讀取 - Miss (同 index), 逐出 dirty 區塊"),
    ]

    for op, addr, desc in operations:
        if op == 'R':
            result = cache.read(addr)
        else:
            result = cache.write(addr, 42)

        print(f"  {desc}")
        print(f"    {result.description}")

    cache.print_stats()


def demo_write_buffer():
    """展示 Write Buffer 的效果"""
    print("\n" + "=" * 70)
    print("示範 3：Write Buffer 效果")
    print("=" * 70)

    print("""
Write Buffer (寫入緩衝區)：
────────────────────────────
用於 Write-Through 策略，減少 CPU 等待時間

工作原理：
1. CPU 寫入時，資料放入 Write Buffer
2. CPU 繼續執行，不需等待記憶體
3. Buffer 在背景慢慢寫入記憶體

時序比較 (假設記憶體寫入需要 100 週期)：

沒有 Write Buffer:
  寫入 A: [寫快取 1] [等待記憶體 100] [完成]
  寫入 B: [等待]     [等待]           [寫快取 1] [等待記憶體 100] [完成]
  總時間: 202 週期

有 Write Buffer:
  寫入 A: [寫快取+Buffer 1] [完成]
  寫入 B: [寫快取+Buffer 1] [完成]  (Buffer 背景寫入)
  總時間: 2 週期 (CPU 感知)

注意：
- Buffer 滿時 CPU 仍需暫停
- 讀取時需檢查 Buffer (RAW 危害)

典型 Write Buffer 大小：4-8 entries
""")


def print_policy_comparison_table():
    """印出策略比較表"""
    print("\n" + "=" * 70)
    print("寫入策略比較表")
    print("=" * 70)

    print("""
┌─────────────────────────────────────────────────────────────────────────────┐
│                           快取寫入策略比較                                  │
├──────────────────┬──────────────────────┬───────────────────────────────────┤
│ 策略             │ 描述                 │ 優缺點                            │
├──────────────────┼──────────────────────┼───────────────────────────────────┤
│ Write-Through    │ 寫入同時更新快取     │ ✓ 簡單，一致性好                  │
│                  │ 和記憶體             │ ✗ 記憶體頻寬消耗大                │
├──────────────────┼──────────────────────┼───────────────────────────────────┤
│ Write-Back       │ 只更新快取，標記     │ ✓ 減少記憶體寫入                  │
│                  │ dirty，逐出時寫回    │ ✗ 系統複雜，需要一致性協定        │
├──────────────────┼──────────────────────┼───────────────────────────────────┤
│ Write-Allocate   │ 寫入未命中時，先載入 │ ✓ 利用 spatial locality           │
│                  │ 區塊再寫入           │ ✗ Miss 時多一次讀取               │
├──────────────────┼──────────────────────┼───────────────────────────────────┤
│ No-Write-Allocate│ 寫入未命中時，直接   │ ✓ Miss 時快一點                   │
│                  │ 寫記憶體             │ ✗ 連續寫入效率差                  │
└──────────────────┴──────────────────────┴───────────────────────────────────┘

常見組合：
──────────
1. Write-Through + No-Write-Allocate
   - 用途：簡單系統、多核心共享快取
   - 實例：早期 Intel 處理器的 L2

2. Write-Back + Write-Allocate
   - 用途：高效能系統
   - 實例：現代處理器的 L1/L2

記憶體流量分析：
────────────────
假設: 30% 寫入, 70% 讀取, 10% miss rate

Write-Through:
  每次寫入都產生記憶體流量
  流量 = 0.3 × 1 + 0.7 × 0.1 = 0.37 (per access)

Write-Back:
  只有 dirty 逐出時寫回
  流量 ≈ 0.1 (per access, 假設大部分 eviction 是 dirty)

結論: Write-Back 記憶體流量約為 Write-Through 的 1/4
""")


def main():
    """主程式"""
    print("=" * 70)
    print("    快取寫入策略模擬器")
    print("    Cache Write Policy Simulator")
    print("=" * 70)

    demo_write_through()
    demo_write_back()
    demo_write_buffer()
    compare_policies()
    print_policy_comparison_table()

    print("\n" + "=" * 70)
    print("模擬完成！")
    print("=" * 70)


if __name__ == "__main__":
    main()
