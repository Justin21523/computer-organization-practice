# Week 15（Page size sweep 緩解 page coloring）Notebook 說明：固定 L2 2-way，看 `colors` → `mem_tx_ratio` 收斂

本文件對應 `notebooks/week15_page_size_sweep_mitigates_page_coloring.ipynb`。本週把「page coloring」的關鍵條件用更系統化的方式驗證：**固定 L2 幾何與 ways**，只 sweep **page size**，觀察最壞的 frame allocation（`same-color-first`）造成的 `mem_tx_ratio` 是否會隨 `colors` 收斂到 1.0x。

## 核心直覺（你要背的關係式）

- `sets = cache_size / (line_size * ways)`（本週固定 L2=64KB/64B/2-way，所以 `sets=512` 固定）  
- `page_lines = page_size / line_size`（page size 越大，page_lines 越大）  
- 若 `sets > page_lines` ⇒ set index 用到 PPN bits ⇒ **page coloring 可能影響 cache**  
- `colors = sets / page_lines`（在這些參數下整除，直覺非常清楚）  

對固定 ways 來說，page size 的「去 coloring 閾值」可用不等式看：

- 想要 `sets <= page_lines`  
  ⇒ `cache_size/(line_size*ways) <= page_size/line_size`  
  ⇒ `page_size >= cache_size/ways`  

因此本週（L2=64KB, ways=2）理論上 `page_size >= 32KB` 就會讓 `colors=1`，進而讓 `mixed` 與 `same-color-first` 趨近一致。

## 你要看的指標

- `colors`：用幾何直接算出來，代表 coloring 維度（越大越容易被 OS 分配順序影響）
- `mem_tx`：真正到 memory 的 transactions（L2 enabled 時以 `L2->Mem reads/writes` 為準）
- `mem_tx_ratio`：`same-color-first / mixed`，用來量化「最壞情況比 baseline 糟多少」

## 核心程式碼（節錄：page size sweep + worst-case 對照）

```py
colors = page_colors(num_sets=l2_sets, page_size=page_size, line_size=L2_BLOCK_SIZE)  # Compute color count for this page size (PPN-in-index effect).
order = build_free_frame_order_grouped_by_mod(num_frames=frames, mod=colors)  # Build a worst-case frame allocation order (same-color-first).

for ps in PAGE_SIZES:  # Sweep page sizes (power-of-two values like 4KB/16KB/32KB/64KB/2MB).
    for order_mode in ['mixed', 'same-color-first']:  # Compare baseline vs worst-case OS allocation orders.
        r = run_one(page_size=int(ps), order_mode=str(order_mode))  # Run one E2E experiment (VA->PA->L1/L2) and collect mem_tx/top_set_share.
        results.append(r)  # Save raw metrics so we can compute mem_tx_ratio per page size.
```

