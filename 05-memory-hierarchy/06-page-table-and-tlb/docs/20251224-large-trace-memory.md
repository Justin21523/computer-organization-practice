# 大型 trace 的記憶體優化：只在需要時記錄 per-access VM trace

本文件說明 `05-memory-hierarchy/06-page-table-and-tlb/python/vm_trace_simulator.py` 的一個實用改動：當 trace 很大時（例如長迴圈、矩陣訪存序列），避免把每次存取的 trace row 全部存進記憶體，讓模擬器更適合做參數掃描與大型實驗。

## 背景問題

`VirtualMemorySimulator.access()` 原本會在 `self.trace` 中 **為每一次存取都追加一筆 `VMTraceRow`**，以支援 CLI 的 `--trace` 印表格。

但在大型 trace 下，`self.trace` 可能佔用大量記憶體，而你多半只需要 Summary（TLB hits/misses、page faults、平均 cycles）。

## 解法：`record_trace`

新增 `record_trace: bool = True` 參數：

- `True`：保留完整 `self.trace`（用於 `--trace` 或除錯/教學）
- `False`：不保留每筆 `VMTraceRow`（節省記憶體）

核心邏輯如下（節錄）：

```py
if self.record_trace:
    self.trace.append(VMTraceRow(...))
```

## CLI 行為的變更

在 CLI 模式中（`python3 vm_trace_simulator.py ...`），模擬器只會在你加上 `--trace` 時才記錄 per-access rows：

- `--trace`：`record_trace=True`（可印表格）
- 未加 `--trace`：`record_trace=False`（只輸出 Summary，較省記憶體）

