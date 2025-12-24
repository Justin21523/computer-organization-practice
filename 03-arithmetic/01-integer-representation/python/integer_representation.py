#!/usr/bin/env python3
"""
整數表示法模擬器 (Integer Representation Simulator)

本程式展示：
- 二補數表示法 (Two's Complement)
- 有號與無號整數
- 位元運算
- 溢位偵測

This program demonstrates:
- Two's complement representation
- Signed and unsigned integers
- Bitwise operations
- Overflow detection
"""

from typing import Tuple


def int_to_binary(value: int, bits: int = 32) -> str:
    """
    將整數轉換為二進位字串
    Convert integer to binary string

    Args:
        value: 整數值（有號）
        bits: 位元數

    Returns:
        二進位字串（含前綴 0b）
    """
    if value >= 0:
        binary = bin(value)[2:].zfill(bits)
    else:
        # 負數使用二補數
        binary = bin(value & ((1 << bits) - 1))[2:].zfill(bits)

    return binary


def binary_to_int_signed(binary: str) -> int:
    """
    將二進位字串轉換為有號整數
    Convert binary string to signed integer

    Uses two's complement interpretation
    """
    bits = len(binary)
    value = int(binary, 2)

    # 如果最高位是 1，則為負數
    if binary[0] == '1':
        value -= (1 << bits)

    return value


def binary_to_int_unsigned(binary: str) -> int:
    """
    將二進位字串轉換為無號整數
    Convert binary string to unsigned integer
    """
    return int(binary, 2)


def twos_complement(value: int, bits: int = 32) -> int:
    """
    計算二補數
    Calculate two's complement

    步驟 (Steps):
    1. 反轉所有位元 (Invert all bits)
    2. 加 1 (Add 1)
    """
    mask = (1 << bits) - 1
    return (~value + 1) & mask


def demonstrate_twos_complement():
    """展示二補數表示法 (Demonstrate two's complement)"""
    print("=" * 60)
    print("二補數表示法 (Two's Complement Representation)")
    print("=" * 60)
    print()

    bits = 8  # 使用 8-bit 方便展示

    print(f"使用 {bits}-bit 整數\n")

    # 展示一些數值
    values = [0, 1, 5, 127, -1, -5, -128]

    print(f"{'十進位':<10}{'二進位':<15}{'十六進位':<10}{'無號解釋':<10}")
    print("-" * 45)

    for v in values:
        binary = int_to_binary(v, bits)
        hex_val = hex(v & ((1 << bits) - 1))
        unsigned = v & ((1 << bits) - 1)
        print(f"{v:<10}{binary:<15}{hex_val:<10}{unsigned:<10}")

    print()

    # 展示二補數計算過程
    print("二補數計算範例：-5 的表示")
    print("-" * 45)
    print(f"原始值 5:    {int_to_binary(5, bits)}")
    print(f"反轉所有位元: {int_to_binary(~5, bits)}")
    print(f"加 1:        {int_to_binary(-5, bits)}")
    print()

    # 驗證：-5 + 5 = 0
    print("驗證：-5 + 5 = 0")
    five = int_to_binary(5, bits)
    neg_five = int_to_binary(-5, bits)
    result = (5 + (-5)) & ((1 << bits) - 1)
    print(f"  {five}")
    print(f"+ {neg_five}")
    print("-" * 12)
    print(f"  {int_to_binary(result, bits)} = {result}")


def demonstrate_overflow():
    """展示溢位 (Demonstrate overflow)"""
    print()
    print("=" * 60)
    print("整數溢位 (Integer Overflow)")
    print("=" * 60)
    print()

    bits = 8

    # 有號溢位
    print(f"{bits}-bit 有號整數範圍：-{2**(bits-1)} 到 {2**(bits-1)-1}")
    print()

    print("有號溢位範例：127 + 1")
    print("-" * 30)
    a, b = 127, 1
    result_binary = int_to_binary((a + b) & 0xFF, bits)
    result_signed = binary_to_int_signed(result_binary)

    print(f"  {int_to_binary(a, bits)} ({a})")
    print(f"+ {int_to_binary(b, bits)} ({b})")
    print("-" * 12)
    print(f"  {result_binary} ({result_signed})")
    print()
    print(f"結果：127 + 1 = -128 （溢位！）")
    print()

    # 無號溢位
    print(f"{bits}-bit 無號整數範圍：0 到 {2**bits - 1}")
    print()

    print("無號溢位範例：255 + 1")
    print("-" * 30)
    a, b = 255, 1
    result = (a + b) & 0xFF
    print(f"  {int_to_binary(a, bits)} ({a})")
    print(f"+ {int_to_binary(b, bits)} ({b})")
    print("-" * 12)
    print(f"  {int_to_binary(result, bits)} ({result})")
    print()
    print(f"結果：255 + 1 = 0 （溢位 wrap around！）")


def detect_overflow_signed(a: int, b: int, bits: int = 32) -> Tuple[int, bool]:
    """
    偵測有號加法溢位
    Detect signed addition overflow

    溢位條件 (Overflow conditions):
    - 正 + 正 = 負 → 溢位
    - 負 + 負 = 正 → 溢位

    Returns:
        (結果, 是否溢位)
    """
    max_val = (1 << (bits - 1)) - 1
    min_val = -(1 << (bits - 1))

    result = a + b

    # 截斷到指定位元數
    mask = (1 << bits) - 1
    truncated = result & mask
    if truncated >= (1 << (bits - 1)):
        truncated -= (1 << bits)

    # 偵測溢位
    overflow = False
    if a > 0 and b > 0 and truncated < 0:
        overflow = True
    elif a < 0 and b < 0 and truncated > 0:
        overflow = True

    return truncated, overflow


def detect_overflow_unsigned(a: int, b: int, bits: int = 32) -> Tuple[int, bool]:
    """
    偵測無號加法溢位
    Detect unsigned addition overflow

    Returns:
        (結果, 是否產生進位)
    """
    mask = (1 << bits) - 1
    result = a + b
    truncated = result & mask

    carry = result > mask

    return truncated, carry


def demonstrate_overflow_detection():
    """展示溢位偵測 (Demonstrate overflow detection)"""
    print()
    print("=" * 60)
    print("溢位偵測 (Overflow Detection)")
    print("=" * 60)
    print()

    bits = 8

    test_cases = [
        (50, 30, "正常相加"),
        (100, 50, "有號溢位"),
        (127, 1, "最大值 + 1"),
        (-100, -50, "負數溢位"),
        (-128, -1, "最小值 - 1"),
        (200, 100, "無號溢位"),
    ]

    print("有號整數測試：")
    print(f"{'A':<8}{'B':<8}{'結果':<10}{'溢位':<8}{'說明'}")
    print("-" * 50)

    for a, b, desc in test_cases:
        # 先轉為 8-bit 有號
        if a > 127:
            a = a - 256
        if b > 127:
            b = b - 256

        if a < -128 or a > 127 or b < -128 or b > 127:
            continue

        result, overflow = detect_overflow_signed(a, b, bits)
        print(f"{a:<8}{b:<8}{result:<10}{'是' if overflow else '否':<8}{desc}")

    print()
    print("無號整數測試：")
    print(f"{'A':<8}{'B':<8}{'結果':<10}{'進位':<8}{'說明'}")
    print("-" * 50)

    test_cases_unsigned = [
        (50, 30, "正常相加"),
        (200, 100, "產生進位"),
        (255, 1, "最大值 + 1"),
        (128, 128, "128 + 128"),
    ]

    for a, b, desc in test_cases_unsigned:
        result, carry = detect_overflow_unsigned(a, b, bits)
        print(f"{a:<8}{b:<8}{result:<10}{'是' if carry else '否':<8}{desc}")


def demonstrate_sign_extension():
    """展示符號擴展 (Demonstrate sign extension)"""
    print()
    print("=" * 60)
    print("符號擴展 (Sign Extension)")
    print("=" * 60)
    print()

    print("將 8-bit 值擴展為 16-bit：")
    print()

    values = [5, 127, -5, -128]

    print(f"{'8-bit':<20}{'16-bit (有號擴展)':<25}{'值'}")
    print("-" * 55)

    for v in values:
        binary_8 = int_to_binary(v, 8)
        binary_16 = int_to_binary(v, 16)
        print(f"{binary_8:<20}{binary_16:<25}{v}")

    print()
    print("說明：")
    print("- 正數：高位補 0")
    print("- 負數：高位補 1（保持負數性質）")


def demonstrate_bitwise_operations():
    """展示位元運算 (Demonstrate bitwise operations)"""
    print()
    print("=" * 60)
    print("位元運算 (Bitwise Operations)")
    print("=" * 60)
    print()

    a = 0b11001010
    b = 0b10101100
    bits = 8

    print(f"A = {int_to_binary(a, bits)} ({a})")
    print(f"B = {int_to_binary(b, bits)} ({b})")
    print()

    operations = [
        ("AND (A & B)", a & b),
        ("OR  (A | B)", a | b),
        ("XOR (A ^ B)", a ^ b),
        ("NOT (~A)", ~a & 0xFF),
        ("左移 (A << 2)", (a << 2) & 0xFF),
        ("右移 (A >> 2)", a >> 2),
    ]

    print(f"{'運算':<15}{'結果 (二進位)':<15}{'結果 (十進位)'}")
    print("-" * 45)

    for name, result in operations:
        print(f"{name:<15}{int_to_binary(result, bits):<15}{result}")

    print()
    print("常見應用：")
    print("-" * 30)

    # 取得特定位元
    bit_pos = 3
    bit_value = (a >> bit_pos) & 1
    print(f"取得第 {bit_pos} 位: {bit_value}")

    # 設定特定位元
    new_val = a | (1 << bit_pos)
    print(f"設定第 {bit_pos} 位: {int_to_binary(new_val, bits)}")

    # 清除特定位元
    new_val = a & ~(1 << bit_pos)
    print(f"清除第 {bit_pos} 位: {int_to_binary(new_val, bits)}")

    # 取得低 4 位
    mask = 0x0F
    low_4 = a & mask
    print(f"取得低 4 位: {int_to_binary(low_4, 4)} ({low_4})")


def main():
    """主程式 (Main program)"""
    print("=" * 60)
    print("    整數表示法模擬器")
    print("    Integer Representation Simulator")
    print("=" * 60)

    demonstrate_twos_complement()
    demonstrate_overflow()
    demonstrate_overflow_detection()
    demonstrate_sign_extension()
    demonstrate_bitwise_operations()

    print()
    print("=" * 60)
    print("模擬完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
