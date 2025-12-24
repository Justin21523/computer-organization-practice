# 2025/12/24：Set-Associative Cache（支援 LRU / FIFO）實作說明

## 目標

本次將 `05-memory-hierarchy/01-cache-basics/python/cache_simulator.py` 從「僅直接映射」擴充成可設定的 **N-way set-associative cache**，並加入兩種常見替換策略：

- **LRU**（Least Recently Used）
- **FIFO**（First In, First Out）

同時保留「直接映射」作為 **associativity=1 的特例**，避免破壞原本的教學用途。

---

## 快取幾何（Cache Geometry）與位址拆解

給定：
- `cache_size`：快取容量（Bytes）
- `block_size`：區塊大小（Bytes）
- `associativity`：每個 Set 的 ways 數（N-way）

推導：
- `total_lines = cache_size / block_size`
- `num_sets = total_lines / associativity`
- `offset_bits = log2(block_size)`
- `index_bits  = log2(num_sets)`
- `tag_bits    = address_bits - index_bits - offset_bits`

程式中採用 `bit_length()-1` 來做 `log2(2^k)=k` 的計算，並限制 `block_size` 與 `num_sets` 必須是 2 的次方，讓 Index/Offset 可以用位元遮罩直接抽取。

---

## 資料結構設計

快取以「Set → Way」的二維結構儲存：
- `sets[set_index][way_index] -> CacheLine`

每個 `CacheLine` 同時存放 tag 與替換策略所需的時間戳記：

```py
@dataclass
class CacheLine:
    valid: bool = False
    tag: Optional[int] = None
    inserted_at: int = 0  # FIFO uses this
    last_used: int = 0    # LRU uses this
```

其中 `_time` 是全域遞增的「邏輯時鐘」，每次 `access()` 都會 +1，用來建立順序關係。

---

## 存取流程（Hit / Miss）

核心流程：
1) 由位址抽出 `(tag, set_index, offset)`
2) 在該 `set_index` 的所有 ways 內搜尋是否存在相同 tag（且 valid）
3) Hit：更新 `last_used`
4) Miss：選出 victim way（優先找空的 way，否則依 LRU/FIFO 挑一個），寫入新 tag，並更新時間戳

程式中的 hit/miss 分支大意如下：

```py
hit_way_index = self._find_hit_way(set_index, tag)
if hit_way_index is not None:
    self.hits += 1
    cache_line.last_used = self._time
else:
    self.misses += 1
    victim_way_index = self._select_victim_way(set_index)
    cache_line.tag = tag
    cache_line.inserted_at = self._time
    cache_line.last_used = self._time
```

---

## 替換策略（LRU vs FIFO）

當 Set 內沒有空 way 時才需要替換：

- **FIFO**：淘汰 `inserted_at` 最小（最早被填入）的那一行
- **LRU**：淘汰 `last_used` 最小（最久沒被使用）的那一行

對應到程式的 victim 選擇邏輯（節錄）：

```py
if self.replacement_policy == "fifo":
    # pick smallest inserted_at
else:
    # pick smallest last_used
```

---

## 如何執行與驗證

執行全部示範：

```bash
python3 05-memory-hierarchy/01-cache-basics/python/cache_simulator.py
```

只跑特定示範（建議依序觀察）：

```bash
python3 05-memory-hierarchy/01-cache-basics/python/cache_simulator.py --demo conflict
python3 05-memory-hierarchy/01-cache-basics/python/cache_simulator.py --demo policy
```

### 預期觀察

- `--demo conflict`：
  - 1-way（Direct-Mapped）在 `0,256,0,256,...` 會因同 set 競爭而頻繁 miss
  - 2-way 能同時容納兩個 tag，因此在前兩次 compulsory miss 後，後續更容易 hit
- `--demo policy`：
  - 在 `A,B,A,C,A` 模式下，FIFO 可能會淘汰「最早進來的 A」，導致最後一次 A miss
  - LRU 會保留「剛用過的 A」，更容易讓最後一次 A hit

---

## 目前簡化/限制（後續可延伸）

- 僅模擬 tag/set/offset 與替換，不模擬 dirty bit、write-back/write-through、寫入配置策略（write-allocate 等）。
- 不計入 miss penalty、實際時間，只用 hit/miss 與替換行為作教學。
- 若要更貼近 COD 後續章節，可延伸：
  - 加入 write path（read/write 分開統計）
  - 加入 dirty bit 與 write-back 行為
  - 加入不同映射（Fully associative、pseudo-LRU 等）
