# Week 13（Page Size × Page Coloring × L1/L2 + VM Thrashing）Notebook 說明

本文件對應 `notebooks/week13_page_size_coloring_and_vm_thrashing_with_l2.ipynb`。本週的目的，是把三個常見考點放在同一個 E2E（VA→PA→Cache）流程裡，用同一份 matmul trace 觀察趨勢：

1) **Page size**（4KB vs 2MB）會同時影響 TLB reach、page faults 數量、以及 cache index 是否會用到 PPN bits  
2) **Page coloring（OS frame allocation order）** 只在 `sets > page_lines` 時會影響 cache（因為 set index 需要 PPN bits）  
3) **VM thrashing**（frames 太小 + `page_fault_latency>0`）會把瓶頸推回 VM 端（fault/eviction 增加，`vm_pen` 變大）  

## 相關檔案

- Notebook：`notebooks/week13_page_size_coloring_and_vm_thrashing_with_l2.ipynb`
- VM/TLB 模擬器：`05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py`
- Cache 模擬器：`05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`

## 你要記住的判斷式（最重要）

- `sets = cache_size / (line_size * ways)`
- `page_lines = page_size / line_size`
- 若 `sets > page_lines` ⇒ set index 用到 PPN bits ⇒ **page coloring 可能影響 miss/conflict**
- `colors = sets / page_lines`（在 sets 是 page_lines 倍數時可用這個直覺）

## Notebook 結構

- **Part A（geometry）**：用表格直接算出 L1/L2 在 4KB 與 2MB 下的 `colors`（判斷 coloring 會不會影響）。  
- **Part C（coloring）**：固定 frames 足夠且 `page_fault_latency=0`，比較 `mixed` vs `same-color-first`，觀察 `mem_tx` 與 set histogram 的集中度（`top_set_share`）。  
- **Part D（thrashing）**：固定 `frames=4` 並設 `page_fault_latency=2000`，比較 4KB vs 2MB +（可選）L2 on/off，觀察 `pf/evict/disk_writes` 與 `dominant` 是否轉為 VM 端主導。  

## 核心程式碼（節錄：用 colors 造 worst-case frame order，然後跑 E2E）

```py
colors_l2 = page_colors(num_sets=l2_sets, page_size=ps, line_size=L2_BLOCK_SIZE)  # Compute page colors for L2 given cache geometry and page size.
order = build_free_frame_order_grouped_by_mod(num_frames=frames, mod=colors_l2)  # Build a worst-case frame allocation order (same-color-first).
result = run_e2e(  # Run the end-to-end pipeline: VA->PA translation then L1/L2 cache simulation.
    name=f'color_ps{ps}_same-color-first',  # Set a readable scenario name for tables.
    page_size=ps,  # Choose page size (e.g., 4096 or 2*1024*1024).
    tlb_entries=64,  # Keep TLB large so TLB capacity is not the bottleneck.
    tile=64,  # Use a large tile to stress cache behavior.
    l2_cache_size=L2_CACHE_SIZE,  # Enable L2 to observe true L2->Mem traffic.
    num_frames=frames,  # Provide enough frames so we isolate coloring (no page evictions).
    page_fault_latency=0,  # Set PF latency to 0 to focus on cache/mapping effects.
    free_frame_order=order,  # Inject the custom frame order to control page coloring.
    hist_sets=l2_sets,  # Track set-index histogram for L2.
    hist_block=L2_BLOCK_SIZE,  # Use L2 block size for set index extraction.
)  # End run_e2e.
print(result['mem_tx'], result['hist_top_share'])  # Observe memory traffic and set-index concentration signals.
```

