# 計算機組織與結構學習資源
**Computer Organization and Design Learning Repository**

專為台灣資工研究所「計算機組織與結構」考科設計的學習資源庫，
以程式實驗深化硬體概念理解，並為後續的作業系統、效能調校與系統程式設計打下基礎。

---

## 學習目標

1. **掌握考試核心觀念**：涵蓋 Patterson & Hennessy《Computer Organization and Design》重點章節
2. **實作驗證理論**：透過 Python / C / C++ / Java / JavaScript / C# 實際體驗硬體行為
3. **建立系統觀**：理解硬體與軟體的互動關係，為 OS、編譯器、效能調校鋪路

---

## 章節總覽

| 章節 | 名稱 | 核心主題 |
|------|------|----------|
| 01 | [電腦抽象層次](./01-computer-abstractions/) | 效能定義、技術趨勢、功耗牆 |
| 02 | [指令集基礎](./02-instruction-set-basics/) | RISC-V 指令、暫存器、定址模式 |
| 03 | [算術運算](./03-arithmetic/) | 整數表示法、浮點數、ALU 設計 |
| 04 | [處理器與管線](./04-processor-and-pipelining/) | Datapath、Pipeline、Hazards |
| 05 | [記憶體階層](./05-memory-hierarchy/) | Cache、Virtual Memory、TLB |
| 06 | [儲存與 I/O](./06-storage-and-io/) | 磁碟、SSD、Bus、DMA、RAID |
| 07 | [多處理器](./07-multiprocessors/) | 平行處理、Cache Coherence、同步 |
| 08 | [效能分析](./08-performance/) | CPI、Amdahl's Law、Benchmarking |

---

## 與其他科目的關聯

### 作業系統 (Operating Systems)
- **記憶體階層** → Virtual Memory、Page Replacement、Memory Protection
- **I/O 系統** → Device Driver、Interrupt Handling、DMA
- **多處理器** → Process Synchronization、Scheduling、Cache Coherence

### 演算法 (Algorithms)
- **快取友善演算法**：理解 locality 讓你設計更有效率的演算法
- **平行演算法**：多處理器章節幫助理解 parallel algorithm 的硬體基礎

### 編譯器 (Compilers)
- **指令集** → Code Generation、Instruction Selection
- **暫存器配置** → Register Allocation
- **管線** → Instruction Scheduling、Software Pipelining

### 系統程式設計 (Systems Programming)
- **記憶體佈局** → Stack、Heap、Memory Alignment
- **效能調校** → Cache-aware Programming、SIMD Intrinsics

---

## 使用方式

### 學習路徑建議

```
初學者路線：
01 → 02 → 03 → 04 → 05 → 08

進階路線（已有基礎）：
05 → 04 → 07 → 08 → 補強弱項章節

考前衝刺：
05 (Cache) → 04 (Pipeline) → 08 (Performance) → 歷屆考古題
```

### 每個單元的結構

```
XX-topic-name/
├── README.md          # 觀念說明（中文為主，英文術語補充）
├── python/            # Python 實驗程式
├── c/                 # C 實驗程式
├── cpp/               # C++ 實驗程式
├── java/              # Java 實驗程式（視主題）
├── javascript/        # JavaScript 實驗程式（視主題）
└── csharp/            # C# 實驗程式（視主題）
```

### 執行實驗

```bash
# Python 實驗
python3 05-memory-hierarchy/01-cache-basics/python/cache_simulator.py

# C 實驗（需要編譯）
cd 05-memory-hierarchy/01-cache-basics/c/
gcc -O2 -o cache_timing cache_timing.c
./cache_timing
```

---

## 主要參考書籍

1. **Computer Organization and Design: The Hardware/Software Interface**
   - David A. Patterson, John L. Hennessy
   - RISC-V Edition 或 ARM Edition 皆可

2. **Computer Architecture: A Quantitative Approach** (進階)
   - John L. Hennessy, David A. Patterson

3. **補充資源**
   - 《計算機結構》各大學上課講義
   - 台灣各校研究所歷屆考古題

---

## 學習建議

### 考試準備
1. **Cache 計算題必考**：熟練 tag/index/offset 位元數計算、hit/miss 判斷
2. **Pipeline Hazard**：Data hazard、Control hazard 的辨識與解決
3. **效能公式**：CPU Time、CPI、Amdahl's Law 的應用

### 深度理解
1. 每個單元都實際跑過實驗程式
2. 修改參數觀察行為變化
3. 嘗試預測結果再驗證

### 長期目標
1. 能解釋「為什麼這樣寫程式比較快」
2. 能從硬體角度思考軟體效能問題
3. 為學習 OS、Compiler 建立堅實基礎

---

## 貢獻指南

歡迎提交 Pull Request 補充內容：
- 修正錯誤或改善說明
- 新增其他語言的實驗程式
- 補充考古題相關的觀念說明

---

## 授權

MIT License
