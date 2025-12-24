# 同步機制
**Synchronization**

---

## 核心概念

### 為什麼需要同步？

```
多執行緒存取共享資料時的 Race Condition：

Thread 0:           Thread 1:
read count  (0)     read count  (0)
add 1               add 1
write count (1)     write count (1)

預期：count = 2
實際：count = 1（Lost Update）

需要同步機制確保正確性
```

### 同步的類型

```
1. Mutual Exclusion（互斥）
   - 確保同一時間只有一個執行緒在 Critical Section
   - 使用 Lock / Mutex

2. Barrier（屏障）
   - 所有執行緒到達某點才能繼續
   - 用於平行演算法的同步點

3. Condition Synchronization（條件同步）
   - 等待特定條件成立
   - 使用 Condition Variable
```

---

## Lock（鎖）

### 基本 Lock 介面

```c
void lock_acquire(lock_t *lock);   // 取得鎖
void lock_release(lock_t *lock);   // 釋放鎖

// 使用模式
lock_acquire(&lock);
// Critical Section
// 存取共享資料
lock_release(&lock);
```

### Spin Lock 實作

**Test-and-Set**
```c
void spin_lock_tas(int *lock) {
    while (test_and_set(lock) == 1)
        ; // 忙等
}

void spin_unlock(int *lock) {
    *lock = 0;
}

問題：
- 大量 Cache Invalidation
- 每次 TAS 都是寫入操作
- 競爭時效能很差
```

**Test-and-Test-and-Set (TTAS)**
```c
void spin_lock_ttas(int *lock) {
    while (1) {
        while (*lock == 1)  // 只讀取，在 Cache 中 spin
            ;
        if (test_and_set(lock) == 0)
            return;  // 成功取得鎖
    }
}

優點：
- 在 Cache 中 spin（讀取是共享的）
- 減少匯流排流量
```

**Ticket Lock**
```c
typedef struct {
    atomic_int next_ticket;
    atomic_int now_serving;
} ticket_lock_t;

void ticket_lock_acquire(ticket_lock_t *lock) {
    int my_ticket = atomic_fetch_add(&lock->next_ticket, 1);
    while (lock->now_serving != my_ticket)
        ;
}

void ticket_lock_release(ticket_lock_t *lock) {
    lock->now_serving++;
}

優點：
- 公平性（FIFO 順序）
- 避免飢餓

缺點：
- 所有等待者同時看到 now_serving 改變
- 仍有大量 Cache Invalidation
```

**MCS Lock**
```c
// 每個執行緒有自己的節點
typedef struct mcs_node {
    struct mcs_node *next;
    int locked;
} mcs_node_t;

// 在自己的節點上 spin
// 只有前一個持有者會修改它

優點：
- 每個等待者在自己的變數上 spin
- 減少 Cache 競爭
- 可擴展性好
```

---

## Barrier（屏障）

### 基本概念

```
所有執行緒必須到達 Barrier 才能繼續

Thread 0    Thread 1    Thread 2
   │           │           │
   ▼           ▼           ▼
[Work A]    [Work A]    [Work A]
   │           │           │
   ▼           │           │
═══╪═══════════╪═══════════╪═══ Barrier
   │ (wait)    │ (wait)    │
   │           ▼           │
   │ (wait) [arrive]       │
   │           │ (wait)    ▼
   │           │ (wait) [arrive]
   ▼           ▼           ▼
[Continue] [Continue] [Continue]
```

### Centralized Barrier

```c
typedef struct {
    atomic_int count;
    int total;
    atomic_int sense;  // 避免重複使用問題
} barrier_t;

thread_local int local_sense = 0;

void barrier(barrier_t *b) {
    local_sense = !local_sense;

    if (atomic_fetch_add(&b->count, 1) == b->total - 1) {
        // 最後到達的執行緒
        b->count = 0;
        b->sense = local_sense;  // 釋放所有等待者
    } else {
        while (b->sense != local_sense)
            ;  // spin
    }
}

問題：
- 所有執行緒在同一變數上 spin
- 不適合大規模系統
```

### Tree Barrier

```
使用樹狀結構減少競爭

          ┌───┐
          │Top│
          └─┬─┘
      ┌────┴────┐
    ┌─┴─┐     ┌─┴─┐
    │   │     │   │
    └─┬─┘     └─┬─┘
   ┌──┴──┐   ┌──┴──┐
  P0    P1  P2    P3

優點：
- O(log N) 競爭而非 O(N)
- 更好的可擴展性
```

---

## Condition Variable

### 基本概念

```
等待特定條件成立，而非忙等

典型用法：
mutex_lock(&m);
while (!condition)
    cond_wait(&cv, &m);  // 原子地釋放鎖並等待
// condition 成立
mutex_unlock(&m);

喚醒：
mutex_lock(&m);
condition = true;
cond_signal(&cv);  // 或 cond_broadcast
mutex_unlock(&m);
```

### Producer-Consumer 範例

```c
int buffer[N];
int count = 0;
mutex_t mutex;
cond_t not_empty, not_full;

void producer(int item) {
    mutex_lock(&mutex);
    while (count == N)  // Buffer 滿了
        cond_wait(&not_full, &mutex);
    buffer[count++] = item;
    cond_signal(&not_empty);  // 通知消費者
    mutex_unlock(&mutex);
}

int consumer() {
    mutex_lock(&mutex);
    while (count == 0)  // Buffer 空了
        cond_wait(&not_empty, &mutex);
    int item = buffer[--count];
    cond_signal(&not_full);  // 通知生產者
    mutex_unlock(&mutex);
    return item;
}
```

---

## Lock-Free 程式設計

### 為什麼要 Lock-Free？

```
Lock 的問題：
1. Priority Inversion（優先權反轉）
2. Deadlock 風險
3. 持有者被 preempt 時其他執行緒卡住

Lock-Free 優點：
- 至少一個執行緒能進展
- 沒有 Deadlock
```

### Lock-Free Stack

```c
typedef struct node {
    int value;
    struct node *next;
} node_t;

node_t *top;  // atomic

void push(int value) {
    node_t *new_node = malloc(sizeof(node_t));
    new_node->value = value;
    do {
        new_node->next = top;
    } while (!CAS(&top, new_node->next, new_node));
}

int pop() {
    node_t *old_top;
    do {
        old_top = top;
        if (old_top == NULL) return EMPTY;
    } while (!CAS(&top, old_top, old_top->next));
    int value = old_top->value;
    free(old_top);  // 注意：需要小心處理
    return value;
}
```

### ABA 問題

```
Lock-Free 的隱患：

Thread 0:              Thread 1:
pop() 開始
old_top = A
(被中斷)
                      pop() - 取出 A
                      pop() - 取出 B
                      push(A) - A 回來了
繼續 pop()
CAS(&top, A, A->next)  // 成功！但 A->next 已經不對了

問題：A 的位址相同，但內容可能不同

解決：
1. 使用 LL/SC
2. 版本號（Double-width CAS）
3. Hazard Pointers
```

---

## 與考試常見題型的連結

1. **Lock 實作**：使用原子操作實作 Spin Lock
2. **Barrier 實作**：設計正確的 Barrier 同步
3. **正確性分析**：判斷同步程式是否正確
4. **效能分析**：比較不同 Lock 實作的效能

---

## 觀念檢查問題

### 問題：為什麼 Test-and-Test-and-Set 比 Test-and-Set 效能更好？

**答案**：

```
Test-and-Set (TAS) 問題：

while (TAS(lock) == 1) ;

每次迴圈都執行 TAS（寫入操作）
→ 每次都產生匯流排事務
→ 每次都使其他 Cache 失效
→ 即使等待，也持續產生匯流排流量

Test-and-Test-and-Set (TTAS) 改進：

while (1) {
    while (*lock == 1)   // 只讀取
        ;
    if (TAS(lock) == 0)
        return;
}

內層迴圈只是讀取：
→ 在 Cache 中 spin（S 狀態）
→ 不產生匯流排流量
→ 多個等待者可同時讀取（Shared）

只在鎖釋放時才嘗試 TAS：
→ 大幅減少寫入操作
→ 減少 Cache Invalidation

效能差異：
- 高競爭時，TTAS 可能快數倍
- 特別是在多核心系統上

進一步改進：
- 退避（Backoff）：TAS 失敗後等待一段時間
- 排隊鎖：在自己的變數上 spin
```

---

## 對應 COD 章節

本單元對應《Computer Organization and Design》第六章，
介紹多處理器系統中的同步機制。
