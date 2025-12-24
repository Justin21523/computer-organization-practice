#!/usr/bin/env python3
"""
磁碟排程演算法模擬器
Disk Scheduling Algorithm Simulator

本程式模擬各種磁碟排程演算法：
- FCFS (First Come First Served)
- SSTF (Shortest Seek Time First)
- SCAN (電梯演算法)
- C-SCAN (Circular SCAN)
- LOOK / C-LOOK

This program simulates disk scheduling algorithms.
"""

from dataclasses import dataclass
from typing import List, Tuple, Optional
from enum import Enum
import random


class SchedulingAlgorithm(Enum):
    """排程演算法"""
    FCFS = "FCFS"           # 先來先服務
    SSTF = "SSTF"           # 最短搜尋時間優先
    SCAN = "SCAN"           # 電梯演算法
    CSCAN = "C-SCAN"        # 循環 SCAN
    LOOK = "LOOK"           # 只掃到有請求的地方
    CLOOK = "C-LOOK"        # 循環 LOOK


@dataclass
class DiskRequest:
    """磁碟請求"""
    track: int              # 軌道號碼
    arrival_time: int = 0   # 到達時間


@dataclass
class ScheduleResult:
    """排程結果"""
    algorithm: SchedulingAlgorithm
    sequence: List[int]      # 服務順序
    total_movement: int      # 總移動距離
    average_seek: float      # 平均搜尋距離


class DiskScheduler:
    """
    磁碟排程器

    模擬各種磁碟排程演算法
    """

    def __init__(self, num_tracks: int = 200, initial_head: int = 50):
        """
        初始化磁碟排程器

        Args:
            num_tracks: 磁碟軌道數 (0 到 num_tracks-1)
            initial_head: 磁頭初始位置
        """
        self.num_tracks = num_tracks
        self.initial_head = initial_head

    def fcfs(self, requests: List[int]) -> ScheduleResult:
        """
        FCFS (First Come First Served) - 先來先服務

        按照請求到達的順序處理。
        優點：公平、簡單
        缺點：效率低，可能有大量不必要的磁頭移動
        """
        if not requests:
            return ScheduleResult(SchedulingAlgorithm.FCFS, [], 0, 0)

        sequence = list(requests)
        total_movement = 0
        current = self.initial_head

        for track in sequence:
            total_movement += abs(track - current)
            current = track

        return ScheduleResult(
            algorithm=SchedulingAlgorithm.FCFS,
            sequence=sequence,
            total_movement=total_movement,
            average_seek=total_movement / len(requests)
        )

    def sstf(self, requests: List[int]) -> ScheduleResult:
        """
        SSTF (Shortest Seek Time First) - 最短搜尋時間優先

        每次選擇離目前磁頭最近的請求。
        優點：減少總搜尋時間
        缺點：可能導致飢餓（遠端請求永遠得不到服務）
        """
        if not requests:
            return ScheduleResult(SchedulingAlgorithm.SSTF, [], 0, 0)

        remaining = list(requests)
        sequence = []
        total_movement = 0
        current = self.initial_head

        while remaining:
            # 找最近的請求
            nearest = min(remaining, key=lambda x: abs(x - current))
            total_movement += abs(nearest - current)
            current = nearest
            sequence.append(nearest)
            remaining.remove(nearest)

        return ScheduleResult(
            algorithm=SchedulingAlgorithm.SSTF,
            sequence=sequence,
            total_movement=total_movement,
            average_seek=total_movement / len(requests)
        )

    def scan(self, requests: List[int], direction: str = "up") -> ScheduleResult:
        """
        SCAN (電梯演算法)

        磁頭往一個方向移動，處理路上的所有請求，
        到達端點後反向移動。

        優點：避免飢餓
        缺點：端點附近的請求等待時間較長
        """
        if not requests:
            return ScheduleResult(SchedulingAlgorithm.SCAN, [], 0, 0)

        sequence = []
        total_movement = 0
        current = self.initial_head

        # 分成兩部分：比當前位置小和大
        lower = sorted([r for r in requests if r < current], reverse=True)
        upper = sorted([r for r in requests if r >= current])

        if direction == "up":
            # 先向上
            for track in upper:
                total_movement += abs(track - current)
                current = track
                sequence.append(track)

            # 如果還有下面的請求，先到最上端
            if lower:
                # 到達最上端
                total_movement += abs(self.num_tracks - 1 - current)
                current = self.num_tracks - 1
                # 向下處理
                for track in lower:
                    total_movement += abs(track - current)
                    current = track
                    sequence.append(track)
        else:
            # 先向下
            for track in lower:
                total_movement += abs(track - current)
                current = track
                sequence.append(track)

            if upper:
                # 到達最下端
                total_movement += abs(0 - current)
                current = 0
                # 向上處理
                for track in upper:
                    total_movement += abs(track - current)
                    current = track
                    sequence.append(track)

        return ScheduleResult(
            algorithm=SchedulingAlgorithm.SCAN,
            sequence=sequence,
            total_movement=total_movement,
            average_seek=total_movement / len(requests) if requests else 0
        )

    def cscan(self, requests: List[int]) -> ScheduleResult:
        """
        C-SCAN (Circular SCAN)

        只往一個方向處理請求，到達端點後直接跳回起點。
        提供更均勻的等待時間。
        """
        if not requests:
            return ScheduleResult(SchedulingAlgorithm.CSCAN, [], 0, 0)

        sequence = []
        total_movement = 0
        current = self.initial_head

        sorted_requests = sorted(requests)

        # 分成兩部分
        upper = [r for r in sorted_requests if r >= current]
        lower = [r for r in sorted_requests if r < current]

        # 先向上
        for track in upper:
            total_movement += abs(track - current)
            current = track
            sequence.append(track)

        if lower:
            # 到達最上端
            total_movement += abs(self.num_tracks - 1 - current)
            current = self.num_tracks - 1

            # 跳回起點（這段移動通常很快，但仍計入）
            total_movement += self.num_tracks - 1
            current = 0

            # 從起點開始處理剩餘請求
            for track in lower:
                total_movement += abs(track - current)
                current = track
                sequence.append(track)

        return ScheduleResult(
            algorithm=SchedulingAlgorithm.CSCAN,
            sequence=sequence,
            total_movement=total_movement,
            average_seek=total_movement / len(requests) if requests else 0
        )

    def look(self, requests: List[int], direction: str = "up") -> ScheduleResult:
        """
        LOOK

        類似 SCAN，但不會移動到磁碟端點，
        只移動到最遠的請求位置。
        """
        if not requests:
            return ScheduleResult(SchedulingAlgorithm.LOOK, [], 0, 0)

        sequence = []
        total_movement = 0
        current = self.initial_head

        lower = sorted([r for r in requests if r < current], reverse=True)
        upper = sorted([r for r in requests if r >= current])

        if direction == "up":
            # 先向上（到最遠的請求，不是端點）
            for track in upper:
                total_movement += abs(track - current)
                current = track
                sequence.append(track)

            # 然後向下
            for track in lower:
                total_movement += abs(track - current)
                current = track
                sequence.append(track)
        else:
            # 先向下
            for track in lower:
                total_movement += abs(track - current)
                current = track
                sequence.append(track)

            # 然後向上
            for track in upper:
                total_movement += abs(track - current)
                current = track
                sequence.append(track)

        return ScheduleResult(
            algorithm=SchedulingAlgorithm.LOOK,
            sequence=sequence,
            total_movement=total_movement,
            average_seek=total_movement / len(requests) if requests else 0
        )

    def clook(self, requests: List[int]) -> ScheduleResult:
        """
        C-LOOK (Circular LOOK)

        類似 C-SCAN，但不會移動到磁碟端點。
        """
        if not requests:
            return ScheduleResult(SchedulingAlgorithm.CLOOK, [], 0, 0)

        sequence = []
        total_movement = 0
        current = self.initial_head

        sorted_requests = sorted(requests)

        upper = [r for r in sorted_requests if r >= current]
        lower = [r for r in sorted_requests if r < current]

        # 先向上
        for track in upper:
            total_movement += abs(track - current)
            current = track
            sequence.append(track)

        if lower:
            # 直接跳到最小的請求（不是磁碟起點）
            total_movement += abs(lower[0] - current)
            current = lower[0]
            sequence.append(lower[0])

            # 繼續處理剩餘
            for track in lower[1:]:
                total_movement += abs(track - current)
                current = track
                sequence.append(track)

        return ScheduleResult(
            algorithm=SchedulingAlgorithm.CLOOK,
            sequence=sequence,
            total_movement=total_movement,
            average_seek=total_movement / len(requests) if requests else 0
        )


def visualize_schedule(scheduler: DiskScheduler, requests: List[int],
                      result: ScheduleResult):
    """視覺化排程結果"""
    print(f"\n{'─'*60}")
    print(f"{result.algorithm.value} 排程")
    print(f"{'─'*60}")
    print(f"初始磁頭位置: {scheduler.initial_head}")
    print(f"請求順序: {requests}")
    print(f"服務順序: {result.sequence}")
    print(f"總移動距離: {result.total_movement} 軌道")
    print(f"平均搜尋距離: {result.average_seek:.2f} 軌道")

    # ASCII 視覺化
    print("\n軌道移動圖示:")
    print(f"  0{' ' * 48}{scheduler.num_tracks-1}")
    print(f"  |{'─'*48}|")

    current = scheduler.initial_head
    positions = [current] + result.sequence

    for i, pos in enumerate(positions):
        marker = '█' if i > 0 else '●'  # 起點用 ●
        line = [' '] * 50
        scaled_pos = int(pos / scheduler.num_tracks * 49)
        line[scaled_pos] = marker

        if i == 0:
            print(f"  {''.join(line)} <- 起始 ({pos})")
        else:
            print(f"  {''.join(line)} <- {pos}")


def compare_algorithms():
    """比較所有演算法"""
    print("=" * 70)
    print("磁碟排程演算法比較")
    print("=" * 70)

    scheduler = DiskScheduler(num_tracks=200, initial_head=50)

    # 測試請求
    requests = [98, 183, 37, 122, 14, 124, 65, 67]

    print(f"\n初始磁頭位置: {scheduler.initial_head}")
    print(f"請求序列: {requests}")
    print(f"磁碟軌道數: {scheduler.num_tracks}")

    # 執行所有演算法
    results = [
        scheduler.fcfs(requests),
        scheduler.sstf(requests),
        scheduler.scan(requests, "up"),
        scheduler.cscan(requests),
        scheduler.look(requests, "up"),
        scheduler.clook(requests),
    ]

    print(f"\n{'演算法':<15}{'總移動距離':<15}{'平均搜尋':<15}{'服務順序'}")
    print("-" * 70)

    for result in results:
        seq_str = str(result.sequence)
        if len(seq_str) > 30:
            seq_str = seq_str[:27] + "..."
        print(f"{result.algorithm.value:<15}"
              f"{result.total_movement:<15}"
              f"{result.average_seek:<15.2f}"
              f"{seq_str}")

    # 視覺化最佳和最差
    best = min(results, key=lambda x: x.total_movement)
    worst = max(results, key=lambda x: x.total_movement)

    print(f"\n最佳: {best.algorithm.value} (移動 {best.total_movement} 軌道)")
    print(f"最差: {worst.algorithm.value} (移動 {worst.total_movement} 軌道)")
    print(f"改善: {(worst.total_movement - best.total_movement) / worst.total_movement * 100:.1f}%")

    return results


def demo_individual_algorithms():
    """展示每個演算法的詳細運作"""
    scheduler = DiskScheduler(num_tracks=200, initial_head=50)
    requests = [98, 183, 37, 122, 14, 124, 65, 67]

    # FCFS
    result = scheduler.fcfs(requests)
    visualize_schedule(scheduler, requests, result)

    # SSTF
    result = scheduler.sstf(requests)
    visualize_schedule(scheduler, requests, result)

    # SCAN
    result = scheduler.scan(requests, "up")
    visualize_schedule(scheduler, requests, result)

    # C-LOOK
    result = scheduler.clook(requests)
    visualize_schedule(scheduler, requests, result)


def print_algorithm_descriptions():
    """印出演算法說明"""
    print("\n" + "=" * 70)
    print("磁碟排程演算法說明")
    print("=" * 70)

    print("""
┌─────────────────────────────────────────────────────────────────────────────┐
│                           磁碟排程演算法比較                                │
├──────────────┬──────────────────────────────┬───────────────────────────────┤
│ 演算法       │ 特點                         │ 優缺點                        │
├──────────────┼──────────────────────────────┼───────────────────────────────┤
│ FCFS         │ 按到達順序服務               │ ✓ 公平簡單                    │
│              │                              │ ✗ 效率最差                    │
├──────────────┼──────────────────────────────┼───────────────────────────────┤
│ SSTF         │ 選擇最近的請求               │ ✓ 效率高                      │
│              │                              │ ✗ 可能導致飢餓                │
├──────────────┼──────────────────────────────┼───────────────────────────────┤
│ SCAN         │ 電梯演算法：往返掃描         │ ✓ 避免飢餓                    │
│              │ 到達端點才反向               │ ✗ 端點等待時間長              │
├──────────────┼──────────────────────────────┼───────────────────────────────┤
│ C-SCAN       │ 只往一個方向服務             │ ✓ 等待時間更均勻              │
│              │ 到端點後跳回起點             │ ✗ 跳回時無法服務              │
├──────────────┼──────────────────────────────┼───────────────────────────────┤
│ LOOK         │ 類似 SCAN                    │ ✓ 比 SCAN 少移動              │
│              │ 但只到最遠請求               │ ✗ 仍需往返                    │
├──────────────┼──────────────────────────────┼───────────────────────────────┤
│ C-LOOK       │ 類似 C-SCAN                  │ ✓ 最實用的演算法              │
│              │ 但只到最遠請求               │ ✓ 效率與公平性平衡            │
└──────────────┴──────────────────────────────┴───────────────────────────────┘


磁碟存取時間組成：
────────────────
總存取時間 = 搜尋時間 + 旋轉延遲 + 傳輸時間

- 搜尋時間 (Seek Time): 移動磁頭到目標軌道
  - 典型值：3-15 ms
  - 這是排程演算法主要優化的目標

- 旋轉延遲 (Rotational Latency): 等待目標磁區轉到磁頭下方
  - 平均 = 旋轉一圈時間 / 2
  - 7200 RPM 磁碟：約 4.17 ms

- 傳輸時間 (Transfer Time): 實際讀寫資料
  - 取決於傳輸速率和資料量


SSD 的影響：
───────────
SSD 沒有機械部件，因此：
- 沒有搜尋時間
- 沒有旋轉延遲
- 存取時間 < 0.1 ms (vs HDD 的 10+ ms)

對於 SSD，磁碟排程演算法的重要性大幅降低，
但仍可能因為 NAND Flash 特性而有其他最佳化考量。
""")


def main():
    """主程式"""
    print("=" * 70)
    print("    磁碟排程演算法模擬器")
    print("    Disk Scheduling Algorithm Simulator")
    print("=" * 70)

    print_algorithm_descriptions()
    compare_algorithms()
    demo_individual_algorithms()

    print("\n" + "=" * 70)
    print("模擬完成！")
    print("=" * 70)


if __name__ == "__main__":
    main()
