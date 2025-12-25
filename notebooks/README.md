# Notebooks（筆記本）

本資料夾提供 **Python Jupyter Notebooks** 版本的學習單，方便你在同一份檔案中：
- 直接執行本 repo 的模擬器（用 trace 調參數看統計）
- 立刻把觀察、推論、疑問寫成筆記（Markdown 區塊）

## 目前提供

- `notebooks/week1_cache_practice.ipynb`：Week 1（Cache）實作觀察（Day 1–5）
  - 對應工具：`05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`
  - 重點：Hit/Miss、Evictions、WT/WB + WA/NWA、L1/L2 + AMAT-like
- `notebooks/week1_tlb_vm_practice.ipynb`：Week 1（TLB/VM）實作觀察（Day 6–7 + 參數掃描）
  - 對應工具：`05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py`
  - 重點：TLB hit/miss、page fault、frames replacement（LRU/FIFO）、平均 cycles（簡化模型）
- `notebooks/week2_end_to_end_va_to_cache.ipynb`：Week 2（端到端）把 VA→PA→Cache 串起來（Day 1–5）
  - 對應工具：`05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py` + `05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`
  - 重點：E2E-like（VM avg + Cache AMAT-like）、`tlb_entries`/`num_frames`/L2 參數掃描
  - 讀我：`notebooks/docs/week2_end_to_end_va_to_cache.md`
- `notebooks/week3_cache_parameter_tuning.ipynb`：Week 3（Cache 調參）用 trace 掃參數看統計（Day 1–5）
  - 對應工具：`05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`
  - 重點：`block_size`/`ways`/L2/寫入策略 對 hit rate、memory traffic、AMAT-like 的影響
  - 讀我：`notebooks/docs/week3_cache_parameter_tuning.md`
- `notebooks/week4_vm_mapping_affects_cache.ipynb`：Week 4（VM→Cache）看 TLB thrashing + mapping 如何改變 cache 衝突（Day 1–4）
  - 對應工具：`05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py` + `05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`
  - 重點：sets > 64 時 index 用到 PPN bits、frame allocation order 導致 set 分佈改變、TLB thrashing 對 E2E-like 的影響
  - 讀我：`notebooks/docs/week4_vm_mapping_affects_cache.md`
- `notebooks/week5_program_access_traces.ipynb`：Week 5（程式訪存 trace）row-major vs column-major vs blocked（Day 1–5）
  - 對應工具：`05-memory-hierarchy/01-cache-basics/python/cache_simulator.py` + `05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py`
  - 重點：2D array traversal 的 cache/TLB 直覺、blocking 的改善效果、E2E-like 趨勢分析
  - 讀我：`notebooks/docs/week5_program_access_traces.md`
- `notebooks/week6_matrix_multiply_traces.ipynb`：Week 6（矩陣乘法）ijk vs ikj vs blocked（Day 1–4）
  - 對應工具：`05-memory-hierarchy/01-cache-basics/python/cache_simulator.py` + `05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py`
  - 重點：loop order / blocking 如何同時影響 cache 與 TLB；觀察 L1-only 與 L1+L2 的差異
  - 讀我：`notebooks/docs/week6_matrix_multiply_traces.md`
- `notebooks/week7_cache_tuning_and_vm_thrashing.ipynb`：Week 7（整合）Cache 寫入策略調參 + TLB/VM thrashing/mapping 對 cache 的影響
  - 對應工具：`05-memory-hierarchy/01-cache-basics/python/cache_simulator.py` + `05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py`
  - 重點：WT/WB × WA/NWA 的 memory traffic、page coloring 直覺（frame allocation order）如何改變 cache conflicts、掃 `tlb_entries` × `page_size`
  - 讀我：`notebooks/docs/week7_cache_tuning_and_vm_thrashing.md`
  - 本機實測紀錄（可直接抄筆記）：`notebooks/docs/20251225_week7_local_run_notes.md`
- `notebooks/week8_page_replacement_and_thrashing.ipynb`：Week 8（VM）Page Replacement / Thrashing（含 Belady anomaly）＋（可選）E2E-like（VM + Cache）
  - 對應工具：`05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py` + `05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`
  - 重點：FIFO Belady anomaly、dirty pages 的 `disk_writes`、working set vs frames 的 thrashing threshold、用 E2E-like 看瓶頸
  - 讀我：`notebooks/docs/week8_page_replacement_and_thrashing.md`
- `notebooks/week9_matrix_multiply_write_policies_and_tile_sweep.ipynb`：Week 9（矩陣乘法）更真實寫入模型 + Write policy + Tile sweep
  - 對應工具：`05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`
  - 重點：C 的 write-once vs RMW、WT/WB × WA/NWA 的 memory traffic、blocked tile size sweep
  - 讀我：`notebooks/docs/week9_matrix_multiply_write_policies_and_tile_sweep.md`
  - 追加跑測筆記（改 N / L1 / tile_sizes）：`notebooks/docs/20251225_week9_parameter_variants_notes.md`
- `notebooks/week10_multilevel_cache_amat_matmul_tile_sweep.ipynb`：Week 10（多層快取）L1/L2 + AMAT-like + matmul tile sweep
  - 對應工具：`05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`
  - 重點：L1-only vs L1+L2 的 memory traffic（以 L2->Mem 為準）、tile sweep 在 L2 存在時的差異、掃 L2 size 看容量效應
  - 讀我：`notebooks/docs/week10_multilevel_cache_amat_matmul_tile_sweep.md`
- `notebooks/week11_vm_tlb_mapping_affects_cache_matmul.ipynb`：Week 11（VM/TLB→Cache）page size / TLB / page coloring 影響 matmul 的統計
  - 對應工具：`05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py` + `05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`
  - 重點：VA→PA 後再跑 cache、`sets > page_size/line_size` 時 PPN 進入 index、frame order（coloring）如何改變 conflict 與 write-backs
  - 讀我：`notebooks/docs/week11_vm_tlb_mapping_affects_cache_matmul.md`
- `notebooks/week12_e2e_vm_to_multilevel_cache_amat.ipynb`：Week 12（E2E-like）把 VM/TLB 串到 L1+L2，輸出一張表判斷瓶頸
  - 對應工具：`05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py` + `05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`
  - 重點：同一份 trace 同時看 `vm_pen`（TLB/PT/PF）、`L2_cy`（L2）、`Mem_cy`（memory）與 `L2->Mem traffic (mem_tx)`，快速判斷瓶頸落點
  - 讀我：`notebooks/docs/week12_e2e_vm_to_multilevel_cache_amat.md`
  - 延伸（sweep + thrashing）：`notebooks/docs/week12_sweep_and_thrashing_extensions.md`
- `notebooks/week13_page_size_coloring_and_vm_thrashing_with_l2.ipynb`：Week 13（Page size × coloring × thrashing）把 mapping 與 page faults 放進同一張 E2E 表比較
  - 對應工具：`05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py` + `05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`
  - 重點：4KB vs 2MB 下 `sets > page_lines` 的差異（page coloring 是否有效）、`same-color-first` 如何讓 `mem_tx` 暴增、以及 frames 太小時 `page_fault_latency` 如何把瓶頸推回 VM 端
  - 讀我：`notebooks/docs/week13_page_size_coloring_and_vm_thrashing_with_l2.md`
- `notebooks/week14_l2_associativity_mitigates_page_coloring.ipynb`：Week 14（L2 ways sweep）用 associativity 緩解 page coloring 的 worst-case
  - 對應工具：`05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py` + `05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`
  - 重點：ways 增加 → sets/colors 下降 → `same-color-first` 的 `mem_tx_ratio` 逐步收斂；到 `colors=1` 時兩種 order 趨近一致
  - 讀我：`notebooks/docs/week14_l2_associativity_mitigates_page_coloring.md`
- `notebooks/week15_page_size_sweep_mitigates_page_coloring.ipynb`：Week 15（page size sweep）固定 L2 2-way，看 page size 變大如何讓 worst-case 收斂
  - 對應工具：`05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py` + `05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`
  - 重點：page size 變大 → `page_lines` 變大 → `colors` 下降；到 `page_size >= cache_size/ways` 時 `colors=1`，`mem_tx_ratio` 收斂到 1.0x
  - 讀我：`notebooks/docs/week15_page_size_sweep_mitigates_page_coloring.md`

## 使用方式

1) 確保你本機已安裝 Jupyter（`jupyter lab` 或 `jupyter notebook`）。  
2) 在 repo 根目錄啟動後，開啟 `notebooks/` 內的 `.ipynb`。  
3) 依序執行每個 section 的 code cell，並在「筆記區」補上你的觀察。

> 筆記本內會自動尋找 repo root（透過 `.git/`），因此即使你在不同工作目錄啟動 Jupyter，通常也能正常運作。

## 驗證（可選）

若你有修改快取模擬器，建議先跑測試確保核心規則沒被改壞：

```bash
python3 -m unittest discover \
  -s 05-memory-hierarchy/01-cache-basics/python/tests \
  -p "test_*.py"
```
