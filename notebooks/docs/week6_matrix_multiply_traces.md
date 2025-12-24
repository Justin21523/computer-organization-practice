# Week 6（矩陣乘法）Notebook 說明：ijk vs ikj vs blocked 的 Cache/TLB 差異

本文件說明 `notebooks/week6_matrix_multiply_traces.ipynb` 的用途與使用方式。此學習單使用「教學型」訪存模型，重點是把矩陣乘法的 **loop order / blocking** 變成可重現的 trace，並用本 repo 的模擬器量化差異。

## 目標

- 比較三種版本的訪存型態：`ijk`、`ikj`、`blocked(tile=16)`。
- 觀察 loop order 對：
  - Cache：`hit rate`、`mem_reads`、`write_backs`、`AMAT-like`
  - TLB/VM：`tlb_hit_rate`、`tlb_misses`、`avg_cycles_per_access`
- 建立考題級直覺：為什麼換 loop order（或做 blocking）能大幅改善效能？

## 相關檔案

- Notebook：`notebooks/week6_matrix_multiply_traces.ipynb`
- Cache 模擬器：`05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`
  - 大型 trace 記憶體優化：`05-memory-hierarchy/01-cache-basics/docs/20251224-large-trace-memory.md`
- VM 模擬器：`05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py`
  - 大型 trace 記憶體優化：`05-memory-hierarchy/06-page-table-and-tlb/docs/20251224-large-trace-memory.md`

## 訪存模型（簡化說明）

為了把重點放在 A/B 的局部性差異，學習單使用簡化模型：
- 每次 multiply-add 都做兩次讀取：`read A[i][k]` + `read B[k][j]`
- 每個 `C[i][j]` 最後做一次寫入（`write C[i][j]`）

這不是 cycle-accurate，但非常適合用來比較「loop order 改變訪存序列」所帶來的統計差異。

## 核心：trace 產生器（節錄）

```py
trace_ijk = generate_matmul_trace(n=N, elem=ELEM, base_a=BASE_A, base_b=BASE_B, base_c=BASE_C, order="ijk")
trace_ikj = generate_matmul_trace(n=N, elem=ELEM, base_a=BASE_A, base_b=BASE_B, base_c=BASE_C, order="ikj")
trace_blk = generate_matmul_trace(n=N, elem=ELEM, base_a=BASE_A, base_b=BASE_B, base_c=BASE_C, order="ikj", tile=16)
```

## 使用方式

1) 開啟 `notebooks/week6_matrix_multiply_traces.ipynb`。  
2) 若執行時間過長，先把 `N=64` 改成 `N=32`。  
3) 依 Day 1 → Day 4 執行並填寫筆記區。  

## 你應該觀察到的重點

- `ijk` 通常最差：因為 B 多半呈現「column access」（stride 大、reuse distance 大）。
- `ikj` 通常顯著改善：B 會變成「row access」（j 連續）。
- `blocked` 會再進一步改善：在更小的 tiles 內反覆使用相同的 pages/lines，通常對 TLB 與 cache 都更友善。

