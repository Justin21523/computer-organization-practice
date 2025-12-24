# Cache Coherence
**快取一致性**

---

## 核心概念

### 為什麼需要 Cache Coherence？

```
問題場景：

Initial: X = 0 in Memory

CPU 0                  CPU 1
┌─────────────┐       ┌─────────────┐
│ Cache: X=0  │       │ Cache: X=0  │
└─────────────┘       └─────────────┘
        │                   │
════════╪═══════════════════╪═══════════
              Memory: X=0

Step 1: CPU 0 writes X = 1

CPU 0                  CPU 1
┌─────────────┐       ┌─────────────┐
│ Cache: X=1  │       │ Cache: X=0  │ ← 舊值！
└─────────────┘       └─────────────┘

CPU 1 讀取 X 會得到舊值 0，而非新值 1！
這就是 Cache Coherence 問題
```

### 一致性的定義

```
Write Propagation：
- 一個處理器的寫入最終要被其他處理器看到

Write Serialization：
- 所有處理器看到對同一位址的寫入順序相同
```

---

## Snooping Protocol

### 基本原理

```
所有 Cache 監聽匯流排上的活動

┌────────┐  ┌────────┐  ┌────────┐
│ Cache0 │  │ Cache1 │  │ Cache2 │
│ Snoop  │  │ Snoop  │  │ Snoop  │
└───┬────┘  └───┬────┘  └───┬────┘
    │           │           │
════╪═══════════╪═══════════╪═══ Shared Bus
                │
         ┌──────┴──────┐
         │   Memory    │
         └─────────────┘

特點：
- 適合小規模系統
- 依賴共享匯流排
- 延遲低
```

### Write Invalidate vs Write Update

**Write Invalidate（寫入失效）**
```
寫入時，使其他 Cache 的副本失效

CPU 0 writes X = 1:
1. CPU 0 發出 Invalidate 訊息
2. 其他 Cache 將 X 標記為 Invalid
3. CPU 0 完成寫入

優點：減少匯流排流量
缺點：讀取時需重新載入
```

**Write Update（寫入更新）**
```
寫入時，更新其他 Cache 的副本

CPU 0 writes X = 1:
1. CPU 0 廣播新值
2. 其他 Cache 更新 X 的值

優點：讀取不需重新載入
缺點：匯流排流量大（每次寫入都廣播）
```

---

## MSI Protocol

### 三種狀態

```
Modified (M)：
- 此 Cache 有唯一的修改過的副本
- 與記憶體不同
- 可直接讀寫

Shared (S)：
- 此 Cache 有副本
- 可能有其他 Cache 也有
- 只能讀取

Invalid (I)：
- 此 Cache 沒有有效副本
- 需要載入才能存取
```

### 狀態轉換圖

```
              PrWr / Bus Invalidate
           ┌──────────────────────────┐
           │                          │
           ▼                          │
        ┌─────┐                   ┌───┴─┐
    ┌──►│  M  │◄──────────────────│  S  │◄──┐
    │   └──┬──┘  PrWr/BusInv      └──┬──┘   │
    │      │                         │      │
    │      │ BusRd/Flush             │      │
    │      ▼                         │      │
    │   ┌─────┐                      │      │
    │   │  S  │                      │      │
    │   └─────┘                      │      │
    │                                │      │
PrWr│                                │PrRd  │BusRd
    │                                │      │
    │      ┌─────┐                   │      │
    └──────│  I  │◄──────────────────┘      │
           └──┬──┘       BusInv             │
              │                             │
              └─────────────────────────────┘
                     PrRd / BusRd

PrRd：處理器讀取
PrWr：處理器寫入
BusRd：匯流排讀取請求
BusInv：匯流排失效請求
```

### MSI 範例

```
Initial: 所有 Cache 都是 Invalid，Memory X = 0

操作 1: CPU 0 Read X
- CPU 0: I → S（從記憶體載入）
- Cache 0: X = 0 (S)

操作 2: CPU 1 Read X
- CPU 1: I → S（從記憶體載入）
- Cache 0: X = 0 (S)
- Cache 1: X = 0 (S)

操作 3: CPU 0 Write X = 1
- CPU 0 發出 BusInv
- CPU 1: S → I（失效）
- CPU 0: S → M
- Cache 0: X = 1 (M)
- Cache 1: X = Invalid

操作 4: CPU 1 Read X
- CPU 1 發出 BusRd
- CPU 0 回應（Flush）：X = 1
- CPU 0: M → S
- CPU 1: I → S
- Cache 0: X = 1 (S)
- Cache 1: X = 1 (S)
```

---

## MESI Protocol

### 增加 Exclusive 狀態

```
MSI 的問題：
即使只有一個 Cache 有資料，寫入仍需發 BusInv

MESI 增加 Exclusive (E) 狀態：
- 只有此 Cache 有副本
- 但與記憶體相同
- 可以直接轉成 M，不需匯流排操作

四種狀態：
M (Modified)：獨佔、已修改
E (Exclusive)：獨佔、未修改
S (Shared)：共享
I (Invalid)：無效
```

### MESI 狀態轉換

```
關鍵差異：

載入時若無其他 Cache 有：
MSI:  I → S
MESI: I → E

E 狀態寫入（無匯流排操作）：
E → M（直接轉換，不需 BusInv）

這減少了單一擁有者情況的匯流排流量
```

---

## MOESI Protocol

### 增加 Owner 狀態

```
MESI 的問題：
M 狀態的 Cache 回應 BusRd 時，需寫回記憶體再變 S

MOESI 增加 Owner (O) 狀態：
- 此 Cache 負責回應請求
- 可能有其他 S 狀態的 Cache
- 記憶體可能是舊值

優點：
減少記憶體寫入（延遲寫回）

五種狀態：
M (Modified)：獨佔、已修改
O (Owner)：共享、已修改、負責回應
E (Exclusive)：獨佔、未修改
S (Shared)：共享、可能有 O 存在
I (Invalid)：無效
```

---

## Directory-Based Coherence

### 為什麼需要 Directory？

```
Snooping 的限制：
- 依賴共享匯流排
- 匯流排無法擴展到很多處理器
- 所有 Cache 都要監聽

Directory 解決方案：
- 集中記錄每個區塊的狀態
- 點對點通訊
- 可擴展到大規模系統
```

### Directory 結構

```
每個記憶體區塊對應一個 Directory Entry：

┌────────────────────────────────────┐
│            Directory Entry         │
├───────────┬────────────────────────┤
│   State   │    Sharers Bit Vector  │
│   (M/S/I) │    [P0][P1][P2]...[Pn] │
└───────────┴────────────────────────┘

例如：
State = S, Sharers = [1, 1, 0, 1]
表示 P0, P1, P3 有此區塊的共享副本
```

### Directory Protocol 操作

```
Read Miss（讀取未命中）：
1. 發送請求到 Home Node
2. Directory 檢查狀態：
   - I 或 S：直接回應資料，加入 Sharers
   - M：轉發請求到 Owner，取得資料

Write Miss（寫入未命中）：
1. 發送請求到 Home Node
2. Directory 發送 Invalidate 給所有 Sharers
3. 等待確認
4. 回應資料給請求者
5. 更新 Directory：State = M，清除 Sharers
```

---

## 與考試常見題型的連結

1. **狀態追蹤**：給定操作序列，追蹤 MSI/MESI 狀態
2. **匯流排流量分析**：比較不同協定的匯流排使用
3. **Snooping vs Directory**：解釋差異與適用場景
4. **False Sharing**：解釋並提出解決方案

---

## 觀念檢查問題

### 問題：什麼是 False Sharing？如何避免？

**答案**：

```
False Sharing 定義：
不同處理器存取同一 Cache Line 中的不同資料，
但因為 Coherence 是以 Cache Line 為單位，
導致不必要的失效和傳輸。

範例：
struct {
    int counter0;  // CPU 0 使用
    int counter1;  // CPU 1 使用
} counters;

counter0 和 counter1 在同一 Cache Line
CPU 0 寫入 counter0 會使 CPU 1 的 Line 失效
CPU 1 寫入 counter1 會使 CPU 0 的 Line 失效
即使它們存取的是「不同」的資料！

效能影響：
- 大量 Cache Miss
- 匯流排流量增加
- 嚴重影響效能

解決方案：

1. Padding（填充）
struct {
    int counter0;
    char pad0[60];  // 填充到不同 Cache Line
    int counter1;
    char pad1[60];
} counters;

2. 對齊
alignas(64) int counter0;
alignas(64) int counter1;

3. Per-Core 資料結構
每個 Core 有自己的副本，最後合併
```

---

## 對應 COD 章節

本單元對應《Computer Organization and Design》第六章，
介紹 Cache Coherence 的問題與解決方案。
