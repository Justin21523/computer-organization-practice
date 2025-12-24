# 處理器與管線化
**The Processor: Datapath and Control**

---

## 章節概述

本章節是計組最核心的部分，介紹如何設計一個能執行指令的處理器。
從單週期開始，逐步引入管線化來提升效能，
並深入討論管線中的各種 Hazard 及其解決方案。

**這是考試的重點章節！**

---

## 單元列表

| 單元 | 名稱 | 重點 |
|------|------|------|
| 01 | [資料路徑基礎](./01-datapath-basics/) | PC、Register File、ALU、Memory |
| 02 | [控制單元](./02-control-unit/) | 控制訊號產生、FSM |
| 03 | [單週期 vs 多週期](./03-single-cycle-vs-multicycle/) | 設計取捨、時脈週期 |
| 04 | [管線化基礎](./04-pipelining-basics/) | 五階段 Pipeline、Pipeline Registers |
| 05 | [管線 Hazard](./05-pipeline-hazards/) | Data/Control/Structural Hazard |
| 06 | [Forwarding 與 Stalling](./06-forwarding-and-stalling/) | Data Hazard 解決方案 |
| 07 | [分支預測](./07-branch-prediction/) | Static/Dynamic Prediction |

---

## 核心觀念

### 五階段管線 (Five-Stage Pipeline)
1. **IF (Instruction Fetch)**：取指令
2. **ID (Instruction Decode)**：解碼、讀取暫存器
3. **EX (Execute)**：ALU 運算
4. **MEM (Memory Access)**：存取記憶體
5. **WB (Write Back)**：寫回暫存器

### 管線 Hazard
- **Structural Hazard**：硬體資源衝突
- **Data Hazard**：資料相依性（RAW, WAR, WAW）
- **Control Hazard**：分支指令導致的問題

### Data Hazard 解決方案
- **Forwarding (Bypassing)**：直接轉送結果，不等寫回
- **Stalling (Pipeline Bubble)**：插入 NOP 等待
- **Compiler Scheduling**：編譯器重排指令

### Control Hazard 解決方案
- **Stall**：等到分支結果確定
- **Predict Not Taken**：預測不跳轉
- **Delayed Branch**：延遲槽
- **Branch Prediction**：動態預測

---

## 與考試的關聯

- 畫出 Datapath 並標示控制訊號
- 計算 CPI、Pipeline Speedup
- 判斷指令序列中的 Hazard
- 決定 Forwarding 路徑
- 分析 Branch Prediction 的準確率影響

---

## 對應 COD 內容

本章節對應《Computer Organization and Design》第四章，
是整本書中篇幅最長也最重要的一章。
