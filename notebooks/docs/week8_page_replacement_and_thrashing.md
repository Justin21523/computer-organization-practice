# Week 8：Page Replacement / Thrashing（含 Belady anomaly）學習單說明

對應 Notebook：`notebooks/week8_page_replacement_and_thrashing.ipynb`  
本週目標：用可重現的 reference string 與 working set trace，建立你對 **page replacement**、**dirty pages**、**thrashing** 的直覺，並能把結果用「統計」講清楚。

## 如何使用

1) 在 repo 根目錄啟動 Jupyter：`jupyter lab`（或 `jupyter notebook`）。  
2) 開啟 `notebooks/week8_page_replacement_and_thrashing.ipynb`。  
3) 依序執行 Part A → B → C → D（可選）。  
4) 每一節先寫下你的預測，再跑出表格，最後把差異原因寫進筆記區。

## Part A：Belady anomaly（FIFO）

使用經典 reference string：`1 2 3 4 1 2 5 1 2 3 4 5`，比較：
- `page_replacement=fifo`，frames=3 vs 4
- `page_replacement=lru`，frames=3 vs 4

你要觀察：FIFO 可能出現「frames 增加但 faults 變多」；LRU 不會（stack property）。

## Part B：Dirty pages → disk writes

同一份 reference string，做兩種 trace：
- read-only（全部 `r:`）
- write-heavy（全部 `w:`）

你要觀察：`disk_writes` 會在 write-heavy 明顯上升，因為 dirty page 被 evict 時需要寫回（教學模型用 `disk_writes` 計數呈現）。

## Part C：Thrashing threshold（working set vs frames）

用 `num_pages=32` 的 working set，掃 `frames=[4,8,16,32]`，並比較：
- `repeats_per_page=1`（幾乎沒有 locality）
- `repeats_per_page=16`（同一頁內連續存取 16 次）

你要觀察：
- frames < working set 且 repeats=1：fault rate 逼近 100%（典型 thrashing）
- repeats 變大：fault rate 下降（同一個 fault 被「攤提」到多次 access）

## Part D（可選）：E2E-like（VM avg + Cache AMAT-like）

這節把 VM 與 cache 放一起看：`E2E-like ≈ VM_avg + Cache_AMAT-like`。  
提醒：有 page replacement 時，真實系統還會牽涉 page-in 寫入記憶體、cache coherence/invalidations；為了避免把這些細節硬塞進模型，本節 cache 端以 **VA pattern 當作 stable PA** 來估算 AMAT-like（看趨勢）。

## 建議你下一步怎麼改（最有學習價值）

- 把 Part A 的 reference string 換成你課本/投影片的例子，確認 FIFO 的 anomaly 是否仍出現。  
- 把 Part B 改成「只有部分 page 是 write」：例如每輪只寫固定 8 個 pages，觀察 `disk_writes` 如何隨工作集合改變。  
- 在 Part C 加一個 `page_replacement='fifo'` 版本，對照 LRU/FIFO 在 thrashing 下的差異。  
- 延伸：把 `page_size` 改成 `2*1024*1024`，搭配小 `tlb_entries`，看 TLB thrashing 與 paging 的相對影響。  

