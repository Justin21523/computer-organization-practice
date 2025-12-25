# Week 12 延伸（Sweep + Thrashing）Notebook 補充：一次完成「調參」與「VM 抖動」兩種觀察

本文件對應 `notebooks/week12_e2e_vm_to_multilevel_cache_amat.ipynb` 的 Part D / Part E 延伸內容，目標是把兩個常見考點用同一套 trace 串起來看：

- **Cache 調參（sweep）**：掃 `tlb_entries × tile × L2 size`，看 `vm_pen / mem_tx / e2e_like / dominant` 怎麼變  
- **VM thrashing**：刻意縮小 `num_frames` 並設 `page_fault_latency>0`，看 page fault/eviction 如何把瓶頸推回 VM 端

## Part D：參數 sweep（tlb_entries × tile × L2）

這段會印一張小型掃描表（預設 12 組），你可以直接用兩個訊號抓趨勢：

- `vm_pen`：TLB miss + PT walk + page fault 的平均成本（教學模型）；**TLB 太小時它會主導**
- `mem_tx`：真正到 memory 的 transactions（L2 enabled 時看 `L2->Mem`）；**L2 關掉或 locality 變差時它會暴增**

## Part E：VM thrashing（page_fault_latency>0 + 小 frames）

這段會額外印出 VM 指標：

- `page_faults / page_evictions / disk_writes`：用來量化「frames 不夠」造成的抖動與 dirty evictions
- `vm_pf_cy`：page fault latency 平均攤到每次存取的 cycles（即使 fault rate 很低，也可能因 latency 很大而主導）

## 核心程式碼（節錄：在主表後執行 Part D/E）

Notebook 的設計是先跑主整合表，再接著跑 sweep 與 thrashing（避免在 helper 尚未定義時就執行）。下面是最核心的呼叫點：

```py
if 'run_part_d_sweep' in globals():  # Run the sweep only when the helper function is defined. 
    _ = run_part_d_sweep()  # Execute the sweep and print the integrated table to stdout. 

if 'run_part_e_thrashing' in globals():  # Run the thrashing experiment only when the helper is defined. 
    _ = run_part_e_thrashing()  # Execute thrashing and print VM+cache metrics to stdout. 
```

