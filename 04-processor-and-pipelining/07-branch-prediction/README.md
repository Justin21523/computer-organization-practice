# 分支預測
**Branch Prediction**

---

## 核心概念

### 為什麼需要分支預測？

```
分支指令的結果要到 EX 階段才知道，但管線不能等待。

選項：
1. 每次分支都 stall 等待 → 效能損失大（分支佔 15-25%）
2. 猜測並繼續執行 → 猜對省時間，猜錯再清除
```

### Branch Penalty

```
猜錯時需要清除錯誤取得的指令（Pipeline Flush）

假設分支在 EX 解析：
- 猜錯代價 = 2 cycles（已取的 2 條指令作廢）

假設分支在 MEM 解析：
- 猜錯代價 = 3 cycles
```

---

## 靜態分支預測

### 方法 1：Always Not Taken

```
永遠預測「不跳轉」，繼續取下一條指令。

優點：簡單
缺點：迴圈準確率低（迴圈通常會跳回去）
```

### 方法 2：Always Taken

```
永遠預測「跳轉」。

優點：迴圈準確率高
缺點：需要知道跳轉目標（可能還沒計算出來）
```

### 方法 3：BTFN (Backward Taken, Forward Not Taken)

```
向後跳（負 offset）→ 預測跳轉（通常是迴圈）
向前跳（正 offset）→ 預測不跳轉（通常是 if）

準確率通常 60-70%
```

---

## 動態分支預測

根據分支的歷史行為來預測。

### 1-bit Predictor

```
記錄上次結果，預測這次一樣。

狀態：Taken (T) 或 Not Taken (N)

轉換：
- 結果是 T → 狀態變 T
- 結果是 N → 狀態變 N
```

**問題：迴圈結尾猜錯兩次**

```
for (i = 0; i < 10; i++) { ... }

分支歷史：T T T T T T T T T N
預測：     ? T T T T T T T T T
結果：     T T T T T T T T T N
正確：     ? ✓ ✓ ✓ ✓ ✓ ✓ ✓ ✓ ✗

下次進入迴圈：
分支歷史：T T T T T T T T T N | T ...
預測：                        | N（猜錯！）

每次迴圈結束和開始各猜錯一次。
```

### 2-bit Predictor（飽和計數器）

```
需要連續猜錯兩次才改變預測。

四個狀態：
- Strongly Taken (ST)
- Weakly Taken (WT)
- Weakly Not Taken (WN)
- Strongly Not Taken (SN)

狀態轉換：
        Taken           Taken
    ┌────────┐      ┌────────┐
    │   ST   ├─────►│   WT   │
    │        │◄─────┤        │
    └────────┘      └────────┘
     Not Taken       Not Taken
         │               │
         │    Taken      │
         ▼               ▼
    ┌────────┐      ┌────────┐
    │   SN   │◄─────┤   WN   │
    │        ├─────►│        │
    └────────┘      └────────┘
     Not Taken       Not Taken

預測：ST, WT → Taken
      WN, SN → Not Taken
```

**迴圈表現**：

```
for (i = 0; i < 10; i++) { ... }

狀態：ST ST ST ST ST ST ST ST ST WT ST ...
結果：T  T  T  T  T  T  T  T  T  N  T  ...
預測：T  T  T  T  T  T  T  T  T  T  T  ...
正確：✓  ✓  ✓  ✓  ✓  ✓  ✓  ✓  ✓  ✗  ✓  ...

每次迴圈只猜錯一次（結尾），比 1-bit 好！
```

### Branch History Table (BHT)

```
用 PC 的低位元作為 index，查表得到預測器。

PC[9:2] → BHT[256 entries] → 2-bit predictor

問題：不同分支可能映射到同一個 entry（aliasing）
```

### 兩級預測器 (Two-Level Predictor)

```
考慮全域分支歷史或局部分支歷史。

Global History：
- 記錄最近 n 次任何分支的結果
- 用 (PC, History) 查表

Local History：
- 記錄每個分支自己的歷史
- 用 PC 查 History，再用 History 查預測
```

### Tournament Predictor

```
同時使用多個預測器，選擇表現最好的。

例如：Global + Local + 選擇器

現代 CPU 常用：
- Intel：TAGE predictor
- 準確率可達 95%+
```

---

## Branch Target Buffer (BTB)

除了預測「是否跳轉」，還需要知道「跳到哪裡」。

```
BTB 結構：
┌─────────────┬─────────────────┬───────┐
│    Tag      │  Target Address │ Valid │
├─────────────┼─────────────────┼───────┤
│   PC[31:10] │     0x1000      │   1   │
│     ...     │      ...        │  ...  │
└─────────────┴─────────────────┴───────┘

用 PC 查 BTB：
- Hit + 預測跳轉 → 直接跳到記錄的 Target
- Miss → 計算目標地址
```

---

## 分支預測效能分析

### CPI 計算

```
分支帶來的 CPI 增加 = 分支比例 × 猜錯率 × 猜錯代價

例如：
- 分支指令佔 20%
- 預測準確率 90%（猜錯率 10%）
- 猜錯代價 2 cycles

分支 CPI = 0.20 × 0.10 × 2 = 0.04

總 CPI = 1 + 0.04 = 1.04（只考慮分支）
```

### 提高準確率的價值

```
假設分支佔 20%，猜錯代價 3 cycles：

準確率 80%：分支 CPI = 0.20 × 0.20 × 3 = 0.12
準確率 95%：分支 CPI = 0.20 × 0.05 × 3 = 0.03

CPI 差異 = 0.09，效能提升約 8%
```

---

## 與考試常見題型的連結

1. **預測器狀態追蹤**：給定分支序列，追蹤 2-bit 預測器狀態
2. **準確率計算**：計算預測準確率和 CPI
3. **比較預測方法**：1-bit vs 2-bit 的差異

---

## 觀念檢查問題

### 問題：2-bit 預測器為什麼比 1-bit 好？

**答案**：

2-bit 預測器需要連續猜錯兩次才會改變預測，這對迴圈特別有利：

```
1-bit：迴圈結束時猜錯 → 狀態變 N
       下次進入迴圈第一次又猜錯 → 狀態變 T
       每個迴圈猜錯兩次

2-bit：迴圈結束時猜錯 → 狀態從 ST 變 WT（還是預測 T）
       下次進入迴圈猜對 → 狀態回 ST
       每個迴圈只猜錯一次
```

---

## 對應 COD 章節

本單元對應《Computer Organization and Design》第四章，
介紹分支預測的各種技術。
