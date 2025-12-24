# 磁碟與固態硬碟
**Disk and SSD**

---

## 核心概念

### 儲存技術演進

```
磁帶 → 磁碟 → 固態硬碟 → ???

HDD (Hard Disk Drive)：機械式、旋轉磁盤
SSD (Solid State Drive)：電子式、快閃記憶體
```

---

## 硬碟 (HDD) 結構

### 物理結構

```
        ┌─────────────────────────┐
        │      Spindle（主軸）     │
        │           │             │
        │   ┌───────┼───────┐     │
        │   │  Platter（磁盤）│     │
        │   │       │       │     │
        │   │   ○───┼───○   │     │ ← Track（磁軌）
        │   │       │       │     │
        │   └───────┼───────┘     │
        │           │             │
        │       ┌───┘             │
        │       │ Arm（讀寫臂）    │
        │       ▼                 │
        │    [Head（讀寫頭）]      │
        └─────────────────────────┘

術語：
- Platter：磁盤（可能多個堆疊）
- Track：磁軌（同心圓）
- Sector：磁區（磁軌的一段，通常 512B 或 4KB）
- Cylinder：磁柱（所有磁盤同一位置的磁軌）
```

### HDD 存取時間分解

```
存取時間 = Seek Time + Rotational Latency + Transfer Time

Seek Time（尋軌時間）：
- 讀寫頭移動到目標磁軌
- 典型值：3-15 ms
- 平均約 1/3 最大距離

Rotational Latency（旋轉延遲）：
- 等待目標磁區轉到讀寫頭下方
- 平均等待半圈
- 7200 RPM：60/7200/2 ≈ 4.17 ms

Transfer Time（傳輸時間）：
- 實際讀寫資料
- 取決於傳輸率和資料量
```

### HDD 效能計算範例

```
題目：
- 7200 RPM 硬碟
- 平均 Seek Time = 8 ms
- 傳輸率 = 100 MB/s
- 讀取 4KB 區塊

計算：
Rotational Latency = 60s / 7200 / 2 = 4.17 ms
Transfer Time = 4KB / 100MB/s = 0.04 ms

總存取時間 = 8 + 4.17 + 0.04 ≈ 12.2 ms

注意：傳輸時間相對很短！
瓶頸在 Seek 和 Rotation
```

---

## 固態硬碟 (SSD)

### Flash Memory 基礎

```
NAND Flash 儲存結構：

┌─────────────────────────────────┐
│              SSD                │
│  ┌─────────┐  ┌─────────┐      │
│  │ Package │  │ Package │ ...  │
│  │ ┌─────┐ │  └─────────┘      │
│  │ │ Die │ │                   │
│  │ │┌───┐│ │                   │
│  │ ││Blk││ │  Block = 擦除單位  │
│  │ │├───┤│ │  Page = 讀寫單位   │
│  │ ││Pg ││ │                   │
│  │ │└───┘│ │                   │
│  │ └─────┘ │                   │
│  └─────────┘                   │
└─────────────────────────────────┘
```

### SSD vs HDD 特性比較

| 特性 | HDD | SSD |
|------|-----|-----|
| 隨機讀取 | ~10 ms | ~0.1 ms |
| 順序讀取 | ~100 MB/s | ~500+ MB/s |
| 耗電 | 高（馬達） | 低 |
| 抗震 | 差 | 優 |
| 壽命 | 無寫入限制 | 有寫入次數限制 |
| 價格/GB | 低 | 高 |

### SSD 獨特挑戰

**Write Amplification（寫入放大）**
```
問題：
- Page 可以直接寫入（如果是空的）
- 但不能直接覆蓋（必須先擦除整個 Block）
- Block 通常 256KB-4MB，Page 通常 4-16KB

結果：
寫入 4KB 可能觸發：
1. 讀取整個 Block 到緩衝區
2. 修改需要的 Page
3. 擦除整個 Block
4. 寫回整個 Block

實際寫入量 >> 使用者請求量
```

**Wear Leveling（磨損平衡）**
```
問題：每個 Cell 有寫入次數限制
- SLC：~100,000 次
- MLC：~10,000 次
- TLC：~3,000 次
- QLC：~1,000 次

解決：控制器分散寫入到不同區塊
確保所有區塊均勻磨損
```

**TRIM 命令**
```
問題：SSD 不知道哪些資料已被刪除

OS 刪除檔案只是標記，不實際清除
SSD 以為那些區塊仍在使用

TRIM：OS 告知 SSD 哪些區塊可以預先擦除
讓 SSD 有更多乾淨的區塊可用
```

---

## Flash Translation Layer (FTL)

### FTL 的功能

```
FTL 是 SSD 控制器的核心軟體

邏輯區塊位址 (LBA)          實體區塊位址 (PBA)
     │                           │
     └──────── FTL ──────────────┘
           mapping table

功能：
1. 位址映射（邏輯→實體）
2. 垃圾回收
3. 磨損平衡
4. 錯誤校正
```

### 垃圾回收 (Garbage Collection)

```
1. 選擇一個有效資料較少的 Block
2. 將有效 Pages 複製到新 Block
3. 擦除舊 Block
4. 將舊 Block 加入可用池

       舊 Block                新 Block
    ┌─────────┐             ┌─────────┐
    │ Valid   │ ──────────► │ Valid   │
    │ Invalid │             │ Valid   │
    │ Valid   │ ──────────► │ Empty   │
    │ Invalid │             │ Empty   │
    └─────────┘             └─────────┘
         │
         ▼
       Erase
```

---

## NVMe 與介面演進

### 介面比較

```
SATA (Serial ATA)：
- 設計於 HDD 時代
- 最大 600 MB/s
- 單命令佇列

NVMe (Non-Volatile Memory Express)：
- 專為 SSD 設計
- 走 PCIe 通道
- 多佇列（65535 個佇列，每個 65535 命令）
- 延遲更低
- PCIe 4.0 x4：~7 GB/s
```

---

## 與考試常見題型的連結

1. **HDD 存取時間計算**：給定 RPM、Seek Time，計算總存取時間
2. **SSD 特性比較**：解釋 Write Amplification、Wear Leveling
3. **效能分析**：何時選擇 HDD vs SSD

---

## 觀念檢查問題

### 問題：為什麼 SSD 的隨機存取比 HDD 快這麼多？

**答案**：

```
HDD 隨機存取：
- 需要 Seek Time（機械移動讀寫臂）：~8ms
- 需要 Rotational Latency（等待磁盤旋轉）：~4ms
- 總計：~12ms

SSD 隨機存取：
- 沒有機械部件
- 直接電子定址
- 存取任何位置時間相同
- 總計：~0.1ms

差距：100 倍以上

這就是為什麼資料庫、OS 等需要大量隨機存取的應用
在 SSD 上效能大幅提升
```

---

## 對應 COD 章節

本單元對應《Computer Organization and Design》第六章，
介紹磁碟與固態硬碟的運作原理與效能特性。
