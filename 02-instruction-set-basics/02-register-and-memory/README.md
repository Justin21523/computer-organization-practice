# 暫存器與記憶體
**Registers and Memory**

---

## 核心概念

### 為什麼需要暫存器？

```
記憶體存取速度：約 50-100 奈秒
暫存器存取速度：約 0.5 奈秒

差距約 100-200 倍！
```

暫存器是 CPU 內部最快的儲存空間，數量有限但速度極快。

---

## RISC-V 的 32 個暫存器

| 暫存器 | 別名 | 用途 | 詳細說明 |
|--------|------|------|----------|
| x0 | zero | 恆為 0 | 讀取永遠得 0，寫入無效 |
| x1 | ra | Return Address | 函式返回地址 |
| x2 | sp | Stack Pointer | 堆疊指標 |
| x3 | gp | Global Pointer | 全域資料指標 |
| x4 | tp | Thread Pointer | 執行緒指標 |
| x5-x7 | t0-t2 | Temporaries | 暫時變數（Caller-saved） |
| x8 | s0/fp | Saved/Frame Pointer | 保存暫存器/框架指標 |
| x9 | s1 | Saved | 保存暫存器 |
| x10-x11 | a0-a1 | Arguments/Return | 函式參數/返回值 |
| x12-x17 | a2-a7 | Arguments | 函式參數 |
| x18-x27 | s2-s11 | Saved | 保存暫存器（Callee-saved） |
| x28-x31 | t3-t6 | Temporaries | 暫時變數（Caller-saved） |

### 暫存器分類記憶口訣

```
x0 = 永遠是 0（超常用！）
a0-a7 = Arguments，傳參數用
s0-s11 = Saved，要保存的變數
t0-t6 = Temporary，暫時用，隨時可能被覆蓋
ra = Return Address，記住要返回哪裡
sp = Stack Pointer，堆疊在哪裡
```

### Caller-saved vs Callee-saved

| 類型 | 暫存器 | 規則 |
|------|--------|------|
| Caller-saved | t0-t6, a0-a7 | 呼叫函式前，呼叫者要自己備份 |
| Callee-saved | s0-s11, ra, sp | 被呼叫的函式要負責保存和恢復 |

**實際意義**：
```
如果你的函式用到 s0，你必須：
1. 函式開頭：把 s0 存到 stack
2. 函式結尾：從 stack 恢復 s0

如果你用 t0，不需要保存，
但呼叫其他函式後 t0 的值可能被覆蓋
```

---

## 零暫存器 x0 的妙用

x0 是一個「零暫存器」(Zero Register)，硬體設計上讓它：
- 讀取時永遠回傳 0
- 寫入時丟棄資料（無效果）

### 用更少的指令完成更多操作

```assembly
# 載入常數（不需要特別的 li 指令）
addi x5, x0, 42     # x5 = 0 + 42 = 42

# 複製暫存器（不需要 mov 指令）
add  x5, x6, x0     # x5 = x6 + 0 = x6

# 取負數
sub  x5, x0, x6     # x5 = 0 - x6 = -x6

# 無條件跳躍
beq  x0, x0, label  # 0 == 0 永遠成立

# 丟棄結果
jal  x0, func       # 呼叫函式但不保存返回地址
```

---

## 記憶體存取（Load / Store）

### Load/Store 架構

RISC 架構中，**只有 Load 和 Store 指令可以存取記憶體**，其他運算都在暫存器進行。

```
CISC (如 x86):
    add eax, [memory]    # 可以直接對記憶體做加法

RISC (如 RISC-V):
    lw  x5, 0(x10)       # 先載入到暫存器
    add x5, x5, x6       # 在暫存器做運算
    sw  x5, 0(x10)       # 存回記憶體
```

### Load 指令

```assembly
# 語法：lX rd, offset(rs1)
# 意義：rd = Memory[rs1 + offset]

lw   x5, 0(x10)     # Load Word: 載入 32 bits
lh   x5, 0(x10)     # Load Half: 載入 16 bits，有號擴展
lhu  x5, 0(x10)     # Load Half Unsigned: 載入 16 bits，無號擴展
lb   x5, 0(x10)     # Load Byte: 載入 8 bits，有號擴展
lbu  x5, 0(x10)     # Load Byte Unsigned: 載入 8 bits，無號擴展
```

### Store 指令

```assembly
# 語法：sX rs2, offset(rs1)
# 意義：Memory[rs1 + offset] = rs2

sw   x5, 0(x10)     # Store Word: 存 32 bits
sh   x5, 0(x10)     # Store Half: 存 16 bits
sb   x5, 0(x10)     # Store Byte: 存 8 bits
```

### 記憶體定址示意

```
假設 x10 = 1000（基底地址）

lw x5, 0(x10)    # 載入地址 1000 的資料
lw x6, 4(x10)    # 載入地址 1004 的資料
lw x7, 8(x10)    # 載入地址 1008 的資料

記憶體：
地址      內容
1000    [  資料 A  ] ← x5 (offset = 0)
1004    [  資料 B  ] ← x6 (offset = 4)
1008    [  資料 C  ] ← x7 (offset = 8)
1012    [  資料 D  ]
```

### 為什麼 offset 是 4 的倍數？

```
一個 word = 32 bits = 4 bytes

陣列 int arr[4] 的記憶體佈局：
arr[0] 在地址 1000 (offset 0)
arr[1] 在地址 1004 (offset 4)
arr[2] 在地址 1008 (offset 8)
arr[3] 在地址 1012 (offset 12)
```

---

## 有號擴展 vs 無號擴展

當載入的資料比暫存器小時，需要決定如何填充高位元：

```
假設記憶體中有一個 byte: 0xFF (二進位: 11111111)

lb x5, 0(x10)   # 有號擴展
→ x5 = 0xFFFFFFFF (解讀為 -1)
  高位元全部補 1（符號位）

lbu x5, 0(x10)  # 無號擴展
→ x5 = 0x000000FF (解讀為 255)
  高位元全部補 0
```

---

## 與考試常見題型的連結

1. **暫存器用途辨識**：給定暫存器編號，說明其用途
2. **Load/Store 地址計算**：給定基底和 offset，計算有效地址
3. **有號/無號擴展**：解釋 lb 和 lbu 的差異

---

## 觀念檢查問題

### 問題 1：`lw x5, 8(x10)` 做了什麼？x10=100 時從哪載入？

**答案**：

```
lw = Load Word (載入 32 bits)

格式：lw rd, offset(rs1)
意義：rd = Memory[rs1 + offset]

lw x5, 8(x10)
→ x5 = Memory[x10 + 8]
→ x5 = Memory[100 + 8]
→ x5 = Memory[108]

從記憶體地址 108 載入 4 bytes 的資料到 x5
```

### 問題 2：為什麼 RISC 只允許 Load/Store 存取記憶體？

**答案**：

**1. 簡化硬體設計**
```
CISC: add x5, x6, [memory]
      → ALU 需要同時處理加法和記憶體存取

RISC: lw  x7, 0(x10)     # Memory Unit 處理
      add x5, x6, x7     # ALU 處理
      → 功能單元分離，設計簡單
```

**2. 利於管線化 (Pipelining)**
- 固定的指令格式讓 CPU 容易預測資源需求
- 可以更有效地排程管線

**3. 促進暫存器使用**
- 存取記憶體較麻煩 → 程式設計者多用暫存器 → 效能更好

---

## 對應 COD 章節

本單元對應《Computer Organization and Design》第二章，
介紹暫存器組織與記憶體存取指令。
