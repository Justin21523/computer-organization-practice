# Week 3（Cache 調參）Notebook 說明：Parameter Tuning 與實作觀察

本文件說明 `notebooks/week3_cache_parameter_tuning.ipynb` 的用途與使用方式。此學習單以「實作觀察」為主：**固定可重現的 trace → 掃參數 → 看統計**，建立你對快取行為的直覺。

## 目標

- 用不同的 trace（sequential / stride / conflict / random）建立「什麼叫 locality、什麼叫 conflict」的可觀察差異。
- 系統化掃描快取參數，理解每個 knob 會影響哪些統計：
  - 幾何：`cache_size` / `block_size` / `ways` / `policy`
  - 寫入：`write-through` / `write-back` + `write-allocate` / `no-write-allocate`
  - L1/L2：加入 L2 後觀察 `L2 Hit rate` 與 `AMAT-like`

## 相關檔案

- Notebook：`notebooks/week3_cache_parameter_tuning.ipynb`
- Cache 模擬器：`05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`

## 使用方式

1) 在 repo 根目錄啟動 Jupyter（`jupyter lab` 或 `jupyter notebook`）。  
2) 開啟 `notebooks/week3_cache_parameter_tuning.ipynb`。  
3) 依 Day 1 → Day 5 順序執行 code cell，並在每節的「筆記區」記錄觀察與推論。  

Notebook 會透過 `.git/` 自動定位 repo root，因此通常不需要手動調整工作目錄。

## 章節對照（你在做什麼）

- Day 1：固定一組 baseline cache，對照不同 trace 的 hit rate / memory reads（建立直覺）
- Day 2：掃 `block_size`（空間局部性 vs lines 數量）
- Day 3：掃 `ways`（衝突 miss 的主要解法）
- Day 4：加入 L2（看 traffic 與 AMAT-like，而不是只看 hit rate）
- Day 5：比較 WT/WB + WA/NWA（看 memory reads/writes 與 write-backs 的根本差異）

## 核心：如何「掃參數」並輸出表格（節錄）

Notebook 內會用 subprocess 跑 CLI，並把 Summary 解析成 dict，再印成簡單表格。最常改的是 sweep loop：

```py
for ways in [1, 2, 4, 8]:  # Sweep associativity values.
    args = [  # Build cache args for this sweep point.
        "--cache-size", "4096",  # Keep total capacity fixed.
        "--block-size", "64",  # Keep block size fixed.
        "--ways", str(ways),  # Set associativity.
        "--policy", "lru",  # Choose replacement policy.
        "--address-bits", "32",  # Use 32-bit addresses.
    ]
    trace = make_conflict_trace(cache_size=4096, block_size=64, ways=ways, unique_blocks=16, rounds=8)  # Same-set trace.
    res = run_cache_from_tokens(cache_args=args, access_tokens=trace)  # Run the simulator.
```

## 下一步（承接 Week 2）

當你能清楚解釋「調 cache 參數為何會變好/變差」後，再回到 Week 2 去做：把 `num_frames` 調小讓 **PA mapping 變動**，觀察 cache hit rate 是否被影響（這就是「TLB/VM thrashing 與 mapping 對 cache 的影響」）。

