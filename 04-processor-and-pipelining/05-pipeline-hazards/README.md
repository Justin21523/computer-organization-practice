# 管線危障
**Pipeline Hazards**

---

## 核心概念

**Hazard（危障）** 是指管線中造成停頓或錯誤執行的情況。

三種類型：
1. **Structural Hazard**：硬體資源衝突
2. **Data Hazard**：資料相依性
3. **Control Hazard**：控制流程不確定

---

## Structural Hazard（結構危障）

### 定義

多條指令同時需要使用同一個硬體資源。

### 範例：單一記憶體

```
假設 Instruction Memory 和 Data Memory 共用：

時脈    1    2    3    4    5    6
lw     IF   ID   EX   MEM  WB
                      ↑ 需要讀記憶體
add         IF   ID   EX   MEM  WB
sub              IF   ID   EX   MEM  WB
or                    IF   ...
                      ↑ 也需要讀記憶體（取指令）

IF 和 MEM 同時需要記憶體 → 衝突！
```

### 解決方案

```
1. 分離記憶體：Instruction Memory 和 Data Memory 分開
   - 大多數現代 CPU 採用（Harvard Architecture）

2. 複製硬體：多個相同資源
   - 如多個 ALU

3. Stall：讓其中一個等待
   - 效能損失
```

---

## Data Hazard（資料危障）

### 定義

後面的指令需要用到前面指令還沒產生的結果。

### RAW (Read After Write) - 最常見

```assembly
add x1, x2, x3    # 寫入 x1
sub x4, x1, x5    # 讀取 x1 ← 但 x1 還沒寫回！
```

```
時脈    1    2    3    4    5    6
add    IF   ID   EX   MEM  WB
                           ↑ x1 在這裡才寫回
sub         IF   ID   EX   MEM  WB
                 ↑ 這裡就需要讀 x1！
```

### WAR (Write After Read)

```assembly
sub x4, x1, x5    # 先讀 x1
add x1, x2, x3    # 後寫 x1
```

在簡單的 5 階段管線中不會發生（讀在 ID，寫在 WB，讀一定先完成）。

### WAW (Write After Write)

```assembly
add x1, x2, x3    # 先寫 x1
sub x1, x4, x5    # 後寫 x1
```

在簡單的 5 階段管線中不會發生（按順序寫回）。

---

## Data Hazard 解決方案

### 方法 1：Stalling（暫停）

插入 NOP（氣泡），等待資料準備好。

```assembly
add x1, x2, x3
nop              # stall
nop              # stall
sub x4, x1, x5   # 現在 x1 已經寫回了
```

```
時脈    1    2    3    4    5    6    7    8
add    IF   ID   EX   MEM  WB
                           ↑ x1 寫回
sub         IF   ID   ID   ID   EX   MEM  WB
                 ↑ stall ↑ stall ↑ 現在可以讀了
```

**缺點**：效能損失，CPI 增加。

### 方法 2：Forwarding / Bypassing（轉送/旁路）

不等寫回，直接把 ALU 結果傳給需要的指令。

```
時脈    1    2    3    4    5    6
add    IF   ID   EX   MEM  WB
                 │
                 │ Forwarding
                 ▼
sub         IF   ID   EX   MEM  WB
```

#### Forwarding 路徑

```
EX/MEM → EX：最常用（上一條指令的結果）
MEM/WB → EX：上上條指令的結果

硬體需要：
1. Hazard Detection Unit：偵測是否需要 Forward
2. Forwarding Unit：選擇 Forward 來源
3. MUX：在 ALU 輸入端選擇來源
```

#### Forwarding 條件

```
// EX Hazard (Forward from EX/MEM)
if (EX/MEM.RegWrite
    && EX/MEM.Rd != 0
    && EX/MEM.Rd == ID/EX.Rs1)
    ForwardA = from EX/MEM

// MEM Hazard (Forward from MEM/WB)
if (MEM/WB.RegWrite
    && MEM/WB.Rd != 0
    && !(EX/MEM.RegWrite && EX/MEM.Rd == ID/EX.Rs1)  // EX hazard 優先
    && MEM/WB.Rd == ID/EX.Rs1)
    ForwardA = from MEM/WB
```

### Load-Use Hazard

**即使有 Forwarding，也需要一個 Stall 的情況**：

```assembly
lw  x1, 0(x2)    # 資料在 MEM 結束才有
add x3, x1, x4   # EX 開始就需要 x1
```

```
時脈    1    2    3    4    5    6    7
lw     IF   ID   EX   MEM  WB
                      │ 資料在這裡才出來
                      ▼ 但 Forward 只能傳給下一個週期的 EX
add         IF   ID   stall EX   MEM  WB
                 ↑ 無法 Forward，必須 stall 一個週期
```

#### Load-Use Stall 條件

```
if (ID/EX.MemRead
    && ((ID/EX.Rd == IF/ID.Rs1) || (ID/EX.Rd == IF/ID.Rs2)))
    Stall the pipeline
```

### 方法 3：編譯器排程

編譯器重排指令順序，將不相依的指令插入中間。

```assembly
# 原始程式碼
lw  x1, 0(x2)
add x3, x1, x4    # x1 相依
sub x5, x6, x7    # 獨立

# 編譯器重排後
lw  x1, 0(x2)
sub x5, x6, x7    # 先做獨立的指令
add x3, x1, x4    # 現在 x1 已經準備好了
```

---

## Control Hazard（控制危障）

### 定義

分支指令的結果還沒出來，不知道下一條該執行什麼。

```assembly
beq x1, x2, label   # 分支結果在 EX 才知道
add x3, x4, x5      # 這條該不該執行？
```

```
時脈    1    2    3    4    5
beq    IF   ID   EX   MEM  WB
                 ↑ 這裡才知道是否跳轉
???         IF   ID   ...
            ↑ 已經開始取了，可能取錯！
```

### 解決方案

詳見下一單元「分支預測」。

---

## Hazard 偵測與處理總結

| Hazard 類型 | 偵測方法 | 解決方案 |
|-------------|----------|----------|
| Structural | 同時存取同資源 | 分離資源、Stall |
| Data (RAW) | 暫存器編號比較 | Forwarding、Stall |
| Load-Use | Load 後立即使用 | 必須 Stall 1 週期 |
| Control | 分支指令 | 預測、Stall、Flush |

---

## 與考試常見題型的連結

1. **辨識 Hazard**：給定指令序列，找出所有 Hazard
2. **畫 Forwarding 路徑**：標示資料來源
3. **計算 Stall**：分析需要幾個 stall 週期
4. **CPI 計算**：考慮 Hazard 的實際 CPI

---

## 觀念檢查問題

### 問題：為什麼 Load-Use 即使有 Forwarding 也要 Stall？

**答案**：

```
lw  x1, 0(x2)    # MEM 結束才有資料
add x3, x1, x4   # EX 開始就需要資料

時序分析：
- lw 的資料在週期 4 的 MEM 結束時才出來
- add 的 EX 在週期 4 開始時就需要資料
- 時間上來不及！

Forwarding 可以把 MEM 結束的資料傳給「下一個週期」的 EX。
但 add 的 EX 和 lw 的 MEM 在同一個週期，所以必須 stall 一個週期。
```

---

## 對應 COD 章節

本單元對應《Computer Organization and Design》第四章，
詳細介紹管線危障的種類與解決方案。
