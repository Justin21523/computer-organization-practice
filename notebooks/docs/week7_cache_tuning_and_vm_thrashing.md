# Week 7：Cache 調參 + VM/TLB Thrashing 與 Mapping（整合實作觀察）

本週學習單對應：`notebooks/week7_cache_tuning_and_vm_thrashing.ipynb`  
核心目標：用同一套 trace 介面，把 **Cache 寫入策略** 與 **VM/TLB 的 mapping 行為** 串起來做可重現的統計觀察。

## 使用方式

1) 在 repo 根目錄啟動 Jupyter（`jupyter lab` 或 `jupyter notebook`）。  
2) 開啟 `notebooks/week7_cache_tuning_and_vm_thrashing.ipynb`，依序執行每個 section。  
3) 每一節都先「預測趨勢」再執行，最後把你看到的數字寫進筆記區。

## Part A：WT/WB × WA/NWA（寫入行為）

這節用兩種 trace：
- **write-only streaming**：只寫連續陣列（最能凸顯 `write-allocate` 是否會造成額外 `mem_reads`）。
- **RMW（read-modify-write）**：每個 element 先讀再寫（更接近更新變數/累加器）。

你要看三個量的差異：
- `mem_reads`：WA 在 write miss 時會先把整個 line 讀進來（常見會上升）。
- `mem_writes`：WT 會把每次寫入往下層推（通常更高）。
- `write_backs`：WB 會把多次寫合併，最後以 dirty eviction 的形式下推。

## Part B：page coloring 直覺（mapping 影響 cache conflicts）

這節固定一份 VA trace（反覆存取 8 pages，offset=0），然後只改 **free frame order** 來改變 VPN→PPN 分配，最後把 PA trace 丟進 cache 模擬器。

重點觀察：
- `Top sets (good/bad)`：set index 分佈是否變得更集中（衝突更嚴重）。
- `l1_hit` / `mem_reads`：集中到少數 sets 時，direct-mapped cache 會更容易互相驅逐。

下面是「刻意做出 bad mapping」的核心片段（英語註解符合本 repo 規範）：

```python
def build_frame_order_same_low_bits(num_frames: int, step: int, take: int) -> list[int]:  # Build a frame order that repeats low-bit patterns.
    preferred = [i * step for i in range(take) if i * step < num_frames]  # Pick frames like 0,8,16,... so low 3 bits stay constant.
    preferred_set = set(preferred)  # Convert to a set for fast membership tests.
    rest = [f for f in range(num_frames) if f not in preferred_set]  # Append all remaining frames after the preferred ones.
    return preferred + rest  # Return the final free-frame order used by the VM simulator.
```

## Part C：TLB thrashing（page_size × tlb_entries）

這節用「以 page 為單位」的工作集合去掃 `tlb_entries`，同時比較 `page_size=4KB` 與 `2MB` 的差異。  
延伸練習：把工作集合改成「固定 bytes」，再比較兩種 page size 的 TLB 行為（會更公平）。

## 建議你下一步做的改動（最有學習價值）

- 把 `cache_common` 的 `--ways` 從 1 改成 2/4，觀察 direct-mapped 的衝突是否被緩解。  
- 把 Part B 的 `OFFSET` 改成 64、128、256（讓 index bits 更多來自 page offset），觀察 mapping 影響是否變小。  
- 針對 Part A：固定 trace，掃 `--block-size`（32/64/128）看 memory traffic 的敏感度。  

