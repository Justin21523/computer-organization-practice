/**
 * 快取存取時間量測實驗
 * Cache Access Timing Experiment
 *
 * 本程式透過實際量測不同存取模式的執行時間，
 * 讓你「感受」快取對程式效能的真實影響。
 *
 * 編譯指令：
 *     gcc -O2 -o cache_timing cache_timing.c
 *     # 使用 -O2 最佳化，但避免編譯器過度優化掉我們的實驗
 *
 * 執行：
 *     ./cache_timing
 */

#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <string.h>

/* === 陣列大小設定 ===
 * 配置足夠大的陣列以超過 L1/L2 Cache 容量，
 * 確保能觀察到 Cache Miss 的效果
 * (Allocate array larger than L1/L2 cache to observe cache miss effects)
 */
#define ARRAY_SIZE (64 * 1024 * 1024)  /* 64 MB - 遠超過典型的 L3 Cache */
#define ITERATIONS 10                   /* 重複次數以獲得穩定結果 */

/* 全域陣列，避免 Stack 溢出 */
static char array[ARRAY_SIZE];

/**
 * 取得高精度時間（秒）
 * Get high-precision time in seconds
 */
double get_time(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec / 1e9;
}

/**
 * 以指定步幅存取陣列
 * Access array with specified stride
 *
 * 參數說明：
 * - stride: 每次存取間隔的 bytes 數
 *
 * 返回：每次存取的平均時間（奈秒）
 */
double measure_stride_access(int stride) {
    /* === 實驗設計 ===
     * 以指定步幅走訪陣列，量測總時間
     * 步幅越大，越難利用 Cache Line 載入的資料
     * (Larger stride = less utilization of loaded cache line data)
     */

    volatile char sum = 0;  /* volatile 防止編譯器優化掉存取 */
    int accesses = ARRAY_SIZE / stride;

    double start = get_time();

    for (int iter = 0; iter < ITERATIONS; iter++) {
        for (int i = 0; i < ARRAY_SIZE; i += stride) {
            /* === Stride 存取 ===
             * 每次跳過 stride 個 bytes
             * stride=1: 連續存取，充分利用 Cache Line
             * stride=64: 每次存取跳過一整個 Cache Line
             * (stride=1: sequential, good cache utilization
             *  stride=64: jumps entire cache line each time)
             */
            sum += array[i];
        }
    }

    double end = get_time();
    double total_time = end - start;
    double time_per_access = (total_time / ITERATIONS / accesses) * 1e9;  /* 奈秒 */

    /* 使用 sum 防止編譯器優化 */
    if (sum == 123456789) printf("Never printed\n");

    return time_per_access;
}

/**
 * 示範 1：不同步幅的存取時間比較
 * Demo 1: Access time comparison with different strides
 */
void demo_stride_timing(void) {
    printf("=======================================================\n");
    printf("示範 1：存取步幅 (Stride) 對效能的影響\n");
    printf("Demo 1: Effect of Access Stride on Performance\n");
    printf("=======================================================\n\n");

    printf("陣列大小: %d MB\n", ARRAY_SIZE / (1024 * 1024));
    printf("重複次數: %d\n\n", ITERATIONS);

    /* === 步幅測試 ===
     * 典型的 Cache Line 大小是 64 Bytes
     * 當步幅達到或超過 64 時，每次存取都會 Miss
     * (Typical cache line size is 64 bytes,
     *  when stride >= 64, every access causes a miss)
     */
    int strides[] = {1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024};
    int num_strides = sizeof(strides) / sizeof(strides[0]);

    printf("%-12s | %-15s | %s\n", "步幅 (Bytes)", "時間 (ns/access)", "說明");
    printf("------------------------------------------------------\n");

    double baseline = 0;

    for (int i = 0; i < num_strides; i++) {
        double time_ns = measure_stride_access(strides[i]);

        if (i == 0) baseline = time_ns;

        /* 分析結果 */
        const char *explanation;
        if (strides[i] < 64) {
            explanation = "利用空間局部性";
        } else if (strides[i] == 64) {
            explanation = "≈ Cache Line 大小";
        } else {
            explanation = "超過 Cache Line";
        }

        printf("%-12d | %-15.2f | %s (%.1fx)\n",
               strides[i], time_ns, explanation, time_ns / baseline);
    }

    printf("\n分析 (Analysis):\n");
    printf("- stride=1 時，每次 Cache Line 載入可服務多次存取\n");
    printf("- stride=64 時，每次存取都需要載入新的 Cache Line\n");
    printf("- 注意時間跳躍的位置，約在 stride=64 附近\n");
    printf("  (Notice the timing jump around stride=64)\n\n");
}

/**
 * 示範 2：陣列大小對 Cache 效能的影響
 * Demo 2: Effect of array size on cache performance
 */
void demo_working_set_size(void) {
    printf("=======================================================\n");
    printf("示範 2：工作集大小 (Working Set Size) 的影響\n");
    printf("Demo 2: Effect of Working Set Size\n");
    printf("=======================================================\n\n");

    /* === Working Set Size 概念 ===
     * 當資料量小於 Cache 容量時，重複存取都會 Hit
     * 當資料量超過 Cache 容量時，會發生大量 Miss
     * (When data fits in cache, repeated access hits
     *  When data exceeds cache, many misses occur)
     */

    printf("透過改變存取範圍，觀察存取時間的變化\n");
    printf("(Observe timing changes as access range varies)\n\n");

    int sizes_kb[] = {4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192};
    int num_sizes = sizeof(sizes_kb) / sizeof(sizes_kb[0]);

    printf("%-15s | %-15s | %s\n", "範圍 (KB)", "時間 (ns/access)", "可能的 Cache 層級");
    printf("------------------------------------------------------\n");

    for (int s = 0; s < num_sizes; s++) {
        int size = sizes_kb[s] * 1024;
        volatile char sum = 0;
        int accesses = size;  /* 存取整個範圍 */

        double start = get_time();

        for (int iter = 0; iter < ITERATIONS * 10; iter++) {
            for (int i = 0; i < size; i++) {
                sum += array[i];
            }
        }

        double end = get_time();
        double time_per_access = (end - start) / (ITERATIONS * 10) / accesses * 1e9;

        /* 推測 Cache 層級 */
        const char *cache_level;
        if (sizes_kb[s] <= 32) {
            cache_level = "可能在 L1";
        } else if (sizes_kb[s] <= 256) {
            cache_level = "可能在 L2";
        } else if (sizes_kb[s] <= 8192) {
            cache_level = "可能在 L3";
        } else {
            cache_level = "超過 L3";
        }

        printf("%-15d | %-15.2f | %s\n", sizes_kb[s], time_per_access, cache_level);

        if (sum == 123456789) printf("Never printed\n");
    }

    printf("\n分析 (Analysis):\n");
    printf("- 存取時間會在某些大小處出現跳躍\n");
    printf("- 這些跳躍點對應不同層級 Cache 的容量\n");
    printf("- 典型配置：L1=32KB, L2=256KB, L3=數MB\n");
    printf("  (Typical: L1=32KB, L2=256KB, L3=several MB)\n\n");
}

/**
 * 示範 3：預取 (Prefetching) 的效果
 * Demo 3: Effect of prefetching
 */
void demo_prefetch_effect(void) {
    printf("=======================================================\n");
    printf("示範 3：硬體預取 (Hardware Prefetching) 的效果\n");
    printf("Demo 3: Effect of Hardware Prefetching\n");
    printf("=======================================================\n\n");

    /* === 硬體預取 ===
     * 現代 CPU 會偵測循序存取模式，自動預先載入資料
     * 這讓循序存取即使在大陣列上也能維持好效能
     * (Modern CPUs detect sequential patterns and prefetch data
     *  This maintains good performance even on large arrays)
     */

    printf("比較循序存取與隨機存取的效能差異\n");
    printf("(Compare sequential vs random access performance)\n\n");

    int test_size = 16 * 1024 * 1024;  /* 16 MB */
    int num_accesses = 1000000;

    /* 循序存取 */
    volatile char sum = 0;
    double start = get_time();

    for (int i = 0; i < num_accesses; i++) {
        sum += array[i % test_size];
    }

    double seq_time = (get_time() - start) / num_accesses * 1e9;

    /* 隨機存取 - 使用簡單的偽隨機 */
    unsigned int seed = 12345;
    start = get_time();

    for (int i = 0; i < num_accesses; i++) {
        /* 簡單的線性同餘產生器 */
        seed = seed * 1103515245 + 12345;
        int index = (seed >> 16) % test_size;
        sum += array[index];
    }

    double rand_time = (get_time() - start) / num_accesses * 1e9;

    if (sum == 123456789) printf("Never printed\n");

    printf("%-20s | %-15s\n", "存取模式", "時間 (ns/access)");
    printf("------------------------------------------\n");
    printf("%-20s | %-15.2f\n", "循序存取", seq_time);
    printf("%-20s | %-15.2f\n", "隨機存取", rand_time);
    printf("%-20s | %-15.1fx\n", "隨機/循序 比值", rand_time / seq_time);

    printf("\n分析 (Analysis):\n");
    printf("- 循序存取觸發硬體預取，大幅隱藏記憶體延遲\n");
    printf("  (Sequential access triggers prefetching, hiding latency)\n");
    printf("- 隨機存取無法預測，每次都要等待記憶體\n");
    printf("  (Random access is unpredictable, must wait for memory)\n");
    printf("- 這就是為什麼 Array 通常比 Linked List 快\n");
    printf("  (This is why arrays are usually faster than linked lists)\n\n");
}

int main(void) {
    printf("\n");
    printf("========================================================\n");
    printf("   快取存取時間量測實驗\n");
    printf("   Cache Access Timing Experiment\n");
    printf("========================================================\n\n");

    printf("本實驗讓你實際觀察快取對程式效能的影響。\n");
    printf("透過量測不同存取模式的執行時間，理解：\n");
    printf("1. 為什麼步幅 (Stride) 對效能有巨大影響\n");
    printf("2. 不同大小的 Working Set 對應不同的 Cache 層級\n");
    printf("3. 硬體預取如何幫助循序存取\n\n");

    printf("注意：實際結果會因硬體配置而異。\n");
    printf("(Note: Results vary depending on your hardware)\n\n");

    /* 初始化陣列 - 確保頁面已分配 */
    memset(array, 1, ARRAY_SIZE);

    demo_stride_timing();
    demo_working_set_size();
    demo_prefetch_effect();

    printf("========================================================\n");
    printf("實驗完成！\n");
    printf("========================================================\n\n");

    printf("延伸練習：\n");
    printf("1. 修改陣列大小，觀察 Cache 層級的邊界\n");
    printf("2. 使用 perf 工具量測 Cache Miss 次數\n");
    printf("   perf stat -e cache-misses,cache-references ./cache_timing\n");
    printf("3. 比較不同編譯器最佳化等級的影響\n\n");

    return 0;
}
