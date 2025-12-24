/**
 * 2D 陣列走訪效能比較：Row-major vs Column-major
 * 2D Array Traversal Performance: Row-major vs Column-major
 *
 * 本程式展示 C 語言記憶體佈局對 Cache 效能的影響。
 * 這是寫出高效能程式碼最基本也最重要的概念之一。
 *
 * 編譯指令：
 *     gcc -O2 -o array_traversal array_traversal.c
 *
 * 執行：
 *     ./array_traversal
 */

#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <string.h>

/* === 矩陣大小設定 ===
 * 使用足夠大的矩陣以超過 Cache 容量
 * (Use matrix large enough to exceed cache capacity)
 */
#define ROWS 4000
#define COLS 4000

/* 全域矩陣，避免 Stack 溢出 */
static int matrix[ROWS][COLS];

/**
 * 取得高精度時間（秒）
 */
double get_time(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec / 1e9;
}

/**
 * Row-major 走訪（Cache 友善）
 * Row-major traversal (Cache Friendly)
 *
 * === C 語言的記憶體佈局 ===
 * C 語言的 2D 陣列以 Row-major order 儲存：
 * matrix[0][0], matrix[0][1], matrix[0][2], ... 在記憶體中是連續的
 * (C stores 2D arrays in row-major order:
 *  matrix[0][0], matrix[0][1], matrix[0][2], ... are contiguous)
 *
 * === Row-major 存取優點 ===
 * 內層迴圈走 column (j)，存取連續的記憶體位址
 * 一次 Cache Line 載入可以服務多次存取
 * (Inner loop over columns accesses contiguous memory,
 *  one cache line load serves multiple accesses)
 */
long long sum_row_major(void) {
    long long sum = 0;

    for (int i = 0; i < ROWS; i++) {
        for (int j = 0; j < COLS; j++) {
            /* === 循序存取 ===
             * matrix[i][0], matrix[i][1], matrix[i][2]...
             * 在記憶體中是連續的，充分利用空間局部性
             * (Sequential access in memory - good spatial locality)
             */
            sum += matrix[i][j];
        }
    }

    return sum;
}

/**
 * Column-major 走訪（Cache 不友善）
 * Column-major traversal (Cache Unfriendly)
 *
 * === Column-major 存取問題 ===
 * 內層迴圈走 row (i)，每次跳過一整個 row
 * matrix[0][j] 和 matrix[1][j] 相距 COLS * sizeof(int) bytes
 * 幾乎每次存取都會 Cache Miss！
 * (Inner loop over rows jumps entire rows,
 *  almost every access causes cache miss!)
 */
long long sum_column_major(void) {
    long long sum = 0;

    for (int j = 0; j < COLS; j++) {
        for (int i = 0; i < ROWS; i++) {
            /* === 跳躍存取 ===
             * matrix[0][j], matrix[1][j], matrix[2][j]...
             * 每次跳過 COLS 個元素，破壞空間局部性
             * (Jumping by COLS elements - poor spatial locality)
             */
            sum += matrix[i][j];
        }
    }

    return sum;
}

/**
 * 示範 1：基本的 Row vs Column 比較
 */
void demo_basic_comparison(void) {
    printf("=========================================================\n");
    printf("示範 1：Row-major vs Column-major 基本比較\n");
    printf("Demo 1: Basic Row-major vs Column-major Comparison\n");
    printf("=========================================================\n\n");

    printf("矩陣大小: %d x %d (%d MB)\n",
           ROWS, COLS, (int)(ROWS * COLS * sizeof(int) / 1024 / 1024));
    printf("元素大小: %lu bytes\n\n", sizeof(int));

    /* 初始化矩陣 */
    for (int i = 0; i < ROWS; i++) {
        for (int j = 0; j < COLS; j++) {
            matrix[i][j] = 1;
        }
    }

    /* Row-major 測試 */
    printf("測試 Row-major 走訪...\n");
    double start = get_time();
    long long sum1 = sum_row_major();
    double row_time = get_time() - start;

    /* Column-major 測試 */
    printf("測試 Column-major 走訪...\n");
    start = get_time();
    long long sum2 = sum_column_major();
    double col_time = get_time() - start;

    /* 驗證結果一致 */
    if (sum1 != sum2) {
        printf("錯誤：兩種方法的結果不一致！\n");
        return;
    }

    printf("\n結果 (Results):\n");
    printf("%-20s | %-12s | %s\n", "存取方式", "時間 (秒)", "相對速度");
    printf("---------------------------------------------------\n");
    printf("%-20s | %-12.4f | 1.0x (基準)\n", "Row-major", row_time);
    printf("%-20s | %-12.4f | %.1fx 慢\n", "Column-major", col_time, col_time / row_time);

    printf("\n=== 分析 (Analysis) ===\n");
    printf("\n記憶體佈局示意圖：\n");
    printf("┌────────────────────────────────────────┐\n");
    printf("│ matrix[0][0] matrix[0][1] matrix[0][2] │ ← Row 0\n");
    printf("│ matrix[1][0] matrix[1][1] matrix[1][2] │ ← Row 1\n");
    printf("│ matrix[2][0] matrix[2][1] matrix[2][2] │ ← Row 2\n");
    printf("└────────────────────────────────────────┘\n");
    printf("\n實際記憶體位址（連續）：\n");
    printf("[0][0] → [0][1] → [0][2] → [1][0] → [1][1] → ...\n");
    printf("\nRow-major: 按記憶體順序存取 ✓\n");
    printf("Column-major: 每次跳過整個 row ✗\n\n");
}

/**
 * 示範 2：Cache Line 大小的影響
 */
void demo_cache_line_effect(void) {
    printf("=========================================================\n");
    printf("示範 2：Cache Line 大小的影響\n");
    printf("Demo 2: Effect of Cache Line Size\n");
    printf("=========================================================\n\n");

    /* === Cache Line 與元素個數 ===
     * 典型 Cache Line = 64 bytes
     * int = 4 bytes → 一個 Cache Line 可放 16 個 int
     * (Typical cache line = 64 bytes, fits 16 ints)
     */

    int cache_line = 64;
    int elements_per_line = cache_line / sizeof(int);

    printf("假設 Cache Line = %d bytes\n", cache_line);
    printf("每個 Cache Line 可容納 %d 個 int\n\n", elements_per_line);

    printf("Row-major 存取分析：\n");
    printf("- 存取 matrix[i][0] 時，載入 matrix[i][0..15]\n");
    printf("- 接下來 15 次存取 (matrix[i][1..15]) 都會 Hit\n");
    printf("- 理想 Hit Rate ≈ %.0f%%\n\n",
           (1.0 - 1.0 / elements_per_line) * 100);

    printf("Column-major 存取分析：\n");
    printf("- 存取 matrix[0][j] 時，載入的資料是 matrix[0][j..j+15]\n");
    printf("- 但下一次存取是 matrix[1][j]，完全不同的 Cache Line\n");
    printf("- 幾乎每次都 Miss！\n\n");

    /* 計算理論 Miss 次數 */
    long row_misses = (long)ROWS * COLS / elements_per_line;
    long col_misses = (long)ROWS * COLS;

    printf("理論 Cache Miss 次數：\n");
    printf("- Row-major:    %ld\n", row_misses);
    printf("- Column-major: %ld\n", col_misses);
    printf("- 比值: %.0fx\n\n", (double)col_misses / row_misses);
}

/**
 * 示範 3：不同矩陣大小的影響
 */
void demo_size_effect(void) {
    printf("=========================================================\n");
    printf("示範 3：矩陣大小與效能差距\n");
    printf("Demo 3: Matrix Size vs Performance Gap\n");
    printf("=========================================================\n\n");

    printf("矩陣越大，Row/Column 效能差距通常越明顯\n");
    printf("因為大矩陣更容易超出 Cache 容量\n\n");

    /* 使用較小的測試矩陣 */
    static int small_matrix[512][512];

    /* 初始化 */
    for (int i = 0; i < 512; i++) {
        for (int j = 0; j < 512; j++) {
            small_matrix[i][j] = 1;
        }
    }

    printf("%-15s | %-12s | %-12s | %s\n",
           "矩陣大小", "Row-major", "Col-major", "倍數");
    printf("--------------------------------------------------------\n");

    /* 小矩陣測試 (512x512 = 1MB) */
    long long sum;
    double start, row_t, col_t;

    start = get_time();
    sum = 0;
    for (int i = 0; i < 512; i++)
        for (int j = 0; j < 512; j++)
            sum += small_matrix[i][j];
    row_t = get_time() - start;
    if (sum == -1) printf("never\n");  /* 防止優化 */

    start = get_time();
    sum = 0;
    for (int j = 0; j < 512; j++)
        for (int i = 0; i < 512; i++)
            sum += small_matrix[i][j];
    col_t = get_time() - start;
    if (sum == -1) printf("never\n");

    printf("%-15s | %-12.6f | %-12.6f | %.1fx\n",
           "512x512 (1MB)", row_t, col_t, col_t / row_t);

    /* 大矩陣測試 (使用全域 matrix) */
    start = get_time();
    sum = sum_row_major();
    row_t = get_time() - start;
    if (sum == -1) printf("never\n");

    start = get_time();
    sum = sum_column_major();
    col_t = get_time() - start;
    if (sum == -1) printf("never\n");

    printf("%-15s | %-12.6f | %-12.6f | %.1fx\n",
           "4000x4000 (64MB)", row_t, col_t, col_t / row_t);

    printf("\n觀察：大矩陣的效能差距更明顯\n");
    printf("(Larger matrices show bigger performance gap)\n\n");
}

/**
 * 示範 4：實際程式碼改寫建議
 */
void demo_code_patterns(void) {
    printf("=========================================================\n");
    printf("示範 4：程式碼改寫建議\n");
    printf("Demo 4: Code Rewriting Suggestions\n");
    printf("=========================================================\n\n");

    printf("常見的 Cache 不友善程式碼與改進方式：\n\n");

    printf("【範例 1：矩陣求和】\n");
    printf("❌ 不良寫法：\n");
    printf("   for (j = 0; j < cols; j++)\n");
    printf("       for (i = 0; i < rows; i++)\n");
    printf("           sum += matrix[i][j];\n\n");
    printf("✓ 改進寫法：\n");
    printf("   for (i = 0; i < rows; i++)\n");
    printf("       for (j = 0; j < cols; j++)\n");
    printf("           sum += matrix[i][j];\n\n");

    printf("【範例 2：矩陣轉置】\n");
    printf("❌ 直接轉置（一邊 Cache 不友善）：\n");
    printf("   for (i = 0; i < n; i++)\n");
    printf("       for (j = 0; j < n; j++)\n");
    printf("           B[j][i] = A[i][j];\n\n");
    printf("✓ 使用 Blocking 改進：\n");
    printf("   for (ii = 0; ii < n; ii += BLOCK)\n");
    printf("       for (jj = 0; jj < n; jj += BLOCK)\n");
    printf("           for (i = ii; i < ii+BLOCK; i++)\n");
    printf("               for (j = jj; j < jj+BLOCK; j++)\n");
    printf("                   B[j][i] = A[i][j];\n\n");

    printf("【範例 3：結構陣列 vs 陣列結構】\n");
    printf("❌ Array of Structures (AoS) - 當只需要部分欄位時效率差：\n");
    printf("   struct Point { float x, y, z; };\n");
    printf("   struct Point points[N];\n");
    printf("   // 只加總 x：會載入很多不需要的 y, z\n\n");
    printf("✓ Structure of Arrays (SoA) - 存取特定欄位更有效率：\n");
    printf("   struct Points {\n");
    printf("       float x[N], y[N], z[N];\n");
    printf("   };\n");
    printf("   // 加總 x：連續存取，Cache 友善\n\n");
}

int main(void) {
    printf("\n");
    printf("=========================================================\n");
    printf("   2D 陣列走訪效能實驗\n");
    printf("   2D Array Traversal Performance Experiment\n");
    printf("=========================================================\n\n");

    printf("本實驗展示 C 語言記憶體佈局對 Cache 效能的影響。\n");
    printf("這是每個系統程式設計師都必須理解的基本概念！\n\n");

    printf("核心觀念 (Key Concept):\n");
    printf("C 語言的 2D 陣列以 Row-major 順序儲存，\n");
    printf("因此走訪順序會大幅影響 Cache 效能。\n\n");

    demo_basic_comparison();
    demo_cache_line_effect();
    demo_size_effect();
    demo_code_patterns();

    printf("=========================================================\n");
    printf("總結 (Summary)\n");
    printf("=========================================================\n\n");

    printf("1. 永遠以 Row-major 順序走訪 C 的 2D 陣列\n");
    printf("   (Always traverse C arrays in row-major order)\n\n");

    printf("2. 內層迴圈應該走變化最快的維度（最右邊的 index）\n");
    printf("   (Inner loop should iterate over rightmost index)\n\n");

    printf("3. 對於大矩陣運算，考慮使用 Cache Blocking\n");
    printf("   (Consider cache blocking for large matrix operations)\n\n");

    printf("4. 使用 perf 工具驗證 Cache 行為：\n");
    printf("   perf stat -e L1-dcache-load-misses ./array_traversal\n\n");

    return 0;
}
