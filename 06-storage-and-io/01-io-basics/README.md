# I/O 基礎
**I/O Basics**

---

## 核心概念

### I/O 的挑戰

```
CPU 速度 vs I/O 速度的差距：

CPU：~GHz，每秒數十億次運算
記憶體：~100ns 存取時間
SSD：~100μs 存取時間（比記憶體慢 1000 倍）
HDD：~10ms 存取時間（比記憶體慢 100,000 倍）

如何讓快的 CPU 與慢的 I/O 協調工作？
```

### I/O 的角色

```
電腦系統三大組成：
1. Processor（處理器）
2. Memory（記憶體）
3. I/O（輸入/輸出）

I/O 負責：
- 與外部世界溝通
- 持久性儲存
- 人機互動
```

---

## I/O 設備分類

### 依用途分類

| 類型 | 設備範例 | 特性 |
|------|----------|------|
| 儲存設備 | HDD, SSD, USB | 持久性、大容量 |
| 輸入設備 | 鍵盤、滑鼠、掃描器 | 人→電腦 |
| 輸出設備 | 螢幕、印表機、喇叭 | 電腦→人 |
| 網路設備 | 網卡、WiFi | 電腦↔電腦 |

### 依傳輸特性分類

```
Block Device（區塊設備）：
- 以固定大小區塊傳輸
- 可隨機存取
- 例如：硬碟、SSD

Character Device（字元設備）：
- 以字元串流傳輸
- 通常是順序存取
- 例如：鍵盤、串列埠
```

---

## I/O 傳輸方式

### Programmed I/O（程式化 I/O）

```
CPU 直接控制 I/O，輪詢等待

while (device_not_ready) {
    check_status();  // CPU 忙等
}
transfer_data();

優點：簡單
缺點：CPU 忙等，效率極差
```

### Interrupt-Driven I/O（中斷驅動 I/O）

```
1. CPU 發出 I/O 請求
2. CPU 繼續執行其他工作
3. I/O 完成時發出中斷
4. CPU 處理中斷，取得資料

優點：CPU 不用忙等
缺點：每個位元組都要中斷，大量傳輸仍不效率
```

### DMA (Direct Memory Access)

```
1. CPU 設定 DMA 控制器（來源、目的、大小）
2. DMA 控制器直接在記憶體與 I/O 間傳輸
3. 傳輸完成後，DMA 發出一次中斷

優點：大量資料傳輸效率高
缺點：硬體較複雜
```

### 三種方式比較

```
傳輸 1000 bytes 資料：

Programmed I/O：
- CPU 參與 1000 次傳輸
- CPU 使用率：100%（忙等）

Interrupt-Driven：
- CPU 參與 1000 次中斷
- CPU 使用率：高（中斷處理）

DMA：
- CPU 設定 1 次，中斷 1 次
- CPU 使用率：極低
```

---

## I/O 介面與匯流排

### I/O 介面的功能

```
I/O 設備透過介面連接到系統：

┌─────────┐     ┌──────────┐     ┌─────────┐
│   CPU   │────│   Bus    │────│ I/O     │
│         │     │          │     │ 介面    │────設備
└─────────┘     └──────────┘     └─────────┘
                     │
              ┌──────────┐
              │  Memory  │
              └──────────┘

介面功能：
1. 位址解碼（判斷是否被選中）
2. 資料緩衝（速度匹配）
3. 控制信號轉換
4. 錯誤檢測
```

### Port-Mapped vs Memory-Mapped I/O

**Port-Mapped I/O**
```
- I/O 有獨立位址空間
- 使用特殊指令（IN, OUT）
- x86 架構使用

例如：
OUT 0x60, AL   ; 寫資料到 port 0x60
IN AL, 0x60    ; 從 port 0x60 讀資料
```

**Memory-Mapped I/O**
```
- I/O 與記憶體共用位址空間
- 使用一般 Load/Store 指令
- RISC 架構常用

例如：
*((volatile int*)0xFFFF0000) = data;  // 寫入
data = *((volatile int*)0xFFFF0000);  // 讀取

優點：
- 可用一般記憶體指令
- 編譯器最佳化可用
- 保護機制可用
```

---

## I/O 效能指標

### 頻寬 (Bandwidth / Throughput)

```
單位時間傳輸的資料量

例如：
- USB 2.0：480 Mbps
- USB 3.0：5 Gbps
- SATA III：6 Gbps
- PCIe 4.0 x16：64 GB/s
```

### 延遲 (Latency)

```
從發出請求到開始傳輸的時間

例如：
- HDD：~10ms（尋軌 + 旋轉延遲）
- SSD：~100μs
- NVMe SSD：~20μs
```

### IOPS (I/O Operations Per Second)

```
每秒可完成的 I/O 操作數

例如：
- HDD：~100-200 IOPS
- SATA SSD：~100,000 IOPS
- NVMe SSD：~500,000+ IOPS

IOPS 對隨機存取效能影響大
```

---

## 與考試常見題型的連結

1. **I/O 方式比較**：比較三種 I/O 傳輸方式的優缺點
2. **CPU 使用率計算**：計算 I/O 操作時 CPU 的使用率
3. **效能計算**：計算傳輸時間、頻寬

---

## 觀念檢查問題

### 問題：為什麼 DMA 比 Interrupt-Driven I/O 效率更高？

**答案**：

```
Interrupt-Driven I/O：
- 每傳輸一個單位資料就產生一次中斷
- 每次中斷都有額外負擔（保存/恢復狀態）
- 傳輸 N 個單位需要 N 次中斷

DMA：
- CPU 只需設定一次 DMA 控制器
- DMA 直接在記憶體與設備間傳輸
- 傳輸完成後只產生一次中斷
- CPU 可同時處理其他工作

對於大量資料傳輸，DMA 大幅降低 CPU 負擔
```

---

## 對應 COD 章節

本單元對應《Computer Organization and Design》第六章，
介紹 I/O 的基本概念與傳輸方式。
