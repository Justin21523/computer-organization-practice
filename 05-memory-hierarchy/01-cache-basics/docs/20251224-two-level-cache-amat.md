# 2025/12/24：兩層快取（L1/L2）+ AMAT（可設定 latency）實作說明

## 目標

在 `05-memory-hierarchy/01-cache-basics/python/cache_simulator.py` 的 CLI 模式加入：

- **兩層快取串接**：L1 miss/寫入流量會變成對 L2 的 request；L2 miss 才會去主記憶體
- **可設定延遲模型**：`L1 hit / L2 hit / Memory` 的 latency（cycles）
- **輸出 AMAT-like 平均存取時間**與分層 memory traffic（L1→L2、L2→Mem）

此功能非常貼近考試常見的 AMAT 題型與「兩層快取 miss penalty」推導。

---

## 使用方式

### 1) 單層（L2 關閉，預設）

不指定 `--l2-cache-size`（或設為 0）即為單層模式：

```bash
python3 05-memory-hierarchy/01-cache-basics/python/cache_simulator.py \
  --cache-size 256 --block-size 64 --ways 2 --policy lru --address-bits 16 \
  --l1-hit-latency 1 --memory-latency 100 \
  --addresses 0 64 128 0 64 192 0 256 0
```

輸出重點：
- `Memory reads/writes`：此時代表 L1 直接對主記憶體的交易
- `Average access time (AMAT-like)`：用 latency 模型估計的平均 cycles

---

### 2) 兩層（啟用 L2）

只要 `--l2-cache-size > 0` 即啟用兩層模式：

```bash
python3 05-memory-hierarchy/01-cache-basics/python/cache_simulator.py \
  --cache-size 64 --block-size 64 --ways 1 --policy lru --address-bits 16 \
  --l2-cache-size 256 --l2-block-size 64 --l2-ways 2 --l2-policy lru \
  --l1-hit-latency 1 --l2-hit-latency 10 --memory-latency 100 \
  --addresses 0 64 0 128 0
```

輸出重點（兩層模式會改成分層顯示）：
- `L1->L2 reads/writes`：L1 對下層（L2）的交易量（由 L1 的 fill、write-through、write-back 觸發）
- `L2->Mem reads/writes`：L2 對主記憶體的交易量（只在 L2 miss 或 L2 write-through/write-back 時發生）
- `Average access time (AMAT-like)`：基於「實際觀察到的 transactions」做加總

---

## 延遲模型（AMAT-like 計算方式）

本實作使用「交易次數加總」的簡化模型：

### 單層

```
TotalCycles = (L1_hit_latency * Accesses)
           + (Mem_latency * (MemoryReads + MemoryWrites))
AMAT_like  = TotalCycles / Accesses
```

### 兩層

```
TotalCycles = (L1_hit_latency * Accesses)
           + (L2_hit_latency * L2Accesses)
           + (Mem_latency * (L2MemoryReads + L2MemoryWrites))
AMAT_like  = TotalCycles / Accesses
```

其中：
- `L2Accesses` 是由 L1 的 `mem_read/mem_write` 推導（例如：L1 miss fill、write-through、dirty write-back）
- `L2MemoryReads/Writes` 取自 L2 自身的統計（真正到主記憶體的交易）

---

## 相關程式碼區段（摘要）

兩層模式的核心概念是：把 L1 的「下層交易」轉譯成對 L2 的 access。

例如：
- `L1 mem_read=True` → `L2.access(addr, is_write=False)`
- `L1 mem_write=True & write_back=True` → `L2.access(evicted_block_base, is_write=True)`
- `L1 mem_write=True & write_back=False` → `L2.access(addr, is_write=True)`

evicted block base 的重建使用：

```py
block_number = (tag << index_bits) | set_index
block_base   = block_number << offset_bits
```

---

## 限制與延伸

- 目前是「教學用延遲模型」，不是 cycle-accurate pipeline/memory controller 模擬。
- 若要更貼近真實系統，可延伸：
  - 分開建模「fill latency」與「write buffer」行為
  - 進一步串接 TLB/Page Table 模擬（把 VA trace 先轉成 PA trace 再進 cache）
