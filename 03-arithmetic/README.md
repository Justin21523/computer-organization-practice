# 算術運算
**Arithmetic for Computers**

---

## 章節概述

本章節深入探討電腦如何表示與處理數值，
包含整數的補數表示法、加減乘除的硬體實作，
以及 IEEE 754 浮點數標準。

---

## 單元列表

| 單元 | 名稱 | 重點 |
|------|------|------|
| 01 | [整數表示法](./01-integer-representation/) | 二補數、Sign Extension |
| 02 | [加法與減法](./02-addition-and-subtraction/) | 溢位偵測、進位 |
| 03 | [乘法](./03-multiplication/) | Booth's Algorithm、Wallace Tree |
| 04 | [除法](./04-division/) | Restoring/Non-Restoring Division |
| 05 | [浮點數](./05-floating-point/) | IEEE 754、特殊值、精度問題 |

---

## 核心觀念

### 二補數 (Two's Complement)
- 最常用的有號整數表示法
- 優點：加法器可同時處理有號與無號數
- 範圍：-2^(n-1) 到 2^(n-1) - 1

### 溢位 (Overflow)
- 有號數：同號相加得異號
- 無號數：進位超出位元範圍
- 處理方式因應用而異（例外 vs 忽略）

### IEEE 754 浮點數
- **單精度 (Single Precision)**：32 位元 (1 + 8 + 23)
- **雙精度 (Double Precision)**：64 位元 (1 + 11 + 52)
- 表示：(-1)^S × (1.M) × 2^(E-bias)
- 特殊值：±0, ±∞, NaN, Denormalized numbers

### ALU 設計
- 多功能單元：AND, OR, ADD, SUB, SLT
- 控制訊號選擇運算類型

---

## 與考試的關聯

- 二補數與數值的互轉
- 浮點數的位元表示解析
- 溢位判斷
- 浮點數運算的精度問題

---

## 對應 COD 內容

本章節對應《Computer Organization and Design》第三章，
涵蓋整數與浮點數的表示法，以及 ALU 的設計概念。
