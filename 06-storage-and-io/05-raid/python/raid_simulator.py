#!/usr/bin/env python3
"""
RAID 模擬器 (RAID Simulator)

本程式模擬不同 RAID 等級的運作：
- RAID 0 (條帶化)
- RAID 1 (鏡像)
- RAID 5 (分散校驗)
- RAID 6 (雙校驗)
- RAID 10 (1+0)

包含效能分析和故障模擬

This program simulates different RAID levels with performance analysis.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Tuple
from enum import Enum
import random


class RAIDLevel(Enum):
    """RAID 等級"""
    RAID0 = "RAID 0 (Striping)"
    RAID1 = "RAID 1 (Mirroring)"
    RAID5 = "RAID 5 (Distributed Parity)"
    RAID6 = "RAID 6 (Double Parity)"
    RAID10 = "RAID 10 (1+0)"


@dataclass
class Disk:
    """磁碟模型"""
    id: int
    capacity: int           # MB
    failed: bool = False
    data: Dict[int, int] = field(default_factory=dict)  # block_id -> data

    def read(self, block_id: int) -> Optional[int]:
        if self.failed:
            return None
        return self.data.get(block_id, 0)

    def write(self, block_id: int, value: int) -> bool:
        if self.failed:
            return False
        self.data[block_id] = value
        return True


@dataclass
class RAIDStatistics:
    """RAID 統計"""
    read_ops: int = 0
    write_ops: int = 0
    disk_reads: int = 0
    disk_writes: int = 0
    parity_calculations: int = 0
    rebuild_ops: int = 0


class RAIDArray:
    """
    RAID 陣列模擬器
    RAID Array Simulator
    """

    def __init__(self, level: RAIDLevel, num_disks: int,
                 disk_capacity: int = 1000, stripe_size: int = 64):
        """
        初始化 RAID 陣列

        Args:
            level: RAID 等級
            num_disks: 磁碟數量
            disk_capacity: 每個磁碟容量 (MB)
            stripe_size: 條帶大小 (KB)
        """
        self.level = level
        self.num_disks = num_disks
        self.stripe_size = stripe_size

        # 驗證配置
        self._validate_config()

        # 建立磁碟
        self.disks = [Disk(id=i, capacity=disk_capacity)
                      for i in range(num_disks)]

        # 計算容量
        self.usable_capacity = self._calculate_usable_capacity(disk_capacity)

        # 統計
        self.stats = RAIDStatistics()

    def _validate_config(self):
        """驗證 RAID 配置"""
        min_disks = {
            RAIDLevel.RAID0: 2,
            RAIDLevel.RAID1: 2,
            RAIDLevel.RAID5: 3,
            RAIDLevel.RAID6: 4,
            RAIDLevel.RAID10: 4,
        }

        if self.num_disks < min_disks[self.level]:
            raise ValueError(f"{self.level.value} 需要至少 {min_disks[self.level]} 個磁碟")

        if self.level == RAIDLevel.RAID10 and self.num_disks % 2 != 0:
            raise ValueError("RAID 10 需要偶數個磁碟")

    def _calculate_usable_capacity(self, disk_capacity: int) -> int:
        """計算可用容量"""
        if self.level == RAIDLevel.RAID0:
            return disk_capacity * self.num_disks
        elif self.level == RAIDLevel.RAID1:
            return disk_capacity * (self.num_disks // 2)
        elif self.level == RAIDLevel.RAID5:
            return disk_capacity * (self.num_disks - 1)
        elif self.level == RAIDLevel.RAID6:
            return disk_capacity * (self.num_disks - 2)
        elif self.level == RAIDLevel.RAID10:
            return disk_capacity * (self.num_disks // 2)
        return 0

    def _xor_blocks(self, *values: int) -> int:
        """計算 XOR（用於校驗）"""
        result = 0
        for v in values:
            result ^= v
        self.stats.parity_calculations += 1
        return result

    def write(self, logical_block: int, data: int) -> bool:
        """
        寫入資料

        Args:
            logical_block: 邏輯區塊編號
            data: 要寫入的資料

        Returns:
            是否成功
        """
        self.stats.write_ops += 1

        if self.level == RAIDLevel.RAID0:
            return self._write_raid0(logical_block, data)
        elif self.level == RAIDLevel.RAID1:
            return self._write_raid1(logical_block, data)
        elif self.level == RAIDLevel.RAID5:
            return self._write_raid5(logical_block, data)
        elif self.level == RAIDLevel.RAID6:
            return self._write_raid6(logical_block, data)
        elif self.level == RAIDLevel.RAID10:
            return self._write_raid10(logical_block, data)
        return False

    def read(self, logical_block: int) -> Optional[int]:
        """
        讀取資料

        Args:
            logical_block: 邏輯區塊編號

        Returns:
            讀取的資料，失敗返回 None
        """
        self.stats.read_ops += 1

        if self.level == RAIDLevel.RAID0:
            return self._read_raid0(logical_block)
        elif self.level == RAIDLevel.RAID1:
            return self._read_raid1(logical_block)
        elif self.level == RAIDLevel.RAID5:
            return self._read_raid5(logical_block)
        elif self.level == RAIDLevel.RAID6:
            return self._read_raid6(logical_block)
        elif self.level == RAIDLevel.RAID10:
            return self._read_raid10(logical_block)
        return None

    # ===== RAID 0 =====
    def _write_raid0(self, logical_block: int, data: int) -> bool:
        """RAID 0 寫入：純條帶化"""
        disk_id = logical_block % self.num_disks
        physical_block = logical_block // self.num_disks

        self.stats.disk_writes += 1
        return self.disks[disk_id].write(physical_block, data)

    def _read_raid0(self, logical_block: int) -> Optional[int]:
        """RAID 0 讀取"""
        disk_id = logical_block % self.num_disks
        physical_block = logical_block // self.num_disks

        self.stats.disk_reads += 1
        return self.disks[disk_id].read(physical_block)

    # ===== RAID 1 =====
    def _write_raid1(self, logical_block: int, data: int) -> bool:
        """RAID 1 寫入：鏡像到兩個磁碟"""
        disk_pair = (logical_block % (self.num_disks // 2)) * 2
        physical_block = logical_block // (self.num_disks // 2)

        self.stats.disk_writes += 2
        success1 = self.disks[disk_pair].write(physical_block, data)
        success2 = self.disks[disk_pair + 1].write(physical_block, data)

        return success1 or success2  # 只要一個成功就算成功

    def _read_raid1(self, logical_block: int) -> Optional[int]:
        """RAID 1 讀取：從任一鏡像讀取"""
        disk_pair = (logical_block % (self.num_disks // 2)) * 2
        physical_block = logical_block // (self.num_disks // 2)

        self.stats.disk_reads += 1
        # 先嘗試第一個磁碟
        data = self.disks[disk_pair].read(physical_block)
        if data is not None:
            return data

        # 第一個失敗，嘗試鏡像
        self.stats.disk_reads += 1
        return self.disks[disk_pair + 1].read(physical_block)

    # ===== RAID 5 =====
    def _get_raid5_mapping(self, logical_block: int) -> Tuple[int, int, int]:
        """
        計算 RAID 5 映射

        Returns:
            (stripe_number, data_disk, parity_disk)
        """
        data_disks = self.num_disks - 1
        stripe = logical_block // data_disks
        data_offset = logical_block % data_disks

        # 分散校驗：每個 stripe 的 parity 在不同磁碟
        parity_disk = (self.num_disks - 1) - (stripe % self.num_disks)

        # 調整 data_disk 避開 parity
        if data_offset >= parity_disk:
            data_disk = data_offset + 1
        else:
            data_disk = data_offset

        return stripe, data_disk, parity_disk

    def _write_raid5(self, logical_block: int, data: int) -> bool:
        """
        RAID 5 寫入

        Small Write: 讀舊資料、讀舊校驗、計算新校驗、寫新資料、寫新校驗
        """
        stripe, data_disk, parity_disk = self._get_raid5_mapping(logical_block)

        # 讀取舊資料
        self.stats.disk_reads += 1
        old_data = self.disks[data_disk].read(stripe) or 0

        # 讀取舊校驗
        self.stats.disk_reads += 1
        old_parity = self.disks[parity_disk].read(stripe) or 0

        # 計算新校驗: P_new = P_old ^ D_old ^ D_new
        new_parity = self._xor_blocks(old_parity, old_data, data)

        # 寫入新資料和新校驗
        self.stats.disk_writes += 2
        self.disks[data_disk].write(stripe, data)
        self.disks[parity_disk].write(stripe, new_parity)

        return True

    def _read_raid5(self, logical_block: int) -> Optional[int]:
        """RAID 5 讀取：可從校驗重建"""
        stripe, data_disk, parity_disk = self._get_raid5_mapping(logical_block)

        self.stats.disk_reads += 1
        data = self.disks[data_disk].read(stripe)

        if data is not None:
            return data

        # 磁碟故障，需要從校驗重建
        self.stats.rebuild_ops += 1
        result = 0

        for i in range(self.num_disks):
            if i != data_disk:
                self.stats.disk_reads += 1
                block_data = self.disks[i].read(stripe)
                if block_data is not None:
                    result ^= block_data
                else:
                    return None  # 多個磁碟故障

        return result

    # ===== RAID 6 =====
    def _write_raid6(self, logical_block: int, data: int) -> bool:
        """RAID 6 寫入（簡化版）"""
        # 簡化：使用類似 RAID 5 的方式，但有兩個校驗
        data_disks = self.num_disks - 2
        stripe = logical_block // data_disks
        data_offset = logical_block % data_disks

        # P 校驗在倒數第二個位置，Q 在最後
        parity_p = (self.num_disks - 2 - (stripe % self.num_disks)) % self.num_disks
        parity_q = (self.num_disks - 1 - (stripe % self.num_disks)) % self.num_disks

        # 調整 data_disk
        data_disk = data_offset
        if data_disk >= min(parity_p, parity_q):
            data_disk += 1
        if data_disk >= max(parity_p, parity_q):
            data_disk += 1

        # 讀舊值
        self.stats.disk_reads += 3
        old_data = self.disks[data_disk].read(stripe) or 0
        old_p = self.disks[parity_p].read(stripe) or 0
        old_q = self.disks[parity_q].read(stripe) or 0

        # 計算新校驗
        new_p = self._xor_blocks(old_p, old_data, data)
        new_q = self._xor_blocks(old_q, old_data, data)  # 簡化版

        # 寫入
        self.stats.disk_writes += 3
        self.disks[data_disk].write(stripe, data)
        self.disks[parity_p].write(stripe, new_p)
        self.disks[parity_q].write(stripe, new_q)

        return True

    def _read_raid6(self, logical_block: int) -> Optional[int]:
        """RAID 6 讀取"""
        data_disks = self.num_disks - 2
        stripe = logical_block // data_disks
        data_offset = logical_block % data_disks

        parity_p = (self.num_disks - 2 - (stripe % self.num_disks)) % self.num_disks
        parity_q = (self.num_disks - 1 - (stripe % self.num_disks)) % self.num_disks

        data_disk = data_offset
        if data_disk >= min(parity_p, parity_q):
            data_disk += 1
        if data_disk >= max(parity_p, parity_q):
            data_disk += 1

        self.stats.disk_reads += 1
        data = self.disks[data_disk].read(stripe)

        if data is not None:
            return data

        # 重建（類似 RAID 5）
        self.stats.rebuild_ops += 1
        result = 0
        for i in range(self.num_disks):
            if i != data_disk and i != parity_q:  # 使用 P 校驗重建
                self.stats.disk_reads += 1
                block_data = self.disks[i].read(stripe)
                if block_data is not None:
                    result ^= block_data

        return result

    # ===== RAID 10 =====
    def _write_raid10(self, logical_block: int, data: int) -> bool:
        """RAID 10 寫入：先條帶，再鏡像"""
        num_stripes = self.num_disks // 2
        stripe_id = logical_block % num_stripes
        physical_block = logical_block // num_stripes

        # 每個 stripe 是一對鏡像
        disk1 = stripe_id * 2
        disk2 = stripe_id * 2 + 1

        self.stats.disk_writes += 2
        self.disks[disk1].write(physical_block, data)
        self.disks[disk2].write(physical_block, data)

        return True

    def _read_raid10(self, logical_block: int) -> Optional[int]:
        """RAID 10 讀取"""
        num_stripes = self.num_disks // 2
        stripe_id = logical_block % num_stripes
        physical_block = logical_block // num_stripes

        disk1 = stripe_id * 2
        disk2 = stripe_id * 2 + 1

        self.stats.disk_reads += 1
        data = self.disks[disk1].read(physical_block)
        if data is not None:
            return data

        self.stats.disk_reads += 1
        return self.disks[disk2].read(physical_block)

    def fail_disk(self, disk_id: int):
        """模擬磁碟故障"""
        if 0 <= disk_id < self.num_disks:
            self.disks[disk_id].failed = True
            print(f"磁碟 {disk_id} 故障！")

    def get_failed_disks(self) -> List[int]:
        """取得故障磁碟列表"""
        return [d.id for d in self.disks if d.failed]

    def can_survive_failures(self, num_failures: int) -> bool:
        """檢查是否能承受指定數量的故障"""
        tolerance = {
            RAIDLevel.RAID0: 0,
            RAIDLevel.RAID1: self.num_disks // 2,  # 每對可壞一個
            RAIDLevel.RAID5: 1,
            RAIDLevel.RAID6: 2,
            RAIDLevel.RAID10: 1,  # 每對可壞一個
        }
        return num_failures <= tolerance.get(self.level, 0)

    def print_config(self):
        """印出配置"""
        print(f"\n{'='*50}")
        print(f"RAID 配置")
        print(f"{'='*50}")
        print(f"等級:         {self.level.value}")
        print(f"磁碟數量:     {self.num_disks}")
        print(f"每磁碟容量:   {self.disks[0].capacity} MB")
        print(f"可用容量:     {self.usable_capacity} MB")
        print(f"空間效率:     {self.usable_capacity / (self.disks[0].capacity * self.num_disks):.0%}")
        print(f"容錯數:       {self._get_fault_tolerance()}")

    def _get_fault_tolerance(self) -> int:
        """取得容錯數"""
        tolerance = {
            RAIDLevel.RAID0: 0,
            RAIDLevel.RAID1: self.num_disks // 2,
            RAIDLevel.RAID5: 1,
            RAIDLevel.RAID6: 2,
            RAIDLevel.RAID10: 1,
        }
        return tolerance.get(self.level, 0)

    def print_statistics(self):
        """印出統計"""
        print(f"\n運行統計:")
        print(f"  讀取操作:   {self.stats.read_ops}")
        print(f"  寫入操作:   {self.stats.write_ops}")
        print(f"  磁碟讀取:   {self.stats.disk_reads}")
        print(f"  磁碟寫入:   {self.stats.disk_writes}")
        print(f"  校驗計算:   {self.stats.parity_calculations}")
        print(f"  重建操作:   {self.stats.rebuild_ops}")

        if self.stats.write_ops > 0:
            write_amplification = self.stats.disk_writes / self.stats.write_ops
            print(f"  寫入放大:   {write_amplification:.2f}x")


def demo_raid_levels():
    """示範不同 RAID 等級"""
    print("=" * 60)
    print("RAID 等級比較")
    print("=" * 60)

    configs = [
        (RAIDLevel.RAID0, 4),
        (RAIDLevel.RAID1, 4),
        (RAIDLevel.RAID5, 4),
        (RAIDLevel.RAID6, 4),
        (RAIDLevel.RAID10, 4),
    ]

    for level, num_disks in configs:
        raid = RAIDArray(level, num_disks, disk_capacity=1000)
        raid.print_config()


def demo_fault_tolerance():
    """示範故障容忍"""
    print("\n" + "=" * 60)
    print("故障容忍測試")
    print("=" * 60)

    # RAID 5 故障測試
    print("\nRAID 5 故障測試:")
    raid5 = RAIDArray(RAIDLevel.RAID5, 4)

    # 寫入資料
    test_data = [100, 200, 300, 400, 500]
    for i, data in enumerate(test_data):
        raid5.write(i, data)

    print("寫入完成，讀取驗證:")
    for i in range(len(test_data)):
        print(f"  Block {i}: {raid5.read(i)}")

    # 故障一個磁碟
    raid5.fail_disk(1)
    print("\n磁碟 1 故障後讀取:")
    for i in range(len(test_data)):
        data = raid5.read(i)
        status = "重建" if raid5.stats.rebuild_ops > 0 else "正常"
        print(f"  Block {i}: {data} ({status})")

    raid5.print_statistics()


def demo_write_performance():
    """示範寫入效能差異"""
    print("\n" + "=" * 60)
    print("寫入效能比較")
    print("=" * 60)

    levels = [RAIDLevel.RAID0, RAIDLevel.RAID1, RAIDLevel.RAID5, RAIDLevel.RAID10]
    num_writes = 100

    print(f"\n寫入 {num_writes} 個區塊的磁碟操作次數:")
    print("-" * 50)
    print(f"{'RAID 等級':<20}{'磁碟寫入':<15}{'寫入放大'}")
    print("-" * 50)

    for level in levels:
        min_disks = {RAIDLevel.RAID0: 4, RAIDLevel.RAID1: 4,
                     RAIDLevel.RAID5: 4, RAIDLevel.RAID10: 4}
        raid = RAIDArray(level, min_disks[level])

        for i in range(num_writes):
            raid.write(i, i * 10)

        write_amp = raid.stats.disk_writes / raid.stats.write_ops
        print(f"{level.value:<20}{raid.stats.disk_writes:<15}{write_amp:.2f}x")


def main():
    """主程式"""
    print("=" * 60)
    print("    RAID 模擬器")
    print("    RAID Simulator")
    print("=" * 60)

    demo_raid_levels()
    demo_fault_tolerance()
    demo_write_performance()

    print("\n" + "=" * 60)
    print("模擬完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
