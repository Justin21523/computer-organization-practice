# 大型 trace 的記憶體優化：只在需要時記錄 per-access history

本文件說明 `05-memory-hierarchy/01-cache-basics/python/cache_simulator.py` 的一個實用改動：當 trace 很大（例如矩陣乘法、長迴圈產生的訪存序列）時，避免因為「每次存取都存一份 history」而造成不必要的記憶體負擔。

## 背景問題

`SetAssociativeCache.access()` 原本會在 `self.access_history` 中 **為每一次存取都追加一筆 dict**，方便 `--trace` 印表格。

但在大型 trace（數十萬～數百萬次存取）下：
- `access_history` 會佔用大量記憶體
- 其實多數情況你只想看 Summary，不需要每一步 trace

## 解法：`record_history` + `last_access`

### 1) `record_history` 參數

新增 `record_history: bool = True`：
- `True`：保留完整 `access_history`（用於 `--trace` 或教學觀察）
- `False`：不保留整段 history（節省記憶體）

### 2) `last_access` 欄位

即使 `record_history=False`，仍然會保留「最新一次存取」的結果在 `last_access`，方便上層邏輯做低成本判斷（例如 L1→L2 轉換）：

```py
access_record = {...}  # One access outcome dictionary.
self.last_access = access_record  # Always keep the latest record.
if self.record_history:
    self.access_history.append(access_record)  # Only keep full history when enabled.
```

## CLI 行為的變更（重要）

在 CLI mode（使用 `--addresses/--addr-file`）下：
- L1 只有在 `--trace` 時才會記錄完整 history
- L2 只有在 `--trace-l2` 時才會記錄完整 history

同時，兩層快取的「L1→L2 交易轉換」不再依賴 `access_history[-1]`，而改用 `last_access`，因此就算不記錄整段 history，也能正確模擬 L2。

