# 2025/12/24：寫入策略（Write-Through / Write-Back）與寫入配置（Write-Allocate / No-Write-Allocate）

## 目標

在 `05-memory-hierarchy/01-cache-basics/python/cache_simulator.py` 加入更貼近真實快取的「寫入行為」模擬，包含：

- **Write-Through (WT)**：每次 write 都直接寫到主記憶體
- **Write-Back (WB)**：write 先寫在 cache，標記 dirty，等 eviction 才回寫主記憶體
- **Write-Allocate (WA)**：write miss 先把 block 載入 cache，再寫
- **No-Write-Allocate (NWA)**：write miss 直接寫主記憶體，不載入 cache

並在輸出中加入：
- `Dirty` 狀態
- `Memory reads/writes` 與 `write-backs` 統計

---

## 程式碼設計（核心概念）

### Dirty bit

`CacheLine` 新增 `dirty: bool`，只有在 **write-back** 模式下才有實質意義：

```py
@dataclass
class CacheLine:
    ...
    dirty: bool = False
```

- WB + write hit：`dirty=True`
- WB + read miss fill：`dirty=False`（從 memory 載入後，cache 與 memory 一致）

### 主要存取邏輯

`SetAssociativeCache.access(address, is_write=False)` 依 `is_write` 分成 read/write 路徑，並依 `write_policy` + `write_allocate_policy` 決定：
- miss 時是否 allocate
- eviction 時是否 write-back
- write 時是否立即 memory write

---

## CLI 使用方式

新增參數：
- `--write-policy write-through|write-back`
- `--write-allocate write-allocate|no-write-allocate`

輸入序列支援 `r:` / `w:` 前綴（預設 token 視為 read）：

```bash
python3 05-memory-hierarchy/01-cache-basics/python/cache_simulator.py \
  --cache-size 128 --block-size 64 --ways 1 --address-bits 16 \
  --write-policy write-back --write-allocate write-allocate \
  --addresses w:0 r:64 w:128 --trace
```

### 你應該觀察到什麼？

在 WB/WA 的例子中：
- `w:0` 會把該 line 標成 dirty
- 當後續 `w:128` 造成 eviction 且 victim dirty 時，trace 會顯示 `WB=Y`，summary 的 `write-backs` 會增加

相對地，在 WT/NWA：

```bash
python3 05-memory-hierarchy/01-cache-basics/python/cache_simulator.py \
  --write-policy write-through --write-allocate no-write-allocate \
  --addresses w:0 w:0 r:0
```

你會看到：
- writes 幾乎都直接增加 `Memory writes`
- write miss 不會 allocate，因此 cache 命中率可能更低（但 cache 汙染較少）

---

## 目前限制與可延伸方向

- 目前僅模擬 tag/set/offset、replacement、dirty 與 memory traffic，不模擬實際資料內容與 miss penalty 時間。
- 可延伸：加入 write buffer、store coalescing、或分離統計 L1/L2 等多層快取模型。
