# Week 4（VM Mapping 影響 Cache）Notebook 說明：TLB Thrashing 與 PPN 對 Set Index 的影響

本文件說明 `notebooks/week4_vm_mapping_affects_cache.ipynb` 的用途與使用方式。此學習單延伸 Week 2 / Week 3：你已經會調 cache 參數，這一週要把「虛擬記憶體」加入推理，理解 **TLB** 與 **VPN→PPN mapping** 如何影響端到端效能與 cache 行為。

## 目標

- **TLB thrashing**：掃 `tlb_entries`，觀察 `avg_cycles_per_access` 變化，理解「translation 成本」怎麼成為瓶頸。
- **Mapping 影響 cache**：在 cache 的 set index 用到 PPN bits 的情況下，同一份 VA trace 在不同 frame 分配下，PA 的 set 分佈會改變，導致 conflict 行為不同。

## 相關檔案

- Notebook：`notebooks/week4_vm_mapping_affects_cache.ipynb`
- VM 模擬器：`05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py`
- Cache 模擬器：`05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`

## 使用方式

1) 在 repo 根目錄啟動 Jupyter。  
2) 開啟 `notebooks/week4_vm_mapping_affects_cache.ipynb`。  
3) 依 Day 1 → Day 4 順序執行，並在每節的「筆記區」寫下推論。  

## Day 2 的重點（為什麼會出現差異）

以 4KB pages + 64B blocks 為例：
- page offset = 12 bits
- block offset = 6 bits
→ page offset 最多能提供 6 個 index bits（也就是 64 sets）不碰到 PPN

因此：
- 小 L1（sets ≤ 64）：set index 完全由 page offset 決定，mapping 變動通常不改 set index
- 大 L1（sets > 64）：set index 會用到 PPN bits，mapping 變動可能改 set index → conflict 行為可能改變

## 核心串接程式碼（節錄）

Notebook 會先把 VA trace 翻成 PA trace（並允許你覆寫 `free_frames` 的順序，模擬 OS 的 frame 分配差異），再把 PA tokens 丟進 cache 模擬器：

```py
vm_run = run_vm_translate(access_tokens=va_trace, vm_config=vm_config, free_frame_order=order_b)  # Translate VA->PA under a chosen frame allocation order.
cache_run = run_cache_from_tokens(cache_args=cache_args_large, access_tokens=vm_run.physical_tokens)  # Run cache on the derived PA trace.
```

## 注意事項（模型假設）

- 這是教學型模型：`E2E-like = VM_avg + Cache_AMAT_like` 主要用來做趨勢比較（不是 cycle-accurate）。
- Day 3 的 page replacement 例子重點在「VPN→PPN 會變」與「set index 可能跟著變」，不保證每次都會讓 cache hit rate 變差（因為 frames 變小也會縮小物理工作集合）。

