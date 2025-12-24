# 2025/12/24：VM Trace 模擬器（TLB + Page Table + Page Replacement）實作說明

## 目標

本次在 `05-memory-hierarchy/06-page-table-and-tlb/` 新增一個「可餵 trace」的虛擬記憶體模擬器，並沿用快取模擬器的輸入介面：

- 支援 `--addresses` 或 `--addr-file`
- 支援 token 前綴 `r:` / `w:`（預設 token 視為 read）
- 輸出 **TLB hit/miss**、**page fault**、以及 **TLB / page replacement（LRU/FIFO）** 統計

對應腳本：
- `05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py`

---

## 支援的替換策略

### TLB replacement

- `--tlb-policy lru|fifo`

TLB 在此模型中為 fully-associative，victim 依：
- FIFO：淘汰 `inserted_at` 最小（最早插入）
- LRU：淘汰 `last_used` 最小（最久沒用）

### Page replacement（實體 frame）

- `--page-policy lru|fifo`
- `--num-frames N` 限制可同時駐留的 pages 數量（觸發 eviction）

當 frame 不足時會驅逐一個 resident page：
- 若 victim page dirty，會計入 `dirty disk writes`（教學用簡化，代表換出需要寫回磁碟）

---

## Trace 輸入格式

### 指令列輸入

```bash
python3 05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py \
  --tlb-entries 4 --tlb-policy lru \
  --num-frames 2 --page-policy lru \
  --addresses 0x0 0x4 0x1000 0x0 w:0x2000 r:0x0 \
  --trace --max-trace 50
```

### 檔案輸入

`trace.txt`：

```text
# comments are allowed
0x0
0x4
0x1000
w:0x2000
```

執行：

```bash
python3 05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py \
  --addr-file trace.txt --trace
```

---

## Latency 模型（可選）

本工具也提供簡化的 cycles 模型（用於題目推導與比較）：

- `--tlb-hit-latency`
- `--pt-levels` 與 `--pt-level-latency`（TLB miss 時 page table walk）
- `--page-fault-latency`

輸出會包含：
- `Total cycles (model)`
- `Average cycles/access`

---

## 相關程式碼區段（摘要）

核心流程是：
1) TLB lookup（hit → 直接得到 PPN）
2) miss → page table walk
3) page fault → 分配 frame（必要時 eviction），更新 PTE + TLB

其中 eviction 會同步做：
- page table `valid=False`
- TLB invalidation（避免 stale translation）

此設計方便後續延伸：把 VM 的 PA trace 串接到快取模擬器，形成「TLB + Cache」整合實驗。
