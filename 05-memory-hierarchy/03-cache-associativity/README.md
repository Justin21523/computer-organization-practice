# 快取關聯度
**Cache Associativity**

---

## 核心概念

### 三種映射方式

| 類型 | 說明 | 優點 | 缺點 |
|------|------|------|------|
| Direct-Mapped | 每個位址只能放一個位置 | 簡單、快 | Conflict Miss 多 |
| Set-Associative | 每個位址可放 n 個位置之一 | 平衡 | 較複雜 |
| Fully-Associative | 可放任何位置 | 最少 Conflict | 最複雜、慢 |

---

## Direct-Mapped Cache

### 位址映射

```
Cache Line = (Block Address) mod (Number of Lines)

例如：8 個 Line 的 Cache
位址 0, 8, 16, 24... 都映射到 Line 0
位址 1, 9, 17, 25... 都映射到 Line 1
```

### 優缺點

```
優點：
- 硬體簡單
- 查詢快（只需比較一個 Tag）

缺點：
- Conflict Miss 嚴重
- 兩個常用位址若映射同一 Line，效能災難
```

---

## Set-Associative Cache

### n-way Set-Associative

```
將 Cache Lines 分成 Sets
每個 Set 有 n 個 Lines

例如：4-way Set-Associative
- 每個 Set 有 4 個 Lines
- 資料可放在對應 Set 的任一 Line
```

### 位址拆解

```
|<----- Tag ----->|<-- Index -->|<- Offset ->|

Index 選擇 Set
在 Set 內部用 Tag 比較所有 n 個 Lines
```

### 計算公式

```
Number of Sets = Cache Size / (Block Size × Associativity)
Index bits = log₂(Number of Sets)
```

### 範例

```
Cache = 16KB, Block = 64B, 4-way, 32-bit 位址

Sets = 16KB / (64B × 4) = 64 = 2⁶

Offset bits = log₂(64) = 6
Index bits = log₂(64) = 6
Tag bits = 32 - 6 - 6 = 20
```

---

## Fully-Associative Cache

### 特性

```
- 整個 Cache 就是一個 Set
- 沒有 Index bits（或說 Index = 0）
- 任何資料可放任何位置
- 查詢需要比較所有 Tag

|<---------- Tag ---------->|<- Offset ->|
```

### 使用場景

```
通常只用於小型 Cache：
- TLB（通常 32-128 entries）
- Victim Cache

大型 Cache 用 Fully-Associative 太貴
- 需要並行比較器
- 延遲增加
```

---

## Replacement Policy

當 Set 滿時，決定驅逐哪個 Line。

### LRU (Least Recently Used)

```
驅逐最久沒被存取的 Line

實作：
- 2-way：1 bit 記錄誰較新
- 4-way：需要更多 bits 追蹤順序
- 高 Associativity：用 Pseudo-LRU 近似

優點：利用時間局部性
缺點：硬體複雜
```

### Random

```
隨機選擇一個驅逐

優點：簡單
缺點：可能驅逐剛要用的資料

實務：效能接近 LRU，常用於 L2/L3
```

### FIFO (First In First Out)

```
驅逐最早載入的 Line

優點：實作簡單
缺點：不考慮存取頻率
```

---

## Associativity Trade-offs

### 增加 Associativity 的影響

| 面向 | 影響 |
|------|------|
| Conflict Miss | 減少 |
| Hit Time | 可能增加（更多比較） |
| 硬體成本 | 增加（比較器、MUX） |

### 典型配置

```
L1 Cache：2-way 或 4-way（速度優先）
L2 Cache：8-way 或 16-way
L3 Cache：更高 Associativity

TLB：Fully-Associative（小但重要）
```

---

## 與考試常見題型的連結

1. **位元數計算**：給定 Cache 配置，計算 Tag/Index/Offset
2. **Hit/Miss 追蹤**：追蹤 n-way 的存取結果
3. **LRU 狀態追蹤**：記錄驅逐決策

---

## 觀念檢查問題

### 問題：2-way Set-Associative 比 Direct-Mapped 好在哪？

**答案**：

```
主要優點：減少 Conflict Miss

Direct-Mapped：
- 位址 A 和 B 若映射到同一 Line
- 交替存取會 100% Miss

2-way：
- 位址 A 和 B 若映射到同一 Set
- Set 內有兩個位置，兩者可以共存
- 不會互相驅逐

缺點：
- 硬體稍複雜（需比較 2 個 Tag）
- Hit Time 可能略增
```

---

## 對應 COD 章節

本單元對應《Computer Organization and Design》第五章，
介紹不同關聯度的 Cache 設計。
