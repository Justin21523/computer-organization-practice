# Week 10（多層快取）Notebook 說明：L1/L2 + AMAT-like + matmul tile sweep

本文件說明 `notebooks/week10_multilevel_cache_amat_matmul_tile_sweep.ipynb` 的學習目標與使用方式。這份學習單延續 Week 9 的 **blocked RMW matmul** trace，加入 **L2** 後觀察：
- **真正對主記憶體的流量**應該看 `L2->Mem reads/writes`（而不是 L1 的 `Memory reads/writes`）
- 用 `--l1-hit-latency/--l2-hit-latency/--memory-latency` 估算 **AMAT-like**，理解「哪一層在主導平均成本」
- tile size 最佳值是否會因為 L2 的存在而改變（L2 能吸收 miss，使最佳化目標不同）

## 相關檔案

- Notebook：`notebooks/week10_multilevel_cache_amat_matmul_tile_sweep.ipynb`
- Cache 模擬器（CLI）：`05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`

## 三個實驗在看什麼

1) **Experiment 1（固定 tile）**：比較 L1-only vs L1+L2 的 `mem_tx` 與 `AMAT-like`。  
2) **Experiment 2（tile sweep）**：掃 `tile_sizes=[2,4,8,16,32,64]`，同時跑 L1-only 與 L1+L2，對照：
   - L1-only：`mem_reads/mem_writes/write_backs` 直接代表主記憶體流量  
   - L1+L2：主記憶體流量要看 `L2->Mem reads/writes`  
3) **Experiment 3（掃 L2 size）**：固定 tile（預設 16），掃 `L2 size` 觀察容量不足時的 write-back（dirty eviction）會如何增加 `mem_writes`。

## 指標怎麼讀（重點）

- `L1_hit`：只看 **L1** 命中率；加不加 L2 通常不會直接改變它  
- `L2_hit`：只在 L2 enabled 時才有（L1 miss / write-through / write-back 會造成 L2 access）  
- `mem_reads/mem_writes/write_backs`：Notebook 統一用「**真正對主記憶體**」的流量（L1-only 時 = L1；L1+L2 時 = L2->Mem）  
- 注意：`write-back` 只在 **eviction** 時寫回；模擬器不會在程式結束時自動 flush，所以可能看到 `mem_writes=0`

## 核心程式碼（節錄）

下面節錄的是「同一份 trace，用不同 CLI 參數跑 L1-only vs L1+L2」的最小流程：

```py
base_l1_args = [  # Base L1 args for all runs. 
    "--cache-size", "8192",  # Set L1 size (bytes). 
    "--block-size", "64",  # Set L1 block size (bytes). 
    "--ways", "4",  # Set L1 associativity. 
    "--policy", "lru",  # Use LRU replacement. 
    "--write-policy", "write-back",  # Use write-back policy. 
    "--write-allocate", "write-allocate",  # Use write-allocate on write miss. 
    "--l1-hit-latency", "1",  # L1 hit latency (cycles). 
    "--memory-latency", "100",  # Memory latency (cycles). 
]  # End base_l1_args. 

base_l2_args = [  # Enable L2 by providing a positive size. 
    "--l2-cache-size", "65536",  # Set L2 size (bytes). 
    "--l2-block-size", "64",  # Set L2 block size. 
    "--l2-ways", "8",  # Set L2 associativity. 
    "--l2-policy", "lru",  # Use LRU at L2. 
    "--l2-hit-latency", "10",  # L2 hit latency (cycles). 
]  # End base_l2_args. 

res_l1 = run_cache_from_token_iter(cache_args=base_l1_args, token_iter=tokens)  # Run L1-only. 
res_l1_l2 = run_cache_from_token_iter(cache_args=base_l1_args + base_l2_args, token_iter=tokens)  # Run L1+L2. 
```

## 使用方式

1) 開啟 `notebooks/week10_multilevel_cache_amat_matmul_tile_sweep.ipynb`。  
2) 若執行太慢，先把 `N=64` 改成 `N=32`。  
3) 依序執行三個 Experiments，並在每段「筆記區」寫下你看到的 `mem_reads/mem_writes/write_backs/L1_hit` 趨勢。  

