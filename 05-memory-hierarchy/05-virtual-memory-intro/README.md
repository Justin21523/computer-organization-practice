# 虛擬記憶體概論
**Virtual Memory Introduction**

---

## 核心概念

### 為什麼需要虛擬記憶體？

**問題 1：實體記憶體不夠**
```
程式需要 8GB，但只有 4GB RAM
→ 把部分資料放在磁碟上
```

**問題 2：多程式衝突**
```
程式 A 想用位址 0x1000
程式 B 也想用位址 0x1000
→ 每個程式有自己的位址空間
```

**問題 3：記憶體保護**
```
程式 A 不應該存取程式 B 的資料
→ 硬體強制隔離
```

### 虛擬記憶體的概念

```
每個程式有自己的「虛擬位址空間」
硬體+OS 負責將虛擬位址轉換成實體位址

程式 A 的位址 0x1000 → 實體 0x5000
程式 B 的位址 0x1000 → 實體 0x9000
```

---

## Page vs Frame

### 記憶體分割

```
虛擬記憶體分成固定大小的 Page（頁）
實體記憶體分成相同大小的 Frame（框）

典型 Page Size：4KB（也有 2MB, 1GB 的大頁）
```

### 位址分解

```
虛擬位址：|<-- VPN -->|<-- Page Offset -->|
實體位址：|<-- PPN -->|<-- Page Offset -->|

VPN = Virtual Page Number
PPN = Physical Page Number (Frame Number)
Page Offset = 頁內偏移（不變）
```

### 範例

```
32-bit 虛擬位址，4KB Page

Page Offset = log₂(4KB) = log₂(4096) = 12 bits
VPN = 32 - 12 = 20 bits

虛擬位址 0x12345678：
VPN = 0x12345
Page Offset = 0x678
```

---

## Page Table

### 基本結構

```
Page Table 是 VPN → PPN 的映射表

┌───────────┬───────────┬───────┬───────┬───────┐
│    VPN    │    PPN    │ Valid │ Dirty │ Prot  │
├───────────┼───────────┼───────┼───────┼───────┤
│     0     │    5      │   1   │   0   │  RW   │
│     1     │    3      │   1   │   1   │  RW   │
│     2     │   Disk    │   0   │   -   │  RW   │  ← 不在記憶體
│     3     │    7      │   1   │   0   │  R    │
│    ...    │   ...     │  ...  │  ...  │  ...  │
└───────────┴───────────┴───────┴───────┴───────┘
```

### Page Table Entry (PTE) 欄位

| 欄位 | 說明 |
|------|------|
| PPN | Physical Page Number（或磁碟位置） |
| Valid | 是否在實體記憶體中 |
| Dirty | 是否被修改過（Write-Back 用） |
| Reference | 最近是否被存取（LRU 用） |
| Protection | 讀/寫/執行權限 |

---

## Page Fault

### 定義

存取的 Page 不在實體記憶體中（Valid = 0）。

### 處理流程

```
1. CPU 存取虛擬位址
2. 查 Page Table，發現 Valid = 0
3. 產生 Page Fault Exception
4. OS 接管處理：
   a. 找到該 Page 在磁碟的位置
   b. 選擇一個 Victim Page 驅逐
   c. 如果 Victim 是 Dirty，先寫回磁碟
   d. 從磁碟載入需要的 Page
   e. 更新 Page Table
5. 返回並重新執行造成 Fault 的指令
```

### Page Fault 代價

```
磁碟存取時間：~10 ms = 10,000,000 ns
記憶體存取時間：~100 ns

差距：100,000 倍！

所以 Page Fault Rate 必須非常低（< 0.0001%）
```

---

## 多層 Page Table

### 問題：Page Table 太大

```
32-bit 位址，4KB Page：
VPN = 20 bits → 2²⁰ = 1M 個 entries
每個 entry 4 bytes → Page Table = 4MB

64-bit 位址更誇張！
```

### 解決：多層結構

```
兩層 Page Table 範例：

虛擬位址：
|<- L1 Index ->|<- L2 Index ->|<- Offset ->|
|     10       |      10      |     12     |

L1 Table：1024 entries，指向 L2 Tables
L2 Tables：各 1024 entries，指向實體 Frame

優點：
- 不需要的 L2 Table 不用配置
- 實際使用的記憶體小很多
```

---

## 位址轉換流程

### 完整流程

```
1. 程式存取虛擬位址 VA
2. 從 VA 提取 VPN 和 Page Offset
3. 用 VPN 查 TLB（Translation Lookaside Buffer）
4. TLB Hit：直接取得 PPN
5. TLB Miss：
   a. 查 Page Table（可能多層）
   b. 若 Valid = 0 → Page Fault
   c. 若 Valid = 1 → 更新 TLB
6. 組合 PPN + Page Offset = 實體位址 PA
7. 用 PA 存取 Cache / 記憶體
```

### 時序分析

```
TLB Hit + Cache Hit：~1-2 cycles（最快）
TLB Hit + Cache Miss：~10-100 cycles
TLB Miss + Cache Hit：~10-20 cycles
TLB Miss + Cache Miss：~100+ cycles
Page Fault：~10,000,000 cycles（災難！）
```

---

## 與考試常見題型的連結

1. **位址轉換**：給定 VA，計算 PA
2. **Page Table 大小**：計算需要多少記憶體
3. **Page Fault 分析**：追蹤存取序列的 Fault 次數

---

## 觀念檢查問題

### 問題：虛擬記憶體的三個主要好處是什麼？

**答案**：

1. **位址空間擴展**
   - 程式可使用比實體記憶體更大的空間
   - 不常用的資料放在磁碟

2. **記憶體保護**
   - 每個程式有獨立位址空間
   - 硬體強制檢查存取權限

3. **程式隔離**
   - 程式 A 無法存取程式 B 的記憶體
   - OS 可以安全地同時執行多個程式

---

## 對應 COD 章節

本單元對應《Computer Organization and Design》第五章，
介紹虛擬記憶體的基本概念與運作機制。
