# 共享記憶體多處理器
**Shared Memory Multiprocessor**

---

## 核心概念

### 共享記憶體架構

```
所有處理器看到相同的記憶體位址空間

┌──────┐  ┌──────┐  ┌──────┐  ┌──────┐
│ P0   │  │ P1   │  │ P2   │  │ P3   │
│Cache │  │Cache │  │Cache │  │Cache │
└───┬──┘  └───┬──┘  └───┬──┘  └───┬──┘
    │         │         │         │
════╪═════════╪═════════╪═════════╪════ 互連網路
                    │
             ┌──────────────┐
             │   Main       │
             │   Memory     │
             └──────────────┘

特點：
- 程式設計模型簡單（共用變數）
- 硬體需維護 Cache Coherence
- 擴展性受限於記憶體頻寬
```

### UMA vs NUMA

**UMA (Uniform Memory Access)**
```
所有處理器存取記憶體的延遲相同

┌────┐ ┌────┐ ┌────┐ ┌────┐
│ P0 │ │ P1 │ │ P2 │ │ P3 │
└──┬─┘ └──┬─┘ └──┬─┘ └──┬─┘
   └──────┴──────┴──────┘
              │
           ┌──┴──┐
           │ MEM │  ← 所有 P 存取延遲相同
           └─────┘

優點：程式設計簡單
缺點：擴展性差（記憶體成為瓶頸）
常見：小型 SMP (Symmetric Multiprocessor)
```

**NUMA (Non-Uniform Memory Access)**
```
存取本地記憶體快，存取遠端記憶體慢

┌───────────────────┐    ┌───────────────────┐
│      Node 0       │    │      Node 1       │
│ ┌────┐    ┌────┐ │    │ ┌────┐    ┌────┐ │
│ │ P0 │    │ P1 │ │    │ │ P2 │    │ P3 │ │
│ └──┬─┘    └──┬─┘ │    │ └──┬─┘    └──┬─┘ │
│    └────┬────┘   │    │    └────┬────┘   │
│         │        │    │         │        │
│    ┌────┴────┐   │    │    ┌────┴────┐   │
│    │Local MEM│   │    │    │Local MEM│   │
│    └─────────┘   │    │    └─────────┘   │
└────────┬─────────┘    └────────┬─────────┘
         │       互連網路         │
         └───────────────────────┘

存取延遲：
- 本地記憶體：~80 ns
- 遠端記憶體：~150 ns

優點：可擴展到更多處理器
缺點：需考慮資料放置（Data Placement）
```

---

## 記憶體一致性模型

### 為什麼需要一致性模型？

```
多處理器環境中，操作順序可能被重排：

CPU 0:               CPU 1:
write X = 1          while (X == 0) ;
write Y = 1          read Y

問題：CPU 1 看到 X = 1 時，Y 一定是 1 嗎？
取決於記憶體一致性模型！
```

### Sequential Consistency (SC)

```
最強的一致性模型

定義：
執行結果等同於所有處理器的操作
以某種順序交錯執行

特點：
- 直覺、易理解
- 每個處理器的操作按程式順序
- 全域存在唯一的操作順序
- 效能較差（限制最佳化）
```

### Relaxed Consistency Models

```
允許某些操作重排以提高效能

常見類型：
1. Total Store Ordering (TSO)
   - 允許 Load 超前 Store
   - x86 使用

2. Weak Ordering
   - 需要明確的 Memory Barrier
   - ARM、RISC-V 使用

3. Release Consistency
   - 區分 Acquire 和 Release 操作
```

### Memory Barrier (Fence)

```
強制特定的記憶體操作順序

// 確保 X = 1 在 Y = 1 之前完成
X = 1;
__sync_synchronize();  // Memory Barrier
Y = 1;

用途：
- 同步原語實作
- Lock-free 資料結構
- 確保可見性
```

---

## 同步機制硬體支援

### Test-and-Set (TAS)

```
原子地讀取並設定一個值

bool test_and_set(bool *lock) {
    bool old = *lock;
    *lock = true;
    return old;
}

// 以上必須是不可分割的原子操作

使用：
void acquire_lock(bool *lock) {
    while (test_and_set(lock))
        ; // spin
}

void release_lock(bool *lock) {
    *lock = false;
}
```

### Compare-and-Swap (CAS)

```
比較後有條件地交換

bool compare_and_swap(int *ptr, int expected, int new_val) {
    if (*ptr == expected) {
        *ptr = new_val;
        return true;
    }
    return false;
}

// 以上必須是原子操作

更強大：可實作 Lock-free 資料結構
```

### Load-Linked / Store-Conditional (LL/SC)

```
RISC 架構常用

LL (Load-Linked)：
- 讀取值並標記

SC (Store-Conditional)：
- 若標記仍有效，寫入成功
- 若其他處理器修改過，寫入失敗

優點：
- 避免 ABA 問題
- 更通用

// 使用 LL/SC 實作原子加法
retry:
    LL   R1, (addr)    // Load-Linked
    ADD  R1, R1, 1
    SC   R1, (addr)    // Store-Conditional
    BEQ  R1, retry     // 若失敗，重試
```

---

## Spin Lock vs Block Lock

### Spin Lock（自旋鎖）

```c
void spin_lock(int *lock) {
    while (atomic_exchange(lock, 1) == 1)
        ; // busy waiting
}

void spin_unlock(int *lock) {
    *lock = 0;
}

優點：
- 延遲低（鎖快速釋放時）
- 無 Context Switch 開銷

缺點：
- 浪費 CPU 時間
- 不適合長時間持有的鎖
```

### Block Lock（阻塞鎖）

```c
void block_lock(mutex_t *m) {
    if (!try_acquire(m)) {
        add_to_wait_queue(m);
        block_current_thread();
    }
}

優點：
- 不浪費 CPU
- 適合長時間操作

缺點：
- Context Switch 開銷
- 延遲較高
```

### 何時用哪種？

```
Spin Lock 適合：
- 鎖持有時間短
- 少量競爭
- 多核心系統

Block Lock 適合：
- 鎖持有時間長
- 競爭激烈
- 單核心系統
```

---

## 與考試常見題型的連結

1. **UMA vs NUMA**：解釋差異與適用場景
2. **一致性模型**：判斷特定執行是否符合 SC
3. **原子操作**：解釋 TAS、CAS、LL/SC 的工作原理
4. **同步機制**：使用原子操作實作 Lock

---

## 觀念檢查問題

### 問題：為什麼 NUMA 架構在大型系統中比 UMA 更常見？

**答案**：

```
UMA 的瓶頸：

1. 記憶體頻寬爭奪
   - 所有處理器共享記憶體介面
   - N 個處理器分享同樣的頻寬
   - 增加處理器 → 效能不成比例增加

2. 互連複雜度
   - 全連接需要 O(N²) 的連線
   - 集中式連接成為瓶頸

NUMA 的解決方案：

1. 本地記憶體
   - 每個節點有私有的高速記憶體
   - 大部分存取在本地完成

2. 可擴展性
   - 增加節點不會使單一元件成為瓶頸
   - 可擴展到數百甚至數千處理器

3. 實際效能
   - 若資料放置正確，大部分存取是本地的
   - 整體記憶體頻寬隨節點數增加

代價：
- 程式需要考慮資料放置
- 遠端存取延遲較高
- 作業系統需要 NUMA-aware 排程
```

---

## 對應 COD 章節

本單元對應《Computer Organization and Design》第六章，
介紹共享記憶體多處理器的架構與程式設計模型。
