# 多處理器
**Multiprocessors and Thread-Level Parallelism**

---

## 章節概述

隨著單核心效能成長趨緩，多核心處理器成為主流。
本章節介紹平行處理的基本概念、共享記憶體架構的挑戰，
以及 Cache Coherence 與同步機制。

這些概念與作業系統的 Process Synchronization、Scheduling 密切相關。

---

## 單元列表

| 單元 | 名稱 | 重點 |
|------|------|------|
| 01 | [平行處理概論](./01-parallel-processing-intro/) | Flynn's Taxonomy、Speedup |
| 02 | [SIMD 與向量處理](./02-simd-and-vector/) | Vector Operations、SIMD Extension |
| 03 | [共享記憶體多處理器](./03-shared-memory-multiprocessor/) | UMA vs NUMA |
| 04 | [Cache Coherence](./04-cache-coherence/) | MSI/MESI Protocol、Snooping |
| 05 | [同步機制](./05-synchronization/) | Atomic Operations、Lock |
| 06 | [GPU 基礎](./06-gpu-basics/) | GPGPU、CUDA Model |

---

## 核心觀念

### Flynn's Taxonomy
- **SISD**：傳統單處理器
- **SIMD**：單指令多資料（向量處理）
- **MISD**：少見，主要用於容錯
- **MIMD**：多核心處理器

### Cache Coherence Problem
- 多核心各有私有 Cache
- 共享資料的修改必須保持一致
- **Snooping Protocol**：監聽匯流排
- **Directory Protocol**：集中式目錄管理

### MSI/MESI Protocol
- **M (Modified)**：此 Cache 獨有最新值
- **S (Shared)**：多個 Cache 共享，與記憶體一致
- **I (Invalid)**：此行無效
- **E (Exclusive)**：獨有但未修改

### 同步原語 (Synchronization Primitives)
- **Test-and-Set**
- **Compare-and-Swap (CAS)**
- **Load-Linked / Store-Conditional (LL/SC)**

---

## 與考試的關聯

- Flynn 分類的識別
- Cache Coherence Protocol 狀態轉換
- 計算平行加速比與 Amdahl's Law
- 同步機制的正確性分析

---

## 對應 COD 內容

本章節對應《Computer Organization and Design》第六章的多處理器部分，
以及部分進階內容。
