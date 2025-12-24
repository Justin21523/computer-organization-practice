#!/usr/bin/env python3
"""
Set-Associative Cache 模擬器
Set-Associative Cache Simulator

本程式實作多種關聯度的 Cache：
- Direct-Mapped (1-way)
- N-way Set-Associative
- Fully-Associative

包含多種替換策略：
- LRU (Least Recently Used)
- FIFO (First In First Out)
- Random

This program implements caches with different associativity levels
and replacement policies.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from enum import Enum
import random
from collections import OrderedDict


class ReplacementPolicy(Enum):
    """替換策略 (Replacement Policy)"""
    LRU = "LRU"
    FIFO = "FIFO"
    RANDOM = "Random"


@dataclass
class CacheLine:
    """Cache Line 結構 (Cache Line Structure)"""
    valid: bool = False
    tag: int = 0
    data: int = 0
    dirty: bool = False


@dataclass
class CacheStatistics:
    """Cache 統計 (Cache Statistics)"""
    accesses: int = 0
    hits: int = 0
    misses: int = 0
    compulsory_misses: int = 0
    capacity_misses: int = 0
    conflict_misses: int = 0
    writebacks: int = 0

    @property
    def hit_rate(self) -> float:
        if self.accesses == 0:
            return 0.0
        return self.hits / self.accesses

    @property
    def miss_rate(self) -> float:
        return 1.0 - self.hit_rate


class SetAssociativeCache:
    """
    N-way Set-Associative Cache 模擬器
    N-way Set-Associative Cache Simulator
    """

    def __init__(self, cache_size: int, block_size: int, associativity: int,
                 replacement_policy: ReplacementPolicy = ReplacementPolicy.LRU,
                 address_bits: int = 32):
        """
        初始化 Cache

        Args:
            cache_size: Cache 總大小（bytes）
            block_size: Block 大小（bytes）
            associativity: 關聯度（ways）
            replacement_policy: 替換策略
            address_bits: 位址位元數
        """
        self.cache_size = cache_size
        self.block_size = block_size
        self.associativity = associativity
        self.replacement_policy = replacement_policy
        self.address_bits = address_bits

        # 計算參數 (Calculate parameters)
        self.num_blocks = cache_size // block_size
        self.num_sets = self.num_blocks // associativity

        # 位元數計算 (Bit calculations)
        self.offset_bits = self._log2(block_size)
        self.index_bits = self._log2(self.num_sets)
        self.tag_bits = address_bits - self.offset_bits - self.index_bits

        # 建立 Cache 結構
        # cache[set_index][way] = CacheLine
        self.cache: List[List[CacheLine]] = [
            [CacheLine() for _ in range(associativity)]
            for _ in range(self.num_sets)
        ]

        # LRU 追蹤：每個 set 的存取順序
        # 使用 OrderedDict 追蹤最近使用順序
        self.lru_order: List[OrderedDict] = [
            OrderedDict() for _ in range(self.num_sets)
        ]

        # FIFO 追蹤
        self.fifo_order: List[List[int]] = [
            [] for _ in range(self.num_sets)
        ]

        # 統計
        self.stats = CacheStatistics()

        # 追蹤所有存取過的位址（用於 3C 分類）
        self.accessed_blocks: set = set()

        # 存取歷史
        self.access_log: List[Dict] = []

    @staticmethod
    def _log2(n: int) -> int:
        """計算 log2"""
        if n <= 0:
            return 0
        result = 0
        while (1 << result) < n:
            result += 1
        return result

    def _parse_address(self, address: int) -> Tuple[int, int, int]:
        """
        解析位址
        Parse address into tag, index, offset

        |<---- tag ---->|<-- index -->|<- offset ->|
        """
        offset = address & ((1 << self.offset_bits) - 1)
        index = (address >> self.offset_bits) & ((1 << self.index_bits) - 1)
        tag = address >> (self.offset_bits + self.index_bits)

        return tag, index, offset

    def _find_line(self, set_index: int, tag: int) -> Optional[int]:
        """
        在 set 中尋找 tag
        Find tag in set, return way index or None
        """
        for way in range(self.associativity):
            line = self.cache[set_index][way]
            if line.valid and line.tag == tag:
                return way
        return None

    def _find_victim(self, set_index: int) -> int:
        """
        選擇要驅逐的 line
        Select victim line for eviction
        """
        # 先找無效的 line
        for way in range(self.associativity):
            if not self.cache[set_index][way].valid:
                return way

        # 根據替換策略選擇
        if self.replacement_policy == ReplacementPolicy.LRU:
            # 取得最久未使用的
            if self.lru_order[set_index]:
                oldest_tag = next(iter(self.lru_order[set_index]))
                for way in range(self.associativity):
                    if self.cache[set_index][way].tag == oldest_tag:
                        return way

        elif self.replacement_policy == ReplacementPolicy.FIFO:
            if self.fifo_order[set_index]:
                oldest_tag = self.fifo_order[set_index][0]
                for way in range(self.associativity):
                    if self.cache[set_index][way].tag == oldest_tag:
                        return way

        elif self.replacement_policy == ReplacementPolicy.RANDOM:
            return random.randint(0, self.associativity - 1)

        return 0

    def _update_replacement_info(self, set_index: int, tag: int, is_new: bool):
        """更新替換資訊 (Update replacement information)"""
        if self.replacement_policy == ReplacementPolicy.LRU:
            # 移到最近使用
            if tag in self.lru_order[set_index]:
                self.lru_order[set_index].move_to_end(tag)
            else:
                self.lru_order[set_index][tag] = True

        elif self.replacement_policy == ReplacementPolicy.FIFO:
            if is_new:
                self.fifo_order[set_index].append(tag)

    def _remove_replacement_info(self, set_index: int, tag: int):
        """移除替換資訊 (Remove replacement information)"""
        if self.replacement_policy == ReplacementPolicy.LRU:
            if tag in self.lru_order[set_index]:
                del self.lru_order[set_index][tag]

        elif self.replacement_policy == ReplacementPolicy.FIFO:
            if tag in self.fifo_order[set_index]:
                self.fifo_order[set_index].remove(tag)

    def _classify_miss(self, block_address: int, set_index: int) -> str:
        """
        分類 Miss 類型 (3C Model)
        Classify miss type using 3C model
        """
        # Compulsory Miss：第一次存取該 block
        if block_address not in self.accessed_blocks:
            return "compulsory"

        # 檢查是否因為 set 滿了
        set_full = all(line.valid for line in self.cache[set_index])

        if set_full:
            # Conflict Miss：set 滿了，但 cache 整體可能還有空間
            # Capacity Miss：整個 cache 都滿了
            total_valid = sum(
                1 for s in self.cache for line in s if line.valid
            )
            if total_valid < self.num_blocks:
                return "conflict"
            else:
                return "capacity"

        return "conflict"  # 其他情況視為 conflict

    def access(self, address: int, is_write: bool = False) -> bool:
        """
        存取 Cache

        Args:
            address: 記憶體位址
            is_write: 是否為寫入操作

        Returns:
            True if hit, False if miss
        """
        tag, set_index, offset = self._parse_address(address)
        block_address = address >> self.offset_bits

        self.stats.accesses += 1

        log_entry = {
            'address': address,
            'tag': tag,
            'index': set_index,
            'offset': offset,
            'is_write': is_write,
            'hit': False,
            'miss_type': None
        }

        # 檢查是否 Hit
        way = self._find_line(set_index, tag)

        if way is not None:
            # Hit
            self.stats.hits += 1
            log_entry['hit'] = True

            if is_write:
                self.cache[set_index][way].dirty = True

            self._update_replacement_info(set_index, tag, is_new=False)

        else:
            # Miss
            self.stats.misses += 1

            # 分類 miss
            miss_type = self._classify_miss(block_address, set_index)
            log_entry['miss_type'] = miss_type

            if miss_type == "compulsory":
                self.stats.compulsory_misses += 1
            elif miss_type == "capacity":
                self.stats.capacity_misses += 1
            else:
                self.stats.conflict_misses += 1

            # 選擇 victim
            victim_way = self._find_victim(set_index)
            victim_line = self.cache[set_index][victim_way]

            # 如果 victim 是 dirty，需要 writeback
            if victim_line.valid and victim_line.dirty:
                self.stats.writebacks += 1

            # 移除舊的替換資訊
            if victim_line.valid:
                self._remove_replacement_info(set_index, victim_line.tag)

            # 載入新的 block
            self.cache[set_index][victim_way] = CacheLine(
                valid=True,
                tag=tag,
                data=0,  # 簡化：不實際存資料
                dirty=is_write
            )

            self._update_replacement_info(set_index, tag, is_new=True)
            self.accessed_blocks.add(block_address)

        self.access_log.append(log_entry)
        return log_entry['hit']

    def read(self, address: int) -> bool:
        """讀取操作 (Read operation)"""
        return self.access(address, is_write=False)

    def write(self, address: int) -> bool:
        """寫入操作 (Write operation)"""
        return self.access(address, is_write=True)

    def print_config(self):
        """印出 Cache 配置 (Print cache configuration)"""
        print("\nCache 配置 (Configuration):")
        print("=" * 40)
        print(f"Cache 大小:    {self.cache_size} bytes")
        print(f"Block 大小:    {self.block_size} bytes")
        print(f"關聯度:        {self.associativity}-way")
        print(f"Set 數量:      {self.num_sets}")
        print(f"Block 數量:    {self.num_blocks}")
        print(f"替換策略:      {self.replacement_policy.value}")
        print()
        print("位址格式:")
        print(f"  Tag bits:    {self.tag_bits}")
        print(f"  Index bits:  {self.index_bits}")
        print(f"  Offset bits: {self.offset_bits}")

    def print_statistics(self):
        """印出統計資訊 (Print statistics)"""
        print("\n存取統計 (Access Statistics):")
        print("=" * 40)
        print(f"總存取次數:     {self.stats.accesses}")
        print(f"命中次數:       {self.stats.hits}")
        print(f"未命中次數:     {self.stats.misses}")
        print(f"命中率:         {self.stats.hit_rate:.2%}")
        print(f"未命中率:       {self.stats.miss_rate:.2%}")
        print()
        print("3C 分類 (3C Classification):")
        print(f"  Compulsory:  {self.stats.compulsory_misses}")
        print(f"  Capacity:    {self.stats.capacity_misses}")
        print(f"  Conflict:    {self.stats.conflict_misses}")
        print()
        print(f"Writebacks:    {self.stats.writebacks}")

    def print_cache_state(self):
        """印出 Cache 狀態 (Print cache state)"""
        print("\nCache 狀態 (Cache State):")
        print("=" * 50)

        for set_idx in range(min(self.num_sets, 8)):  # 最多顯示 8 個 set
            print(f"Set {set_idx}:")
            for way in range(self.associativity):
                line = self.cache[set_idx][way]
                if line.valid:
                    dirty_str = " (D)" if line.dirty else ""
                    print(f"  Way {way}: Tag={line.tag:#x}{dirty_str}")
                else:
                    print(f"  Way {way}: [Invalid]")

        if self.num_sets > 8:
            print(f"  ... ({self.num_sets - 8} more sets)")


def demo_direct_mapped():
    """示範 Direct-Mapped Cache"""
    print("\n" + "=" * 60)
    print("示範 1：Direct-Mapped Cache")
    print("=" * 60)

    # 256 bytes, 64-byte blocks, direct-mapped
    cache = SetAssociativeCache(
        cache_size=256,
        block_size=64,
        associativity=1,
        replacement_policy=ReplacementPolicy.LRU,
        address_bits=16
    )

    cache.print_config()

    # 存取序列
    addresses = [0x0000, 0x0040, 0x0080, 0x00C0,  # 不同的 blocks
                 0x0000, 0x0100, 0x0000]  # 0x0100 會與 0x0000 衝突

    print("\n存取序列:")
    print("-" * 50)
    for addr in addresses:
        hit = cache.read(addr)
        tag, index, _ = cache._parse_address(addr)
        result = "Hit" if hit else "Miss"
        print(f"Read {addr:#06x}: Tag={tag:#x}, Index={index}, {result}")

    cache.print_statistics()
    cache.print_cache_state()


def demo_set_associative():
    """示範 Set-Associative Cache"""
    print("\n" + "=" * 60)
    print("示範 2：2-way Set-Associative Cache")
    print("=" * 60)

    cache = SetAssociativeCache(
        cache_size=256,
        block_size=64,
        associativity=2,
        replacement_policy=ReplacementPolicy.LRU,
        address_bits=16
    )

    cache.print_config()

    # 相同的存取序列
    addresses = [0x0000, 0x0040, 0x0080, 0x00C0,
                 0x0000, 0x0100, 0x0000]

    print("\n存取序列:")
    print("-" * 50)
    for addr in addresses:
        hit = cache.read(addr)
        result = "Hit" if hit else "Miss"
        print(f"Read {addr:#06x}: {result}")

    cache.print_statistics()
    print("\n注意：2-way 可以同時容納 0x0000 和 0x0100，減少 Conflict Miss")


def demo_lru_replacement():
    """示範 LRU 替換策略"""
    print("\n" + "=" * 60)
    print("示範 3：LRU 替換策略")
    print("=" * 60)

    # 小 cache，容易觀察
    cache = SetAssociativeCache(
        cache_size=128,
        block_size=32,
        associativity=2,
        replacement_policy=ReplacementPolicy.LRU,
        address_bits=16
    )

    cache.print_config()

    # 設計存取序列展示 LRU
    # A, B, C 映射到同一個 set，但只有 2 ways
    addresses = [
        (0x0000, "A"),  # Miss, load A
        (0x0080, "B"),  # Miss, load B (same set)
        (0x0000, "A"),  # Hit on A (A becomes most recent)
        (0x0100, "C"),  # Miss, evict B (LRU), load C
        (0x0080, "B"),  # Miss, evict A, load B
    ]

    print("\n存取序列（展示 LRU）:")
    print("-" * 50)
    for addr, name in addresses:
        hit = cache.read(addr)
        result = "Hit" if hit else "Miss"
        print(f"Read {name} ({addr:#06x}): {result}")

    cache.print_cache_state()


def demo_array_access_patterns():
    """示範陣列存取模式"""
    print("\n" + "=" * 60)
    print("示範 4：陣列存取模式")
    print("=" * 60)

    cache = SetAssociativeCache(
        cache_size=256,
        block_size=32,  # 8 個 int
        associativity=4,
        replacement_policy=ReplacementPolicy.LRU,
        address_bits=32
    )

    cache.print_config()

    # 模擬陣列存取
    # 假設 int array[64]，base address = 0x1000
    base = 0x1000
    int_size = 4

    print("\n順序存取 (Row-major):")
    print("-" * 40)
    for i in range(32):  # 存取前 32 個元素
        addr = base + i * int_size
        cache.read(addr)

    print(f"Hit rate: {cache.stats.hit_rate:.2%}")

    # 重置並嘗試 stride 存取
    cache2 = SetAssociativeCache(
        cache_size=256,
        block_size=32,
        associativity=4,
        replacement_policy=ReplacementPolicy.LRU,
        address_bits=32
    )

    print("\nStride 存取 (stride=8):")
    print("-" * 40)
    for i in range(32):
        addr = base + (i * 8) * int_size  # stride = 8
        cache2.read(addr)

    print(f"Hit rate: {cache2.stats.hit_rate:.2%}")
    print("\n結論：Stride 存取破壞 spatial locality，導致更多 miss")


def compare_associativity():
    """比較不同關聯度"""
    print("\n" + "=" * 60)
    print("示範 5：關聯度比較")
    print("=" * 60)

    # 生成隨機存取模式
    random.seed(42)
    addresses = [random.randint(0, 1023) << 2 for _ in range(1000)]

    results = []

    for assoc in [1, 2, 4, 8]:
        cache = SetAssociativeCache(
            cache_size=256,
            block_size=32,
            associativity=assoc,
            replacement_policy=ReplacementPolicy.LRU,
            address_bits=16
        )

        for addr in addresses:
            cache.read(addr)

        results.append((assoc, cache.stats.hit_rate, cache.stats.conflict_misses))

    print("\n關聯度 vs 效能:")
    print("-" * 50)
    print(f"{'關聯度':<10}{'Hit Rate':<15}{'Conflict Misses'}")
    print("-" * 50)

    for assoc, hit_rate, conflicts in results:
        name = "Direct" if assoc == 1 else f"{assoc}-way"
        print(f"{name:<10}{hit_rate:.2%}{'':>7}{conflicts}")


def main():
    """主程式"""
    print("=" * 60)
    print("    Set-Associative Cache 模擬器")
    print("    Set-Associative Cache Simulator")
    print("=" * 60)

    demo_direct_mapped()
    demo_set_associative()
    demo_lru_replacement()
    demo_array_access_patterns()
    compare_associativity()

    print("\n" + "=" * 60)
    print("模擬完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
