# Week 14（L2 associativity 緩解 page coloring）Notebook 說明：ways sweep 看 worst-case `mem_tx` 如何收斂

本文件對應 `notebooks/week14_l2_associativity_mitigates_page_coloring.ipynb`。本週延續 Week 13 的 page coloring 現象，改從「硬體參數」角度切入：**只調 L2 的 associativity（ways）**，觀察 OS 的最壞 frame allocation（`same-color-first`）是否仍能造成大量 conflict 與 memory traffic。

## 核心直覺（你要記住的兩個式子）

- `sets = cache_size / (line_size * ways)`
- `page_lines = page_size / line_size`
- 若 `sets > page_lines` ⇒ set index 需要 PPN bits ⇒ **page coloring 可能影響 cache**
- `colors = sets / page_lines`（在這裡的幾何設定下是整除的，所以很直觀）

因此：**ways 增加 → sets 下降 → colors 下降**，OS 能「搞壞」的顏色維度變少，最壞情況應該被緩解；當 `colors=1` 時（index bits 全在 page offset 裡），理論上 `mixed` 與 `same-color-first` 會趨近一致。

## 實驗設定（固定不動的部分）

- page size：4KB（讓 coloring 有機會發生）
- 工作負載：matmul blocked RMW（`N=64, tile=64`）
- VM：`tlb_entries=64`、`num_frames=1024`、`page_fault_latency=0`（避免 TLB/PF 成為瓶頸）
- L2：固定 `cache_size=64KB`、`line_size=64B`，只 sweep `ways=2/4/8/16`

## 你要看的指標

- `mem_tx`：真正到 memory 的 transactions（L2 enabled 時以 `L2->Mem` 為準）
- `mem_tx_ratio = (same-color-first mem_tx) / (mixed mem_tx)`：最壞情況相對於 baseline 的放大倍數
- `top_set_share`：PA 被映射到某個 set 的集中度（越集中越像 conflict 的徵兆）

## 核心程式碼（節錄：ways sweep + worst-case 對照）

```py
sets = cache_sets(cache_size=L2_CACHE_SIZE, block_size=L2_BLOCK_SIZE, ways=ways)  # Compute L2 set count from capacity/line/associativity.
colors = page_colors(num_sets=sets, page_size=PAGE_SIZE, line_size=L2_BLOCK_SIZE)  # Compute color count (PPN-in-index effect).

for ways in L2_WAYS_LIST:  # Sweep L2 associativity values.
    for order in ['mixed', 'same-color-first']:  # Compare OS frame allocation orders (baseline vs worst-case).
        r = run_one(l2_ways=int(ways), order_mode=str(order))  # Run one E2E experiment and collect metrics.
        results.append(r)  # Save raw metrics so we can compute ratios after the loop.
```

