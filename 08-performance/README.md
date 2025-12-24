# 效能分析
**Measuring and Improving Performance**

---

## 章節概述

本章節統整效能相關的概念與公式，
包含 CPU Time 的組成、CPI 的計算、Amdahl's Law，
以及效能量測與最佳化的實務方法。

這些概念貫穿整個計組課程，也是考試的常客。

---

## 單元列表

| 單元 | 名稱 | 重點 |
|------|------|------|
| 01 | [效能指標](./01-performance-metrics/) | 回應時間、吞吐量、MIPS |
| 02 | [CPU Time 與 CPI](./02-cpu-time-and-cpi/) | 鐵三角公式、多類指令 CPI |
| 03 | [Amdahl's Law](./03-amdahl-law/) | 加速比上限、平行化限制 |
| 04 | [Benchmarking](./04-benchmarking/) | SPEC、測試方法論 |
| 05 | [Profiling 與最佳化](./05-profiling-and-optimization/) | 效能分析工具、瓶頸識別 |

---

## 核心觀念

### CPU Time 公式（鐵三角）
```
CPU Time = Instruction Count × CPI × Clock Cycle Time
         = IC × CPI / Clock Rate
```

### CPI (Cycles Per Instruction)
```
Average CPI = Σ (CPI_i × Frequency_i)
```
- 不同指令類型有不同 CPI
- Pipeline 理想 CPI = 1，但受 Hazard 影響

### Amdahl's Law
```
Speedup = 1 / ((1 - f) + f/S)
```
- f：可加速部分的比例
- S：該部分的加速倍數
- 啟示：不可加速的部分限制了整體加速

### MIPS 與 MFLOPS
- **MIPS**：Million Instructions Per Second
- **MFLOPS**：Million Floating-Point Operations Per Second
- 注意：這些指標可能誤導，因為不同 ISA 每指令工作量不同

### Benchmarks
- **Synthetic Benchmarks**：人工設計（如 Dhrystone）
- **Application Benchmarks**：真實程式（如 SPEC）
- **Kernel Benchmarks**：核心運算片段（如 LINPACK）

---

## 與考試的關聯

- CPU Time 計算與比較
- 給定指令組成，計算 Average CPI
- Amdahl's Law 的應用與推導
- Pipeline Speedup 計算
- 解釋為什麼某個最佳化有效（或無效）

---

## 對應 COD 內容

本章節內容分散在《Computer Organization and Design》各章，
主要在第一章（效能定義）與第四章（Pipeline 效能）。
本整理將效能相關概念集中，方便複習。
