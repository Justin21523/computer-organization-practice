#!/usr/bin/env python3
"""
IEEE 754 浮點數模擬器 (IEEE 754 Floating-Point Simulator)

本程式展示：
- IEEE 754 單精度 (32-bit) 和雙精度 (64-bit) 格式
- 浮點數的編碼與解碼
- 特殊值 (NaN, Infinity, Denormalized)
- 精度問題示範

This program demonstrates:
- IEEE 754 single (32-bit) and double (64-bit) precision formats
- Encoding and decoding floating-point numbers
- Special values (NaN, Infinity, Denormalized)
- Precision issues demonstration
"""

import struct
import math
from dataclasses import dataclass
from typing import Tuple, Optional


@dataclass
class FloatComponents:
    """IEEE 754 浮點數組成 (IEEE 754 Float Components)"""
    sign: int           # 符號位 (0 或 1)
    exponent: int       # 指數欄位 (原始值)
    mantissa: int       # 尾數欄位 (原始值)
    bias: int           # 指數偏移量
    exp_bits: int       # 指數位元數
    mantissa_bits: int  # 尾數位元數

    @property
    def actual_exponent(self) -> int:
        """實際指數 = 指數欄位 - bias"""
        return self.exponent - self.bias

    @property
    def is_denormalized(self) -> bool:
        """是否為非正規化數"""
        return self.exponent == 0 and self.mantissa != 0

    @property
    def is_zero(self) -> bool:
        """是否為零"""
        return self.exponent == 0 and self.mantissa == 0

    @property
    def is_infinity(self) -> bool:
        """是否為無限大"""
        max_exp = (1 << self.exp_bits) - 1
        return self.exponent == max_exp and self.mantissa == 0

    @property
    def is_nan(self) -> bool:
        """是否為 NaN"""
        max_exp = (1 << self.exp_bits) - 1
        return self.exponent == max_exp and self.mantissa != 0


def float_to_bits(f: float) -> int:
    """
    將浮點數轉換為其二進位表示
    Convert float to its binary representation
    """
    return struct.unpack('>I', struct.pack('>f', f))[0]


def bits_to_float(bits: int) -> float:
    """
    將二進位表示轉換為浮點數
    Convert binary representation to float
    """
    return struct.unpack('>f', struct.pack('>I', bits))[0]


def double_to_bits(d: float) -> int:
    """
    將雙精度浮點數轉換為其二進位表示
    Convert double to its binary representation
    """
    return struct.unpack('>Q', struct.pack('>d', d))[0]


def bits_to_double(bits: int) -> float:
    """
    將二進位表示轉換為雙精度浮點數
    Convert binary representation to double
    """
    return struct.unpack('>d', struct.pack('>Q', bits))[0]


def decode_float32(bits: int) -> FloatComponents:
    """
    解碼 32-bit 單精度浮點數
    Decode 32-bit single precision float

    格式: | 1 bit sign | 8 bits exponent | 23 bits mantissa |
    """
    sign = (bits >> 31) & 1
    exponent = (bits >> 23) & 0xFF
    mantissa = bits & 0x7FFFFF

    return FloatComponents(
        sign=sign,
        exponent=exponent,
        mantissa=mantissa,
        bias=127,
        exp_bits=8,
        mantissa_bits=23
    )


def decode_float64(bits: int) -> FloatComponents:
    """
    解碼 64-bit 雙精度浮點數
    Decode 64-bit double precision float

    格式: | 1 bit sign | 11 bits exponent | 52 bits mantissa |
    """
    sign = (bits >> 63) & 1
    exponent = (bits >> 52) & 0x7FF
    mantissa = bits & 0xFFFFFFFFFFFFF

    return FloatComponents(
        sign=sign,
        exponent=exponent,
        mantissa=mantissa,
        bias=1023,
        exp_bits=11,
        mantissa_bits=52
    )


def encode_float32(sign: int, exponent: int, mantissa: int) -> int:
    """
    編碼 32-bit 單精度浮點數
    Encode 32-bit single precision float
    """
    return (sign << 31) | (exponent << 23) | mantissa


def float_to_decimal(comp: FloatComponents) -> float:
    """
    將 IEEE 754 組成轉換為十進位值
    Convert IEEE 754 components to decimal value

    正規化數: (-1)^sign × 1.mantissa × 2^(exponent - bias)
    非正規化: (-1)^sign × 0.mantissa × 2^(1 - bias)
    """
    if comp.is_zero:
        return -0.0 if comp.sign else 0.0

    if comp.is_infinity:
        return float('-inf') if comp.sign else float('inf')

    if comp.is_nan:
        return float('nan')

    sign_mult = -1 if comp.sign else 1

    if comp.is_denormalized:
        # 非正規化數
        mantissa_value = comp.mantissa / (1 << comp.mantissa_bits)
        exp_value = 1 - comp.bias
    else:
        # 正規化數
        mantissa_value = 1 + comp.mantissa / (1 << comp.mantissa_bits)
        exp_value = comp.exponent - comp.bias

    return sign_mult * mantissa_value * (2 ** exp_value)


def print_float_analysis(value: float, name: str = ""):
    """
    詳細分析浮點數
    Detailed analysis of a floating-point number
    """
    bits = float_to_bits(value)
    comp = decode_float32(bits)

    if name:
        print(f"\n分析: {name}")
    else:
        print(f"\n分析: {value}")
    print("-" * 50)

    # 二進位表示
    binary = format(bits, '032b')
    print(f"十進位值:     {value}")
    print(f"二進位:       {binary[0]} | {binary[1:9]} | {binary[9:]}")
    print(f"              S |   Exp    |      Mantissa")
    print()
    print(f"符號 (S):     {comp.sign} ({'負' if comp.sign else '正'})")
    print(f"指數欄位:     {comp.exponent} ({format(comp.exponent, '08b')})")
    print(f"實際指數:     {comp.exponent} - {comp.bias} = {comp.actual_exponent}")
    print(f"尾數欄位:     {comp.mantissa} ({format(comp.mantissa, '023b')})")

    # 特殊情況
    if comp.is_zero:
        print(f"類型:        零 (Zero)")
    elif comp.is_infinity:
        print(f"類型:        無限大 (Infinity)")
    elif comp.is_nan:
        print(f"類型:        NaN (Not a Number)")
    elif comp.is_denormalized:
        print(f"類型:        非正規化數 (Denormalized)")
    else:
        print(f"類型:        正規化數 (Normalized)")

    # 計算值
    calc_value = float_to_decimal(comp)
    print(f"計算值:      {calc_value}")


def demonstrate_float_format():
    """展示浮點數格式 (Demonstrate float format)"""
    print("=" * 60)
    print("IEEE 754 浮點數格式 (IEEE 754 Float Format)")
    print("=" * 60)

    print("""
單精度 (32-bit):
┌───┬────────────┬───────────────────────────────┐
│ S │  Exponent  │           Mantissa            │
│ 1 │     8      │              23               │ bits
└───┴────────────┴───────────────────────────────┘

雙精度 (64-bit):
┌───┬───────────────┬────────────────────────────────────────────────────┐
│ S │   Exponent    │                      Mantissa                      │
│ 1 │      11       │                         52                         │ bits
└───┴───────────────┴────────────────────────────────────────────────────┘
""")

    # 分析一些常見數值
    test_values = [
        (1.0, "1.0"),
        (2.0, "2.0"),
        (0.5, "0.5"),
        (-1.0, "-1.0"),
        (0.1, "0.1"),
        (3.14159, "π (近似)"),
        (0.0, "0.0"),
    ]

    for val, name in test_values:
        print_float_analysis(val, name)


def demonstrate_special_values():
    """展示特殊值 (Demonstrate special values)"""
    print()
    print("=" * 60)
    print("特殊值 (Special Values)")
    print("=" * 60)

    special_values = [
        (float('inf'), "正無限大 (+∞)"),
        (float('-inf'), "負無限大 (-∞)"),
        (float('nan'), "NaN"),
        (0.0, "正零"),
        (-0.0, "負零"),
    ]

    for val, name in special_values:
        print_float_analysis(val, name)

    # 最小正規化數和非正規化數
    print("\n極值分析:")
    print("-" * 50)

    # 最小正規化數
    min_normal_bits = encode_float32(0, 1, 0)  # exp=1, mantissa=0
    min_normal = bits_to_float(min_normal_bits)
    print(f"最小正規化數: {min_normal} = 2^-126")

    # 最大非正規化數
    max_denorm_bits = encode_float32(0, 0, 0x7FFFFF)  # exp=0, mantissa=all 1s
    max_denorm = bits_to_float(max_denorm_bits)
    print(f"最大非正規化數: {max_denorm}")

    # 最小非正規化數
    min_denorm_bits = encode_float32(0, 0, 1)  # exp=0, mantissa=1
    min_denorm = bits_to_float(min_denorm_bits)
    print(f"最小非正規化數: {min_denorm} ≈ 2^-149")

    # 最大正規化數
    max_normal_bits = encode_float32(0, 254, 0x7FFFFF)  # exp=254, mantissa=all 1s
    max_normal = bits_to_float(max_normal_bits)
    print(f"最大正規化數: {max_normal} ≈ 3.4 × 10^38")


def demonstrate_precision_issues():
    """展示精度問題 (Demonstrate precision issues)"""
    print()
    print("=" * 60)
    print("精度問題 (Precision Issues)")
    print("=" * 60)
    print()

    # 問題 1: 0.1 無法精確表示
    print("1. 0.1 無法精確表示:")
    print("-" * 40)
    val = 0.1
    print(f"   0.1 在電腦中實際存為: {val:.20f}")
    print_float_analysis(0.1, "0.1 的表示")

    # 問題 2: 累加誤差
    print("\n2. 累加誤差:")
    print("-" * 40)
    total = 0.0
    for _ in range(10):
        total += 0.1
    print(f"   0.1 加 10 次 = {total}")
    print(f"   應該是 1.0，差異 = {total - 1.0}")

    # 問題 3: 相等比較
    print("\n3. 浮點數比較問題:")
    print("-" * 40)
    a = 0.1 + 0.2
    b = 0.3
    print(f"   0.1 + 0.2 = {a}")
    print(f"   0.3       = {b}")
    print(f"   0.1 + 0.2 == 0.3 ? {a == b}")
    print(f"   差異: {abs(a - b)}")
    print()
    print("   正確做法: 使用 epsilon 比較")
    epsilon = 1e-9
    print(f"   |a - b| < {epsilon} ? {abs(a - b) < epsilon}")

    # 問題 4: 大數加小數
    print("\n4. 大數加小數精度遺失:")
    print("-" * 40)
    big = 1e10
    small = 1.0
    result = big + small - big
    print(f"   (10^10 + 1) - 10^10 = {result}")
    print(f"   應該是 1.0")

    big = 1e16
    result = big + small - big
    print(f"   (10^16 + 1) - 10^16 = {result}")
    print(f"   精度完全遺失！")


def demonstrate_rounding():
    """展示捨入模式 (Demonstrate rounding modes)"""
    print()
    print("=" * 60)
    print("捨入 (Rounding)")
    print("=" * 60)
    print()

    print("IEEE 754 定義的捨入模式:")
    print("-" * 40)
    print("1. Round to Nearest, ties to Even (預設)")
    print("2. Round toward +∞")
    print("3. Round toward -∞")
    print("4. Round toward 0 (truncation)")
    print()

    # 展示 Round to Nearest, ties to Even
    print("Round to Nearest, ties to Even 範例:")
    print("-" * 40)

    examples = [
        (2.5, "2.5"),
        (3.5, "3.5"),
        (1.5, "1.5"),
        (2.500001, "2.500001"),
    ]

    for val, name in examples:
        rounded = round(val)
        print(f"   round({name}) = {rounded}")

    print()
    print("注意: Python 的 round() 使用 'Round half to even'")
    print("      2.5 → 2 (因為 2 是偶數)")
    print("      3.5 → 4 (因為 4 是偶數)")


def demonstrate_operations():
    """展示浮點運算 (Demonstrate floating-point operations)"""
    print()
    print("=" * 60)
    print("浮點運算 (Floating-Point Operations)")
    print("=" * 60)
    print()

    # 加法
    print("1. 加法步驟:")
    print("-" * 40)
    print("   A = 1.5 × 2^4 = 24")
    print("   B = 1.25 × 2^2 = 5")
    print()
    print("   步驟 1: 對齊指數（調整較小的）")
    print("          B = 0.3125 × 2^4")
    print("   步驟 2: 尾數相加")
    print("          1.5 + 0.3125 = 1.8125")
    print("   步驟 3: 正規化（如需要）")
    print("   結果: 1.8125 × 2^4 = 29")
    print(f"   驗證: 24 + 5 = {24 + 5}")

    # 乘法
    print("\n2. 乘法步驟:")
    print("-" * 40)
    print("   A = 1.5 × 2^3 = 12")
    print("   B = 1.25 × 2^2 = 5")
    print()
    print("   步驟 1: 符號 = A_sign XOR B_sign")
    print("   步驟 2: 指數相加 = 3 + 2 = 5")
    print("   步驟 3: 尾數相乘 = 1.5 × 1.25 = 1.875")
    print("   結果: 1.875 × 2^5 = 60")
    print(f"   驗證: 12 × 5 = {12 * 5}")


def main():
    """主程式 (Main program)"""
    print("=" * 60)
    print("    IEEE 754 浮點數模擬器")
    print("    IEEE 754 Floating-Point Simulator")
    print("=" * 60)

    demonstrate_float_format()
    demonstrate_special_values()
    demonstrate_precision_issues()
    demonstrate_rounding()
    demonstrate_operations()

    print()
    print("=" * 60)
    print("模擬完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
