# 儲存與輸入輸出
**Storage and Other I/O Topics**

---

## 章節概述

本章節介紹電腦系統如何與外部設備溝通，
包含儲存裝置的原理、匯流排架構，以及 I/O 處理機制。

這些概念與作業系統的 Device Driver、Interrupt Handling 密切相關。

---

## 單元列表

| 單元 | 名稱 | 重點 |
|------|------|------|
| 01 | [I/O 基礎](./01-io-basics/) | I/O 類型、效能量測 |
| 02 | [磁碟與 SSD](./02-disk-and-ssd/) | HDD 結構、Flash Memory |
| 03 | [匯流排與互連](./03-bus-and-interconnect/) | Bus Protocol、PCIe |
| 04 | [DMA 與中斷](./04-dma-and-interrupt/) | Interrupt-driven I/O、DMA |
| 05 | [RAID](./05-raid/) | RAID 0/1/5/6、可靠性計算 |

---

## 核心觀念

### I/O 存取方式
- **Programmed I/O (Polling)**：CPU 輪詢裝置狀態
- **Interrupt-driven I/O**：裝置完成後通知 CPU
- **DMA (Direct Memory Access)**：裝置直接存取記憶體

### 磁碟效能
- **Seek Time**：磁頭移動時間
- **Rotational Latency**：等待磁區轉到磁頭下方
- **Transfer Time**：實際傳輸時間
- Access Time = Seek + Rotation + Transfer

### SSD (Solid State Drive)
- 基於 Flash Memory
- 無機械移動，延遲較低
- 寫入壽命限制、Wear Leveling

### RAID (Redundant Array of Independent Disks)
- **RAID 0**：Striping，效能但無冗餘
- **RAID 1**：Mirroring，100% 冗餘
- **RAID 5**：Distributed Parity，容許一顆壞
- **RAID 6**：Double Parity，容許兩顆壞

---

## 與考試的關聯

- 磁碟存取時間計算
- I/O 頻寬與效能分析
- RAID 的空間利用率與可靠性比較
- DMA vs Interrupt 的適用場景

---

## 對應 COD 內容

本章節對應《Computer Organization and Design》第六章，
介紹 I/O 系統的設計與實作。
