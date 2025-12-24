#!/usr/bin/env python3
"""
MESI 快取一致性協定模擬器
MESI Cache Coherence Protocol Simulator

本程式模擬 MESI 協定的運作：
- Modified (M): 獨佔且已修改
- Exclusive (E): 獨佔但未修改
- Shared (S): 共享
- Invalid (I): 無效

展示多處理器系統中的快取一致性維護

This program simulates the MESI cache coherence protocol.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from enum import Enum


class CacheState(Enum):
    """MESI 快取狀態"""
    INVALID = "I"      # 無效
    SHARED = "S"       # 共享（可能有其他 cache 也有）
    EXCLUSIVE = "E"    # 獨佔但乾淨（只有這個 cache 有，與記憶體相同）
    MODIFIED = "M"     # 獨佔且髒（只有這個 cache 有，與記憶體不同）


class BusTransaction(Enum):
    """匯流排交易類型"""
    BUS_RD = "BusRd"           # 讀取請求
    BUS_RD_X = "BusRdX"        # 獨佔讀取（用於寫入）
    BUS_UPGR = "BusUpgr"       # 升級請求（S -> M）
    FLUSH = "Flush"            # 回寫資料
    FLUSH_OPT = "FlushOpt"     # 選擇性回寫


@dataclass
class CacheLine:
    """快取行"""
    tag: int = 0
    state: CacheState = CacheState.INVALID
    data: int = 0


@dataclass
class BusEvent:
    """匯流排事件記錄"""
    cycle: int
    source_cpu: int
    transaction: BusTransaction
    address: int
    description: str


class Cache:
    """處理器快取"""

    def __init__(self, cpu_id: int, num_lines: int = 8):
        self.cpu_id = cpu_id
        self.num_lines = num_lines
        self.lines: Dict[int, CacheLine] = {}

    def get_state(self, address: int) -> CacheState:
        """取得指定位址的狀態"""
        if address in self.lines:
            return self.lines[address].state
        return CacheState.INVALID

    def set_state(self, address: int, state: CacheState, data: int = 0):
        """設定狀態"""
        if address not in self.lines:
            self.lines[address] = CacheLine(tag=address)
        self.lines[address].state = state
        if data != 0:
            self.lines[address].data = data

    def invalidate(self, address: int):
        """使快取行失效"""
        if address in self.lines:
            self.lines[address].state = CacheState.INVALID

    def get_data(self, address: int) -> int:
        """取得資料"""
        if address in self.lines:
            return self.lines[address].data
        return 0

    def set_data(self, address: int, data: int):
        """設定資料"""
        if address in self.lines:
            self.lines[address].data = data


class MESISimulator:
    """
    MESI 協定模擬器
    MESI Protocol Simulator
    """

    def __init__(self, num_cpus: int = 4):
        self.num_cpus = num_cpus
        self.caches = [Cache(i) for i in range(num_cpus)]
        self.memory: Dict[int, int] = {}  # 主記憶體

        self.cycle = 0
        self.bus_events: List[BusEvent] = []

        # 統計
        self.stats = {
            'reads': 0,
            'writes': 0,
            'hits': 0,
            'misses': 0,
            'bus_transactions': 0,
            'invalidations': 0,
            'writebacks': 0,
        }

    def _log_bus_event(self, cpu_id: int, trans: BusTransaction,
                       address: int, desc: str):
        """記錄匯流排事件"""
        self.bus_events.append(BusEvent(
            cycle=self.cycle,
            source_cpu=cpu_id,
            transaction=trans,
            address=address,
            description=desc
        ))
        self.stats['bus_transactions'] += 1

    def _snoop_response(self, requesting_cpu: int, address: int) -> Tuple[bool, Optional[int]]:
        """
        Snoop：檢查其他 cache 是否有資料

        Returns:
            (shared: bool, data: Optional[int])
        """
        shared = False
        data = None

        for i, cache in enumerate(self.caches):
            if i == requesting_cpu:
                continue

            state = cache.get_state(address)

            if state == CacheState.MODIFIED:
                # 有 cache 持有修改過的資料
                data = cache.get_data(address)
                shared = True
                # 需要 writeback
                self.memory[address] = data
                self.stats['writebacks'] += 1
                cache.set_state(address, CacheState.SHARED, data)

            elif state == CacheState.EXCLUSIVE:
                # 有 cache 獨佔
                shared = True
                cache.set_state(address, CacheState.SHARED)

            elif state == CacheState.SHARED:
                shared = True

        return shared, data

    def _invalidate_others(self, requesting_cpu: int, address: int):
        """使其他 cache 的副本失效"""
        for i, cache in enumerate(self.caches):
            if i == requesting_cpu:
                continue

            state = cache.get_state(address)

            if state != CacheState.INVALID:
                if state == CacheState.MODIFIED:
                    # 需要先 writeback
                    self.memory[address] = cache.get_data(address)
                    self.stats['writebacks'] += 1

                cache.invalidate(address)
                self.stats['invalidations'] += 1

    def read(self, cpu_id: int, address: int) -> int:
        """
        處理器讀取操作

        狀態轉換：
        - Invalid -> Shared/Exclusive (BusRd)
        - Shared -> Shared (Hit)
        - Exclusive -> Exclusive (Hit)
        - Modified -> Modified (Hit)
        """
        self.cycle += 1
        self.stats['reads'] += 1
        cache = self.caches[cpu_id]
        current_state = cache.get_state(address)

        print(f"\nCycle {self.cycle}: CPU {cpu_id} Read Address {address:#x}")
        print(f"  Current state: {current_state.value}")

        if current_state == CacheState.INVALID:
            # Cache Miss - 需要從匯流排取得
            self.stats['misses'] += 1
            self._log_bus_event(cpu_id, BusTransaction.BUS_RD, address,
                               "Read miss, requesting data")

            shared, data = self._snoop_response(cpu_id, address)

            if data is None:
                # 從記憶體取得
                data = self.memory.get(address, 0)

            if shared:
                # 其他 cache 有副本 -> Shared
                cache.set_state(address, CacheState.SHARED, data)
                print(f"  Transition: I -> S (other caches have copy)")
            else:
                # 沒有其他副本 -> Exclusive
                cache.set_state(address, CacheState.EXCLUSIVE, data)
                print(f"  Transition: I -> E (exclusive copy)")

        else:
            # Cache Hit
            self.stats['hits'] += 1
            data = cache.get_data(address)
            print(f"  Cache Hit! State remains: {current_state.value}")

        print(f"  Data: {data}")
        return data

    def write(self, cpu_id: int, address: int, data: int):
        """
        處理器寫入操作

        狀態轉換：
        - Invalid -> Modified (BusRdX, invalidate others)
        - Shared -> Modified (BusUpgr, invalidate others)
        - Exclusive -> Modified (no bus transaction)
        - Modified -> Modified (Hit)
        """
        self.cycle += 1
        self.stats['writes'] += 1
        cache = self.caches[cpu_id]
        current_state = cache.get_state(address)

        print(f"\nCycle {self.cycle}: CPU {cpu_id} Write Address {address:#x} = {data}")
        print(f"  Current state: {current_state.value}")

        if current_state == CacheState.INVALID:
            # Write miss
            self.stats['misses'] += 1
            self._log_bus_event(cpu_id, BusTransaction.BUS_RD_X, address,
                               "Write miss, requesting exclusive ownership")

            # 使其他 cache 失效
            self._invalidate_others(cpu_id, address)

            cache.set_state(address, CacheState.MODIFIED, data)
            print(f"  Transition: I -> M (got exclusive ownership)")

        elif current_state == CacheState.SHARED:
            # 需要取得獨佔權
            self._log_bus_event(cpu_id, BusTransaction.BUS_UPGR, address,
                               "Upgrade from Shared to Modified")

            self._invalidate_others(cpu_id, address)
            cache.set_state(address, CacheState.MODIFIED, data)
            print(f"  Transition: S -> M (invalidated other copies)")

        elif current_state == CacheState.EXCLUSIVE:
            # 已經獨佔，可以直接寫入
            self.stats['hits'] += 1
            cache.set_state(address, CacheState.MODIFIED, data)
            print(f"  Transition: E -> M (silent upgrade, no bus transaction)")

        elif current_state == CacheState.MODIFIED:
            # 已經是 Modified，直接寫入
            self.stats['hits'] += 1
            cache.set_data(address, data)
            print(f"  State remains: M (hit)")

        print(f"  Written data: {data}")

    def print_state(self):
        """印出所有快取狀態"""
        print("\n" + "=" * 60)
        print("快取狀態 (Cache State)")
        print("=" * 60)

        # 收集所有位址
        all_addresses = set()
        for cache in self.caches:
            all_addresses.update(cache.lines.keys())

        if not all_addresses:
            print("(empty)")
            return

        # 印出表頭
        header = f"{'Address':<12}"
        for i in range(self.num_cpus):
            header += f"{'CPU'+str(i):<10}"
        header += "Memory"
        print(header)
        print("-" * (12 + 10 * self.num_cpus + 10))

        # 印出每個位址的狀態
        for addr in sorted(all_addresses):
            row = f"{addr:#010x}  "
            for cache in self.caches:
                state = cache.get_state(addr)
                data = cache.get_data(addr) if state != CacheState.INVALID else "-"
                row += f"{state.value}({data})".ljust(10)
            mem_data = self.memory.get(addr, 0)
            row += f"{mem_data}"
            print(row)

    def print_statistics(self):
        """印出統計資訊"""
        print("\n" + "=" * 60)
        print("統計資訊 (Statistics)")
        print("=" * 60)
        print(f"總讀取次數:     {self.stats['reads']}")
        print(f"總寫入次數:     {self.stats['writes']}")
        print(f"Cache Hits:     {self.stats['hits']}")
        print(f"Cache Misses:   {self.stats['misses']}")
        print(f"匯流排交易:     {self.stats['bus_transactions']}")
        print(f"Invalidations: {self.stats['invalidations']}")
        print(f"Writebacks:    {self.stats['writebacks']}")

        total = self.stats['hits'] + self.stats['misses']
        if total > 0:
            hit_rate = self.stats['hits'] / total
            print(f"Hit Rate:      {hit_rate:.2%}")


def demo_basic_mesi():
    """基本 MESI 協定示範"""
    print("=" * 60)
    print("示範 1：基本 MESI 協定運作")
    print("=" * 60)

    sim = MESISimulator(num_cpus=2)

    # CPU 0 讀取位址 0x100（第一個存取，變成 Exclusive）
    sim.read(0, 0x100)

    # CPU 1 讀取同一位址（變成 Shared）
    sim.read(1, 0x100)

    # CPU 0 寫入（從 Shared 升級到 Modified，使 CPU 1 失效）
    sim.write(0, 0x100, 42)

    # CPU 1 讀取（Miss，CPU 0 要 writeback）
    sim.read(1, 0x100)

    sim.print_state()
    sim.print_statistics()


def demo_write_invalidate():
    """展示寫入使其他快取失效"""
    print("\n" + "=" * 60)
    print("示範 2：Write Invalidate")
    print("=" * 60)

    sim = MESISimulator(num_cpus=4)

    # 所有 CPU 讀取同一位址（都變成 Shared）
    for cpu in range(4):
        sim.read(cpu, 0x200)

    sim.print_state()

    # CPU 2 寫入（使其他所有快取失效）
    sim.write(2, 0x200, 100)

    sim.print_state()
    sim.print_statistics()


def demo_false_sharing():
    """展示 False Sharing 問題"""
    print("\n" + "=" * 60)
    print("示範 3：False Sharing 問題")
    print("=" * 60)

    sim = MESISimulator(num_cpus=2)

    print("\nFalse Sharing: 兩個 CPU 存取同一 cache line 的不同資料")
    print("模擬：兩個變數在同一 cache line（位址 0x300）")
    print()

    # 模擬交替存取（在實際系統中，這兩個位址可能在同一 cache line）
    address = 0x300

    for i in range(5):
        sim.write(0, address, i * 2)      # CPU 0 寫入
        sim.write(1, address, i * 2 + 1)  # CPU 1 寫入（使 CPU 0 失效）

    sim.print_statistics()
    print(f"\n注意：只有 {10} 次寫入，但產生了 {sim.stats['invalidations']} 次 invalidation")
    print("這就是 False Sharing 的效能問題！")


def demo_state_transitions():
    """展示完整的狀態轉換"""
    print("\n" + "=" * 60)
    print("示範 4：MESI 狀態轉換")
    print("=" * 60)

    print("""
MESI 狀態轉換圖:

           ┌──────────────────────────────────────────────┐
           │                                              │
           │    ┌─────────────────────────────────────┐   │
           │    │          BusRdX / BusUpgr           │   │
           │    ▼                                     │   │
     ┌───────────┐                             ┌───────────┐
     │           │         PrRd / --           │           │
     │  Modified │◄────────────────────────────│  Shared   │
     │    (M)    │                             │    (S)    │
     │           │───────────────────────────►│           │
     └───────────┘    BusRd / Flush            └───────────┘
           │                                         ▲
           │ BusRd/Flush                             │
           │ BusRdX/Flush                            │ BusRd
           ▼                                         │ (other cache has)
     ┌───────────┐                             ┌───────────┐
     │           │         PrRd / BusRd        │           │
     │  Exclusive│◄────────────────────────────│  Invalid  │
     │    (E)    │    (no other cache has)     │    (I)    │
     │           │────────────────────────────►│           │
     └───────────┘       BusRd / --            └───────────┘
           │                                         ▲
           │ PrWr / --                               │
           ▼                                         │
     ┌───────────┐                                   │
     │  Modified │───────────────────────────────────┘
     │    (M)    │       BusRdX / Flush
     └───────────┘

圖例:
  PrRd: 處理器讀取
  PrWr: 處理器寫入
  BusRd: 匯流排讀取請求
  BusRdX: 匯流排獨佔讀取請求
  BusUpgr: 匯流排升級請求
  Flush: 資料回寫
""")


def main():
    """主程式"""
    print("=" * 60)
    print("    MESI 快取一致性協定模擬器")
    print("    MESI Cache Coherence Protocol Simulator")
    print("=" * 60)

    demo_state_transitions()
    demo_basic_mesi()
    demo_write_invalidate()
    demo_false_sharing()

    print("\n" + "=" * 60)
    print("模擬完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
