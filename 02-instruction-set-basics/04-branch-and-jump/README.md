# 分支與跳躍指令
**Branch and Jump Instructions**

---

## 核心概念

控制流程指令讓程式能夠：
- **條件分支 (Branch)**：根據條件決定是否跳躍
- **無條件跳躍 (Jump)**：直接跳到指定位置

---

## 條件分支指令 (B-type)

### 指令格式

```
┌───┬────────┬─────┬─────┬───────┬────────┬───┬─────────┐
│[12]│[10:5] │ rs2 │ rs1 │ funct3│ [4:1]  │[11]│ opcode │
└───┴────────┴─────┴─────┴───────┴────────┴───┴─────────┘
        立即值（分散存放）       比較的兩個暫存器
```

### 六種分支指令

```assembly
# 相等/不相等
beq  x5, x6, label  # if (x5 == x6) goto label (Branch if Equal)
bne  x5, x6, label  # if (x5 != x6) goto label (Branch if Not Equal)

# 有號數比較
blt  x5, x6, label  # if (x5 < x6) goto label  (Branch if Less Than)
bge  x5, x6, label  # if (x5 >= x6) goto label (Branch if Greater or Equal)

# 無號數比較
bltu x5, x6, label  # if (x5 < x6) goto label  (Unsigned)
bgeu x5, x6, label  # if (x5 >= x6) goto label (Unsigned)
```

### 跳躍範圍

B-type 使用 **13-bit 立即值**（但最低位固定為 0），可以跳躍：
- 範圍：PC ± 4KB
- 跳躍目標必須是 2-byte 對齊

---

## 實現控制結構

### if-else 結構

```c
// C 程式碼
if (a == b) {
    c = 1;
} else {
    c = 2;
}
```

```assembly
# 假設 a 在 x5, b 在 x6, c 在 x7
    bne  x5, x6, else   # if (a != b) goto else
    addi x7, x0, 1      # c = 1
    beq  x0, x0, end    # goto end (無條件跳躍技巧)
else:
    addi x7, x0, 2      # c = 2
end:
    # 繼續執行...
```

**注意**：組合語言通常用「相反條件」來跳過 if 區塊

### while 迴圈

```c
// C 程式碼
while (i < n) {
    sum += arr[i];
    i++;
}
```

```assembly
# i 在 x5, n 在 x6, sum 在 x7, arr 基底在 x10
loop:
    bge  x5, x6, done   # if (i >= n) goto done

    slli x28, x5, 2     # x28 = i * 4
    add  x28, x10, x28  # x28 = &arr[i]
    lw   x29, 0(x28)    # x29 = arr[i]
    add  x7, x7, x29    # sum += arr[i]

    addi x5, x5, 1      # i++
    beq  x0, x0, loop   # goto loop
done:
```

### for 迴圈

```c
// C 程式碼
for (int i = 0; i < n; i++) {
    sum += i;
}
```

```assembly
# sum 在 x7, n 在 x6
    addi x5, x0, 0      # i = 0
loop:
    bge  x5, x6, done   # if (i >= n) goto done
    add  x7, x7, x5     # sum += i
    addi x5, x5, 1      # i++
    beq  x0, x0, loop   # goto loop
done:
```

---

## 無條件跳躍指令

### JAL (Jump And Link)

```assembly
jal  rd, label      # rd = PC + 4; PC = label
```

- 將「下一條指令的位址」存到 rd
- 跳躍到 label
- 主要用於**函式呼叫**

```assembly
# 呼叫函式
jal  ra, function   # ra = 返回地址, 跳到 function
```

### JALR (Jump And Link Register)

```assembly
jalr rd, offset(rs1)  # rd = PC + 4; PC = rs1 + offset
```

- 跳躍目標由暫存器計算
- 主要用於**函式返回**或**間接跳躍**

```assembly
# 從函式返回
jalr x0, 0(ra)      # PC = ra, 不保存返回地址（存到 x0 = 丟棄）
```

### 無條件跳躍的技巧

```assembly
# 方法 1：用 beq x0, x0
beq  x0, x0, label  # 0 == 0 永遠成立

# 方法 2：用 jal x0（不保存返回地址）
jal  x0, label      # 跳到 label，返回地址存到 x0（丟棄）
```

---

## 函式呼叫與返回

### 基本流程

```assembly
# 主程式
main:
    # ... 一些程式碼 ...
    jal  ra, func       # 呼叫 func，ra = 返回地址
    # ... 繼續執行 ...   # ← 函式返回後從這裡繼續

# 函式
func:
    # ... 函式內容 ...
    jalr x0, 0(ra)      # 返回到 ra 指向的位置
```

### 巢狀函式呼叫

如果函式 A 呼叫函式 B，需要保存 ra：

```assembly
funcA:
    addi sp, sp, -4     # 配置 stack 空間
    sw   ra, 0(sp)      # 保存 ra

    jal  ra, funcB      # 呼叫 funcB（會覆蓋 ra）

    lw   ra, 0(sp)      # 恢復 ra
    addi sp, sp, 4      # 釋放 stack 空間
    jalr x0, 0(ra)      # 返回
```

---

## PC 相對定址

分支和跳躍指令使用 **PC 相對定址**：

```
目標地址 = PC + offset

例如：beq x5, x6, 100
假設這條指令在 PC = 1000
則跳躍目標 = 1000 + 100 = 1100
```

**優點**：
- 程式碼可以放在記憶體任何位置（Position Independent Code）
- 不需要知道絕對地址

---

## 與考試常見題型的連結

1. **控制流程轉換**：將 C 的 if/while/for 轉成組合語言
2. **跳躍地址計算**：給定 PC 和 offset，計算目標地址
3. **函式呼叫分析**：追蹤 ra 和 stack 的變化

---

## 觀念檢查問題

### 問題：為什麼組合語言的 if 通常用「相反條件」？

**答案**：

```c
// C 程式碼
if (a == b) {
    doSomething();
}
// 繼續...
```

```assembly
# 直觀但低效的寫法
    beq  x5, x6, then
    beq  x0, x0, skip
then:
    # doSomething
skip:
    # 繼續...

# 實際寫法：用相反條件跳過 if 區塊
    bne  x5, x6, skip   # if (a != b) 跳過
    # doSomething
skip:
    # 繼續...
```

用相反條件可以**減少一次跳躍**，程式更簡潔。

---

## 對應 COD 章節

本單元對應《Computer Organization and Design》第二章，
介紹 RISC-V 的分支與跳躍指令。
