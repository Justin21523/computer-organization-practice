# SIMD 與向量處理
**SIMD and Vector Processing**

---

## 核心概念

### SIMD 的原理

```
Single Instruction, Multiple Data
一條指令同時處理多個資料元素

傳統純量運算（4 次迴圈）：
for (i = 0; i < 4; i++)
    C[i] = A[i] + B[i];

SIMD 運算（1 條指令）：
VADD C, A, B    // 同時完成 4 個加法

        A           B           C
    ┌───┬───┬───┬───┐ ┌───┬───┬───┬───┐ ┌───┬───┬───┬───┐
    │a0 │a1 │a2 │a3 │+│b0 │b1 │b2 │b3 │=│c0 │c1 │c2 │c3 │
    └───┴───┴───┴───┘ └───┴───┴───┴───┘ └───┴───┴───┴───┘
```

### 向量暫存器

```
SIMD 使用寬暫存器存放多個資料

128-bit 暫存器可存放：
- 4 × 32-bit 整數
- 4 × 32-bit 浮點數
- 2 × 64-bit 浮點數
- 16 × 8-bit 字元

256-bit 暫存器（AVX）：
- 8 × 32-bit 浮點數
- 4 × 64-bit 浮點數

512-bit 暫存器（AVX-512）：
- 16 × 32-bit 浮點數
- 8 × 64-bit 浮點數
```

---

## x86 SIMD 指令集演進

### MMX (1997)

```
- 64-bit 暫存器（與 FPU 共用）
- 整數運算
- 8 個 MM0-MM7 暫存器
```

### SSE 系列 (1999-2006)

```
SSE：
- 128-bit XMM 暫存器
- 單精度浮點運算
- 8 個 XMM0-XMM7（x86-64 有 16 個）

SSE2：
- 雙精度浮點
- 整數擴展

SSE3/SSSE3/SSE4：
- 更多指令
- 水平運算
```

### AVX 系列 (2011-)

```
AVX：
- 256-bit YMM 暫存器
- 三運算元格式（非破壞性）

AVX2：
- 256-bit 整數運算
- Gather 指令

AVX-512：
- 512-bit ZMM 暫存器
- 遮罩暫存器
- 更多功能
```

---

## SIMD 程式設計

### 使用 Intrinsics

```c
#include <immintrin.h>

// 使用 AVX 做向量加法
void vector_add_avx(float* a, float* b, float* c, int n) {
    for (int i = 0; i < n; i += 8) {
        // 載入 8 個浮點數
        __m256 va = _mm256_loadu_ps(&a[i]);
        __m256 vb = _mm256_loadu_ps(&b[i]);

        // 執行加法
        __m256 vc = _mm256_add_ps(va, vb);

        // 儲存結果
        _mm256_storeu_ps(&c[i], vc);
    }
}

// 純量版本需要 8 次迴圈
// SIMD 版本只需 1 次
```

### 常用 SIMD 操作

```
算術運算：
_mm256_add_ps    // 加法
_mm256_mul_ps    // 乘法
_mm256_fmadd_ps  // 乘加（a*b+c）

載入/儲存：
_mm256_loadu_ps  // 不對齊載入
_mm256_load_ps   // 對齊載入（較快）
_mm256_storeu_ps // 不對齊儲存

比較與選擇：
_mm256_cmp_ps    // 比較
_mm256_blendv_ps // 條件選擇

重排：
_mm256_shuffle_ps // 元素重排
_mm256_permute_ps // 排列
```

### 對齊 (Alignment)

```c
// 對齊的記憶體配置
float* aligned_array = aligned_alloc(32, n * sizeof(float));

// 為什麼要對齊？
// 未對齊：可能跨 Cache Line，需兩次存取
// 對齊：  一次存取完成

// 對齊載入更快
__m256 v = _mm256_load_ps(aligned_array);   // 要求 32-byte 對齊
__m256 v = _mm256_loadu_ps(any_array);      // 任意對齊（可能較慢）
```

---

## 向量處理器 vs SIMD

### 傳統向量處理器

```
特點：
- 很長的向量暫存器（64-256 元素）
- 向量長度可變
- 記憶體流水線化

例如：Cray-1、NEC SX

優點：
- 高記憶體頻寬利用
- 減少指令開銷

缺點：
- 硬體複雜
- 需要長向量才有效率
```

### 現代 SIMD

```
特點：
- 固定寬度暫存器（128-512 bit）
- 與純量指令混合
- 一般用途處理器整合

例如：SSE、AVX、ARM NEON

優點：
- 成本較低
- 通用性強
- 軟體生態成熟

缺點：
- 向量長度限制
- 需要手動向量化
```

---

## SIMD 效能考量

### 向量化的條件

```
可向量化：
1. 迴圈無迭代相依
2. 連續記憶體存取
3. 無複雜控制流程

// 可向量化
for (i = 0; i < n; i++)
    c[i] = a[i] + b[i];

// 不可向量化（迭代相依）
for (i = 1; i < n; i++)
    a[i] = a[i-1] + b[i];

// 難以向量化（非連續存取）
for (i = 0; i < n; i++)
    c[i] = a[index[i]] + b[i];
```

### 效能瓶頸

```
1. 記憶體頻寬
   - SIMD 可能快到受限於記憶體
   - 計算密集才能發揮效果

2. 資料重排開銷
   - 資料需要正確格式
   - Shuffle/Permute 有成本

3. 未對齊存取
   - 效能損失
   - 盡量使用對齊記憶體
```

### 實際加速比

```
理論加速：
256-bit AVX + 32-bit float = 8x

實際加速通常較低：
- 記憶體瓶頸
- 迴圈開銷
- 不完整向量處理

典型結果：2x - 6x 加速
```

---

## 與考試常見題型的連結

1. **SIMD 概念**：解釋 SIMD 的工作原理
2. **效能計算**：計算向量化的理論加速比
3. **向量化條件**：判斷迴圈是否可向量化
4. **Flynn 分類**：識別 SIMD 屬於哪類架構

---

## 觀念檢查問題

### 問題：為什麼不是所有迴圈都能用 SIMD 加速？

**答案**：

```
SIMD 要求資料獨立、平行處理，以下情況無法向量化：

1. 迭代間相依（Loop-Carried Dependency）
   for (i = 1; i < n; i++)
       a[i] = a[i-1] * 2;  // 每次都依賴前一次結果

   無法平行：a[1] 需要 a[0]，a[2] 需要 a[1]...

2. 非連續記憶體存取
   for (i = 0; i < n; i++)
       c[i] = a[index[i]];  // 隨機存取

   無法有效載入成向量

3. 複雜控制流程
   for (i = 0; i < n; i++)
       if (a[i] > 0)
           b[i] = a[i] * 2;
       else
           b[i] = -a[i];

   不同元素走不同路徑
   （可用遮罩解決，但有效率損失）

4. 函數呼叫
   for (i = 0; i < n; i++)
       c[i] = complex_function(a[i]);

   函數呼叫打斷向量化

解決方案：
- 重構資料結構（AoS → SoA）
- 使用遮罩運算
- 手動處理特殊情況
```

---

## 對應 COD 章節

本單元對應《Computer Organization and Design》第六章，
介紹 SIMD 與向量處理的原理與應用。
