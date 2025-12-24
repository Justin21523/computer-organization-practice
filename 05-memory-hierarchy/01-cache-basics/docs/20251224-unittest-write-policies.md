# 2025/12/24：補齊寫入策略（WT/WB + WA/NWA）unittest 測試說明

## 目標

在 `05-memory-hierarchy/01-cache-basics/python/cache_simulator.py` 加入寫入策略後，下一個高風險點是：未來重構或加功能時，很容易把 **WT/WB** 或 **WA/NWA** 的細節弄錯（例如：write miss 是否應該 allocate、dirty eviction 是否應該 write-back）。

因此本次補齊 `unittest`，用「可手算、可重現」的最小案例鎖定核心規則。

---

## 測試位置與執行方式

- 測試檔：`05-memory-hierarchy/01-cache-basics/python/tests/test_cache_simulator.py`

執行：

```bash
python3 -m unittest discover \
  -s 05-memory-hierarchy/01-cache-basics/python/tests \
  -p "test_*.py"
```

---

## 覆蓋行為（四種組合）

### 1) Write-Through + Write-Allocate（WT+WA）

寫入 miss 時會：
- 先 **讀一個 block** 進 cache（`mem_read=True`）
- 再 **把 write-through 的 store 寫到下層**（`mem_write=True`）
- dirty 應保持 `False`

測試對應：`TestWritePolicies.test_write_through_write_allocate_write_miss_allocates_and_writes()`

---

### 2) Write-Through + No-Write-Allocate（WT+NWA）

寫入 miss 時會：
- **不 allocate**（cache 不被污染）
- **直接寫到下層**（`mem_write=True`，且 `way=None`）

接著讀同位址應該是 read miss（因為先前 write miss 沒有把 block 放進 cache）。

測試對應：`TestWritePolicies.test_write_through_no_write_allocate_write_miss_bypasses_cache()`

---

### 3) Write-Back + Write-Allocate（WB+WA）

寫入 miss 時會：
- 先 **讀一個 block** 進 cache（`mem_read=True`）
- **不立即寫到下層**（`mem_write=False`）
- 把 line 標成 `dirty=True`

當後續存取造成 eviction，且 victim dirty 時，應出現：
- `mem_write=True` 且 `write_back=True`

測試對應：`TestWritePolicies.test_write_back_write_allocate_dirty_writeback_on_eviction()`

---

### 4) Write-Back + No-Write-Allocate（WB+NWA）

寫入 miss 時會：
- **不 allocate**
- **直接寫到下層**（這不是 write-back eviction，而是 bypass write）

接著讀同位址依然應該是 read miss（因為 write miss 沒有把 block 放進 cache）。

測試對應：`TestWritePolicies.test_write_back_no_write_allocate_write_miss_bypasses_cache()`

---

## 相關程式碼區段（摘要）

測試主要驗證 `access_history` 內的欄位（節錄）：

```py
{
  "is_write": bool,
  "hit": bool,
  "allocated": bool,
  "mem_read": bool,
  "mem_write": bool,
  "write_back": bool,
  "dirty_after": Optional[bool],
}
```

這些欄位能讓測試在不「推測內部狀態」的情況下，直接驗證政策是否符合預期，且輸出也可用 `--trace` 直觀看到。
