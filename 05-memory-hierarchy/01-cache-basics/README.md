# 快取記憶體基礎
**Cache Basics**

---

## 核心概念

### 為什麼需要快取？

處理器與主記憶體之間存在巨大的速度差距：
- 現代 CPU 每奈秒可執行數個指令
- DRAM 存取延遲約 50-100 奈秒

**快取 (Cache)** 是一塊小而快的記憶體，位於 CPU 與主記憶體之間，
利用**局部性原理 (Principle of Locality)** 來縮小這個速度差距。

### 局部性原理 (Locality of Reference)

| 中文名稱 | 英文名稱 | 說明 |
|----------|----------|------|
| 時間局部性 | Temporal Locality | 最近存取的資料很可能再次被存取 |
| 空間局部性 | Spatial Locality | 相鄰記憶體位址的資料很可能被存取 |

**程式範例**：
```c
// 時間局部性：變數 sum 被重複存取
int sum = 0;
for (int i = 0; i < n; i++) {
    sum += arr[i];  // sum 每次都被存取
}

// 空間局部性：arr[0], arr[1], arr[2]... 連續存取
for (int i = 0; i < n; i++) {
    arr[i] = i;     // 連續的記憶體位址
}
```

### 快取命中與未命中 (Cache Hit vs Cache Miss)

| 術語 | 英文 | 說明 |
|------|------|------|
| 快取命中 | Cache Hit | 資料在快取中找到 |
| 快取未命中 | Cache Miss | 資料不在快取中，需從下層取得 |
| 命中率 | Hit Rate | Hit 次數 / 總存取次數 |
| 未命中率 | Miss Rate | 1 - Hit Rate |
| 未命中代價 | Miss Penalty | 從下層取得資料所需時間 |

### 快取區塊 (Cache Block / Cache Line)

快取以**區塊 (Block)** 為單位存取，而非單一 Byte。
典型的 Cache Line 大小為 **32 或 64 Bytes**。

好處：利用空間局部性，一次載入相鄰的多個資料。

---

## 直接映射快取 (Direct-Mapped Cache)

### 位址拆解

在直接映射快取中，記憶體位址被拆解為三個部分：

```
|<-------- Tag -------->|<--- Index --->|<- Offset ->|
```

| 欄位 | 英文 | 用途 |
|------|------|------|
| 標籤 | Tag | 區分映射到同一 Cache Line 的不同位址 |
| 索引 | Index | 決定資料放在哪個 Cache Line |
| 區塊偏移 | Block Offset | 定位 Block 內的特定 Byte |

### 位元數計算公式

假設：
- 位址寬度 = **A** 位元
- Cache 大小 = **C** Bytes
- Block 大小 = **B** Bytes
- Cache Lines 數量 = C / B

則：
- **Offset bits** = log₂(B)
- **Index bits** = log₂(C / B) = log₂(Cache Lines 數量)
- **Tag bits** = A - Index bits - Offset bits

### 範例計算

**題目**：32-bit 位址，Cache 大小 = 16KB，Block 大小 = 64 Bytes

```
Cache Lines = 16KB / 64B = 256 = 2^8

Offset bits = log₂(64) = 6
Index bits  = log₂(256) = 8
Tag bits    = 32 - 8 - 6 = 18
```

---

## 快取運作流程

### 讀取流程 (Cache Read)

1. CPU 發出記憶體位址
2. 從位址中提取 Index，找到對應的 Cache Line
3. 比較該 Line 的 Tag 與位址中的 Tag
4. 若 Tag 相符且 Valid bit = 1 → **Hit**，從 Cache 取得資料
5. 若 Tag 不符或 Valid bit = 0 → **Miss**，從主記憶體載入整個 Block

### Hit/Miss 判斷範例

假設快取配置：4 Lines, Block size = 4 Bytes, 直接映射

存取序列：0, 4, 8, 0, 4, 12, 0

```
位址 0:  Index = 0, Tag = 0 → Miss (冷啟動)
位址 4:  Index = 1, Tag = 0 → Miss (冷啟動)
位址 8:  Index = 2, Tag = 0 → Miss (冷啟動)
位址 0:  Index = 0, Tag = 0 → Hit! (時間局部性)
位址 4:  Index = 1, Tag = 0 → Hit! (時間局部性)
位址 12: Index = 3, Tag = 0 → Miss (冷啟動)
位址 0:  Index = 0, Tag = 0 → Hit!

Hit Rate = 3/7 ≈ 42.9%
```

---

## 對應 COD 章節

本單元對應《Computer Organization and Design》第五章的前半部分，
涵蓋以下主題：
- 記憶體階層的動機與基本概念
- 局部性原理
- 直接映射快取的運作方式
- 位址拆解與 Tag/Index/Offset 計算

---

## 與考試常見題型的連結

1. **位元數計算**：給定 Cache 配置，計算 Tag/Index/Offset 各佔幾位元
2. **Hit/Miss 判斷**：給定存取序列，追蹤每次存取的結果
3. **Hit Rate 計算**：統計並計算命中率
4. **概念題**：解釋為什麼某種存取模式對 Cache 友善/不友善
5. **程式改進**：如何修改程式以提高 Cache 命中率

---

## 程式碼範例清單

| 檔案 | 語言 | 用途說明 |
|------|------|----------|
| [cache_simulator.py](./python/cache_simulator.py) | Python | 快取模擬器（預設直接映射，支援 N-way、LRU/FIFO），可觀察 Hit/Miss 與替換行為 |
| [access_pattern_demo.py](./python/access_pattern_demo.py) | Python | 比較 Row-major vs Column-major 存取的 Cache 效果 |
| [cache_timing.c](./c/cache_timing.c) | C | 實際量測不同 Stride 存取的執行時間差異 |
| [array_traversal.c](./c/array_traversal.c) | C | Row-major vs Column-major 的效能實測 |

## 實作說明文件

- [2025/12/24：Set-Associative Cache（支援 LRU / FIFO）實作說明](./docs/20251224-set-associative-cache.md)
- [2025/12/24：可參數化 CLI（支援 --cache-size/--block-size/--ways/--policy/--address-bits）](./docs/20251224-cli-parameterized-simulator.md)
- [2025/12/24：自動化測試（unittest）新增說明](./docs/20251224-unittest-cache-simulator.md)
- [2025/12/24：補齊寫入策略（WT/WB + WA/NWA）unittest 測試說明](./docs/20251224-unittest-write-policies.md)
- [2025/12/24：寫入策略（Write-Through / Write-Back）與寫入配置（Write-Allocate / No-Write-Allocate）](./docs/20251224-write-policies.md)
- [2025/12/24：兩層快取（L1/L2）+ AMAT（可設定 latency）實作說明](./docs/20251224-two-level-cache-amat.md)
- [2025/12/24：大型 trace 記憶體優化（只在需要時記錄 per-access history）](./docs/20251224-large-trace-memory.md)

## 測試

目前此單元的 Python 測試使用標準庫 `unittest`，可在專案根目錄執行：

```bash
python3 -m unittest discover \
  -s 05-memory-hierarchy/01-cache-basics/python/tests \
  -p "test_*.py"
```

---

## 觀念檢查問題

### 基礎理解

1. **為什麼記憶體階層能夠有效運作？**
   - 提示：從局部性原理的角度思考

2. **如果 Block Size 變大，會有什麼影響？**
   - 對空間局部性的利用？
   - 對 Miss Penalty？
   - 對 Conflict Miss？

3. **在直接映射快取中，為什麼兩個不同的記憶體位址可能會映射到同一個 Cache Line？**
   - 這種情況稱為什麼？

### 計算練習

4. **Cache Size = 1KB, Block Size = 64 Bytes, 32-bit 位址，請計算：**
   - Cache Lines 數量？
   - Index bits？
   - Offset bits？
   - Tag bits？

5. **給定以下存取序列與直接映射快取（4 Lines, Block = 1 word），判斷每次是 Hit 或 Miss：**
   - 存取位址：0, 8, 0, 6, 8

### 程式設計思考

6. **為什麼以下程式碼對 Cache 不友善？如何改進？**
   ```c
   // 假設 matrix 是 1000x1000 的陣列
   for (int j = 0; j < 1000; j++)
       for (int i = 0; i < 1000; i++)
           sum += matrix[i][j];
   ```

7. **程式設計師可以透過什麼方式寫出對 Cache 更友善的程式碼？**
   - 至少列出三種方法

---

## 延伸閱讀

### 與作業系統的連結
- **Page Cache**：OS 層級的磁碟快取
- **Buffer Cache**：I/O 緩衝
- 理解 Cache 有助於理解 OS 的記憶體管理

### 與效能調校的連結
- **Cache-Oblivious Algorithms**：不需知道 Cache 大小也能獲得好效能的演算法
- **Cache-Aware Programming**：針對特定 Cache 配置最佳化
- **Prefetching**：預先載入可能需要的資料

### 進階主題預告
- **Set-Associative Cache**：降低 Conflict Miss
- **Cache Write Policy**：Write-Through vs Write-Back
- **Multi-level Cache**：L1, L2, L3 Cache 的設計

---

## 參考資料

1. Patterson & Hennessy, *Computer Organization and Design*, Chapter 5
2. Bryant & O'Hallaron, *Computer Systems: A Programmer's Perspective*, Chapter 6
3. Ulrich Drepper, *What Every Programmer Should Know About Memory*
