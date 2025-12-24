#!/usr/bin/env python3
"""
除法器演算法模擬器
Division Algorithm Simulator

本程式模擬多種除法演算法：
- 還原除法 (Restoring Division)
- 非還原除法 (Non-Restoring Division)
- SRT 除法
- Newton-Raphson 除法

This program simulates various division algorithms used in hardware.
"""

from dataclasses import dataclass
from typing import List, Tuple, Optional
from enum import Enum


@dataclass
class DivisionStep:
    """除法步驟記錄"""
    step: int
    remainder: int
    quotient: int
    action: str
    description: str


@dataclass
class DivisionResult:
    """除法結果"""
    dividend: int       # 被除數
    divisor: int        # 除數
    quotient: int       # 商
    remainder: int      # 餘數
    steps: List[DivisionStep]
    algorithm: str


def restoring_division(dividend: int, divisor: int, bits: int = 8) -> DivisionResult:
    """
    還原除法 (Restoring Division)

    最基本的硬體除法演算法。

    原理：
    1. 將餘數左移
    2. 嘗試減去除數
    3. 如果結果為負，還原（加回除數），商位設為 0
    4. 如果結果為正，商位設為 1

    硬體實作：
    - 使用 2n-bit 暫存器存放餘數
    - 除數存在另一個暫存器
    - 商逐位產生
    """
    if divisor == 0:
        raise ValueError("除數不能為零")

    # 處理負數（這裡簡化為無號數除法）
    sign_q = 1 if (dividend >= 0) == (divisor >= 0) else -1
    sign_r = 1 if dividend >= 0 else -1

    dividend = abs(dividend)
    divisor = abs(divisor)

    steps = []

    # 初始化
    # 餘數初始為被除數，放在 2n-bit 暫存器的低位
    remainder = dividend
    quotient = 0

    print(f"\n{'='*60}")
    print(f"還原除法 (Restoring Division)")
    print(f"{'='*60}")
    print(f"被除數: {dividend} ({dividend:0{bits}b})")
    print(f"除數:   {divisor} ({divisor:0{bits}b})")
    print(f"位元數: {bits}")
    print(f"\n{'步驟':<6}{'餘數':<20}{'商':<15}{'動作':<15}")
    print("-" * 60)

    # 初始狀態
    print(f"{'初始':<6}{remainder:0{2*bits}b}  {quotient:0{bits}b}  {'初始化':<15}")

    for i in range(bits):
        # 1. 左移餘數
        remainder = remainder << 1
        step_desc = f"左移, "

        # 2. 嘗試減去除數（從高位減）
        trial = remainder - (divisor << bits)

        if trial >= 0:
            # 3a. 結果非負：接受減法結果，商位 = 1
            remainder = trial
            quotient = (quotient << 1) | 1
            step_desc += f"R-D≥0, Q[{bits-1-i}]=1"
            action = "減法成功"
        else:
            # 3b. 結果為負：還原（不改變餘數），商位 = 0
            quotient = quotient << 1
            step_desc += f"R-D<0, 還原, Q[{bits-1-i}]=0"
            action = "還原"

        step = DivisionStep(
            step=i+1,
            remainder=remainder >> bits,
            quotient=quotient,
            action=action,
            description=step_desc
        )
        steps.append(step)

        print(f"{i+1:<6}{remainder:0{2*bits}b}  {quotient:0{bits}b}  {step_desc}")

    # 取出最終餘數（高 n 位）
    final_remainder = remainder >> bits
    final_quotient = quotient

    # 恢復符號
    final_quotient *= sign_q
    final_remainder *= sign_r

    print("-" * 60)
    print(f"結果: {dividend} ÷ {divisor} = {final_quotient} ... {final_remainder}")
    print(f"驗證: {final_quotient} × {divisor} + {final_remainder} = {final_quotient * divisor + final_remainder}")

    return DivisionResult(
        dividend=dividend,
        divisor=divisor,
        quotient=final_quotient,
        remainder=final_remainder,
        steps=steps,
        algorithm="Restoring Division"
    )


def non_restoring_division(dividend: int, divisor: int, bits: int = 8) -> DivisionResult:
    """
    非還原除法 (Non-Restoring Division)

    改進的除法演算法，不需要還原操作。

    原理：
    - 如果餘數為正：左移後減除數
    - 如果餘數為負：左移後加除數
    - 最後如果餘數為負，需要修正

    優點：
    - 每步只需要一次加法或減法
    - 比還原除法更快
    """
    if divisor == 0:
        raise ValueError("除數不能為零")

    dividend = abs(dividend)
    divisor = abs(divisor)

    steps = []

    print(f"\n{'='*60}")
    print(f"非還原除法 (Non-Restoring Division)")
    print(f"{'='*60}")
    print(f"被除數: {dividend}")
    print(f"除數:   {divisor}")
    print(f"\n{'步驟':<6}{'餘數':<15}{'商':<12}{'動作':<20}")
    print("-" * 60)

    # 初始化
    # A: 餘數（有號）
    # Q: 商
    A = 0
    Q = dividend
    M = divisor

    # 使用有號數運算
    mask = (1 << bits) - 1

    print(f"{'初始':<6}A={A:<8}  Q={Q:<8}  {'初始化'}")

    for i in range(bits):
        # 1. 左移 [A, Q]
        A = ((A << 1) | ((Q >> (bits-1)) & 1)) & ((1 << (bits+1)) - 1)
        Q = (Q << 1) & mask

        # 判斷 A 的符號（用最高位）
        A_signed = A if A < (1 << bits) else A - (1 << (bits+1))

        if A_signed >= 0:
            # A 為正：減除數
            A = (A - M) & ((1 << (bits+1)) - 1)
            action = f"A≥0, A=A-M"
        else:
            # A 為負：加除數
            A = (A + M) & ((1 << (bits+1)) - 1)
            action = f"A<0, A=A+M"

        # 更新 A 的有號值
        A_signed = A if A < (1 << bits) else A - (1 << (bits+1))

        # 設定商位
        if A_signed >= 0:
            Q = Q | 1
            action += ", Q[0]=1"
        else:
            action += ", Q[0]=0"

        step = DivisionStep(
            step=i+1,
            remainder=A_signed,
            quotient=Q,
            action=action,
            description=""
        )
        steps.append(step)

        print(f"{i+1:<6}A={A_signed:<8}  Q={Q:<8}  {action}")

    # 修正：如果最終餘數為負，需要加上除數
    final_A = A if A < (1 << bits) else A - (1 << (bits+1))
    if final_A < 0:
        final_A += M
        print(f"{'修正':<6}A={final_A:<8}  {'餘數為負，加回除數'}")

    final_quotient = Q
    final_remainder = final_A

    print("-" * 60)
    print(f"結果: {dividend} ÷ {divisor} = {final_quotient} ... {final_remainder}")
    print(f"驗證: {final_quotient} × {divisor} + {final_remainder} = {final_quotient * divisor + final_remainder}")

    return DivisionResult(
        dividend=dividend,
        divisor=divisor,
        quotient=final_quotient,
        remainder=final_remainder,
        steps=steps,
        algorithm="Non-Restoring Division"
    )


def long_division_demo(dividend: int, divisor: int):
    """
    長除法展示（類似手算）

    展示傳統的長除法過程，幫助理解硬體除法的原理。
    """
    if divisor == 0:
        raise ValueError("除數不能為零")

    print(f"\n{'='*60}")
    print(f"長除法展示 (手算方式)")
    print(f"{'='*60}")

    print(f"\n    {dividend} ÷ {divisor} = ?\n")

    # 轉換為字串處理
    dividend_str = str(dividend)
    quotient_digits = []
    current = 0

    print(f"        {'_' * (len(dividend_str) + 2)}")
    print(f"   {divisor} ) {dividend}")
    print()

    for i, digit in enumerate(dividend_str):
        # 帶下一位
        current = current * 10 + int(digit)

        # 計算這一位的商
        q = current // divisor
        quotient_digits.append(str(q))

        # 計算餘數
        product = q * divisor
        remainder = current - product

        print(f"   帶下 {digit}: {current}")
        print(f"   {q} × {divisor} = {product}")
        print(f"   餘數: {remainder}")
        print()

        current = remainder

    quotient = int(''.join(quotient_digits))
    remainder = current

    print("-" * 40)
    print(f"   商:  {quotient}")
    print(f"   餘數: {remainder}")
    print(f"\n   驗證: {quotient} × {divisor} + {remainder} = {quotient * divisor + remainder}")


def newton_raphson_division(dividend: float, divisor: float,
                           iterations: int = 5) -> Tuple[float, List[float]]:
    """
    Newton-Raphson 除法

    使用迭代方法計算 1/D，然後乘以 N 得到 N/D。

    原理：
    求 1/D，即找 f(x) = 1/x - D = 0 的根
    Newton-Raphson: x_{n+1} = x_n - f(x_n)/f'(x_n)
                           = x_n - (1/x_n - D) / (-1/x_n^2)
                           = x_n * (2 - D * x_n)

    優點：
    - 收斂速度快（二次收斂）
    - 適合浮點數除法
    - 可以流水線化
    """
    print(f"\n{'='*60}")
    print(f"Newton-Raphson 除法")
    print(f"{'='*60}")
    print(f"計算: {dividend} / {divisor}")
    print(f"\n公式: x_{'{n+1}'} = x_n × (2 - D × x_n)")

    if divisor == 0:
        raise ValueError("除數不能為零")

    D = divisor
    N = dividend

    # 初始近似值（通常用查表得到）
    # 這裡簡單地用 1/D 的粗略估計
    x = 1.0 / (2 ** (len(bin(int(abs(D)))) - 2))  # 簡化的初始估計
    if D < 0:
        x = -x

    approximations = [x]

    print(f"\n{'迭代':<8}{'近似值 x':<20}{'誤差':<20}")
    print("-" * 50)

    exact = 1.0 / D
    print(f"{'初始':<8}{x:<20.10f}{abs(x - exact):<20.10e}")

    for i in range(iterations):
        # Newton-Raphson 迭代
        x = x * (2 - D * x)
        approximations.append(x)

        error = abs(x - exact)
        print(f"{i+1:<8}{x:<20.10f}{error:<20.10e}")

    result = N * x
    print("-" * 50)
    print(f"\n結果: {N} / {D} ≈ {N} × {x:.10f} = {result:.10f}")
    print(f"精確值: {N / D:.10f}")
    print(f"誤差: {abs(result - N/D):.2e}")

    return result, approximations


def goldschmidt_division(dividend: float, divisor: float,
                        iterations: int = 5) -> float:
    """
    Goldschmidt 除法

    另一種迭代除法，同時更新分子和分母。

    原理：
    N/D = (N × F) / (D × F)
    選擇 F 使得 D × F 趨近於 1

    F = 2 - D（當 D 接近 1 時）

    優點：
    - 分子分母可以同時計算（更好的並行性）
    - 適合硬體實現
    """
    print(f"\n{'='*60}")
    print(f"Goldschmidt 除法")
    print(f"{'='*60}")
    print(f"計算: {dividend} / {divisor}")

    if divisor == 0:
        raise ValueError("除數不能為零")

    # 正規化到 [0.5, 1) 範圍
    N = dividend
    D = divisor

    # 簡化：假設 D 已經在合適範圍
    # 實際硬體會先正規化

    print(f"\n{'迭代':<8}{'N':<20}{'D':<20}{'F':<15}")
    print("-" * 65)

    for i in range(iterations):
        F = 2 - D
        N = N * F
        D = D * F

        print(f"{i+1:<8}{N:<20.10f}{D:<20.10f}{F:<15.10f}")

    print("-" * 65)
    print(f"\n結果: {dividend} / {divisor} ≈ {N:.10f}")
    print(f"精確值: {dividend / divisor:.10f}")
    print(f"誤差: {abs(N - dividend/divisor):.2e}")

    return N


def analyze_division_performance():
    """分析除法器效能"""
    print(f"\n{'='*60}")
    print("除法器效能分析")
    print(f"{'='*60}")

    print("""
┌─────────────────────┬───────────────┬────────────────┬────────────────┐
│ 演算法              │ 每次迭代      │ 總延遲 (n-bit) │ 收斂速度       │
├─────────────────────┼───────────────┼────────────────┼────────────────┤
│ 還原除法            │ 1 減法+比較   │ O(n)           │ 每次 1 bit     │
│ (Restoring)         │ (+可能加法)   │                │                │
├─────────────────────┼───────────────┼────────────────┼────────────────┤
│ 非還原除法          │ 1 加/減法     │ O(n)           │ 每次 1 bit     │
│ (Non-Restoring)     │               │                │                │
├─────────────────────┼───────────────┼────────────────┼────────────────┤
│ SRT 除法            │ 1 加/減法     │ O(n/k)         │ 每次 k bits    │
│ (基數 2^k)          │ + 查表        │                │                │
├─────────────────────┼───────────────┼────────────────┼────────────────┤
│ Newton-Raphson      │ 2 乘法+1 減法 │ O(log n)       │ 二次收斂       │
│                     │               │                │ (位數倍增)     │
├─────────────────────┼───────────────┼────────────────┼────────────────┤
│ Goldschmidt         │ 2 乘法        │ O(log n)       │ 二次收斂       │
│                     │ (可並行)      │                │                │
└─────────────────────┴───────────────┴────────────────┴────────────────┘

現代處理器通常使用：
1. 整數除法：SRT 除法（基數 4 或更高）
2. 浮點數除法：Newton-Raphson 或 Goldschmidt

SRT 除法說明：
- Intel Pentium 使用基數 4 的 SRT
- 著名的 Pentium FDIV bug 就是 SRT 查表錯誤

為什麼除法比乘法慢：
- 乘法可以用 Wallace Tree 並行化
- 除法本質上是序列的（後一位依賴前一位結果）
- 現代 CPU：乘法 3-5 週期，除法 10-40 週期
""")


def demo_signed_division():
    """展示有號數除法"""
    print(f"\n{'='*60}")
    print("有號數除法")
    print(f"{'='*60}")

    cases = [
        (7, 2),      #  7 /  2 =  3 ... 1
        (-7, 2),     # -7 /  2 = -3 ...-1 (truncate toward zero)
        (7, -2),     #  7 / -2 = -3 ... 1
        (-7, -2),    # -7 / -2 =  3 ...-1
    ]

    print("\n有號數除法規則（截斷向零）:")
    print("-" * 50)
    print(f"{'被除數':<10}{'除數':<10}{'商':<10}{'餘數':<10}{'驗證'}")
    print("-" * 50)

    for dividend, divisor in cases:
        # Python 的 // 是向下取整，這裡用 int() 截斷
        if dividend * divisor >= 0:
            quotient = dividend // divisor
        else:
            quotient = -(abs(dividend) // abs(divisor))

        # 餘數符號與被除數相同
        remainder = dividend - quotient * divisor

        verify = quotient * divisor + remainder
        print(f"{dividend:<10}{divisor:<10}{quotient:<10}{remainder:<10}{verify}")

    print(f"""
規則：
1. 商的符號 = 被除數符號 XOR 除數符號
2. 餘數的符號 = 被除數符號
3. |商| = |被除數| / |除數|
4. |餘數| = |被除數| mod |除數|

硬體實作：
1. 取絕對值做無號除法
2. 根據原始符號調整結果符號
""")


def main():
    """主程式"""
    print("=" * 60)
    print("    除法器演算法模擬器")
    print("    Division Algorithm Simulator")
    print("=" * 60)

    # 基本長除法展示
    long_division_demo(156, 12)

    # 還原除法
    restoring_division(156, 12, bits=8)

    # 非還原除法
    non_restoring_division(156, 12, bits=8)

    # Newton-Raphson 除法
    newton_raphson_division(156.0, 12.0, iterations=6)

    # Goldschmidt 除法
    goldschmidt_division(156.0, 12.0, iterations=6)

    # 有號數除法
    demo_signed_division()

    # 效能分析
    analyze_division_performance()

    print("\n" + "=" * 60)
    print("模擬完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
