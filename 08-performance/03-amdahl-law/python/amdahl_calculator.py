#!/usr/bin/env python3
"""
Amdahl's Law 計算器與視覺化
Amdahl's Law Calculator and Visualization

本程式展示：
- Amdahl's Law 計算
- Gustafson's Law 比較
- 平行化效益分析
- 最佳化策略建議

This program demonstrates Amdahl's Law and parallel speedup analysis.
"""

from dataclasses import dataclass
from typing import List, Tuple, Dict
import math


@dataclass
class SpeedupResult:
    """加速比計算結果"""
    parallel_fraction: float    # 可平行化比例
    speedup_factor: float       # 該部分的加速倍數
    overall_speedup: float      # 整體加速比
    efficiency: float           # 效率 (speedup / processors)
    theoretical_max: float      # 理論最大加速比


def amdahl_speedup(parallel_fraction: float, speedup_factor: float) -> float:
    """
    計算 Amdahl's Law 加速比

    Speedup = 1 / ((1-f) + f/S)

    Args:
        parallel_fraction: 可平行化部分的比例 (0-1)
        speedup_factor: 可平行化部分的加速倍數

    Returns:
        整體加速比
    """
    serial_fraction = 1 - parallel_fraction

    if speedup_factor <= 0:
        return 1.0

    return 1 / (serial_fraction + parallel_fraction / speedup_factor)


def amdahl_max_speedup(parallel_fraction: float) -> float:
    """
    計算 Amdahl's Law 理論最大加速比

    當加速倍數趨近無限大時：
    Speedup_max = 1 / (1 - f)

    Args:
        parallel_fraction: 可平行化部分的比例

    Returns:
        理論最大加速比
    """
    serial_fraction = 1 - parallel_fraction
    if serial_fraction <= 0:
        return float('inf')
    return 1 / serial_fraction


def gustafson_speedup(parallel_fraction: float, num_processors: int) -> float:
    """
    計算 Gustafson's Law 加速比

    Speedup = (1-f) + f × N

    假設：固定時間，增加問題規模

    Args:
        parallel_fraction: 可平行化部分的比例
        num_processors: 處理器數量

    Returns:
        加速比
    """
    serial_fraction = 1 - parallel_fraction
    return serial_fraction + parallel_fraction * num_processors


def calculate_speedup_table(parallel_fraction: float,
                           processor_counts: List[int]) -> List[SpeedupResult]:
    """
    計算不同處理器數量的加速比表格

    Args:
        parallel_fraction: 可平行化比例
        processor_counts: 處理器數量列表

    Returns:
        加速比結果列表
    """
    results = []
    max_speedup = amdahl_max_speedup(parallel_fraction)

    for n in processor_counts:
        speedup = amdahl_speedup(parallel_fraction, n)
        efficiency = speedup / n if n > 0 else 0

        results.append(SpeedupResult(
            parallel_fraction=parallel_fraction,
            speedup_factor=n,
            overall_speedup=speedup,
            efficiency=efficiency,
            theoretical_max=max_speedup
        ))

    return results


def find_required_speedup(target_overall_speedup: float,
                         parallel_fraction: float) -> float:
    """
    反向計算：給定目標加速比，求所需的平行部分加速倍數

    從 Speedup = 1 / ((1-f) + f/S) 解出 S：
    S = f / (1/Speedup - (1-f))

    Args:
        target_overall_speedup: 目標整體加速比
        parallel_fraction: 可平行化比例

    Returns:
        所需的平行部分加速倍數
    """
    serial_fraction = 1 - parallel_fraction
    denominator = 1/target_overall_speedup - serial_fraction

    if denominator <= 0:
        return float('inf')  # 不可能達到

    return parallel_fraction / denominator


def find_required_parallel_fraction(target_speedup: float,
                                   available_speedup: float) -> float:
    """
    反向計算：給定目標加速比和可用加速倍數，求所需平行化比例

    Args:
        target_speedup: 目標整體加速比
        available_speedup: 可用的加速倍數

    Returns:
        所需的平行化比例
    """
    # 從 Speedup = 1 / ((1-f) + f/S) 解出 f
    # Speedup × ((1-f) + f/S) = 1
    # Speedup × (1-f) + Speedup × f/S = 1
    # Speedup - Speedup×f + Speedup×f/S = 1
    # Speedup - f×(Speedup - Speedup/S) = 1
    # f = (Speedup - 1) / (Speedup - Speedup/S)
    # f = (Speedup - 1) / (Speedup × (1 - 1/S))

    numerator = target_speedup - 1
    denominator = target_speedup * (1 - 1/available_speedup)

    if denominator <= 0:
        return 1.0

    f = numerator / denominator
    return min(1.0, max(0.0, f))


def analyze_optimization_options(components: Dict[str, Tuple[float, float]]) -> List[Dict]:
    """
    分析多個最佳化選項

    Args:
        components: 字典 {組件名稱: (執行時間比例, 可能的加速倍數)}

    Returns:
        各選項的分析結果
    """
    results = []

    for name, (fraction, possible_speedup) in components.items():
        overall_speedup = amdahl_speedup(fraction, possible_speedup)
        improvement = (overall_speedup - 1) * 100

        results.append({
            'component': name,
            'fraction': fraction,
            'speedup_factor': possible_speedup,
            'overall_speedup': overall_speedup,
            'improvement_percent': improvement,
            'cost_effectiveness': improvement / fraction if fraction > 0 else 0
        })

    # 按效益排序
    results.sort(key=lambda x: x['overall_speedup'], reverse=True)

    return results


def print_speedup_table(parallel_fraction: float):
    """印出加速比表格"""
    print(f"\n{'='*60}")
    print(f"Amdahl's Law 加速比表格")
    print(f"可平行化比例: {parallel_fraction:.0%}")
    print(f"{'='*60}")

    processor_counts = [1, 2, 4, 8, 16, 32, 64, 128, 256, 1024]
    results = calculate_speedup_table(parallel_fraction, processor_counts)

    print(f"\n{'處理器數':<12}{'加速比':<12}{'效率':<12}{'理論最大'}")
    print("-" * 48)

    for r in results:
        print(f"{r.speedup_factor:<12}"
              f"{r.overall_speedup:<12.2f}"
              f"{r.efficiency:.1%}{'':<6}"
              f"{r.theoretical_max:.2f}")

    print(f"\n理論最大加速比: {results[0].theoretical_max:.2f}x")
    print(f"序列部分 ({1-parallel_fraction:.0%}) 限制了整體加速")


def print_amdahl_vs_gustafson(parallel_fraction: float):
    """比較 Amdahl's Law 和 Gustafson's Law"""
    print(f"\n{'='*60}")
    print("Amdahl's Law vs Gustafson's Law")
    print(f"可平行化比例: {parallel_fraction:.0%}")
    print(f"{'='*60}")

    print("""
Amdahl's Law:  Speedup = 1 / ((1-f) + f/N)
               假設：固定問題規模，看能多快完成

Gustafson's Law: Speedup = (1-f) + f × N
                 假設：固定時間，看能處理多大問題
""")

    processor_counts = [1, 2, 4, 8, 16, 64, 256]

    print(f"{'處理器數':<12}{'Amdahl':<12}{'Gustafson':<12}")
    print("-" * 36)

    for n in processor_counts:
        amdahl = amdahl_speedup(parallel_fraction, n)
        gustafson = gustafson_speedup(parallel_fraction, n)
        print(f"{n:<12}{amdahl:<12.2f}{gustafson:<12.2f}")


def demo_basic_calculation():
    """基本計算示範"""
    print("=" * 60)
    print("示範 1：基本 Amdahl's Law 計算")
    print("=" * 60)

    # 範例 1：75% 可平行化，8 核心
    f = 0.75
    n = 8

    speedup = amdahl_speedup(f, n)
    max_speedup = amdahl_max_speedup(f)

    print(f"""
題目：程式 {f:.0%} 可以平行化，使用 {n} 核心

計算：
  Speedup = 1 / ((1-{f}) + {f}/{n})
          = 1 / ({1-f} + {f/n:.4f})
          = 1 / {(1-f) + f/n:.4f}
          = {speedup:.2f}x

理論最大值 = 1 / (1-{f}) = {max_speedup:.2f}x
""")


def demo_reverse_calculation():
    """反向計算示範"""
    print("\n" + "=" * 60)
    print("示範 2：反向計算")
    print("=" * 60)

    # 希望整體加速 4 倍，90% 可改進，需要多少加速？
    target = 4.0
    f = 0.9

    required_s = find_required_speedup(target, f)

    print(f"""
題目：希望整體加速 {target}x，{f:.0%} 可改進，需要多少加速？

計算：
  {target} = 1 / ((1-{f}) + {f}/S)
  S = {f} / (1/{target} - (1-{f}))
  S = {required_s:.2f}

驗證：
  Speedup = 1 / ({1-f} + {f}/{required_s:.2f})
          = {amdahl_speedup(f, required_s):.2f}x
""")


def demo_optimization_analysis():
    """最佳化分析示範"""
    print("\n" + "=" * 60)
    print("示範 3：最佳化選項分析")
    print("=" * 60)

    # 假設系統各組件的執行時間比例和可能的加速
    components = {
        "CPU 運算": (0.3, 10),      # 30% 時間，可加速 10x
        "記憶體存取": (0.5, 2),     # 50% 時間，可加速 2x
        "I/O 操作": (0.2, 1.5),     # 20% 時間，可加速 1.5x
    }

    print("\n系統組件分析：")
    print("-" * 60)
    print(f"{'組件':<15}{'時間比例':<12}{'可能加速':<12}{'整體加速':<12}")
    print("-" * 60)

    results = analyze_optimization_options(components)

    for r in results:
        print(f"{r['component']:<15}"
              f"{r['fraction']:.0%}{'':<8}"
              f"{r['speedup_factor']}x{'':<9}"
              f"{r['overall_speedup']:.2f}x")

    print(f"""
結論：
- 改善記憶體存取（佔 50%）只能加速 2 倍，但整體效益最大
- 改善 CPU 運算（佔 30%）可加速 10 倍，但整體效益較小
- 應該優先改善佔比大的部分，即使可能的加速較小
""")


def demo_multicore_limits():
    """多核心限制示範"""
    print("\n" + "=" * 60)
    print("示範 4：多核心的極限")
    print("=" * 60)

    # 不同序列比例的影響
    serial_fractions = [0.01, 0.05, 0.10, 0.20]

    print("\n假設程式只有 X% 必須序列執行：")
    print("-" * 60)

    for serial in serial_fractions:
        parallel = 1 - serial
        max_speedup = amdahl_max_speedup(parallel)

        print(f"\n序列部分 = {serial:.0%}:")
        print(f"  理論最大加速: {max_speedup:.1f}x")

        # 達到 90% 理論最大需要多少核心？
        target_90 = max_speedup * 0.9

        # 二分搜尋找核心數
        for n in [2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 10000]:
            speedup = amdahl_speedup(parallel, n)
            if speedup >= target_90:
                print(f"  達到 90% 理論最大需要: ~{n} 核心")
                break


def print_ascii_chart(parallel_fraction: float):
    """印出 ASCII 圖表"""
    print("\n" + "=" * 60)
    print(f"加速比圖表 (f = {parallel_fraction:.0%})")
    print("=" * 60)

    max_speedup = amdahl_max_speedup(parallel_fraction)
    max_display = min(max_speedup, 50)

    processor_counts = [1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024]

    print(f"\n處理器  加速比  {'|' + '-' * 40 + '|':<43} 理論最大")
    print("-" * 70)

    for n in processor_counts:
        speedup = amdahl_speedup(parallel_fraction, n)
        bar_length = int(speedup / max_display * 40)
        bar = "█" * bar_length

        print(f"{n:>5}   {speedup:>6.2f}  |{bar:<40}| {max_speedup:.1f}")

    print("-" * 70)
    print(f"{'':>13}  0{' ' * 18}加速比{' ' * 17}{max_display:.0f}")


def main():
    """主程式"""
    print("=" * 60)
    print("    Amdahl's Law 計算器")
    print("    Amdahl's Law Calculator")
    print("=" * 60)

    demo_basic_calculation()
    demo_reverse_calculation()
    demo_optimization_analysis()

    print_speedup_table(0.95)
    print_speedup_table(0.75)

    print_amdahl_vs_gustafson(0.90)

    demo_multicore_limits()

    print_ascii_chart(0.95)
    print_ascii_chart(0.75)

    print("\n" + "=" * 60)
    print("計算完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
