# 20251225：Week 9 參數變更追加跑測筆記（N / L1_CACHE_SIZE / tile_sizes）

本文件記錄我在 `notebooks/week9_matrix_multiply_write_policies_and_tile_sweep.ipynb` 內做的「追加跑測」：針對 **N**、**L1_CACHE_SIZE**、**tile_sizes** 各自改 1–2 組，重新觀察 `mem_reads / mem_writes / write_backs / L1_hit` 的趨勢，並把結果回填到每個 Experiment 的「筆記區」。

## 我改了什麼

在 Week 9 Notebook 中新增 3 個 code cell（各自對應 Exp1/Exp2/Exp3 的 variants），做以下比較：

- **N 變更**：`N=64` → `N=32`（其他固定）
- **L1_CACHE_SIZE 變更**：`8KB` → `16KB`（其他固定）
- **tile_sizes 變更（Exp3）**：`[4,8,16,32]` → `[2,4,8,16,32,64]`

你可以直接在 Notebook 看到標籤輸出（例如：`[Variant: Exp3] tile_sizes=[2,4,8,16,32,64] ...`），並在每個 Experiment 的「筆記區」看到對應的表格。

## 關鍵程式碼（節錄）

下面是「只改單一參數」的最小做法：保持其他設定不變、只替換 `N` 或 `--cache-size`，再用同一套 trace generator 重跑一次。

```py
N_ALT = 32  # Use smaller N to change total updates and reduce runtime. 

L1_CACHE_SIZE_ALT = 16 * 1024  # Use a larger L1 size to reduce capacity misses. 
base_args_16k = BASE_CACHE_ARGS.copy()  # Copy baseline args so we only change cache-size. 
base_args_16k[1] = str(L1_CACHE_SIZE_ALT)  # Replace the cache-size value (position 1). 

tile_sizes_ext = [2, 4, 8, 16, 32, 64]  # Extend tile list to test smaller/larger blocking factors. 
```

## 我觀察到的趨勢（摘要）

### 1) `N` 變小（64→32）

- `L1_hit` 普遍上升（working set 變小，更容易留在 cache）。
- `mem_reads` 明顯下降（miss/fill 變少，且總存取量本來就縮小）。
- `write-through` 的 `mem_writes` 會隨 top-level writes 縮小（RMW：大致跟 `N^3` 同量級；write-once：更接近 `N^2`）。
- `write-back` 的 `write_backs` 可能變得非常小（如果 dirty blocks 能留到結束、不被 evict，就不會計入 write-back）。

### 2) `L1_CACHE_SIZE` 變大（8KB→16KB）

- `L1_hit` 上升、`mem_reads` 下降（容量變大，miss 少）。
- `write-through` 的 `mem_writes` 幾乎不受影響（因為 hit 也會往下層寫）。
- `write-back` 的 `write_backs` 是否下降要看「dirty blocks 最終會不會被 evict」：如果演算法是 streaming（或 reuse distance 很大），就算 cache 變大也可能仍然會一直把 dirty lines 趕出去。

### 3) `tile_sizes` 擴充（Exp3）

- `tile` 太小（例如 2）可能造成更多 `mem_reads`（重複載入/overhead）。
- `tile` 太大（例如 64）會退化成接近 unblocked（`tile=N`），`mem_reads` 上升、`L1_hit` 下降。
- 最佳 tile 會隨 cache 容量改變（本機：8KB 時 `tile=8` 較佳；16KB 時 `tile=16` 較佳）。

## 如何重跑

1) 開 `notebooks/week9_matrix_multiply_write_policies_and_tile_sweep.ipynb`。  
2) 直接 Run All（或依序跑到 Exp1/Exp2/Exp3 的 variants code cells）。  
3) 看每個「筆記區」的表格，並把你的直覺用一句話寫下來（例如：哪個參數主要影響 `mem_reads`？哪個主要影響 `mem_writes`？）。  

