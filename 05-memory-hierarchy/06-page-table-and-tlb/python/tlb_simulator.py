#!/usr/bin/env python3
"""
TLB 與 Page Table 模擬器
TLB and Page Table Simulator

本程式模擬虛擬記憶體系統：
- 多層 Page Table
- TLB (Translation Lookaside Buffer)
- 位址轉換流程
- Page Fault 處理

This program simulates virtual memory system components.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from enum import Enum
import random


@dataclass
class PageTableEntry:
    """Page Table Entry 結構"""
    valid: bool = False           # 是否在實體記憶體中
    ppn: int = 0                  # Physical Page Number
    dirty: bool = False           # 是否被修改過
    accessed: bool = False        # 是否被存取過
    read: bool = True             # 讀取權限
    write: bool = True            # 寫入權限
    execute: bool = False         # 執行權限
    disk_location: int = 0        # 在磁碟的位置（若不在記憶體）


@dataclass
class TLBEntry:
    """TLB Entry 結構"""
    valid: bool = False
    vpn: int = 0                  # Virtual Page Number
    ppn: int = 0                  # Physical Page Number
    asid: int = 0                 # Address Space ID
    dirty: bool = False


@dataclass
class MemoryAccessResult:
    """記憶體存取結果"""
    success: bool
    physical_address: int = 0
    tlb_hit: bool = False
    page_table_hit: bool = False
    page_fault: bool = False
    cycles: int = 0


class TLBSimulator:
    """
    TLB 模擬器
    TLB Simulator

    實作 Fully-Associative TLB with LRU replacement
    """

    def __init__(self, num_entries: int = 64, asid_bits: int = 8):
        """
        初始化 TLB

        Args:
            num_entries: TLB 容量
            asid_bits: ASID 位元數
        """
        self.num_entries = num_entries
        self.asid_bits = asid_bits

        # TLB entries
        self.entries: List[TLBEntry] = [TLBEntry() for _ in range(num_entries)]

        # LRU 追蹤（數值越大越近期）
        self.lru_counter: List[int] = [0] * num_entries
        self.global_counter: int = 0

        # 當前 ASID
        self.current_asid: int = 0

        # 統計
        self.hits: int = 0
        self.misses: int = 0

    def lookup(self, vpn: int) -> Optional[int]:
        """
        查詢 TLB

        Args:
            vpn: Virtual Page Number

        Returns:
            PPN if hit, None if miss
        """
        for i, entry in enumerate(self.entries):
            if (entry.valid and
                entry.vpn == vpn and
                entry.asid == self.current_asid):
                # Hit
                self.hits += 1
                self._update_lru(i)
                return entry.ppn

        # Miss
        self.misses += 1
        return None

    def insert(self, vpn: int, ppn: int, dirty: bool = False):
        """
        插入 TLB entry

        Args:
            vpn: Virtual Page Number
            ppn: Physical Page Number
            dirty: Dirty bit
        """
        # 先檢查是否已存在
        for i, entry in enumerate(self.entries):
            if (entry.valid and
                entry.vpn == vpn and
                entry.asid == self.current_asid):
                # 更新現有 entry
                entry.ppn = ppn
                entry.dirty = dirty
                self._update_lru(i)
                return

        # 找空位或 LRU victim
        victim_idx = self._find_victim()

        self.entries[victim_idx] = TLBEntry(
            valid=True,
            vpn=vpn,
            ppn=ppn,
            asid=self.current_asid,
            dirty=dirty
        )
        self._update_lru(victim_idx)

    def invalidate(self, vpn: int):
        """使特定 VPN 的 entry 失效"""
        for entry in self.entries:
            if entry.valid and entry.vpn == vpn and entry.asid == self.current_asid:
                entry.valid = False

    def flush(self):
        """清空整個 TLB"""
        for entry in self.entries:
            entry.valid = False

    def flush_asid(self, asid: int):
        """清空特定 ASID 的 entries"""
        for entry in self.entries:
            if entry.asid == asid:
                entry.valid = False

    def set_asid(self, asid: int):
        """設定當前 ASID（Context Switch）"""
        self.current_asid = asid

    def _update_lru(self, index: int):
        """更新 LRU 計數器"""
        self.global_counter += 1
        self.lru_counter[index] = self.global_counter

    def _find_victim(self) -> int:
        """找出 LRU victim"""
        # 先找無效的 entry
        for i, entry in enumerate(self.entries):
            if not entry.valid:
                return i

        # 找 LRU（計數器最小的）
        min_counter = min(self.lru_counter)
        return self.lru_counter.index(min_counter)

    @property
    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return self.hits / total if total > 0 else 0.0

    def print_state(self):
        """印出 TLB 狀態"""
        print("\nTLB 狀態:")
        print("-" * 50)
        print(f"{'Index':<6}{'Valid':<6}{'VPN':<10}{'PPN':<10}{'ASID':<6}{'Dirty'}")
        print("-" * 50)

        for i, entry in enumerate(self.entries):
            if entry.valid:
                print(f"{i:<6}{'Y':<6}{entry.vpn:#08x}  {entry.ppn:#08x}  "
                      f"{entry.asid:<6}{'Y' if entry.dirty else 'N'}")

        print(f"\nHits: {self.hits}, Misses: {self.misses}, "
              f"Hit Rate: {self.hit_rate:.2%}")


class PageTable:
    """
    Page Table 模擬器（支援多層）
    Multi-level Page Table Simulator
    """

    def __init__(self, virtual_bits: int = 32, physical_bits: int = 32,
                 page_size: int = 4096, levels: int = 2):
        """
        初始化 Page Table

        Args:
            virtual_bits: 虛擬位址位元數
            physical_bits: 實體位址位元數
            page_size: Page 大小（bytes）
            levels: Page Table 層數
        """
        self.virtual_bits = virtual_bits
        self.physical_bits = physical_bits
        self.page_size = page_size
        self.levels = levels

        # 計算位元數
        self.offset_bits = self._log2(page_size)
        self.vpn_bits = virtual_bits - self.offset_bits
        self.ppn_bits = physical_bits - self.offset_bits

        # 每層的 index 位元數
        self.bits_per_level = self.vpn_bits // levels

        # Page Table：使用 dict 模擬（實際上是稀疏的）
        # key: VPN, value: PageTableEntry
        self.entries: Dict[int, PageTableEntry] = {}

        # 實體記憶體使用追蹤
        self.next_free_ppn: int = 0
        self.used_ppns: set = set()

        # 統計
        self.page_faults: int = 0
        self.accesses: int = 0

    @staticmethod
    def _log2(n: int) -> int:
        result = 0
        while (1 << result) < n:
            result += 1
        return result

    def translate(self, virtual_address: int, write: bool = False) -> Optional[int]:
        """
        位址轉換

        Args:
            virtual_address: 虛擬位址
            write: 是否為寫入操作

        Returns:
            實體位址，若 Page Fault 則返回 None
        """
        self.accesses += 1

        # 拆解位址
        offset = virtual_address & ((1 << self.offset_bits) - 1)
        vpn = virtual_address >> self.offset_bits

        # 查詢 Page Table
        if vpn in self.entries:
            entry = self.entries[vpn]

            if entry.valid:
                # 更新存取位
                entry.accessed = True
                if write:
                    entry.dirty = True

                # 組合實體位址
                physical_address = (entry.ppn << self.offset_bits) | offset
                return physical_address

        # Page Fault
        self.page_faults += 1
        return None

    def allocate_page(self, vpn: int) -> int:
        """
        配置新的 page（處理 Page Fault）

        Returns:
            分配的 PPN
        """
        ppn = self._get_free_ppn()

        self.entries[vpn] = PageTableEntry(
            valid=True,
            ppn=ppn,
            dirty=False,
            accessed=True
        )

        return ppn

    def _get_free_ppn(self) -> int:
        """取得空閒的 PPN"""
        ppn = self.next_free_ppn
        self.next_free_ppn += 1
        self.used_ppns.add(ppn)
        return ppn

    def evict_page(self, vpn: int) -> Optional[PageTableEntry]:
        """驅逐 page"""
        if vpn in self.entries:
            entry = self.entries[vpn]
            entry.valid = False
            if entry.ppn in self.used_ppns:
                self.used_ppns.remove(entry.ppn)
            return entry
        return None

    def print_page_table(self, max_entries: int = 20):
        """印出 Page Table"""
        print("\nPage Table:")
        print("-" * 60)
        print(f"{'VPN':<12}{'PPN':<12}{'Valid':<8}{'Dirty':<8}{'Accessed'}")
        print("-" * 60)

        count = 0
        for vpn, entry in sorted(self.entries.items()):
            if count >= max_entries:
                print(f"... (還有 {len(self.entries) - max_entries} 個 entries)")
                break

            print(f"{vpn:#010x}  {entry.ppn:#010x}  "
                  f"{'Y' if entry.valid else 'N':<8}"
                  f"{'Y' if entry.dirty else 'N':<8}"
                  f"{'Y' if entry.accessed else 'N'}")
            count += 1

        print(f"\n總 entries: {len(self.entries)}, "
              f"Page Faults: {self.page_faults}")


class VirtualMemorySystem:
    """
    完整虛擬記憶體系統
    Complete Virtual Memory System

    整合 TLB 和 Page Table
    """

    def __init__(self,
                 virtual_bits: int = 32,
                 physical_bits: int = 32,
                 page_size: int = 4096,
                 tlb_entries: int = 64):
        """初始化虛擬記憶體系統"""
        self.page_size = page_size
        self.offset_bits = PageTable._log2(page_size)

        self.tlb = TLBSimulator(num_entries=tlb_entries)
        self.page_table = PageTable(
            virtual_bits=virtual_bits,
            physical_bits=physical_bits,
            page_size=page_size
        )

        # 存取延遲（週期數）
        self.tlb_hit_latency = 1
        self.page_table_latency = 100
        self.page_fault_latency = 1000000  # ~10ms in cycles

        # 統計
        self.total_cycles = 0
        self.access_count = 0

    def access(self, virtual_address: int, write: bool = False) -> MemoryAccessResult:
        """
        存取虛擬位址

        完整流程：
        1. 查詢 TLB
        2. TLB Miss → 查詢 Page Table
        3. Page Fault → 載入 Page
        """
        result = MemoryAccessResult(success=True)
        self.access_count += 1

        vpn = virtual_address >> self.offset_bits
        offset = virtual_address & ((1 << self.offset_bits) - 1)

        # Step 1: 查詢 TLB
        ppn = self.tlb.lookup(vpn)

        if ppn is not None:
            # TLB Hit
            result.tlb_hit = True
            result.page_table_hit = True
            result.cycles = self.tlb_hit_latency
        else:
            # TLB Miss - 查詢 Page Table
            result.cycles = self.page_table_latency

            physical_address = self.page_table.translate(virtual_address, write)

            if physical_address is not None:
                # Page Table Hit
                result.page_table_hit = True
                ppn = physical_address >> self.offset_bits

                # 更新 TLB
                self.tlb.insert(vpn, ppn, dirty=write)
            else:
                # Page Fault
                result.page_fault = True
                result.cycles += self.page_fault_latency

                # 處理 Page Fault：配置新 page
                ppn = self.page_table.allocate_page(vpn)

                # 更新 TLB
                self.tlb.insert(vpn, ppn, dirty=write)

        result.physical_address = (ppn << self.offset_bits) | offset
        self.total_cycles += result.cycles

        return result

    def read(self, virtual_address: int) -> MemoryAccessResult:
        """讀取操作"""
        return self.access(virtual_address, write=False)

    def write(self, virtual_address: int) -> MemoryAccessResult:
        """寫入操作"""
        return self.access(virtual_address, write=True)

    def context_switch(self, new_asid: int):
        """Context Switch"""
        self.tlb.set_asid(new_asid)
        # 使用 ASID 的 TLB 不需要 flush

    def print_statistics(self):
        """印出統計"""
        print("\n虛擬記憶體系統統計:")
        print("=" * 50)
        print(f"總存取次數:     {self.access_count}")
        print(f"TLB Hits:       {self.tlb.hits}")
        print(f"TLB Misses:     {self.tlb.misses}")
        print(f"TLB Hit Rate:   {self.tlb.hit_rate:.2%}")
        print(f"Page Faults:    {self.page_table.page_faults}")
        print(f"總週期數:       {self.total_cycles}")

        if self.access_count > 0:
            avg_cycles = self.total_cycles / self.access_count
            print(f"平均存取週期:   {avg_cycles:.1f}")


def demo_address_translation():
    """示範位址轉換"""
    print("=" * 60)
    print("示範 1：位址轉換流程")
    print("=" * 60)

    vm = VirtualMemorySystem(
        virtual_bits=32,
        physical_bits=32,
        page_size=4096,
        tlb_entries=16
    )

    # 模擬存取
    addresses = [
        0x00001234,  # Page 1
        0x00001500,  # Page 1（同一個 page）
        0x00002000,  # Page 2
        0x00001234,  # Page 1（應該 TLB hit）
        0x00003000,  # Page 3
        0x00004000,  # Page 4
    ]

    print("\n存取序列：")
    print("-" * 70)
    print(f"{'VA':<12}{'PA':<12}{'TLB':<8}{'PT':<8}{'PF':<8}{'Cycles'}")
    print("-" * 70)

    for va in addresses:
        result = vm.read(va)
        tlb = "Hit" if result.tlb_hit else "Miss"
        pt = "Hit" if result.page_table_hit else "Miss"
        pf = "Yes" if result.page_fault else "No"
        print(f"{va:#010x}  {result.physical_address:#010x}  "
              f"{tlb:<8}{pt:<8}{pf:<8}{result.cycles}")

    vm.print_statistics()


def demo_locality():
    """示範局部性對 TLB 的影響"""
    print("\n" + "=" * 60)
    print("示範 2：局部性與 TLB 效能")
    print("=" * 60)

    # 高局部性存取
    vm1 = VirtualMemorySystem(page_size=4096, tlb_entries=16)

    print("\n高局部性存取（連續位址）：")
    for i in range(1000):
        # 存取連續位址，應該有很高的 TLB hit rate
        addr = 0x10000 + (i * 4)  # 每次加 4 bytes
        vm1.read(addr)

    print(f"TLB Hit Rate: {vm1.tlb.hit_rate:.2%}")

    # 低局部性存取
    vm2 = VirtualMemorySystem(page_size=4096, tlb_entries=16)

    print("\n低局部性存取（隨機 pages）：")
    random.seed(42)
    for i in range(1000):
        # 隨機存取不同 pages
        page = random.randint(0, 100)
        addr = page * 4096 + random.randint(0, 4095)
        vm2.read(addr)

    print(f"TLB Hit Rate: {vm2.tlb.hit_rate:.2%}")


def demo_tlb_thrashing():
    """示範 TLB Thrashing"""
    print("\n" + "=" * 60)
    print("示範 3：TLB Thrashing")
    print("=" * 60)

    # 小 TLB
    vm = VirtualMemorySystem(page_size=4096, tlb_entries=4)

    print("\nTLB 大小: 4 entries")
    print("存取 8 個不同的 pages（循環）：")

    # 循環存取 8 個 pages，但 TLB 只有 4 entries
    for round in range(3):
        for page in range(8):
            addr = page * 4096
            vm.read(addr)

    print(f"TLB Hit Rate: {vm.tlb.hit_rate:.2%}")
    print("結論：Working set > TLB size 導致嚴重的 thrashing")


def demo_context_switch():
    """示範 Context Switch"""
    print("\n" + "=" * 60)
    print("示範 4：Context Switch 與 ASID")
    print("=" * 60)

    vm = VirtualMemorySystem(page_size=4096, tlb_entries=16)

    print("\n程序 A (ASID=0) 存取：")
    vm.tlb.set_asid(0)
    for i in range(5):
        vm.read(0x10000 + i * 4096)

    print(f"TLB entries after Process A: {sum(1 for e in vm.tlb.entries if e.valid)}")

    print("\n切換到程序 B (ASID=1)：")
    vm.context_switch(1)
    for i in range(5):
        vm.read(0x10000 + i * 4096)  # 相同 VA，不同程序

    print(f"TLB entries after Process B: {sum(1 for e in vm.tlb.entries if e.valid)}")
    print("使用 ASID，兩個程序的 TLB entries 可以共存")

    vm.tlb.print_state()


def main():
    """主程式"""
    print("=" * 60)
    print("    TLB 與 Page Table 模擬器")
    print("    TLB and Page Table Simulator")
    print("=" * 60)

    demo_address_translation()
    demo_locality()
    demo_tlb_thrashing()
    demo_context_switch()

    print("\n" + "=" * 60)
    print("模擬完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
