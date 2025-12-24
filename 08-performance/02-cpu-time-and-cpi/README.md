# CPU Time 與 CPI
**CPU Time and Cycles Per Instruction**

---

## 核心概念

### CPU Time 公式（鐵三角）

```
CPU Time = IC × CPI × T = IC × CPI / f

CPU Time：執行時間（秒）
IC：Instruction Count（指令數）
CPI：Cycles Per Instruction（每指令週期數）
T：Clock Cycle Time（週期時間）
f：Clock Rate（頻率）= 1/T
```

### 各因素的意義

| 因素 | 意義 | 影響者 |
|------|------|--------|
| IC | 程式有多少指令 | ISA、編譯器、演算法 |
| CPI | 每條指令平均花幾個週期 | CPU 設計、程式行為 |
| f | CPU 頻率 | 製程技術、設計 |

---

## 指令數 (Instruction Count)

### 影響 IC 的因素

```
1. ISA 設計
   CISC：一條指令做很多事 → IC 較小
   RISC：指令簡單 → IC 較大

2. 編譯器
   好的編譯器可以減少指令數

3. 演算法
   O(n²) vs O(n log n) 的影響巨大
```

---

## CPI (Cycles Per Instruction)

### 理想 vs 實際

```
理想管線 CPI = 1（每個週期完成一條指令）

實際 CPI > 1，因為：
- Data Hazard（Stall）
- Control Hazard（Branch Misprediction）
- Cache Miss
- Memory Access Latency
```

### 多類指令的平均 CPI

```
Average CPI = Σ (CPI_i × F_i)

CPI_i = 第 i 類指令的 CPI
F_i = 第 i 類指令的頻率（比例）
```

### 範例計算

```
指令類型    CPI    頻率
------------------------
ALU         1      50%
Load        4      20%
Store       3      10%
Branch      2      20%

Average CPI = 1×0.5 + 4×0.2 + 3×0.1 + 2×0.2
            = 0.5 + 0.8 + 0.3 + 0.4
            = 2.0
```

---

## CPI 的分解

### 來源分析

```
CPI = CPI_ideal + CPI_stall

CPI_ideal = 1（理想管線）

CPI_stall = 各種 stall 的貢獻：
- Data Hazard stalls
- Branch Misprediction penalty
- Cache Miss penalty
```

### Cache Miss 的影響

```
CPI_memory = Miss Rate × Miss Penalty × Memory Access per Instruction

例如：
- 30% 指令是 Load/Store（Memory Access = 0.3）
- Cache Miss Rate = 5%
- Miss Penalty = 100 cycles

CPI_memory = 0.05 × 100 × 0.3 = 1.5

這會讓 CPI 從 1 變成 2.5！
```

### Branch Misprediction 的影響

```
CPI_branch = Branch Frequency × Misprediction Rate × Penalty

例如：
- Branch 佔 20%
- Misprediction Rate = 10%
- Penalty = 3 cycles

CPI_branch = 0.2 × 0.1 × 3 = 0.06
```

---

## 效能改進分析

### 最佳化的效益

```
題目：
原本 CPI = 2.5
最佳化讓 Cache Miss Rate 從 10% 降到 5%
Memory Access = 0.3, Miss Penalty = 100

原本 CPI_memory = 0.10 × 100 × 0.3 = 3.0
新的 CPI_memory = 0.05 × 100 × 0.3 = 1.5

CPI 改善 = 3.0 - 1.5 = 1.5
新 CPI = 2.5 - 1.5 = 1.0（假設其他不變）

Speedup = 2.5 / 1.0 = 2.5 倍
```

### 找出瓶頸

```
CPI 分解可以找出效能瓶頸：

CPI = 1.0 (ideal)
    + 0.5 (data hazard)
    + 0.2 (branch)
    + 2.0 (cache miss)    ← 主要瓶頸！
--------------------------
    = 3.7

優先改善 Cache 效能！
```

---

## 效能比較範例

### 題目

```
Machine A：
- 頻率 2 GHz
- CPI = 2.5

Machine B：
- 頻率 3 GHz
- CPI = 4.0

執行同一程式（IC 相同），哪個快？
```

### 解答

```
CPU Time = IC × CPI / f

Time_A = IC × 2.5 / (2 × 10⁹) = IC × 1.25 × 10⁻⁹
Time_B = IC × 4.0 / (3 × 10⁹) = IC × 1.33 × 10⁻⁹

Time_A < Time_B

Machine A 較快！
頻率高不一定快，要看 CPI
```

---

## 與考試常見題型的連結

1. **CPU Time 計算**：給定 IC、CPI、頻率，算執行時間
2. **CPI 計算**：給定各類指令的 CPI 和頻率
3. **效能比較**：比較兩個不同配置的 CPU
4. **最佳化分析**：改變某因素後的效能變化

---

## 觀念檢查問題

### 問題：頻率加倍，效能一定加倍嗎？

**答案**：不一定！

```
CPU Time = IC × CPI / f

頻率 f 加倍，但如果 CPI 也增加，效能可能沒有加倍。

例如：
- 原本：f = 2GHz, CPI = 2.0
- 新的：f = 4GHz, CPI = 3.0（因為管線更長，hazard 更多）

Time_old = IC × 2.0 / 2G = IC × 1.0 × 10⁻⁹
Time_new = IC × 3.0 / 4G = IC × 0.75 × 10⁻⁹

實際加速 = 1.0 / 0.75 = 1.33 倍（不是 2 倍）
```

---

## 對應 COD 章節

本單元對應《Computer Organization and Design》第一章和第四章，
介紹 CPU 效能的量化分析方法。
