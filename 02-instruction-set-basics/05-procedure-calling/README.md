# 程序呼叫
**Procedure Calling**

---

## 核心概念

函式呼叫需要處理：
1. **傳遞參數**：把參數傳給被呼叫的函式
2. **保存返回地址**：記住從哪裡呼叫的
3. **保存暫存器**：避免覆蓋重要資料
4. **配置區域變數空間**：函式的私有資料
5. **返回結果**：把結果傳回呼叫者

---

## RISC-V Calling Convention

### 參數傳遞

| 暫存器 | 用途 |
|--------|------|
| a0-a7 (x10-x17) | 傳遞前 8 個參數 |
| a0-a1 (x10-x11) | 同時也是返回值 |

```assembly
# 呼叫 func(1, 2, 3)
addi a0, x0, 1      # 第一個參數
addi a1, x0, 2      # 第二個參數
addi a2, x0, 3      # 第三個參數
jal  ra, func
# 返回值在 a0
```

### 暫存器保存責任

| 類型 | 暫存器 | 誰負責保存？ |
|------|--------|-------------|
| Caller-saved | t0-t6, a0-a7 | 呼叫者在呼叫前保存 |
| Callee-saved | s0-s11, ra, sp | 被呼叫者在使用前保存 |

**實際意義**：
```
如果 funcA 呼叫 funcB：

funcA 的責任（Caller）：
- 如果之後還需要用 t0-t6, a0-a7，自己先備份

funcB 的責任（Callee）：
- 如果會用到 s0-s11，要先存到 stack，結束前恢復
- 如果會呼叫其他函式，要保存 ra
```

---

## Stack（堆疊）

### Stack 的運作

```
高位址
┌─────────────────┐
│  ...            │
├─────────────────┤
│  之前的資料      │
├─────────────────┤ ← 舊的 sp
│  保存的 ra      │
├─────────────────┤
│  保存的 s0      │
├─────────────────┤
│  區域變數       │
├─────────────────┤ ← 新的 sp
│  (空)           │
└─────────────────┘
低位址

Stack 向下成長：配置空間時 sp 減少
```

### Stack 操作

```assembly
# 配置 16 bytes 的 stack 空間
addi sp, sp, -16

# 保存暫存器
sw   ra, 12(sp)     # 保存 ra
sw   s0, 8(sp)      # 保存 s0
sw   s1, 4(sp)      # 保存 s1

# ... 函式內容 ...

# 恢復暫存器
lw   s1, 4(sp)
lw   s0, 8(sp)
lw   ra, 12(sp)

# 釋放 stack 空間
addi sp, sp, 16

# 返回
jalr x0, 0(ra)
```

---

## 完整函式範例

### 簡單函式（Leaf Function）

不呼叫其他函式，可能不需要保存 ra。

```c
// C 程式碼
int add(int a, int b) {
    return a + b;
}
```

```assembly
# a 在 a0, b 在 a1, 返回值放 a0
add_func:
    add  a0, a0, a1     # a0 = a + b
    jalr x0, 0(ra)      # 返回
```

### 非葉函式（Non-leaf Function）

呼叫其他函式，必須保存 ra。

```c
// C 程式碼
int foo(int x) {
    return bar(x) + 1;
}
```

```assembly
foo:
    addi sp, sp, -8     # 配置 stack
    sw   ra, 4(sp)      # 保存 ra
    sw   a0, 0(sp)      # 保存 x（如果之後需要）

    jal  ra, bar        # 呼叫 bar(x)，結果在 a0

    addi a0, a0, 1      # a0 = bar(x) + 1

    lw   ra, 4(sp)      # 恢復 ra
    addi sp, sp, 8      # 釋放 stack
    jalr x0, 0(ra)      # 返回
```

---

## 遞迴函式

### 階乘範例

```c
// C 程式碼
int factorial(int n) {
    if (n <= 1) return 1;
    return n * factorial(n - 1);
}
```

```assembly
# n 在 a0，結果也放在 a0
factorial:
    # 保存 ra 和 n（因為遞迴會覆蓋它們）
    addi sp, sp, -8
    sw   ra, 4(sp)
    sw   a0, 0(sp)      # 保存 n

    # 基本情況：if (n <= 1) return 1
    addi t0, x0, 1
    bgt  a0, t0, recurse
    addi a0, x0, 1      # return 1
    addi sp, sp, 8      # 釋放 stack（提前返回）
    jalr x0, 0(ra)

recurse:
    # 遞迴情況
    addi a0, a0, -1     # a0 = n - 1
    jal  ra, factorial  # 遞迴呼叫 factorial(n-1)

    # 此時 a0 = factorial(n-1)
    lw   t0, 0(sp)      # t0 = 原本的 n
    mul  a0, t0, a0     # a0 = n * factorial(n-1)

    lw   ra, 4(sp)      # 恢復 ra
    addi sp, sp, 8      # 釋放 stack
    jalr x0, 0(ra)      # 返回
```

### Stack 變化追蹤（factorial(3)）

```
呼叫 factorial(3):
┌─────────────┐
│ ra (main)   │
│ n = 3       │ ← sp
└─────────────┘

呼叫 factorial(2):
┌─────────────┐
│ ra (main)   │
│ n = 3       │
├─────────────┤
│ ra (fact)   │
│ n = 2       │ ← sp
└─────────────┘

呼叫 factorial(1):
┌─────────────┐
│ ra (main)   │
│ n = 3       │
├─────────────┤
│ ra (fact)   │
│ n = 2       │
├─────────────┤
│ ra (fact)   │
│ n = 1       │ ← sp（基本情況，開始返回）
└─────────────┘
```

---

## Stack Frame

每個函式呼叫在 stack 上的空間稱為 **Stack Frame**（或 Activation Record）。

```
┌─────────────────────┐
│  參數（超過 8 個時） │  高位址
├─────────────────────┤
│  返回地址 (ra)       │
├─────────────────────┤
│  保存的 s 暫存器     │
├─────────────────────┤ ← fp (frame pointer, s0)
│  區域變數           │
├─────────────────────┤ ← sp (stack pointer)
│  （下一個函式的空間）│  低位址
└─────────────────────┘
```

---

## 與考試常見題型的連結

1. **追蹤 Stack 變化**：給定遞迴呼叫，畫出 stack 狀態
2. **Calling Convention**：哪些暫存器要保存、誰負責
3. **組合語言轉換**：將遞迴 C 程式轉成 RISC-V 組合語言

---

## 觀念檢查問題

### 問題：為什麼遞迴函式必須保存 ra？

**答案**：

```
factorial(3) 呼叫 factorial(2)：
- jal 會把「返回到 factorial(3)」的地址存到 ra
- 如果不保存，factorial(2) 呼叫 factorial(1) 時
- jal 會覆蓋 ra，變成「返回到 factorial(2)」
- factorial(2) 結束時，就回不到 factorial(3) 了！

所以每次遞迴前都要把 ra 存到 stack，
返回前再從 stack 恢復。
```

---

## 對應 COD 章節

本單元對應《Computer Organization and Design》第二章，
介紹 RISC-V 的程序呼叫機制與 calling convention。
