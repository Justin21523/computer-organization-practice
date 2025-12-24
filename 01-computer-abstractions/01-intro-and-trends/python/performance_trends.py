#!/usr/bin/env python3
"""
效能趨勢模擬器 (Performance Trends Simulator)

本程式展示電腦效能的歷史趨勢，包括：
- 摩爾定律 (Moore's Law)
- CPU 頻率演進
- 單執行緒效能 vs 多核心效能
- 功耗限制 (Power Wall)

This program demonstrates historical computer performance trends including:
- Moore's Law (transistor count doubling)
- CPU frequency evolution
- Single-thread vs multi-core performance
- Power constraints
"""

import math
from typing import List, Tuple, Dict
from dataclasses import dataclass


@dataclass
class CPUGeneration:
    """代表一個 CPU 世代的資料 (Represents a CPU generation's data)"""
    year: int
    name: str
    transistors: int          # 電晶體數量
    frequency_mhz: float      # 頻率 (MHz)
    cores: int                # 核心數
    tdp_watts: float          # 熱設計功耗 (TDP)
    process_nm: int           # 製程 (nm)


# 歷史 CPU 資料 (Historical CPU data)
HISTORICAL_CPUS: List[CPUGeneration] = [
    CPUGeneration(1971, "Intel 4004", 2300, 0.74, 1, 0.5, 10000),
    CPUGeneration(1978, "Intel 8086", 29000, 5, 1, 1.5, 3000),
    CPUGeneration(1985, "Intel 386", 275000, 16, 1, 2, 1500),
    CPUGeneration(1993, "Pentium", 3100000, 60, 1, 15, 800),
    CPUGeneration(1999, "Pentium III", 9500000, 500, 1, 25, 250),
    CPUGeneration(2000, "Pentium 4", 42000000, 1500, 1, 75, 180),
    CPUGeneration(2004, "Pentium 4 Prescott", 125000000, 3800, 1, 115, 90),
    CPUGeneration(2006, "Core 2 Duo", 291000000, 2930, 2, 65, 65),
    CPUGeneration(2008, "Core i7 (Nehalem)", 731000000, 3200, 4, 130, 45),
    CPUGeneration(2011, "Core i7 (Sandy Bridge)", 1160000000, 3500, 4, 95, 32),
    CPUGeneration(2014, "Core i7 (Haswell)", 1400000000, 4000, 4, 84, 22),
    CPUGeneration(2017, "Core i7 (Coffee Lake)", 3000000000, 4700, 6, 95, 14),
    CPUGeneration(2020, "Ryzen 9 5950X", 10700000000, 4900, 16, 105, 7),
    CPUGeneration(2023, "Core i9-14900K", 20000000000, 6000, 24, 253, 7),
]


def moores_law_prediction(base_year: int, base_transistors: int,
                          target_year: int, doubling_years: float = 2.0) -> int:
    """
    根據摩爾定律預測電晶體數量
    Predict transistor count based on Moore's Law

    Args:
        base_year: 基準年份
        base_transistors: 基準年份的電晶體數量
        target_year: 目標年份
        doubling_years: 翻倍所需年數（經典摩爾定律為 2 年）

    Returns:
        預測的電晶體數量
    """
    years_elapsed = target_year - base_year
    doublings = years_elapsed / doubling_years
    return int(base_transistors * (2 ** doublings))


def dennard_scaling_frequency(base_freq: float, base_process: int,
                               new_process: int) -> float:
    """
    根據 Dennard Scaling 預測頻率
    Predict frequency based on Dennard Scaling

    Dennard Scaling: 當製程縮小時
    - 電壓 ∝ 尺寸
    - 頻率 ∝ 1/尺寸
    - 功耗密度維持不變

    注意：Dennard Scaling 在 2006 年左右已失效
    Note: Dennard Scaling broke down around 2006
    """
    scaling_factor = base_process / new_process
    return base_freq * scaling_factor


def calculate_power(capacitance: float, voltage: float,
                    frequency: float, activity: float = 1.0) -> float:
    """
    計算動態功耗 (Calculate dynamic power consumption)

    P_dynamic = C × V² × f × α

    Args:
        capacitance: 電容 (Farads)
        voltage: 電壓 (Volts)
        frequency: 頻率 (Hz)
        activity: 活動因子 (0-1)

    Returns:
        功耗 (Watts)
    """
    return capacitance * (voltage ** 2) * frequency * activity


def frequency_vs_power_demo():
    """
    展示頻率與功耗的關係
    Demonstrate the relationship between frequency and power
    """
    print("=" * 60)
    print("頻率 vs 功耗 示範 (Frequency vs Power Demonstration)")
    print("=" * 60)
    print()

    # 假設基準配置 (Assume base configuration)
    base_capacitance = 1e-9  # 1 nF
    base_voltage = 1.0       # 1V
    base_frequency = 1e9     # 1 GHz

    base_power = calculate_power(base_capacitance, base_voltage, base_frequency)

    print(f"基準配置 (Base configuration):")
    print(f"  電壓: {base_voltage}V, 頻率: {base_frequency/1e9}GHz")
    print(f"  功耗: {base_power:.2f}W")
    print()

    print("頻率變化對功耗的影響 (Effect of frequency on power):")
    print("-" * 40)

    for freq_mult in [0.5, 1.0, 1.5, 2.0, 2.5, 3.0]:
        # 頻率增加通常需要電壓也增加
        # Frequency increase typically requires voltage increase
        # 假設 V ∝ f^0.3 (簡化模型)
        voltage = base_voltage * (freq_mult ** 0.3)
        frequency = base_frequency * freq_mult
        power = calculate_power(base_capacitance, voltage, frequency)

        print(f"  {freq_mult}x 頻率: {frequency/1e9:.1f}GHz, "
              f"電壓: {voltage:.2f}V, 功耗: {power:.2f}W ({power/base_power:.1f}x)")

    print()
    print("結論：頻率加倍，功耗可能增加 4 倍以上！")
    print("Conclusion: Doubling frequency can increase power by 4x or more!")


def analyze_historical_trends():
    """
    分析歷史 CPU 趨勢
    Analyze historical CPU trends
    """
    print("=" * 60)
    print("歷史 CPU 趨勢分析 (Historical CPU Trend Analysis)")
    print("=" * 60)
    print()

    # 表頭
    print(f"{'年份':<6}{'CPU':<25}{'電晶體':<15}{'頻率(GHz)':<12}{'核心':<6}{'TDP(W)':<8}")
    print("-" * 72)

    for cpu in HISTORICAL_CPUS:
        transistor_str = format_number(cpu.transistors)
        freq_ghz = cpu.frequency_mhz / 1000
        print(f"{cpu.year:<6}{cpu.name:<25}{transistor_str:<15}"
              f"{freq_ghz:<12.2f}{cpu.cores:<6}{cpu.tdp_watts:<8.0f}")

    print()

    # 計算成長率
    first = HISTORICAL_CPUS[0]
    last = HISTORICAL_CPUS[-1]
    years = last.year - first.year

    transistor_growth = (last.transistors / first.transistors) ** (1/years)
    freq_growth = (last.frequency_mhz / first.frequency_mhz) ** (1/years)

    print(f"電晶體年均成長率: {(transistor_growth-1)*100:.1f}%")
    print(f"頻率年均成長率: {(freq_growth-1)*100:.1f}%")
    print()

    # 找出頻率停滯點
    print("重要轉折點 (Key Turning Points):")
    print("-" * 40)

    max_freq_cpu = max(HISTORICAL_CPUS, key=lambda x: x.frequency_mhz if x.year <= 2006 else 0)
    print(f"  單核心頻率高峰 (2004): {max_freq_cpu.name}")
    print(f"    頻率: {max_freq_cpu.frequency_mhz/1000:.1f} GHz, TDP: {max_freq_cpu.tdp_watts}W")

    first_multicore = next(cpu for cpu in HISTORICAL_CPUS if cpu.cores > 1)
    print(f"  首款多核心 CPU (2006): {first_multicore.name}")
    print(f"    核心數: {first_multicore.cores}, 較低頻率: {first_multicore.frequency_mhz/1000:.1f} GHz")


def moores_law_verification():
    """
    驗證摩爾定律
    Verify Moore's Law against historical data
    """
    print()
    print("=" * 60)
    print("摩爾定律驗證 (Moore's Law Verification)")
    print("=" * 60)
    print()

    base_cpu = HISTORICAL_CPUS[0]

    print(f"{'年份':<8}{'實際電晶體':<18}{'摩爾定律預測':<18}{'誤差':<10}")
    print("-" * 54)

    for cpu in HISTORICAL_CPUS:
        predicted = moores_law_prediction(
            base_cpu.year, base_cpu.transistors, cpu.year, doubling_years=2.0
        )
        error = (cpu.transistors - predicted) / predicted * 100

        actual_str = format_number(cpu.transistors)
        predicted_str = format_number(predicted)

        print(f"{cpu.year:<8}{actual_str:<18}{predicted_str:<18}{error:+.0f}%")

    print()
    print("摩爾定律在整體上仍然有效，但近年成長略有放緩")
    print("Moore's Law still holds overall, but growth has slowed recently")


def format_number(n: int) -> str:
    """格式化大數字 (Format large numbers)"""
    if n >= 1e9:
        return f"{n/1e9:.1f}B"
    elif n >= 1e6:
        return f"{n/1e6:.1f}M"
    elif n >= 1e3:
        return f"{n/1e3:.1f}K"
    return str(n)


def power_wall_demonstration():
    """
    展示功耗牆問題
    Demonstrate the Power Wall problem
    """
    print()
    print("=" * 60)
    print("功耗牆示範 (Power Wall Demonstration)")
    print("=" * 60)
    print()

    print("假設情境：如果繼續單純提高頻率會發生什麼？")
    print("Scenario: What if we kept increasing frequency?")
    print()

    # 以 Pentium 4 Prescott 為基準
    base_freq = 3.8  # GHz
    base_tdp = 115   # Watts

    print(f"基準: Pentium 4 Prescott (2004)")
    print(f"  頻率: {base_freq} GHz, TDP: {base_tdp}W")
    print()

    print("如果繼續提高頻率 (假設 P ∝ f³):")
    print("-" * 40)

    for target_freq in [4.0, 5.0, 6.0, 8.0, 10.0]:
        # 功耗約與頻率的三次方成正比 (電壓也需要提高)
        power = base_tdp * (target_freq / base_freq) ** 3

        status = ""
        if power > 200:
            status = "- 散熱困難!"
        if power > 500:
            status = "- 不可能冷卻!"

        print(f"  {target_freq} GHz: ~{power:.0f}W {status}")

    print()
    print("這就是為什麼 2004 年後轉向多核心發展！")
    print("This is why the industry shifted to multi-core after 2004!")


def multicore_scaling_analysis():
    """
    多核心擴展分析
    Multi-core scaling analysis
    """
    print()
    print("=" * 60)
    print("多核心擴展分析 (Multi-core Scaling Analysis)")
    print("=" * 60)
    print()

    # 應用 Amdahl's Law
    print("使用 Amdahl's Law 分析：")
    print("假設程式有 90% 可以平行化")
    print()

    parallel_fraction = 0.9

    print(f"{'核心數':<10}{'理論加速比':<15}{'效率':<10}")
    print("-" * 35)

    for cores in [1, 2, 4, 8, 16, 32, 64, 128]:
        # Amdahl's Law: Speedup = 1 / ((1-f) + f/N)
        speedup = 1 / ((1 - parallel_fraction) + parallel_fraction / cores)
        efficiency = speedup / cores * 100

        print(f"{cores:<10}{speedup:<15.2f}{efficiency:.1f}%")

    max_speedup = 1 / (1 - parallel_fraction)
    print()
    print(f"理論最大加速比 (無限核心): {max_speedup:.1f}x")
    print("即使有 10% 的序列部分，加速也有上限！")


def main():
    """主程式 (Main program)"""
    print("=" * 60)
    print("     電腦效能趨勢模擬器")
    print("     Performance Trends Simulator")
    print("=" * 60)
    print()

    # 1. 分析歷史趨勢
    analyze_historical_trends()

    # 2. 驗證摩爾定律
    moores_law_verification()

    # 3. 展示功耗牆
    power_wall_demonstration()

    # 4. 頻率與功耗關係
    frequency_vs_power_demo()

    # 5. 多核心擴展分析
    multicore_scaling_analysis()

    print()
    print("=" * 60)
    print("模擬完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
