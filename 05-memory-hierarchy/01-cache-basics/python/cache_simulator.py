#!/usr/bin/env python3
"""
直接映射快取模擬器 (Direct-Mapped Cache Simulator)

本程式模擬直接映射快取的運作，讓學習者理解：
1. 位址如何被拆解為 Tag / Index / Offset
2. 如何判斷 Cache Hit 或 Miss
3. Cache 內部狀態如何變化

用法：
    python cache_simulator.py

或作為模組匯入使用：
    from cache_simulator import DirectMappedCache
"""

import math
from typing import List, Tuple


class DirectMappedCache:
    """
    直接映射快取模擬器
    Direct-Mapped Cache Simulator

    在直接映射快取中，每個記憶體區塊只能放在固定的一個 Cache Line。
    這是最簡單的快取映射方式，但可能造成較多的 Conflict Miss。
    (In direct-mapped cache, each memory block maps to exactly one cache line)
    """

    def __init__(self, cache_size: int, block_size: int, address_bits: int = 32):
        """
        初始化快取配置
        Initialize cache configuration

        參數說明：
        - cache_size: 快取總大小（Bytes）
        - block_size: 每個區塊的大小（Bytes）
        - address_bits: 位址寬度（預設 32 位元）
        """
        # === 快取參數計算 ===
        # 計算快取的基本參數，這是設計快取時的第一步
        # (Calculate basic cache parameters)

        self.cache_size = cache_size
        self.block_size = block_size
        self.address_bits = address_bits

        # 計算 Cache Lines 數量：快取大小 / 區塊大小
        # (Number of cache lines = cache size / block size)
        self.num_lines = cache_size // block_size

        # === 位元數計算 ===
        # 這是考試常見的計算題！
        # (Bit field calculations - common exam question!)

        # Offset 位元數：用來定位 Block 內的 Byte
        # (Offset bits: locates byte within a block)
        self.offset_bits = int(math.log2(block_size))

        # Index 位元數：用來決定資料放在哪個 Cache Line
        # (Index bits: determines which cache line to use)
        self.index_bits = int(math.log2(self.num_lines))

        # Tag 位元數：用來區分映射到同一 Line 的不同位址
        # (Tag bits: distinguishes addresses mapping to same line)
        self.tag_bits = address_bits - self.index_bits - self.offset_bits

        # === 快取狀態初始化 ===
        # 每個 Cache Line 需要儲存 Tag 和 Valid bit
        # (Each cache line stores Tag and Valid bit)
        self.cache = [{'valid': False, 'tag': None} for _ in range(self.num_lines)]

        # 統計資料
        self.hits = 0
        self.misses = 0
        self.access_history: List[dict] = []

    def _extract_fields(self, address: int) -> Tuple[int, int, int]:
        """
        從記憶體位址中提取 Tag, Index, Offset
        Extract Tag, Index, Offset from memory address

        位址格式：|<--- Tag --->|<-- Index -->|<- Offset ->|
        """
        # === 位址拆解 ===
        # 使用位元運算來提取各個欄位
        # (Use bit operations to extract each field)

        # Offset = 位址的最低 offset_bits 位元
        offset_mask = (1 << self.offset_bits) - 1
        offset = address & offset_mask

        # Index = Offset 上方的 index_bits 位元
        index_mask = (1 << self.index_bits) - 1
        index = (address >> self.offset_bits) & index_mask

        # Tag = 剩餘的高位元
        tag = address >> (self.offset_bits + self.index_bits)

        return tag, index, offset

    def access(self, address: int) -> bool:
        """
        存取指定位址，回傳是否 Hit
        Access specified address, return True if hit
        """
        # === Hit/Miss 判斷 ===
        # 這是快取運作的核心邏輯
        # (Core logic of cache operation)

        tag, index, offset = self._extract_fields(address)
        cache_line = self.cache[index]

        # 判斷條件：Valid bit 為 True 且 Tag 相符
        # (Hit condition: Valid bit is True AND Tag matches)
        is_hit = cache_line['valid'] and cache_line['tag'] == tag

        if is_hit:
            self.hits += 1
        else:
            # === Cache Miss 處理 ===
            # Miss 時需要從主記憶體載入資料，並更新 Cache Line
            # (On miss, load data from main memory and update cache line)
            self.misses += 1
            cache_line['valid'] = True
            cache_line['tag'] = tag

        # 記錄存取歷史
        self.access_history.append({
            'address': address,
            'tag': tag,
            'index': index,
            'offset': offset,
            'hit': is_hit
        })

        return is_hit

    def get_hit_rate(self) -> float:
        """
        計算命中率
        Calculate hit rate
        """
        total = self.hits + self.misses
        if total == 0:
            return 0.0
        return self.hits / total

    def print_config(self):
        """
        印出快取配置資訊
        Print cache configuration
        """
        print("=" * 50)
        print("快取配置 (Cache Configuration)")
        print("=" * 50)
        print(f"快取大小 (Cache Size):     {self.cache_size} Bytes")
        print(f"區塊大小 (Block Size):     {self.block_size} Bytes")
        print(f"Cache Lines 數量:          {self.num_lines}")
        print(f"位址寬度 (Address Width):  {self.address_bits} bits")
        print("-" * 50)
        print(f"Tag 位元數:    {self.tag_bits} bits")
        print(f"Index 位元數:  {self.index_bits} bits")
        print(f"Offset 位元數: {self.offset_bits} bits")
        print("=" * 50)

    def print_access_history(self):
        """
        印出存取歷史
        Print access history
        """
        print("\n存取歷史 (Access History)")
        print("-" * 70)
        print(f"{'位址':>10} | {'Tag':>8} | {'Index':>6} | {'Offset':>6} | {'結果':>6}")
        print("-" * 70)

        for entry in self.access_history:
            result = "Hit" if entry['hit'] else "Miss"
            print(f"{entry['address']:>10} | {entry['tag']:>8} | "
                  f"{entry['index']:>6} | {entry['offset']:>6} | {result:>6}")

        print("-" * 70)
        print(f"總存取次數: {len(self.access_history)}")
        print(f"Hit: {self.hits}, Miss: {self.misses}")
        print(f"命中率 (Hit Rate): {self.get_hit_rate():.2%}")

    def print_cache_state(self):
        """
        印出目前快取狀態
        Print current cache state
        """
        print("\n目前快取狀態 (Current Cache State)")
        print("-" * 40)
        print(f"{'Line':>6} | {'Valid':>6} | {'Tag':>10}")
        print("-" * 40)

        for i, line in enumerate(self.cache):
            valid = "Yes" if line['valid'] else "No"
            tag = str(line['tag']) if line['tag'] is not None else "-"
            print(f"{i:>6} | {valid:>6} | {tag:>10}")

    def reset(self):
        """
        重置快取狀態
        Reset cache state
        """
        self.cache = [{'valid': False, 'tag': None} for _ in range(self.num_lines)]
        self.hits = 0
        self.misses = 0
        self.access_history = []


def demo_basic():
    """
    基本示範：展示快取模擬器的使用
    Basic demo: show how to use the cache simulator
    """
    print("\n" + "=" * 60)
    print("示範 1：基本快取運作")
    print("Demo 1: Basic Cache Operation")
    print("=" * 60)

    # === 建立快取 ===
    # 小型快取方便觀察：256 Bytes, Block Size 64 Bytes
    # (Small cache for easy observation)
    cache = DirectMappedCache(
        cache_size=256,      # 256 Bytes
        block_size=64,       # 64 Bytes per block
        address_bits=16      # 16-bit address for simplicity
    )

    cache.print_config()

    # === 模擬存取序列 ===
    # 這個序列展示了時間局部性和衝突
    # (This sequence demonstrates temporal locality and conflicts)
    addresses = [0, 64, 128, 0, 64, 192, 0, 256, 0]

    print("\n開始存取序列...")
    for addr in addresses:
        cache.access(addr)

    cache.print_access_history()
    cache.print_cache_state()


def demo_conflict_miss():
    """
    示範 Conflict Miss：兩個位址映射到同一 Cache Line
    Demo Conflict Miss: two addresses map to the same cache line
    """
    print("\n" + "=" * 60)
    print("示範 2：Conflict Miss (衝突未命中)")
    print("Demo 2: Conflict Miss")
    print("=" * 60)

    # === Conflict Miss 解說 ===
    # 當兩個位址的 Index 相同但 Tag 不同時，
    # 它們會競爭同一個 Cache Line，造成 Conflict Miss
    # (When two addresses have same Index but different Tags,
    #  they compete for the same cache line)

    cache = DirectMappedCache(
        cache_size=256,      # 4 lines (256/64)
        block_size=64,
        address_bits=16
    )

    # 位址 0 和 256 會映射到同一個 Cache Line (Index = 0)
    # (Address 0 and 256 map to the same cache line)
    addresses = [0, 256, 0, 256, 0, 256]

    print("存取序列：0, 256, 0, 256, 0, 256")
    print("注意：這兩個位址的 Index 相同，會互相取代！")
    print("(Note: These addresses have the same Index, causing conflicts!)")

    for addr in addresses:
        cache.access(addr)

    cache.print_access_history()
    print(f"\n觀察：即使重複存取，每次都是 Miss（除了第一次）")
    print("這就是 Conflict Miss 的典型情況")


def demo_sequential_access():
    """
    示範循序存取的好處：充分利用空間局部性
    Demo sequential access: exploiting spatial locality
    """
    print("\n" + "=" * 60)
    print("示範 3：循序存取 vs 跳躍存取")
    print("Demo 3: Sequential Access vs Strided Access")
    print("=" * 60)

    cache = DirectMappedCache(
        cache_size=256,
        block_size=64,       # 一個 Block 可容納 64 個位址
        address_bits=16
    )

    # === 循序存取 ===
    # 連續的位址在同一個 Block 中，只有第一次會 Miss
    # (Consecutive addresses are in the same block, only first access misses)
    print("\n循序存取 (Sequential Access):")
    print("存取位址 0, 1, 2, 3, ..., 63 (都在同一個 Block)")

    cache.reset()
    for addr in range(64):
        cache.access(addr)

    print(f"命中率: {cache.get_hit_rate():.2%}")
    print("解釋：第一次 Miss 載入整個 Block，之後 63 次都 Hit")

    # === 跳躍存取 ===
    # 每次跳過一整個 Block，無法利用空間局部性
    # (Jumping over entire blocks, cannot exploit spatial locality)
    print("\n跳躍存取 (Strided Access, stride=64):")
    print("存取位址 0, 64, 128, 192, 0, 64, 128, 192")

    cache.reset()
    addresses = [0, 64, 128, 192, 0, 64, 128, 192]
    for addr in addresses:
        cache.access(addr)

    print(f"命中率: {cache.get_hit_rate():.2%}")
    print("解釋：每次存取都是不同的 Block，但因為有重複存取所以有一半 Hit")


def main():
    """
    主程式：執行所有示範
    Main: run all demos
    """
    print("=" * 60)
    print("直接映射快取模擬器 (Direct-Mapped Cache Simulator)")
    print("=" * 60)
    print("\n本程式示範直接映射快取的運作原理。")
    print("透過觀察 Hit/Miss 的變化，理解：")
    print("1. Tag/Index/Offset 的作用")
    print("2. 時間局部性如何產生 Hit")
    print("3. Conflict Miss 如何發生")
    print("4. 循序存取為何對 Cache 友善")

    demo_basic()
    demo_conflict_miss()
    demo_sequential_access()

    print("\n" + "=" * 60)
    print("實驗完成！")
    print("=" * 60)
    print("\n建議練習：")
    print("1. 修改 cache_size 和 block_size，觀察位元數變化")
    print("2. 設計自己的存取序列，預測 Hit/Miss")
    print("3. 思考如何避免 Conflict Miss")


if __name__ == "__main__":
    main()
