# Week 11（VM/TLB → Cache）Notebook 說明：matmul trace、page size、TLB、與 page coloring

本文件說明 `notebooks/week11_vm_tlb_mapping_affects_cache_matmul.ipynb` 的用途與使用方式。這份學習單的核心是把同一份 **矩陣乘法（blocked RMW）Virtual Address trace**：
1) 先用 `vm_trace_simulator.py` 做 VA→PA（同時量測 `tlb_hit_rate / avg_cycles`）  
2) 再把產生出的 **Physical Address trace** 丟進 `cache_simulator.py`（量測 `L1_hit / mem_reads / write_backs`）

## 相關檔案

- Notebook：`notebooks/week11_vm_tlb_mapping_affects_cache_matmul.ipynb`
- VM/TLB 模擬器：`05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py`
- Cache 模擬器：`05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`

## 你要帶走的三個直覺

1) **page size 變大 → VPN 數量變少 → TLB 更容易放得下 working set**  
   同一份工作集合下，4KB pages 可能需要很多 VPN；2MB pages 往往只需要少量 VPN。

2) **什麼時候 page coloring 會影響 cache？**  
   關鍵判斷：`num_sets > page_size / line_size`。  
   若成立，cache 的 set index 會用到 PPN bits，這時「OS 分配到哪個 frame（PPN）」會改變 set 分佈與衝突率。

3) **page coloring 的目標（直觀）**  
   避免大量活躍 pages 被分配到「同一個 color」，導致它們集中映射到同一群 sets，造成 conflict misses 與 write-backs 暴增。

## Notebook 結構（對應 Part A/B/C）

- **Part A**：先算 A/B/C 的 bytes 與 pages（4KB vs 2MB），並用 `sets` 與 `page_lines` 判斷 PPN 是否會進入 index。  
- **Part B**：掃 `page_size × tlb_entries × tile`（只看 VM/TLB 指標）。為了不讓 page fault latency 蓋過趨勢，這裡把 `page_fault_latency=0`。  
- **Part C**：固定 4KB pages 與 `cache=32KB/64B/2-way (sets=256)`，比較兩種 free-frame order（mixed vs same-color-first）對 cache 統計的影響。

## 核心程式碼（節錄：做 frame coloring 對照）

下面節錄的是 Part C 的核心流程：先決定 colors（以 sets 與 page_lines 推出），再建立兩種 free-frame order，最後「翻譯 VA→PA 並寫檔」→「跑 cache」。

```py
colors = 4  # Compute page colors for this cache geometry (sets / page_lines). 

order_mixed = list(range(num_frames))  # Use sequential frames to mix colors early. 
order_same_color_first = build_free_frame_order_grouped_by_mod(  # Group frames so first pages share one color. 
    num_frames=num_frames,  # Provide total frame count. 
    mod=colors,  # Group by color (PPN % colors). 
)  # End grouped free-frame order construction. 

vm_res = translate_va_events(  # Translate VA events into PA tokens for the cache simulator. 
    events=events,  # Provide (is_write, va) event stream. 
    vm_config=vm_cfg,  # Provide VM config (page_size, tlb_entries, num_frames, etc.). 
    free_frame_order=order_same_color_first,  # Choose a deterministic allocation order. 
    pa_out_path=pa_path,  # Write PA trace file for cache input. 
    cache_geometry=cache_geom,  # Track set-index histogram while writing PA tokens. 
)  # End translation call. 

cache_res = run_cache_from_pa_file(  # Run the cache simulator on the generated PA trace. 
    cache_args=cache_args,  # Provide cache CLI args (size/ways/policy/write policy). 
    pa_trace_path=pa_path,  # Provide the PA trace path. 
)  # End cache run call. 
```

## 使用方式

1) 開啟 `notebooks/week11_vm_tlb_mapping_affects_cache_matmul.ipynb`。  
2) 依序執行 Part A → Part C，並把你看到的 `tlb_hit_rate / vm_avg_cy` 與 `L1_hit / mem_reads / write_backs` 寫進每段「筆記區」。  
3) 想自己延伸：把 cache 的 `ways` 改大（例如 4 或 8），再看 `same-color-first` 的衝突是否會被緩解。  

