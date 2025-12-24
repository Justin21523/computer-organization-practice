# Week 5（程式訪存 trace）Notebook 說明：Row-major vs Column-major + Blocking

本文件說明 `notebooks/week5_program_access_traces.ipynb` 的用途與使用方式。這份學習單把前幾週的「cache / TLB/VM 模擬器」套用到更接近真實程式的訪存型態：2D array 的 traversal（row-major、column-major、blocked）。

## 目標

- 用「程式訪存」而不是手刻位址序列，產生可重現的 trace。
- 觀察不同 traversal 對：
  - Cache：`hit rate`、`mem_reads`、`AMAT-like`
  - TLB：`tlb_hit_rate`、`tlb_misses`、`avg_cycles_per_access`（教學型 latency 模型）
- 建立考題級直覺：為什麼 column-major 常見很慢？blocking 為什麼能救？

## 相關檔案

- Notebook：`notebooks/week5_program_access_traces.ipynb`
- Cache 模擬器：`05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`
- VM 模擬器：`05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py`

## 使用方式

1) 啟動 Jupyter，開啟 `notebooks/week5_program_access_traces.ipynb`。  
2) 依 Day 1 → Day 5 順序執行 code cell。  
3) 在每個「筆記區」寫下：預期 → 實際 → 解釋。  

## 核心：2D array 位址與 traversal（節錄）

學習單使用 row-major layout：

```py
addr(i,j) = base + (i*M + j) * elem_size
```

並產生三種 trace：

```py
row_major = generate_matrix_trace(base=BASE, n=N, m=M, elem=ELEM, order="ij")  # i outer, j inner
col_major = generate_matrix_trace(base=BASE, n=N, m=M, elem=ELEM, order="ji")  # j outer, i inner
blk_major = generate_matrix_trace(base=BASE, n=N, m=M, elem=ELEM, order="ij", tile=16)  # blocked
```

## 你應該觀察到的重點

- **Cache（Day 2/3）**：row-major 通常受益於較大的 `block_size`；col-major 可能仍然差，因為主要問題是 stride / reuse distance。
- **TLB（Day 4）**：col-major 常會對 `tlb_entries` 很敏感（因為它會反覆掃過同一批 pages），row-major 通常較不敏感。
- **E2E-like（Day 5）**：把 `VM_avg + Cache_AMAT_like` 當作趨勢指標，判斷瓶頸主要在 VM 還是 cache。

