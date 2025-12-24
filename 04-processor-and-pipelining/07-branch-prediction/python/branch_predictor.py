#!/usr/bin/env python3
"""
分支預測器模擬器 (Branch Predictor Simulator)

本程式實作多種分支預測策略：
- 靜態預測 (Always Taken / Always Not Taken)
- 1-bit 預測器
- 2-bit 飽和計數器預測器
- 雙模態預測器 (Bimodal)
- 局部歷史預測器
- 全域歷史預測器 (GShare)
- Tournament 預測器

This program implements various branch prediction strategies.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from enum import Enum
from abc import ABC, abstractmethod
import random


@dataclass
class BranchOutcome:
    """分支結果"""
    address: int        # 分支指令位址
    taken: bool         # 實際是否跳轉
    target: int = 0     # 跳轉目標


@dataclass
class PredictorStats:
    """預測器統計"""
    predictions: int = 0
    correct: int = 0
    incorrect: int = 0

    @property
    def accuracy(self) -> float:
        if self.predictions == 0:
            return 0.0
        return self.correct / self.predictions


class BranchPredictor(ABC):
    """分支預測器基類 (Base class for branch predictors)"""

    def __init__(self, name: str):
        self.name = name
        self.stats = PredictorStats()

    @abstractmethod
    def predict(self, address: int) -> bool:
        """預測分支是否跳轉"""
        pass

    @abstractmethod
    def update(self, address: int, actual_taken: bool):
        """根據實際結果更新預測器狀態"""
        pass

    def evaluate(self, address: int, actual_taken: bool) -> bool:
        """評估預測並更新統計"""
        predicted = self.predict(address)
        self.stats.predictions += 1

        if predicted == actual_taken:
            self.stats.correct += 1
        else:
            self.stats.incorrect += 1

        self.update(address, actual_taken)
        return predicted == actual_taken


class StaticPredictor(BranchPredictor):
    """靜態預測器 (Static Predictor)"""

    def __init__(self, always_taken: bool = True):
        super().__init__(f"Static ({'Always Taken' if always_taken else 'Always Not Taken'})")
        self.always_taken = always_taken

    def predict(self, address: int) -> bool:
        return self.always_taken

    def update(self, address: int, actual_taken: bool):
        pass  # 靜態預測器不更新


class OneBitPredictor(BranchPredictor):
    """
    1-bit 預測器

    狀態：0 (Not Taken) 或 1 (Taken)
    更新：直接設為實際結果
    """

    def __init__(self, table_size: int = 1024):
        super().__init__("1-bit Predictor")
        self.table_size = table_size
        # 預測表：每個 entry 是 0 或 1
        self.table: List[int] = [0] * table_size

    def _get_index(self, address: int) -> int:
        return (address >> 2) % self.table_size

    def predict(self, address: int) -> bool:
        index = self._get_index(address)
        return self.table[index] == 1

    def update(self, address: int, actual_taken: bool):
        index = self._get_index(address)
        self.table[index] = 1 if actual_taken else 0


class TwoBitPredictor(BranchPredictor):
    """
    2-bit 飽和計數器預測器

    狀態：
    0 = Strongly Not Taken
    1 = Weakly Not Taken
    2 = Weakly Taken
    3 = Strongly Taken

    轉換：
    - Taken: 計數器 +1（最大 3）
    - Not Taken: 計數器 -1（最小 0）
    """

    def __init__(self, table_size: int = 1024):
        super().__init__("2-bit Saturating Counter")
        self.table_size = table_size
        # 預測表：每個 entry 是 0-3
        self.table: List[int] = [1] * table_size  # 初始化為 Weakly Not Taken

    def _get_index(self, address: int) -> int:
        return (address >> 2) % self.table_size

    def predict(self, address: int) -> bool:
        index = self._get_index(address)
        return self.table[index] >= 2  # 2 或 3 預測 Taken

    def update(self, address: int, actual_taken: bool):
        index = self._get_index(address)
        if actual_taken:
            self.table[index] = min(3, self.table[index] + 1)
        else:
            self.table[index] = max(0, self.table[index] - 1)


class LocalHistoryPredictor(BranchPredictor):
    """
    局部歷史預測器 (Local History Predictor)

    每個分支有自己的歷史暫存器
    使用局部歷史來索引 PHT (Pattern History Table)
    """

    def __init__(self, bht_size: int = 256, history_bits: int = 4):
        super().__init__("Local History Predictor")
        self.bht_size = bht_size
        self.history_bits = history_bits
        self.pht_size = 1 << history_bits

        # BHT: Branch History Table（每個分支的歷史）
        self.bht: List[int] = [0] * bht_size

        # PHT: Pattern History Table（2-bit 計數器）
        self.pht: List[int] = [1] * self.pht_size

    def _get_bht_index(self, address: int) -> int:
        return (address >> 2) % self.bht_size

    def predict(self, address: int) -> bool:
        bht_index = self._get_bht_index(address)
        history = self.bht[bht_index]
        pht_index = history % self.pht_size
        return self.pht[pht_index] >= 2

    def update(self, address: int, actual_taken: bool):
        bht_index = self._get_bht_index(address)
        history = self.bht[bht_index]
        pht_index = history % self.pht_size

        # 更新 PHT
        if actual_taken:
            self.pht[pht_index] = min(3, self.pht[pht_index] + 1)
        else:
            self.pht[pht_index] = max(0, self.pht[pht_index] - 1)

        # 更新歷史（移位並加入新結果）
        new_history = ((history << 1) | (1 if actual_taken else 0))
        self.bht[bht_index] = new_history & ((1 << self.history_bits) - 1)


class GSharePredictor(BranchPredictor):
    """
    GShare 預測器

    使用全域歷史與 PC 的 XOR 來索引 PHT
    這讓不同分支可以共享歷史資訊
    """

    def __init__(self, pht_size: int = 4096, history_bits: int = 12):
        super().__init__("GShare Predictor")
        self.pht_size = pht_size
        self.history_bits = history_bits

        # 全域歷史暫存器 (GHR)
        self.ghr: int = 0

        # PHT: Pattern History Table
        self.pht: List[int] = [1] * pht_size

    def _get_index(self, address: int) -> int:
        # XOR PC 和全域歷史
        pc_bits = (address >> 2) & ((1 << self.history_bits) - 1)
        return (pc_bits ^ self.ghr) % self.pht_size

    def predict(self, address: int) -> bool:
        index = self._get_index(address)
        return self.pht[index] >= 2

    def update(self, address: int, actual_taken: bool):
        index = self._get_index(address)

        # 更新 PHT
        if actual_taken:
            self.pht[index] = min(3, self.pht[index] + 1)
        else:
            self.pht[index] = max(0, self.pht[index] - 1)

        # 更新全域歷史
        self.ghr = ((self.ghr << 1) | (1 if actual_taken else 0))
        self.ghr &= ((1 << self.history_bits) - 1)


class TournamentPredictor(BranchPredictor):
    """
    Tournament 預測器

    結合兩個預測器，並使用選擇器決定使用哪一個
    選擇器根據過去哪個預測器較準確來調整
    """

    def __init__(self):
        super().__init__("Tournament Predictor")

        # 兩個子預測器
        self.local = LocalHistoryPredictor()
        self.gshare = GSharePredictor()

        # 選擇器（2-bit 計數器）
        # 0,1: 使用 local, 2,3: 使用 gshare
        self.selector_size = 1024
        self.selector: List[int] = [2] * self.selector_size  # 初始化偏好 gshare

    def _get_selector_index(self, address: int) -> int:
        return (address >> 2) % self.selector_size

    def predict(self, address: int) -> bool:
        sel_index = self._get_selector_index(address)

        local_pred = self.local.predict(address)
        gshare_pred = self.gshare.predict(address)

        # 根據選擇器決定使用哪個預測
        if self.selector[sel_index] >= 2:
            return gshare_pred
        else:
            return local_pred

    def update(self, address: int, actual_taken: bool):
        sel_index = self._get_selector_index(address)

        local_pred = self.local.predict(address)
        gshare_pred = self.gshare.predict(address)

        # 更新選擇器
        local_correct = (local_pred == actual_taken)
        gshare_correct = (gshare_pred == actual_taken)

        if local_correct and not gshare_correct:
            # Local 正確，gshare 錯誤 -> 偏向 local
            self.selector[sel_index] = max(0, self.selector[sel_index] - 1)
        elif gshare_correct and not local_correct:
            # Gshare 正確，local 錯誤 -> 偏向 gshare
            self.selector[sel_index] = min(3, self.selector[sel_index] + 1)

        # 更新兩個子預測器
        self.local.update(address, actual_taken)
        self.gshare.update(address, actual_taken)


def generate_loop_pattern(iterations: int = 10, loop_count: int = 100) -> List[BranchOutcome]:
    """
    產生迴圈模式的分支序列

    迴圈：執行 iterations 次後跳出
    模式：TTTT...F (iterations 個 T，最後一個 F)
    """
    outcomes = []
    base_address = 0x1000

    for loop in range(loop_count):
        for i in range(iterations):
            outcomes.append(BranchOutcome(
                address=base_address,
                taken=True
            ))
        # 最後一次不跳轉
        outcomes.append(BranchOutcome(
            address=base_address,
            taken=False
        ))

    return outcomes


def generate_random_pattern(num_branches: int = 1000,
                           taken_probability: float = 0.6) -> List[BranchOutcome]:
    """產生隨機分支模式"""
    outcomes = []
    addresses = [0x1000 + i * 4 for i in range(10)]  # 10 個不同的分支

    for _ in range(num_branches):
        addr = random.choice(addresses)
        taken = random.random() < taken_probability
        outcomes.append(BranchOutcome(address=addr, taken=taken))

    return outcomes


def generate_alternating_pattern(num_branches: int = 1000) -> List[BranchOutcome]:
    """產生交替模式：TNTNTN..."""
    outcomes = []
    base_address = 0x1000

    for i in range(num_branches):
        outcomes.append(BranchOutcome(
            address=base_address,
            taken=(i % 2 == 0)
        ))

    return outcomes


def generate_repeated_pattern(pattern: List[bool], repeats: int = 200) -> List[BranchOutcome]:
    """產生重複的自訂模式"""
    outcomes = []
    base_address = 0x1000

    for _ in range(repeats):
        for taken in pattern:
            outcomes.append(BranchOutcome(address=base_address, taken=taken))

    return outcomes


def evaluate_predictors(predictors: List[BranchPredictor],
                       outcomes: List[BranchOutcome],
                       pattern_name: str):
    """評估多個預測器在給定模式上的表現"""
    print(f"\n{'='*60}")
    print(f"分支模式: {pattern_name}")
    print(f"分支數量: {len(outcomes)}")
    print(f"{'='*60}")

    # 重置所有預測器
    for p in predictors:
        p.stats = PredictorStats()

    # 執行預測
    for outcome in outcomes:
        for predictor in predictors:
            predictor.evaluate(outcome.address, outcome.taken)

    # 印出結果
    print(f"\n{'預測器':<35}{'準確率':<15}{'正確':<10}{'錯誤'}")
    print("-" * 70)

    for p in predictors:
        print(f"{p.name:<35}{p.stats.accuracy:.2%}{'':<7}"
              f"{p.stats.correct:<10}{p.stats.incorrect}")


def demo_2bit_states():
    """展示 2-bit 預測器的狀態轉換"""
    print("=" * 60)
    print("2-bit 飽和計數器狀態轉換")
    print("=" * 60)

    print("""
狀態圖:

     ┌─────────┐    Taken    ┌─────────┐
     │ Strongly│◄────────────│  Weakly │
     │   Not   │             │   Not   │
     │  Taken  │────────────►│  Taken  │
     │  (00)   │  Not Taken  │  (01)   │
     └─────────┘             └─────────┘
          │                       │
          │ Taken            Taken│
          │                       ▼
     ┌────┴────┐             ┌─────────┐
     │ Predict │             │ Predict │
     │Not Taken│             │  Taken  │
     └─────────┘             └─────────┘
          ▲                       │
          │ Not Taken    Not Taken│
          │                       │
     ┌─────────┐             ┌─────────┐
     │  Weakly │◄────────────│ Strongly│
     │  Taken  │             │  Taken  │
     │  (10)   │────────────►│  (11)   │
     └─────────┘    Taken    └─────────┘

預測規則:
- 狀態 00, 01: 預測 Not Taken
- 狀態 10, 11: 預測 Taken
""")

    # 展示狀態轉換
    predictor = TwoBitPredictor(table_size=1)
    address = 0x1000

    print("\n狀態轉換範例:")
    print("-" * 40)

    sequence = [True, True, False, False, False, True]
    state_names = ["SN", "WN", "WT", "ST"]

    current_state = predictor.table[0]
    print(f"初始狀態: {state_names[current_state]}")

    for actual in sequence:
        pred = predictor.predict(address)
        predictor.update(address, actual)
        new_state = predictor.table[0]

        outcome = "Taken" if actual else "Not Taken"
        predicted = "T" if pred else "N"
        correct = "✓" if pred == actual else "✗"

        print(f"  實際: {outcome:<12} 預測: {predicted} {correct}  "
              f"狀態: {state_names[current_state]} -> {state_names[new_state]}")

        current_state = new_state


def main():
    """主程式"""
    print("=" * 60)
    print("    分支預測器模擬器")
    print("    Branch Predictor Simulator")
    print("=" * 60)

    # 展示 2-bit 狀態轉換
    demo_2bit_states()

    # 建立預測器
    predictors = [
        StaticPredictor(always_taken=True),
        StaticPredictor(always_taken=False),
        OneBitPredictor(),
        TwoBitPredictor(),
        LocalHistoryPredictor(),
        GSharePredictor(),
        TournamentPredictor(),
    ]

    # 測試各種分支模式

    # 1. 迴圈模式
    loop_outcomes = generate_loop_pattern(iterations=10, loop_count=100)
    evaluate_predictors(predictors, loop_outcomes, "迴圈模式 (TTTTTTTTTTF × 100)")

    # 2. 隨機模式
    random.seed(42)
    random_outcomes = generate_random_pattern(num_branches=1000, taken_probability=0.7)
    evaluate_predictors(predictors, random_outcomes, "隨機模式 (70% Taken)")

    # 3. 交替模式
    alt_outcomes = generate_alternating_pattern(num_branches=1000)
    evaluate_predictors(predictors, alt_outcomes, "交替模式 (TNTNTN...)")

    # 4. 重複自訂模式
    custom_pattern = [True, True, False, True, False]  # TTFTF
    custom_outcomes = generate_repeated_pattern(custom_pattern, repeats=200)
    evaluate_predictors(predictors, custom_outcomes, "重複模式 (TTFTF × 200)")

    print("\n" + "=" * 60)
    print("模擬完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
