/**
 * 乘法器實作 (Multiplier Implementation)
 *
 * 本程式實作多種整數乘法演算法：
 * - 基本移位相加乘法 (Shift-and-Add)
 * - Booth's Algorithm（處理有號數）
 * - 快速乘法（使用位元操作）
 *
 * This program implements various integer multiplication algorithms.
 *
 * 編譯: gcc -O2 -o multiplier multiplier.c
 */

#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <time.h>
#include <stdbool.h>

/**
 * 基本移位相加乘法 (Shift-and-Add Multiplication)
 *
 * 原理：
 * A × B = A × (b_n × 2^n + b_{n-1} × 2^{n-1} + ... + b_0 × 2^0)
 *       = A × b_n × 2^n + A × b_{n-1} × 2^{n-1} + ... + A × b_0
 *
 * 實作：
 * 1. 檢查乘數最低位
 * 2. 若為 1，累加被乘數
 * 3. 被乘數左移，乘數右移
 * 4. 重複直到乘數為 0
 */
uint32_t multiply_shift_add(uint32_t multiplicand, uint32_t multiplier) {
    uint32_t product = 0;
    uint32_t shifted_multiplicand = multiplicand;

    printf("\n移位相加乘法步驟 (Shift-and-Add):\n");
    printf("被乘數: %u, 乘數: %u\n", multiplicand, multiplier);
    printf("-----------------------------------------\n");

    int step = 0;
    while (multiplier > 0) {
        // 檢查乘數最低位 (LSB)
        if (multiplier & 1) {
            printf("步驟 %d: multiplier[0]=1, 累加 %u\n",
                   step, shifted_multiplicand);
            product += shifted_multiplicand;
        } else {
            printf("步驟 %d: multiplier[0]=0, 跳過\n", step);
        }

        // 被乘數左移（相當於乘以 2）
        shifted_multiplicand <<= 1;

        // 乘數右移（處理下一位）
        multiplier >>= 1;

        step++;
    }

    printf("-----------------------------------------\n");
    printf("結果: %u\n", product);
    return product;
}

/**
 * Booth's Algorithm（布斯演算法）
 *
 * 用於有號數乘法，比基本移位相加更有效率。
 * 原理：利用 "01" 序列可以表示為 2^n - 2^m 的特性
 *
 * 規則：
 * - 00 -> 不做任何事
 * - 01 -> 加被乘數（序列開始）
 * - 10 -> 減被乘數（序列結束）
 * - 11 -> 不做任何事
 */
int32_t multiply_booth(int32_t multiplicand, int32_t multiplier) {
    int64_t product = 0;
    int64_t m = multiplicand;
    int prev_bit = 0;  // 前一位（虛擬的 bit -1）

    printf("\nBooth's Algorithm 步驟:\n");
    printf("被乘數: %d, 乘數: %d\n", multiplicand, multiplier);
    printf("-----------------------------------------\n");

    for (int i = 0; i < 32; i++) {
        int curr_bit = (multiplier >> i) & 1;

        // 檢查 (current_bit, prev_bit) 對
        if (curr_bit == 0 && prev_bit == 1) {
            // 01 -> 加被乘數（左移 i 位）
            printf("步驟 %2d: bit %d,%d = 01 -> 加 M << %d\n",
                   i, curr_bit, prev_bit, i);
            product += (m << i);
        } else if (curr_bit == 1 && prev_bit == 0) {
            // 10 -> 減被乘數（左移 i 位）
            printf("步驟 %2d: bit %d,%d = 10 -> 減 M << %d\n",
                   i, curr_bit, prev_bit, i);
            product -= (m << i);
        } else {
            printf("步驟 %2d: bit %d,%d = %d%d -> 無操作\n",
                   i, curr_bit, prev_bit, curr_bit, prev_bit);
        }

        prev_bit = curr_bit;
    }

    printf("-----------------------------------------\n");
    printf("結果: %d\n", (int32_t)product);
    return (int32_t)product;
}

/**
 * 俄羅斯農民乘法 (Russian Peasant Multiplication)
 *
 * 又稱為埃及乘法，只需要：
 * - 加法
 * - 乘以 2（左移）
 * - 除以 2（右移）
 *
 * 原理與移位相加相同，但從古代就被使用
 */
uint32_t multiply_russian_peasant(uint32_t a, uint32_t b) {
    uint32_t result = 0;

    printf("\n俄羅斯農民乘法:\n");
    printf("   A        B\n");
    printf("-----------------\n");

    while (b > 0) {
        printf("%8u %8u", a, b);

        if (b & 1) {  // b 是奇數
            result += a;
            printf("  <- 加 A\n");
        } else {
            printf("\n");
        }

        a <<= 1;  // A 乘 2
        b >>= 1;  // B 除 2
    }

    printf("-----------------\n");
    printf("結果: %u\n", result);
    return result;
}

/**
 * 使用加法器實現乘法（硬體模擬）
 *
 * 這個版本更接近硬體實作：
 * - 使用 64-bit 暫存器存放部分積
 * - 被乘數存在高 32 位
 * - 乘數存在低 32 位
 */
uint64_t multiply_hardware_style(uint32_t multiplicand, uint32_t multiplier) {
    uint64_t product = multiplier;  // 乘數在低 32 位
    uint64_t m = (uint64_t)multiplicand << 32;  // 被乘數在高位

    printf("\n硬體風格乘法器:\n");
    printf("初始: 乘數=%08X, 被乘數=%08X\n", multiplier, multiplicand);
    printf("Product register: %016llX\n", (unsigned long long)product);
    printf("-----------------------------------------\n");

    for (int i = 0; i < 32; i++) {
        // 檢查 Product 最低位
        if (product & 1) {
            // 加被乘數到 Product 高位
            product += m;
            printf("步驟 %2d: P[0]=1, 加 M, ", i);
        } else {
            printf("步驟 %2d: P[0]=0,        ", i);
        }

        // 右移 Product（包含高位和低位）
        product >>= 1;
        printf("右移 -> %016llX\n", (unsigned long long)product);
    }

    printf("-----------------------------------------\n");
    printf("最終結果: %llu\n", (unsigned long long)product);
    return product;
}

/**
 * 展示乘法器延遲分析
 */
void analyze_multiplier_delay() {
    printf("\n");
    printf("=========================================\n");
    printf("乘法器延遲分析\n");
    printf("=========================================\n");

    printf("\n1. 基本移位相加乘法器:\n");
    printf("   - 每個週期: 一次加法 + 移位\n");
    printf("   - 總週期: N 個週期（N = 位元數）\n");
    printf("   - 32-bit: 32 個週期\n");

    printf("\n2. Booth 乘法器:\n");
    printf("   - 每個週期: 一次加/減法 + 移位\n");
    printf("   - 總週期: N 個週期\n");
    printf("   - 優點: 平均更少的加法操作\n");

    printf("\n3. Wallace Tree 乘法器:\n");
    printf("   - 使用 Carry-Save Adder\n");
    printf("   - 延遲: O(log N)\n");
    printf("   - 32-bit: ~5-6 個週期\n");
    printf("   - 面積較大，但速度快\n");

    printf("\n4. Array 乘法器:\n");
    printf("   - 規則的陣列結構\n");
    printf("   - 延遲: O(N)\n");
    printf("   - 面積較小，速度較慢\n");
}

/**
 * 效能測試
 */
void performance_test() {
    printf("\n");
    printf("=========================================\n");
    printf("效能測試\n");
    printf("=========================================\n");

    const int iterations = 1000000;
    clock_t start, end;
    double time_used;

    // 測試原生乘法
    uint32_t a = 12345, b = 6789;
    volatile uint32_t result;

    start = clock();
    for (int i = 0; i < iterations; i++) {
        result = a * b;
    }
    end = clock();
    time_used = ((double)(end - start)) / CLOCKS_PER_SEC;
    printf("原生乘法 (%d 次): %.4f 秒\n", iterations, time_used);
    printf("結果: %u\n", result);
}

/**
 * 示範有號數乘法的陷阱
 */
void demonstrate_signed_multiplication() {
    printf("\n");
    printf("=========================================\n");
    printf("有號數乘法示範\n");
    printf("=========================================\n");

    // 正數 × 正數
    int32_t a = 5, b = 3;
    printf("\n%d × %d = %d\n", a, b, a * b);

    // 負數 × 正數
    a = -5; b = 3;
    printf("%d × %d = %d\n", a, b, a * b);

    // 負數 × 負數
    a = -5; b = -3;
    printf("%d × %d = %d\n", a, b, a * b);

    // 展示二補數表示
    printf("\n二補數表示:\n");
    printf("-5 = 0x%08X\n", (uint32_t)-5);
    printf(" 3 = 0x%08X\n", (uint32_t)3);
    printf("-5 × 3 = -15 = 0x%08X\n", (uint32_t)(-5 * 3));

    // 溢位範例
    printf("\n溢位範例:\n");
    int32_t big = 100000;
    int32_t result32 = big * big;  // 會溢位
    int64_t result64 = (int64_t)big * big;  // 不會溢位
    printf("100000 × 100000:\n");
    printf("  32-bit 結果: %d (溢位!)\n", result32);
    printf("  64-bit 結果: %lld (正確)\n", (long long)result64);
}

int main() {
    printf("=========================================\n");
    printf("       乘法器實作展示\n");
    printf("       Multiplier Implementation\n");
    printf("=========================================\n");

    // 基本移位相加
    multiply_shift_add(13, 11);

    // Booth's Algorithm
    multiply_booth(13, 11);
    multiply_booth(-5, 3);

    // 俄羅斯農民乘法
    multiply_russian_peasant(37, 23);

    // 硬體風格乘法
    multiply_hardware_style(13, 11);

    // 延遲分析
    analyze_multiplier_delay();

    // 有號數乘法
    demonstrate_signed_multiplication();

    // 效能測試
    performance_test();

    printf("\n=========================================\n");
    printf("程式結束\n");
    printf("=========================================\n");

    return 0;
}
