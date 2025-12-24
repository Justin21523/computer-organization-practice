# Page Table 與 TLB
**Page Table and Translation Lookaside Buffer**

---

## 核心概念

### TLB 的必要性

```
問題：每次記憶體存取都需要查 Page Table
     但 Page Table 本身在記憶體中！

沒有 TLB：
1. 存取 Page Table（記憶體存取 #1）
2. 取得 PPN
3. 存取實際資料（記憶體存取 #2）

記憶體存取次數翻倍！

有 TLB：
TLB 是 Page Table 的 Cache
TLB Hit → 直接取得 PPN，只需一次記憶體存取
```

---

## TLB 結構

### 典型配置

```
┌──────────┬──────────────┬───────┬───────┬───────┐
│   VPN    │     PPN      │ Valid │ Dirty │ ASID  │
├──────────┼──────────────┼───────┼───────┼───────┤
│   0x123  │    0x456     │   1   │   0   │   5   │
│   0x789  │    0xABC     │   1   │   1   │   5   │
│   ...    │    ...       │  ...  │  ...  │  ...  │
└──────────┴──────────────┴───────┴───────┴───────┘

特點：
- 通常 Fully-Associative（小但重要）
- 32-128 entries 常見
- 有些分 I-TLB 和 D-TLB
```

### ASID (Address Space ID)

```
問題：Context Switch 時，不同程式的 VPN 可能相同

解決：加上 ASID 標識程式
- 不需要在切換程式時 flush 整個 TLB
- TLB entry 同時比較 VPN 和 ASID
```

---

## TLB 操作

### TLB Hit

```
1. 提取 VPN
2. 並行比較所有 TLB entries 的 VPN（和 ASID）
3. 找到匹配 → 取出 PPN
4. 組合 PPN + Offset = PA
5. 用 PA 存取 Cache
```

### TLB Miss

```
1. 查 Page Table（硬體或軟體）
2. 若 Page Table Hit：
   a. 取得 PPN
   b. 更新 TLB（可能驅逐舊 entry）
3. 若 Page Table Miss (Valid=0)：
   a. Page Fault
   b. OS 處理（載入 Page）
   c. 返回後重新執行
```

### 硬體 vs 軟體 TLB Miss 處理

| 方式 | 說明 | 例子 |
|------|------|------|
| Hardware Page Walk | 硬體自動查 Page Table | x86, ARM |
| Software TLB Miss | OS 軟體處理 | MIPS, RISC-V |

---

## 多層 Page Table

### 為什麼需要多層？

```
32-bit 位址，4KB Page：
- VPN = 20 bits → 2²⁰ entries = 1M entries
- 每個 entry 4 bytes → 4MB Page Table
- 每個程式 4MB！100 個程式就 400MB

64-bit 更誇張（理論上 2⁵² entries）

解決：多層結構，只配置用到的部分
```

### 兩層 Page Table 範例

```
32-bit 位址，4KB Page：

|<-- L1 Index (10) -->|<-- L2 Index (10) -->|<-- Offset (12) -->|

L1 Table (Page Directory)：
- 1024 entries
- 每個 entry 指向一個 L2 Table（或 NULL）

L2 Table (Page Table)：
- 1024 entries
- 每個 entry 指向一個 Frame

實際配置：
- L1 Table 必須存在：4KB
- L2 Tables 只配置用到的：按需配置
```

### 查詢流程

```
虛擬位址：0x12345678
L1 Index = 0x048 (bits 31-22)
L2 Index = 0x145 (bits 21-12)
Offset = 0x678 (bits 11-0)

1. 用 L1 Index 查 L1 Table，取得 L2 Table 基底地址
2. 用 L2 Index 查 L2 Table，取得 Frame Number
3. Frame Number + Offset = Physical Address
```

### x86-64 的四層 Page Table

```
48-bit 虛擬位址實際使用：

|PML4(9)|PDPT(9)|PD(9)|PT(9)|Offset(12)|

四層，每層 512 entries (9 bits)
支援 256TB 虛擬位址空間
```

---

## TLB 與 Cache 的互動

### 位址轉換時機

**Physically Indexed, Physically Tagged (PIPT)**
```
先查 TLB 轉換，再用實體位址查 Cache

優點：Cache 內容不會因 Context Switch 失效
缺點：TLB 在關鍵路徑上，延遲較大
```

**Virtually Indexed, Virtually Tagged (VIVT)**
```
直接用虛擬位址查 Cache，不用先轉換

優點：最快
缺點：
- Context Switch 要 flush Cache
- Aliasing 問題（不同 VA 指向同一 PA）
```

**Virtually Indexed, Physically Tagged (VIPT)**
```
用虛擬位址的 Index，但用實體位址的 Tag

優點：TLB 和 Cache 查詢可以並行
限制：Index bits ≤ Page Offset bits
常見於 L1 Cache
```

---

## Context Switch 處理

### TLB Flush

```
問題：切換程式時，TLB 內容屬於舊程式

方案 1：完全 Flush
- 清空所有 TLB entries
- 缺點：新程式冷啟動，大量 TLB Miss

方案 2：Tagged TLB (ASID)
- 每個 entry 標記所屬程式
- 切換時不需要 Flush
- 現代 CPU 常用
```

---

## 與考試常見題型的連結

1. **TLB 存取分析**：追蹤 Hit/Miss 序列
2. **位址轉換計算**：多層 Page Table 查詢
3. **AMAT 計算**：考慮 TLB Miss 的影響

---

## 程式碼工具

- 範例/教學用模擬器（含 demo）：`05-memory-hierarchy/06-page-table-and-tlb/python/tlb_simulator.py`
- Trace 驅動模擬器（支援 `--addresses/--addr-file`、TLB/Page LRU/FIFO、page fault/eviction 統計）：`05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py`
- 實作說明文件：`05-memory-hierarchy/06-page-table-and-tlb/docs/20251224-vm-trace-simulator.md`
- 大型 trace 記憶體優化說明（只在需要時記錄 per-access trace）：`05-memory-hierarchy/06-page-table-and-tlb/docs/20251224-large-trace-memory.md`

## 觀念檢查問題

### 問題：為什麼 TLB 通常用 Fully-Associative？

**答案**：

1. **TLB 很小**：通常只有 32-128 entries，硬體可負擔
2. **TLB Miss 代價大**：要查 Page Table（甚至 Page Fault）
3. **避免 Conflict**：Fully-Associative 沒有 Conflict Miss
4. **存取模式**：程式的 Page 存取比較隨機，Associativity 重要

---

## 對應 COD 章節

本單元對應《Computer Organization and Design》第五章，
介紹 TLB 的設計與 Page Table 的層級結構。
