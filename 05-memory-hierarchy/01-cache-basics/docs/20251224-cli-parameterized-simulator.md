# 2025/12/24：可參數化 CLI（支援 `--cache-size/--block-size/--ways/--policy/--address-bits`）

## 目標

讓 `05-memory-hierarchy/01-cache-basics/python/cache_simulator.py` 不只是一個「固定示範腳本」，也能直接當成 **可重複實驗的 CLI 工具** 使用：你用參數指定快取幾何與策略、用指令列或檔案餵存取序列，程式輸出 **hit rate 與替換統計**（如 evictions）以及摘要資訊。

---

## 新增的 CLI 參數（重點）

快取配置：
- `--cache-size`：快取大小（Bytes）
- `--block-size`：Block/Line 大小（Bytes）
- `--ways`：相連度（N-way）
- `--policy`：替換策略（`lru` / `fifo`）
- `--address-bits`：位址寬度（bits）

輸入存取序列：
- `--addresses ...`：直接輸入序列（支援空白或逗號分隔，支援 `0x..`）
- `--addr-file <path>`：從檔案讀取序列（支援 `#` 註解行）

輸出控制：
- `--trace`：印出每次存取的 trace 表格
- `--max-trace N`：限制 trace 筆數
- `--state`：印出最後的 cache set/way 狀態

---

## 存取序列格式

預設 token 代表 **read**：

```bash
python3 05-memory-hierarchy/01-cache-basics/python/cache_simulator.py \
  --cache-size 256 --block-size 64 --ways 2 --policy lru --address-bits 16 \
  --addresses 0 64 128 0 64 192 0 256 0
```

另外也支援在 token 前加上 `r:` / `w:`（此格式會在「寫入策略」實作中派上用場）：

```bash
python3 05-memory-hierarchy/01-cache-basics/python/cache_simulator.py \
  --addresses w:0 r:64 w:128 --trace
```

對應到程式碼的解析入口是 `parse_access_event_token()`，它會把每個 token 轉成 `(is_write, address)` 的結構化事件。

---

## 輸出摘要（Summary）

CLI 模式結束後會輸出：
- `Hit rate`
- `Evictions` / `Eviction rate`
- （延伸）`Memory reads/writes` 等 traffic 統計

這些統計用於快速比較不同 `--ways/--policy` 的效果，而不需要手動改程式或人工算表格。
