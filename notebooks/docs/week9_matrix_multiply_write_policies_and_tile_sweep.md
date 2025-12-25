# Week 9（矩陣乘法）Notebook 說明：更真實寫入模型 + Write Policy + Tile Sweep

本文件說明 `notebooks/week9_matrix_multiply_write_policies_and_tile_sweep.ipynb` 的學習目標與使用方式。這份學習單延續 Week 6 的矩陣乘法 trace，但把 **C 的寫入行為**補得更貼近真實，並用本 repo 的快取模擬器量化：
- `write-through` vs `write-back`
- `write-allocate` vs `no-write-allocate`
- tile size（blocking）對 locality / memory traffic 的影響

## 相關檔案

- Notebook：`notebooks/week9_matrix_multiply_write_policies_and_tile_sweep.ipynb`
- Cache 模擬器（CLI）：`05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`

## 三個實驗在看什麼

1) **Write-once（C = A×B）**：只在最後寫一次 `C[i][j]`（不讀 C）。  
   重點：WA 可能觸發「read-for-ownership（RFO）」→ `mem_reads` 上升；NWA 可能減少 reads 但讓 `mem_writes` 上升。

2) **RMW per update（C += ...）**：每次更新都做 `read C` + `write C`。  
   重點：WT 即使 hit 也會往下層寫，`mem_writes` 會非常敏感；WB 則多半把寫入延後到 eviction（`write_backs`）。

3) **Blocked RMW + tile sweep**：把更新順序換成 `ii/kk/jj` tiles，掃 tile size。  
   重點：tile 太大會讓 working set 超過 cache；tile 太小則可能增加重複載入的 overhead，最佳值通常落在兩者折衷點。

## 指標怎麼讀

- `mem_reads`：block fills /（WA 時的）RFO 讀取
- `mem_writes`：write-through stores、no-allocate bypass writes、以及 write-back 造成的寫回（traffic）
- `write_backs`：dirty eviction 寫回次數（`mem_writes` 的子集合）

## 核心程式碼（節錄）

下面節錄的是「把 token trace 丟進 CLI」的最小流程（Notebook 內會把 tokens **串流寫檔**，避免大 trace 佔用太多 RAM）：

```py
cache_args = [  # Build cache CLI args for one run. 
    "--cache-size", "8192",  # Set L1 cache size (bytes). 
    "--block-size", "64",  # Set cache line size (bytes). 
    "--ways", "4",  # Set associativity (ways). 
    "--policy", "lru",  # Use LRU replacement policy. 
    "--address-bits", "32",  # Fix address width for tag/index/offset. 
    "--write-policy", "write-back",  # Choose write-back or write-through. 
    "--write-allocate", "write-allocate",  # Choose WA or NWA on write miss. 
]  # End args list. 

tokens = generate_matmul_rmw_tokens_blocked(  # Generate blocked RMW tokens (C read+write per update). 
    n=64,  # Matrix dimension (N x N). 
    elem=4,  # Element size in bytes. 
    base_a=0x00000000,  # Base address for A. 
    base_b=0x01000000,  # Base address for B. 
    base_c=0x02000000,  # Base address for C. 
    tile=8,  # Tile size for blocking. 
)  # End token generator call. 

result = run_cache_from_token_iter(cache_args=cache_args, token_iter=tokens)  # Run CLI and parse Summary. 
print(result.summary)  # Inspect hit rate and traffic metrics. 
```

## 使用方式

1) 在 repo 根目錄執行 `jupyter lab`（或 `jupyter notebook`）。  
2) 開啟 `notebooks/week9_matrix_multiply_write_policies_and_tile_sweep.ipynb`。  
3) 依序執行三個 Experiments，並把你觀察到的趨勢寫進每個「筆記區」。  

