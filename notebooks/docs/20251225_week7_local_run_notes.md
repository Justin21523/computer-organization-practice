# Week 7 本機執行筆記（2025-12-25）

本文件記錄我在本 repo 內 **實際執行** `notebooks/week7_cache_tuning_and_vm_thrashing.ipynb` 的觀察結果，並把關鍵統計整理成可抄筆記的格式。

## 執行環境

- Python：3.12.3
- Cache 模擬器：`05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`
- VM/TLB 模擬器：`05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py`

## 重要修正（讓 notebook 能在 Python 3.12 跑）

本機 Python 3.12 對 `dataclasses` 的模組查找更嚴格，因此 notebook 內用 `importlib` 動態載入模組時，需要先把 module 註冊到 `sys.modules`。

```python
import sys  # Register dynamically loaded modules in sys.modules (needed for dataclasses/type introspection).
sys.modules[module_name] = module  # Ensure the module is registered (fixes dataclasses on Python 3.12).
```

## Part A：WT/WB × WA/NWA（memory traffic）

設定摘要：
- L1：32KB、64B line、direct-mapped
- trace：`COUNT=16384, ELEM=4` → footprint 64KB

### write-only（只寫）

| policy | mem_reads | mem_writes | write_backs | l1_hit |
|---|---:|---:|---:|---:|
| WB+WA | 1024 | 512 | 512 | 93.75% |
| WB+NWA | 0 | 16384 | 0 | 0.00% |
| WT+WA | 1024 | 16384 | 0 | 93.75% |
| WT+NWA | 0 | 16384 | 0 | 0.00% |

### RMW（read then write）

| policy | mem_reads | mem_writes | write_backs | l1_hit |
|---|---:|---:|---:|---:|
| WB+WA | 1024 | 512 | 512 | 96.88% |
| WB+NWA | 1024 | 512 | 512 | 96.88% |
| WT+WA | 1024 | 16384 | 0 | 96.88% |
| WT+NWA | 1024 | 16384 | 0 | 96.88% |

重點解讀（你可以抄進筆記區）：
- **write-only + NWA**：write miss 不配置 cache line → 幾乎 **0% hit**，而且寫入直接打到下層（`mem_writes≈寫入次數`）。
- **RMW**：因為先 read，cache line 一定會被帶入，所以 **WA/NWA 幾乎等價**；差異主要變成 WT vs WB（`mem_writes` vs `write_backs`）。

## Part B：mapping（frame order）→ cache conflicts

Top sets：
- good：`[(0,200),(64,200),(128,200),(192,200),(256,200),(320,200),(384,200),(448,200)]`
- bad：`[(0,1600)]`

Cache 統計：
- good：`l1_hit=99.50%`、`mem_reads=8`
- bad：`l1_hit=0.00%`、`mem_reads=1600`

重點解讀：
- 這是一個「page coloring 直覺」示範：bad mapping 讓不同 VPN 被分到低位元相同的 PPN，導致 **同一批 VA 最後撞到同一個 cache set**（direct-mapped → 完全 thrash）。

## Part C：TLB thrashing（固定 bytes 工作集合）

設定摘要：
- `WORKING_SET_BYTES=128KB`、`ROUNDS=50`
- 4KB pages → pages=32；2MB pages → pages=1

觀察結果（節錄重點）：
- 4KB、`tlb_entries < 32`：`tlb_hit=0.00%`、`tlb_misses=1600`、`vm_avg_cy=100.00`
- 4KB、`tlb_entries >= 32`：`tlb_hit=98.00%`、`tlb_misses=32`、`vm_avg_cy=2.98`
- 2MB、`tlb_entries >= 1`：`tlb_hit=98.00%`、`tlb_misses=1`、`vm_avg_cy=2.98`

重點解讀：
- 固定 128KB bytes 時，2MB 幾乎只需要 1 page → TLB 很容易 hit；4KB 需要 32 pages → `tlb_entries` 不夠就會出現典型 thrashing。

## 如何重跑（Notebook 方式）

```bash
# Start Jupyter from repo root.
jupyter lab  # Launch Jupyter Lab (or use `jupyter notebook`).
```

然後依序執行 `notebooks/week7_cache_tuning_and_vm_thrashing.ipynb` 的 Part A → Part B → Part C。

