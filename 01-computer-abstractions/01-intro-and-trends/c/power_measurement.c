/**
 * 功耗與效能量測程式 (Power and Performance Measurement)
 *
 * 本程式展示：
 * - 如何量測程式執行時間
 * - 計算 MIPS/MFLOPS
 * - 展示不同運算的效能差異
 *
 * This program demonstrates:
 * - How to measure program execution time
 * - Calculate MIPS/MFLOPS
 * - Show performance differences between operations
 *
 * 編譯指令 (Compile with):
 *   gcc -O2 -o power_measurement power_measurement.c -lm
 */

#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <math.h>
#include <stdint.h>

// 取得高精度時間 (Get high-precision time)
#ifdef _WIN32
#include <windows.h>
double get_time_seconds() {
    LARGE_INTEGER freq, count;
    QueryPerformanceFrequency(&freq);
    QueryPerformanceCounter(&count);
    return (double)count.QuadPart / freq.QuadPart;
}
#else
#include <sys/time.h>
double get_time_seconds() {
    struct timeval tv;
    gettimeofday(&tv, NULL);
    return tv.tv_sec + tv.tv_usec * 1e-6;
}
#endif

// 防止編譯器優化掉計算結果 (Prevent compiler from optimizing away results)
volatile int sink_int;
volatile double sink_double;

/**
 * 整數運算效能測試 (Integer operation performance test)
 * 測量大量整數加法的執行時間
 */
void benchmark_integer_add(long iterations) {
    printf("\n--- 整數加法測試 (Integer Addition Test) ---\n");

    volatile int a = 1, b = 2, c = 0;
    double start = get_time_seconds();

    for (long i = 0; i < iterations; i++) {
        c = a + b;
        c = a + b;
        c = a + b;
        c = a + b;  // 4 operations per iteration
    }

    double end = get_time_seconds();
    double elapsed = end - start;
    long total_ops = iterations * 4;

    sink_int = c;

    printf("迭代次數 (Iterations): %ld\n", iterations);
    printf("總運算次數 (Total operations): %ld\n", total_ops);
    printf("執行時間 (Execution time): %.4f 秒\n", elapsed);
    printf("效能 (Performance): %.2f MIPS\n", total_ops / elapsed / 1e6);
}

/**
 * 整數乘法效能測試 (Integer multiplication test)
 */
void benchmark_integer_mul(long iterations) {
    printf("\n--- 整數乘法測試 (Integer Multiplication Test) ---\n");

    volatile int a = 7, b = 13, c = 0;
    double start = get_time_seconds();

    for (long i = 0; i < iterations; i++) {
        c = a * b;
        c = a * b;
        c = a * b;
        c = a * b;
    }

    double end = get_time_seconds();
    double elapsed = end - start;
    long total_ops = iterations * 4;

    sink_int = c;

    printf("執行時間 (Execution time): %.4f 秒\n", elapsed);
    printf("效能 (Performance): %.2f MIPS\n", total_ops / elapsed / 1e6);
}

/**
 * 整數除法效能測試 (Integer division test)
 * 除法通常比加法/乘法慢很多
 */
void benchmark_integer_div(long iterations) {
    printf("\n--- 整數除法測試 (Integer Division Test) ---\n");

    volatile int a = 1000000, b = 7, c = 0;
    double start = get_time_seconds();

    for (long i = 0; i < iterations; i++) {
        c = a / b;
        c = a / b;
        c = a / b;
        c = a / b;
    }

    double end = get_time_seconds();
    double elapsed = end - start;
    long total_ops = iterations * 4;

    sink_int = c;

    printf("執行時間 (Execution time): %.4f 秒\n", elapsed);
    printf("效能 (Performance): %.2f MIPS\n", total_ops / elapsed / 1e6);
    printf("注意：除法比加法慢很多！\n");
}

/**
 * 浮點運算效能測試 (Floating-point operation test)
 */
void benchmark_float_ops(long iterations) {
    printf("\n--- 浮點運算測試 (Floating-Point Test) ---\n");

    volatile double a = 3.14159, b = 2.71828, c = 0.0;
    double start = get_time_seconds();

    for (long i = 0; i < iterations; i++) {
        c = a + b;
        c = a * b;
        c = a + b;
        c = a * b;
    }

    double end = get_time_seconds();
    double elapsed = end - start;
    long total_ops = iterations * 4;

    sink_double = c;

    printf("執行時間 (Execution time): %.4f 秒\n", elapsed);
    printf("效能 (Performance): %.2f MFLOPS\n", total_ops / elapsed / 1e6);
}

/**
 * 記憶體存取效能測試 (Memory access performance test)
 * 展示記憶體瓶頸的影響
 */
void benchmark_memory_access(long array_size) {
    printf("\n--- 記憶體存取測試 (Memory Access Test) ---\n");
    printf("陣列大小 (Array size): %ld 個整數 (%.2f MB)\n",
           array_size, array_size * sizeof(int) / 1e6);

    // 配置陣列 (Allocate array)
    int *array = (int *)malloc(array_size * sizeof(int));
    if (!array) {
        printf("記憶體配置失敗！\n");
        return;
    }

    // 初始化 (Initialize)
    for (long i = 0; i < array_size; i++) {
        array[i] = (int)i;
    }

    // 順序存取測試 (Sequential access test)
    double start = get_time_seconds();
    long sum = 0;

    for (long i = 0; i < array_size; i++) {
        sum += array[i];
    }

    double end = get_time_seconds();
    double sequential_time = end - start;

    sink_int = (int)sum;

    printf("順序存取時間 (Sequential): %.4f 秒\n", sequential_time);
    printf("順序存取頻寬 (Bandwidth): %.2f GB/s\n",
           array_size * sizeof(int) / sequential_time / 1e9);

    // 隨機存取測試 (Random access test)
    // 建立隨機索引 (Create random indices)
    long *indices = (long *)malloc(array_size * sizeof(long));
    for (long i = 0; i < array_size; i++) {
        indices[i] = rand() % array_size;
    }

    start = get_time_seconds();
    sum = 0;

    for (long i = 0; i < array_size; i++) {
        sum += array[indices[i]];
    }

    end = get_time_seconds();
    double random_time = end - start;

    sink_int = (int)sum;

    printf("隨機存取時間 (Random): %.4f 秒\n", random_time);
    printf("隨機/順序比值 (Random/Sequential): %.2fx 較慢\n",
           random_time / sequential_time);

    free(array);
    free(indices);

    printf("\n結論：隨機存取因為 Cache Miss 而慢很多！\n");
}

/**
 * 分支預測影響測試 (Branch prediction impact test)
 */
void benchmark_branch_prediction(long iterations) {
    printf("\n--- 分支預測測試 (Branch Prediction Test) ---\n");

    // 配置測試陣列 (Allocate test array)
    long array_size = 10000;
    int *array = (int *)malloc(array_size * sizeof(int));

    // 可預測的模式：0,1,0,1,0,1...
    for (long i = 0; i < array_size; i++) {
        array[i] = i % 2;
    }

    double start = get_time_seconds();
    long sum = 0;

    for (long iter = 0; iter < iterations / array_size; iter++) {
        for (long i = 0; i < array_size; i++) {
            if (array[i]) {
                sum++;
            }
        }
    }

    double predictable_time = get_time_seconds() - start;

    // 隨機模式 (Random pattern)
    for (long i = 0; i < array_size; i++) {
        array[i] = rand() % 2;
    }

    start = get_time_seconds();
    sum = 0;

    for (long iter = 0; iter < iterations / array_size; iter++) {
        for (long i = 0; i < array_size; i++) {
            if (array[i]) {
                sum++;
            }
        }
    }

    double random_time = get_time_seconds() - start;

    sink_int = (int)sum;

    printf("可預測分支時間 (Predictable): %.4f 秒\n", predictable_time);
    printf("隨機分支時間 (Random): %.4f 秒\n", random_time);
    printf("比值 (Ratio): %.2fx\n", random_time / predictable_time);
    printf("\n結論：分支預測失敗會顯著影響效能！\n");

    free(array);
}

/**
 * 動態功耗估算示範 (Dynamic power estimation demonstration)
 */
void demonstrate_power_formula() {
    printf("\n");
    printf("============================================================\n");
    printf("動態功耗公式示範 (Dynamic Power Formula Demonstration)\n");
    printf("============================================================\n");
    printf("\n");
    printf("P = C × V² × f × α\n");
    printf("\n");
    printf("其中 (where):\n");
    printf("  C = 電容負載 (Capacitive load)\n");
    printf("  V = 電壓 (Voltage)\n");
    printf("  f = 頻率 (Frequency)\n");
    printf("  α = 活動因子 (Activity factor)\n");
    printf("\n");

    double C = 1e-9;    // 1 nF
    double V = 1.0;     // 1 V
    double f = 1e9;     // 1 GHz
    double alpha = 0.5; // 50% activity

    double P_base = C * V * V * f * alpha;

    printf("基準配置 (Base configuration):\n");
    printf("  C = 1 nF, V = 1.0 V, f = 1 GHz, α = 0.5\n");
    printf("  P = %.2f W\n", P_base);
    printf("\n");

    printf("情境分析 (Scenario analysis):\n");
    printf("-" "--------------------------------------------------------\n");

    // 頻率加倍 (Double frequency)
    double P_2f = C * V * V * (2*f) * alpha;
    printf("頻率加倍 (2x frequency): P = %.2f W (%.1fx)\n", P_2f, P_2f/P_base);

    // 電壓加倍 (Double voltage)
    double P_2v = C * (2*V) * (2*V) * f * alpha;
    printf("電壓加倍 (2x voltage):   P = %.2f W (%.1fx)\n", P_2v, P_2v/P_base);

    // 頻率加倍且電壓增加 (Double frequency with voltage increase)
    double V_high = 1.2;  // 頻率加倍通常需要提高電壓
    double P_real = C * V_high * V_high * (2*f) * alpha;
    printf("實際 2x 頻率 (1.2V):     P = %.2f W (%.1fx)\n", P_real, P_real/P_base);

    printf("\n");
    printf("結論：功耗與電壓平方成正比，這是頻率無法持續提升的主因！\n");
    printf("Conclusion: Power scales with V², limiting frequency scaling!\n");
}

int main() {
    printf("============================================================\n");
    printf("    效能量測與分析程式\n");
    printf("    Performance Measurement and Analysis\n");
    printf("============================================================\n");

    // 設定隨機種子 (Set random seed)
    srand((unsigned int)time(NULL));

    // 運算效能測試 (Operation performance tests)
    long iterations = 100000000;  // 1億次

    benchmark_integer_add(iterations);
    benchmark_integer_mul(iterations);
    benchmark_integer_div(iterations / 10);  // 除法較慢，減少次數

    benchmark_float_ops(iterations);

    // 記憶體測試 (Memory tests)
    benchmark_memory_access(10000000);  // 1000萬個整數 (~40MB)

    // 分支預測測試 (Branch prediction test)
    benchmark_branch_prediction(100000000);

    // 功耗公式示範 (Power formula demonstration)
    demonstrate_power_formula();

    printf("\n");
    printf("============================================================\n");
    printf("測試完成！(Tests completed!)\n");
    printf("============================================================\n");

    return 0;
}
