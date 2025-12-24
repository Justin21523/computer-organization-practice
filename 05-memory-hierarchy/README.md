# 記憶體階層
**Large and Fast: Exploiting Memory Hierarchy**

---

## 章節概述

記憶體階層是現代電腦系統效能的關鍵。
本章節從 Cache 的基本概念開始，深入探討各種快取設計，
並延伸到 Virtual Memory 與 TLB。

**這是考試的另一個重點章節！與第四章並列為最常考的內容。**

---

## 單元列表

| 單元 | 名稱 | 重點 |
|------|------|------|
| 01 | [快取基礎](./01-cache-basics/) | Locality、Direct-Mapped Cache |
| 02 | [Cache Miss 與最佳化](./02-cache-miss-and-optimizations/) | 3C Model、Blocking |
| 03 | [快取關聯度](./03-cache-associativity/) | Set-Associative、Fully-Associative |
| 04 | [快取寫入策略](./04-cache-write-policy/) | Write-Through vs Write-Back |
| 05 | [虛擬記憶體概論](./05-virtual-memory-intro/) | Address Translation、Page |
| 06 | [Page Table 與 TLB](./06-page-table-and-tlb/) | 多層 Page Table、TLB Miss |
| 07 | [記憶體保護](./07-memory-protection/) | Protection Bits、Segmentation |

---

## 核心觀念

### 局部性原理 (Principle of Locality)
- **時間局部性 (Temporal Locality)**：最近存取的資料可能再次被存取
- **空間局部性 (Spatial Locality)**：相鄰位址的資料可能被存取

### 快取組織 (Cache Organization)
- **Direct-Mapped**：每個區塊只能放一個位置
- **Set-Associative**：每個區塊可放 N 個位置之一
- **Fully-Associative**：每個區塊可放任何位置

### 3C Model (Miss 分類)
- **Compulsory Miss**：首次存取必定 Miss
- **Capacity Miss**：快取容量不足
- **Conflict Miss**：映射衝突

### 虛擬記憶體 (Virtual Memory)
- 將實體記憶體視為磁碟的快取
- 提供位址空間隔離與保護
- **Page Table**：虛擬位址到實體位址的映射
- **TLB**：Page Table 的快取

### AMAT (Average Memory Access Time)
```
AMAT = Hit Time + Miss Rate × Miss Penalty
```

---

## 與考試的關聯

- Cache 位址拆解（Tag / Index / Offset）
- 給定存取序列，判斷 Hit/Miss
- 計算 AMAT
- Page Table 的位址轉換
- TLB 與 Cache 的協同運作

---

## 對應 COD 內容

本章節對應《Computer Organization and Design》第五章，
涵蓋記憶體階層的完整內容，從 Cache 到 Virtual Memory。
