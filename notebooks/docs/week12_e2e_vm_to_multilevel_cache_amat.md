# Week 12（E2E：VM/TLB → L1/L2 Cache）Notebook 說明：同一張表判斷瓶頸在 TLB、L2，或 Memory

本文件說明 `notebooks/week12_e2e_vm_to_multilevel_cache_amat.ipynb` 的用途與使用方式。本週把 **VM/TLB 的 VA→PA 翻譯**（Week 11）串接到 **L1+L2 cache 模擬**（Week 10），最後輸出一張「整合表」，讓你用同一組 trace 直接比較瓶頸落在：

- **TLB/PT**：TLB miss 多 → page table walk 變多（`vm_pen` 上升）
- **L2**：L1 miss 多但 L2 吃得下 → `l2_acc` 變大（`L2_cy` 上升）
- **Memory**：L2 miss 多或關掉 L2 → 真正 `L2->Mem` traffic 變大（`Mem_cy` 上升）

## 相關檔案

- Notebook：`notebooks/week12_e2e_vm_to_multilevel_cache_amat.ipynb`
- VM/TLB 模擬器：`05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py`
- Cache 模擬器：`05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`

## 整合表欄位怎麼看（重點放在「可比較的趨勢」）

- `vm_avg`：VM/TLB 端的平均 cycles/access（教學模型，含 TLB hit latency + PT walk latency + page fault latency）
- `vm_pen`：把 **PT walk + page fault** 拆成「懲罰項」後的 cycles/access（用來抓 TLB/PT 是否主導）
- `L1_hit` / `L2_hit`：命中率（L2 只在啟用 L2 時存在）
- `l2_acc`：L2 端被存取的次數（由 `L1->L2 reads/writes` 推得）
- `mem_tx`：**真正到主記憶體的 transactions**（啟用 L2 時以 `L2->Mem reads/writes` 為準）
- `cache_amat`：Cache 端 AMAT-like cycles/access（教學用簡化）
- `L2_cy` / `Mem_cy`：把 `l2_acc` 與 `mem_tx` 乘上 latency 再除以總存取數，得到「每次存取平均花在 L2 / Memory 的 cycles」
- `e2e_like`：`vm_avg + cache_amat`（教學用加總，非 cycle-accurate；重點是同條件下的相對比較）
- `dominant`：用 `vm_pen`、`L2_cy`、`Mem_cy` 的最大者做粗分類（快速看瓶頸）

## 使用方式（你最常改的地方）

1) 開啟 `notebooks/week12_e2e_vm_to_multilevel_cache_amat.ipynb` 並依序執行。  
2) 想做對照實驗：改 `scenarios` 內的 `page_size / tlb_entries / tile / l2_cache_size`。  
3) 想看 latency 權重如何改變「瓶頸判斷」：改 `L2_HIT_LAT` 與 `MEM_LAT`（VM 端則改 `pt_level_latency`）。  

## 核心流程（節錄：VA→PA→Cache→整合指標）

下面節錄的是本週「端到端」最核心的幾行：先產生 VA trace、做 VA→PA，最後用 PA trace 跑 cache，並把指標合成到同一張表。

```py
events = generate_matmul_rmw_events_blocked(N, ELEM, BASE_A, BASE_B, BASE_C, tile=tile)  # Build the Virtual-Address (VA) event stream.
vm_res = translate_va_events_to_pa_file(events=events, vm_config=vm_cfg, pa_out_path=pa_path)  # Translate VA->PA while collecting TLB/PT statistics.
cache_res = run_cache_on_pa_trace(cache_args=cache_args, pa_trace_path=pa_path)  # Run the cache simulator on the Physical-Address (PA) trace.
mem_tx = int(cache_res.summary['mem_tx_to_mem'])  # Read true memory traffic (L2->Mem when L2 is enabled; otherwise L1->Mem).
e2e_like = float(vm_res.metrics['avg_cycles_per_access']) + float(cache_res.summary['amat_like_cycles'])  # Compute a teaching-only E2E-like sum (not cycle-accurate).
```

