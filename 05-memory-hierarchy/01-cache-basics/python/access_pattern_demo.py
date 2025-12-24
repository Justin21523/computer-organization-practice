#!/usr/bin/env python3
"""
存取模式對 Cache 效能的影響展示
Access Pattern Impact on Cache Performance Demo

本程式展示不同的記憶體存取模式如何影響 Cache 命中率：
1. Row-major vs Column-major 存取
2. 循序存取 vs 隨機存取
3. 存取步幅 (Stride) 對效能的影響

這些概念對於寫出高效能程式碼非常重要！
(These concepts are crucial for writing high-performance code!)
"""

import random
import math
from typing import List, Callable


class SimpleCacheSimulator:
    """
    簡化的快取模擬器，專注於展示存取模式的影響
    Simplified cache simulator focusing on access pattern effects
    """

    def __init__(self, cache_size: int, block_size: int):
        """
        初始化模擬器

        參數：
        - cache_size: 快取大小（Bytes）
        - block_size: 區塊大小（Bytes），代表一次載入多少相鄰資料
        """
        self.cache_size = cache_size
        self.block_size = block_size
        self.num_lines = cache_size // block_size

        # 使用簡單的 LRU 替換策略模擬 Set-Associative Cache
        # (Using simple LRU replacement to simulate set-associative cache)
        self.cache_blocks = set()  # 儲存目前在 cache 中的 block 起始位址
        self.hits = 0
        self.misses = 0

    def _get_block_address(self, address: int) -> int:
        """
        計算位址所屬的區塊起始位址
        Calculate the starting address of the block containing this address
        """
        # 區塊對齊：清除 offset bits
        # (Block alignment: clear offset bits)
        return (address // self.block_size) * self.block_size

    def access(self, address: int) -> bool:
        """
        存取指定位址
        Access the specified address
        """
        block_addr = self._get_block_address(address)

        if block_addr in self.cache_blocks:
            # === 快取命中 ===
            # 資料已在快取中，可直接使用
            # (Cache hit: data already in cache)
            self.hits += 1
            return True
        else:
            # === 快取未命中 ===
            # 需要從主記憶體載入整個 Block
            # (Cache miss: need to load entire block from main memory)
            self.misses += 1

            # 如果快取已滿，移除一個舊的 Block（簡化處理）
            # (If cache is full, evict an old block - simplified)
            if len(self.cache_blocks) >= self.num_lines:
                self.cache_blocks.pop()

            self.cache_blocks.add(block_addr)
            return False

    def reset(self):
        """重置快取狀態"""
        self.cache_blocks = set()
        self.hits = 0
        self.misses = 0

    def get_hit_rate(self) -> float:
        """計算命中率"""
        total = self.hits + self.misses
        return self.hits / total if total > 0 else 0.0


def simulate_2d_array_access(rows: int, cols: int, element_size: int,
                              access_order: str, cache: SimpleCacheSimulator) -> float:
    """
    模擬 2D 陣列的存取
    Simulate 2D array access

    參數：
    - rows, cols: 陣列維度
    - element_size: 每個元素的大小（Bytes）
    - access_order: 'row_major' 或 'column_major'
    - cache: 快取模擬器
    """
    cache.reset()

    if access_order == 'row_major':
        # === Row-major 存取 ===
        # 內層迴圈走 column，符合 C 語言的記憶體佈局
        # 相鄰的存取位址在記憶體中是連續的，充分利用空間局部性
        # (Inner loop over columns matches C memory layout,
        #  adjacent accesses are contiguous in memory - good spatial locality)
        for i in range(rows):
            for j in range(cols):
                address = (i * cols + j) * element_size
                cache.access(address)
    else:
        # === Column-major 存取 ===
        # 內層迴圈走 row，每次跳過一整個 row
        # 破壞空間局部性，效能較差
        # (Inner loop over rows, jumping across entire rows
        #  breaks spatial locality - poor performance)
        for j in range(cols):
            for i in range(rows):
                address = (i * cols + j) * element_size
                cache.access(address)

    return cache.get_hit_rate()


def demo_row_vs_column_major():
    """
    示範 Row-major vs Column-major 存取的效能差異
    Demo: Row-major vs Column-major access performance difference
    """
    print("=" * 70)
    print("示範 1：Row-major vs Column-major 存取")
    print("Demo 1: Row-major vs Column-major Access")
    print("=" * 70)

    # === 模擬參數設定 ===
    # 這些參數模擬了一個中型陣列和典型的 L1 Cache
    # (These parameters simulate a medium array and typical L1 cache)

    rows, cols = 100, 100      # 100x100 陣列
    element_size = 4           # 每個元素 4 Bytes (如 int)
    cache_size = 4096          # 4KB Cache
    block_size = 64            # 64 Bytes per block (典型值)

    print(f"\n陣列配置：{rows} x {cols}，元素大小 {element_size} Bytes")
    print(f"快取配置：{cache_size} Bytes，Block Size {block_size} Bytes")
    print(f"每個 Block 可容納 {block_size // element_size} 個元素")

    cache = SimpleCacheSimulator(cache_size, block_size)

    # Row-major 存取
    print("\n--- Row-major 存取 ---")
    print("存取順序：arr[0][0], arr[0][1], arr[0][2], ...")
    hit_rate_row = simulate_2d_array_access(rows, cols, element_size, 'row_major', cache)
    print(f"命中率：{hit_rate_row:.2%}")
    print(f"Miss 次數：{cache.misses}")

    # Column-major 存取
    print("\n--- Column-major 存取 ---")
    print("存取順序：arr[0][0], arr[1][0], arr[2][0], ...")
    hit_rate_col = simulate_2d_array_access(rows, cols, element_size, 'column_major', cache)
    print(f"命中率：{hit_rate_col:.2%}")
    print(f"Miss 次數：{cache.misses}")

    # === 分析 ===
    print("\n=== 分析 ===")
    print(f"Row-major 比 Column-major 快約 {hit_rate_row / hit_rate_col:.1f} 倍（以 Hit Rate 計）")
    print("\n原因解釋 (Explanation)：")
    print("- C 語言的 2D 陣列以 Row-major 方式儲存")
    print("  (C stores 2D arrays in row-major order)")
    print("- Row-major 存取時，連續存取的元素在記憶體中相鄰")
    print("  (Row-major access: consecutive elements are adjacent in memory)")
    print("- 一次 Block 載入可以滿足多次後續存取（空間局部性）")
    print("  (One block load satisfies multiple subsequent accesses)")
    print("- Column-major 存取每次跳過一整個 row，無法利用載入的資料")
    print("  (Column-major jumps across rows, wasting loaded data)")


def demo_stride_effect():
    """
    示範存取步幅 (Stride) 對 Cache 效能的影響
    Demo: Effect of access stride on cache performance
    """
    print("\n" + "=" * 70)
    print("示範 2：存取步幅 (Stride) 的影響")
    print("Demo 2: Effect of Access Stride")
    print("=" * 70)

    # === 步幅與 Cache 的關係 ===
    # 當步幅等於或大於 Block Size 時，每次存取都會 Miss
    # (When stride >= block size, every access causes a miss)

    array_size = 4096          # 4KB 陣列
    element_size = 4           # 4 Bytes per element
    cache_size = 1024          # 1KB Cache
    block_size = 64            # 64 Bytes per block

    elements_per_block = block_size // element_size

    print(f"\n配置：陣列 {array_size} Bytes，快取 {cache_size} Bytes")
    print(f"Block Size: {block_size} Bytes（可容納 {elements_per_block} 個元素）")

    strides = [1, 2, 4, 8, 16, 32]  # 不同的步幅

    print(f"\n{'步幅 (Stride)':<15} | {'命中率':<10} | {'說明'}")
    print("-" * 60)

    for stride in strides:
        cache = SimpleCacheSimulator(cache_size, block_size)

        # 以指定步幅存取陣列
        address = 0
        accesses = 0
        while address < array_size:
            cache.access(address)
            address += stride * element_size
            accesses += 1

        hit_rate = cache.get_hit_rate()

        # === 分析步幅與 Block Size 的關係 ===
        if stride < elements_per_block:
            explanation = f"步幅 < Block 容量，可利用空間局部性"
        elif stride == elements_per_block:
            explanation = f"步幅 = Block 容量，每次存取都 Miss"
        else:
            explanation = f"步幅 > Block 容量，完全無法利用 Block"

        print(f"{stride:<15} | {hit_rate:<10.2%} | {explanation}")

    print("\n結論 (Conclusion)：")
    print("- 步幅越小，越能利用空間局部性")
    print("  (Smaller stride = better spatial locality utilization)")
    print("- 當步幅達到 Block Size，空間局部性的好處完全消失")
    print("  (When stride reaches block size, spatial locality benefit vanishes)")


def demo_sequential_vs_random():
    """
    示範循序存取 vs 隨機存取
    Demo: Sequential vs Random Access
    """
    print("\n" + "=" * 70)
    print("示範 3：循序存取 vs 隨機存取")
    print("Demo 3: Sequential vs Random Access")
    print("=" * 70)

    array_size = 16384         # 16KB 陣列
    element_size = 4
    cache_size = 4096          # 4KB Cache
    block_size = 64

    num_accesses = 1000        # 存取次數
    num_elements = array_size // element_size

    print(f"\n配置：陣列 {array_size} Bytes，快取 {cache_size} Bytes")
    print(f"存取次數：{num_accesses}")

    # === 循序存取 ===
    print("\n--- 循序存取 ---")
    cache = SimpleCacheSimulator(cache_size, block_size)
    for i in range(num_accesses):
        address = (i % num_elements) * element_size
        cache.access(address)
    print(f"命中率：{cache.get_hit_rate():.2%}")

    # === 隨機存取 ===
    print("\n--- 隨機存取 ---")
    random.seed(42)  # 固定種子以確保可重現
    cache = SimpleCacheSimulator(cache_size, block_size)
    for _ in range(num_accesses):
        address = random.randint(0, num_elements - 1) * element_size
        cache.access(address)
    print(f"命中率：{cache.get_hit_rate():.2%}")

    print("\n分析 (Analysis)：")
    print("- 循序存取：連續存取相鄰位址，充分利用空間局部性")
    print("  (Sequential: accesses adjacent addresses, good spatial locality)")
    print("- 隨機存取：每次存取的位址無規律，幾乎無法利用局部性")
    print("  (Random: no pattern in addresses, almost no locality benefit)")
    print("- 這就是為什麼 Array 比 Linked List 對 Cache 更友善")
    print("  (This is why arrays are more cache-friendly than linked lists)")


def demo_cache_blocking():
    """
    示範 Cache Blocking (分塊處理) 技術
    Demo: Cache Blocking technique
    """
    print("\n" + "=" * 70)
    print("示範 4：Cache Blocking (分塊處理)")
    print("Demo 4: Cache Blocking / Loop Tiling")
    print("=" * 70)

    # === Cache Blocking 概念 ===
    # 將大資料分成小塊，每塊能完全放入 Cache
    # 處理完一塊再處理下一塊，提高 Cache 利用率
    # (Divide large data into small blocks that fit in cache,
    #  process each block completely before moving to next)

    matrix_size = 64           # 64x64 矩陣
    element_size = 4
    cache_size = 1024          # 1KB Cache
    block_size = 64

    print(f"\n矩陣大小：{matrix_size} x {matrix_size}")
    print(f"快取大小：{cache_size} Bytes")

    # 不使用 Blocking：直接存取整個矩陣
    print("\n--- 不使用 Blocking ---")
    cache = SimpleCacheSimulator(cache_size, block_size)

    # 模擬矩陣轉置：for each (i,j), access A[i][j] and B[j][i]
    for i in range(matrix_size):
        for j in range(matrix_size):
            # 存取 A[i][j]
            addr_a = (i * matrix_size + j) * element_size
            cache.access(addr_a)
            # 存取 B[j][i]（轉置後的位置）
            addr_b = (j * matrix_size + i) * element_size + matrix_size * matrix_size * element_size
            cache.access(addr_b)

    print(f"命中率：{cache.get_hit_rate():.2%}")

    # 使用 Blocking：每次處理小塊
    print("\n--- 使用 Blocking (Block Size = 8) ---")
    cache = SimpleCacheSimulator(cache_size, block_size)
    tile_size = 8  # 每個 tile 是 8x8

    for ii in range(0, matrix_size, tile_size):
        for jj in range(0, matrix_size, tile_size):
            # 處理一個 tile
            for i in range(ii, min(ii + tile_size, matrix_size)):
                for j in range(jj, min(jj + tile_size, matrix_size)):
                    addr_a = (i * matrix_size + j) * element_size
                    cache.access(addr_a)
                    addr_b = (j * matrix_size + i) * element_size + matrix_size * matrix_size * element_size
                    cache.access(addr_b)

    print(f"命中率：{cache.get_hit_rate():.2%}")

    print("\n分析 (Analysis)：")
    print("- Blocking 將工作分成小塊，每塊能完全放入 Cache")
    print("  (Blocking divides work into small chunks that fit in cache)")
    print("- 處理小塊時有很好的時間局部性（重複存取同一塊資料）")
    print("  (Good temporal locality when processing each block)")
    print("- 這是矩陣運算、影像處理等領域常用的最佳化技術")
    print("  (Common optimization in matrix operations, image processing)")


def main():
    """
    主程式
    """
    print("=" * 70)
    print("存取模式對 Cache 效能的影響")
    print("Impact of Access Patterns on Cache Performance")
    print("=" * 70)
    print("\n本程式展示不同的記憶體存取模式如何影響 Cache 命中率。")
    print("理解這些概念對於寫出高效能程式碼非常重要！")
    print("(Understanding these concepts is crucial for high-performance code!)")

    demo_row_vs_column_major()
    demo_stride_effect()
    demo_sequential_vs_random()
    demo_cache_blocking()

    print("\n" + "=" * 70)
    print("總結 (Summary)")
    print("=" * 70)
    print("\n寫出 Cache 友善程式碼的原則：")
    print("1. 循序存取優於跳躍存取 (Sequential > Strided)")
    print("2. Row-major 走訪 2D 陣列 (Match memory layout)")
    print("3. 盡量在小範圍內完成工作 (Improve temporal locality)")
    print("4. 考慮使用 Cache Blocking (Loop tiling)")
    print("5. 避免過大的步幅 (Avoid large strides)")
    print("\n延伸閱讀：")
    print("- Ulrich Drepper, 'What Every Programmer Should Know About Memory'")
    print("- 作業系統課程中的 Page Cache 與 Memory Management")


if __name__ == "__main__":
    main()
