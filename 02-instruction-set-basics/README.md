# 指令集基礎
**Instructions: Language of the Computer**

---

## 章節概述

指令集架構 (ISA) 是軟體與硬體之間的介面。
本章節以 RISC-V 為例，介紹指令的種類、格式、暫存器的使用，
以及程序呼叫的機制。

理解指令集是學習處理器設計（第四章）的必要前提。

---

## 單元列表

| 單元 | 名稱 | 重點 |
|------|------|------|
| 01 | [RISC-V 簡介](./01-risc-v-intro/) | RISC 設計哲學、指令格式 |
| 02 | [暫存器與記憶體](./02-register-and-memory/) | 暫存器檔、Load/Store 架構 |
| 03 | [算術與邏輯運算](./03-arithmetic-and-logical-ops/) | R-type、I-type 指令 |
| 04 | [分支與跳躍](./04-branch-and-jump/) | 條件分支、迴圈實作 |
| 05 | [程序呼叫](./05-procedure-calling/) | Stack、Calling Convention |
| 06 | [定址模式](./06-addressing-modes/) | 立即值、相對定址 |

---

## 核心觀念

### RISC vs CISC
- **RISC (Reduced Instruction Set Computer)**：指令簡單、固定長度、Load/Store 架構
- **CISC (Complex Instruction Set Computer)**：指令複雜、可變長度、允許記憶體運算

### 暫存器 (Registers)
- 最快的儲存層級
- RISC-V 有 32 個通用暫存器 (x0-x31)
- x0 永遠為 0

### 指令格式 (Instruction Formats)
- **R-type**：暫存器對暫存器運算
- **I-type**：含立即值的運算、Load 指令
- **S-type**：Store 指令
- **B-type**：條件分支
- **U-type**：大立即值
- **J-type**：無條件跳躍

### 程序呼叫 (Procedure Call)
- **Caller-saved vs Callee-saved** 暫存器
- **Stack Frame**：區域變數、返回地址
- **Calling Convention**：參數傳遞規則

---

## 與考試的關聯

- 組合語言與機器碼的轉換
- 指令格式的位元欄位解析
- 迴圈的組合語言實作
- 遞迴程式的 Stack 變化追蹤

---

## 對應 COD 內容

本章節對應《Computer Organization and Design》第二章，
完整介紹 RISC-V 指令集的各種指令類型與編碼方式。
