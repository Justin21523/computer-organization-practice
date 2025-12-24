# 2025/12/24：自動化測試（`unittest`）新增說明

## 目標

本次在 `05-memory-hierarchy/01-cache-basics/` 加入最小但關鍵的 Python 自動化測試，避免未來擴充（例如 CLI、寫入策略）時，不小心改壞核心行為卻不自知。

測試範圍聚焦三件事：
- 位址欄位拆解是否正確（Tag/Set/Offset）
- FIFO / LRU 的 victim 選擇是否符合預期
- 以可重現序列 `A,B,A,C,A` 驗證 FIFO 與 LRU 行為差異

---

## 檔案位置

- 測試檔：`05-memory-hierarchy/01-cache-basics/python/tests/test_cache_simulator.py`

測試檔會在執行時把 `05-memory-hierarchy/01-cache-basics/python/` 加進 `sys.path`，以便直接 `import cache_simulator`（不需要額外安裝套件或封裝成 package）。

---

## 如何執行

在專案根目錄執行：

```bash
python3 -m unittest discover \
  -s 05-memory-hierarchy/01-cache-basics/python/tests \
  -p "test_*.py"
```

---

## 覆蓋重點（對應程式碼區段）

1) **欄位拆解**：透過小型幾何（`cache_size=256, block_size=64, ways=2`）驗證 `SetAssociativeCache._extract_fields()` 的輸出。

2) **策略差異**：用序列 `0, 256, 0, 512, 0`（A,B,A,C,A）測 `replacement_policy="fifo"` 與 `"lru"` 的 eviction 行為是否不同，並檢查最後一次 A 的 hit/miss 是否符合直覺。

這些測試不追求「大量隨機覆蓋」，而是用「可手算、可對照」的案例確保核心規則正確。
