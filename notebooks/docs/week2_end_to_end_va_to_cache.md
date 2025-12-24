# Week 2（端到端）Notebook 說明：VA → TLB/PT → PA → L1/L2 Cache

本文件說明 `notebooks/week2_end_to_end_va_to_cache.ipynb` 的用途與使用方式。此學習單以「實作觀察」為主：**跑 trace、調參數、看統計**，把虛擬記憶體與快取行為串在同一條資料流上。

## 目標

- 把 **Virtual Address（VA）trace** 經由 **TLB / Page Table / Page Replacement** 轉成 **Physical Address（PA）trace**。
- 用同一份 PA trace 跑 **L1/L2 Cache 模擬器**，比較 hit rate、memory traffic、AMAT-like。
- 用簡化模型把 **VM 平均成本** + **Cache 平均成本** 加總成「**E2E-like average cycles/access**」，方便做參數掃描與考題推理。

## 相關檔案

- Notebook：`notebooks/week2_end_to_end_va_to_cache.ipynb`
- VM 模擬器：`05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py`
- Cache 模擬器：`05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`

## 使用方式（建議流程）

1) 在 repo 根目錄啟動 Jupyter（`jupyter lab` 或 `jupyter notebook`）。  
2) 開啟 `notebooks/week2_end_to_end_va_to_cache.ipynb`。  
3) 依序執行各 Day 的 code cell，並在「筆記區」記錄觀察與推論。  

Notebook 內會透過 `.git/` 自動尋找 repo root，因此通常不需要手動調整工作目錄。

## 你會改的地方（最常用）

- VM 參數：`vm_config`（`tlb_entries` / `num_frames` / `page_replacement` / latency）
- Cache 參數：`cache_l1_args`、`cache_l1_l2_args`（`--cache-size/--block-size/--ways/...`、latency）
- Trace：`locality_va_trace`、`thrash_va_trace`（支援 `r:`/`w:` 前綴）

## 核心串接程式碼（節錄）

下面片段示範「VA trace → PA trace → Cache」的最小骨架（Notebook 內有完整版本）：

```py
vm_run = run_vm_translate(access_tokens=thrash_va_trace, vm_config=vm_cfg)  # Translate VA tokens into PA tokens (and collect VM metrics).
cache_run = run_cache_from_tokens(cache_args=cache_args, access_tokens=vm_run.physical_tokens)  # Run cache simulator on the derived PA trace.

vm_avg = float(vm_run.metrics.get("avg_cycles_per_access", 0.0))  # Read VM average cycles/access from the teaching model.
cache_avg = float(cache_run.summary.get("amat_like_cycles", 0.0))  # Read cache AMAT-like cycles/access from observed traffic + latency knobs.
e2e_like = vm_avg + cache_avg  # Combine the two averages as an end-to-end (E2E-like) cost proxy.
```

## 注意事項（模型假設）

- VM 的 `avg_cycles_per_access` 是「TLB hit / PT walk / page fault」的教學型 latency 模型；Cache 的 `AMAT-like` 是「觀察到的 L1/L2/memory 交易數量」乘上你設定的 latency。
- 真實硬體會有重疊與管線化（例如 TLB 與 cache lookup 的關係），此處的「相加」是 **為了做趨勢分析與參數比較** 的簡化。

