# GPU 基礎
**GPU Basics**

---

## 核心概念

### CPU vs GPU 設計哲學

```
CPU：延遲導向（Latency-Oriented）
┌────────────────────────────────────┐
│ ┌──────────────────┐  ┌─────────┐ │
│ │      Control     │  │  Cache  │ │
│ └──────────────────┘  └─────────┘ │
│ ┌──────────────────────────────┐  │
│ │            ALU               │  │
│ └──────────────────────────────┘  │
└────────────────────────────────────┘

- 複雜控制邏輯（Branch Prediction, OoO）
- 大型 Cache（減少記憶體延遲）
- 少量強大的核心

GPU：吞吐量導向（Throughput-Oriented）
┌────────────────────────────────────┐
│ ┌───┐┌───┐┌───┐┌───┐...┌───┐┌───┐ │
│ │ALU││ALU││ALU││ALU│   │ALU││ALU│ │
│ └───┘└───┘└───┘└───┘...└───┘└───┘ │
│ ┌───┐┌───┐┌───┐┌───┐...┌───┐┌───┐ │
│ │ALU││ALU││ALU││ALU│   │ALU││ALU│ │
│ └───┘└───┘└───┘└───┘...└───┘└───┘ │
│         ... (thousands of ALUs)    │
└────────────────────────────────────┘

- 簡單控制邏輯
- 小型 Cache
- 大量簡單核心
```

### 為什麼 GPU 需要這樣設計？

```
圖形處理特性：
1. 大量獨立運算（每個像素獨立計算）
2. 相同操作套用到大量資料（SIMD）
3. 可容忍高延遲（Pipeline 深）

CPU 優勢場景：
- 複雜控制流程
- 依賴性高的運算
- 低延遲要求

GPU 優勢場景：
- 資料平行運算
- 大量相同運算
- 高吞吐量需求
```

---

## GPU 架構

### NVIDIA GPU 架構（簡化）

```
GPU
┌─────────────────────────────────────────────┐
│  ┌───────────────────────────────────────┐  │
│  │        Streaming Multiprocessor (SM)  │  │
│  │  ┌─────┐┌─────┐┌─────┐...┌─────┐     │  │
│  │  │CUDA ││CUDA ││CUDA │   │CUDA │     │  │
│  │  │Core ││Core ││Core │   │Core │     │  │
│  │  └─────┘└─────┘└─────┘...└─────┘     │  │
│  │         (32 cores per SM)             │  │
│  │  ┌────────────┐ ┌────────────┐       │  │
│  │  │ Shared Mem │ │ L1 Cache  │        │  │
│  │  └────────────┘ └────────────┘       │  │
│  └───────────────────────────────────────┘  │
│  ┌───────────────────────────────────────┐  │
│  │               SM #2                   │  │
│  └───────────────────────────────────────┘  │
│  ...                                        │
│  ┌───────────────────────────────────────┐  │
│  │               SM #N                   │  │
│  └───────────────────────────────────────┘  │
│  ┌───────────────────────────────────────┐  │
│  │              L2 Cache                 │  │
│  └───────────────────────────────────────┘  │
│  ┌───────────────────────────────────────┐  │
│  │           Global Memory (VRAM)        │  │
│  └───────────────────────────────────────┘  │
└─────────────────────────────────────────────┘
```

### SIMT (Single Instruction, Multiple Threads)

```
GPU 的執行模型：

32 個執行緒組成一個 Warp
同一 Warp 的執行緒執行相同指令

Warp 0:
Thread 0:  ADD R1, R2, R3
Thread 1:  ADD R1, R2, R3
Thread 2:  ADD R1, R2, R3
...
Thread 31: ADD R1, R2, R3

但每個執行緒處理不同資料：
Thread 0:  R2 = A[0]
Thread 1:  R2 = A[1]
Thread 2:  R2 = A[2]
...
```

---

## GPU 記憶體階層

### 記憶體類型

```
┌─────────────────────────────────────────┐
│  Thread Private                         │
│  ┌──────────┐                           │
│  │Registers │ 最快，每個執行緒私有       │
│  └──────────┘                           │
├─────────────────────────────────────────┤
│  Block Shared                           │
│  ┌──────────────┐                       │
│  │Shared Memory│ 同 Block 執行緒共享    │
│  └──────────────┘ User-managed cache    │
├─────────────────────────────────────────┤
│  Global (All threads)                   │
│  ┌──────────────┐                       │
│  │Global Memory│ 所有執行緒可存取       │
│  └──────────────┘ VRAM, 頻寬高但延遲大  │
└─────────────────────────────────────────┘
```

### 記憶體存取模式

**Coalesced Access（合併存取）**
```
Thread 0: 存取 addr + 0
Thread 1: 存取 addr + 4
Thread 2: 存取 addr + 8
...
Thread 31: 存取 addr + 124

32 個存取合併成 1 個 128-byte 事務
效率最高！
```

**Non-coalesced Access（非合併存取）**
```
Thread 0: 存取 addr + 0
Thread 1: 存取 addr + 128
Thread 2: 存取 addr + 256
...

每個存取都需要獨立事務
效能大幅下降！
```

---

## GPU 程式設計模型

### CUDA 程式結構

```c
// Kernel：在 GPU 上執行的函數
__global__ void vector_add(float *a, float *b, float *c, int n) {
    int idx = blockIdx.x * blockDim.x + threadIdx.x;
    if (idx < n) {
        c[idx] = a[idx] + b[idx];
    }
}

int main() {
    // 1. 配置 GPU 記憶體
    float *d_a, *d_b, *d_c;
    cudaMalloc(&d_a, n * sizeof(float));
    cudaMalloc(&d_b, n * sizeof(float));
    cudaMalloc(&d_c, n * sizeof(float));

    // 2. 複製資料到 GPU
    cudaMemcpy(d_a, h_a, n * sizeof(float), cudaMemcpyHostToDevice);
    cudaMemcpy(d_b, h_b, n * sizeof(float), cudaMemcpyHostToDevice);

    // 3. 啟動 Kernel
    int blockSize = 256;
    int numBlocks = (n + blockSize - 1) / blockSize;
    vector_add<<<numBlocks, blockSize>>>(d_a, d_b, d_c, n);

    // 4. 複製結果回 CPU
    cudaMemcpy(h_c, d_c, n * sizeof(float), cudaMemcpyDeviceToHost);

    // 5. 釋放記憶體
    cudaFree(d_a); cudaFree(d_b); cudaFree(d_c);
}
```

### Grid、Block、Thread 階層

```
Grid（整個 Kernel 執行）
┌─────────────────────────────────────────────────┐
│  Block(0,0)   Block(1,0)   Block(2,0)   ...    │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐          │
│  │ Thread  │ │ Thread  │ │ Thread  │          │
│  │  0..255 │ │  0..255 │ │  0..255 │          │
│  └─────────┘ └─────────┘ └─────────┘          │
│  Block(0,1)   Block(1,1)   Block(2,1)   ...    │
│  ...                                           │
└─────────────────────────────────────────────────┘

索引計算：
global_idx = blockIdx.x * blockDim.x + threadIdx.x
```

---

## GPU 效能考量

### Occupancy（佔用率）

```
Occupancy = Active Warps / Maximum Warps

影響因素：
1. 暫存器使用量
   - 每個 SM 的暫存器有限
   - Kernel 用太多 → 能同時執行的 Warp 減少

2. Shared Memory 使用量
   - 每個 SM 的 Shared Memory 有限
   - Block 用太多 → 能同時執行的 Block 減少

3. Block Size
   - 太小：不足以隱藏延遲
   - 太大：受限於資源

典型目標：50% 以上 Occupancy
```

### Branch Divergence（分支發散）

```
問題：同一 Warp 的執行緒走不同分支

if (threadIdx.x < 16) {
    // 路徑 A
} else {
    // 路徑 B
}

執行方式：
1. 先執行路徑 A，Thread 16-31 閒置
2. 再執行路徑 B，Thread 0-15 閒置

效能損失 50%！

解決：盡量讓同一 Warp 走同一路徑
```

---

## 與考試常見題型的連結

1. **CPU vs GPU**：比較兩者的設計與適用場景
2. **記憶體存取**：解釋 Coalesced Access 的重要性
3. **SIMT 模型**：解釋 Warp 執行與 Branch Divergence
4. **效能分析**：計算理論加速比與實際限制

---

## 觀念檢查問題

### 問題：為什麼 GPU 不適合執行複雜的控制流程？

**答案**：

```
GPU 的 SIMT 執行模型限制：

1. Branch Divergence
   - 同一 Warp 的 32 個執行緒必須執行相同指令
   - 遇到分支時，不同路徑序列執行
   - 例如 if-else，先執行 if，再執行 else
   - 平均效率可能只有 50%

2. 缺乏複雜預測
   - CPU 有 Branch Prediction（90%+ 準確）
   - GPU 沒有或很簡單的預測
   - 分支代價高

3. 控制邏輯簡化
   - GPU 把電晶體用在 ALU
   - 缺乏 Out-of-Order 執行
   - 缺乏 Speculative 執行

4. 隱藏延遲的方式不同
   - CPU：用複雜控制隱藏延遲
   - GPU：用大量執行緒隱藏延遲
   - 控制流程多變時，執行緒利用率下降

適合 GPU 的程式特徵：
- 簡單、一致的控制流程
- 大量資料平行
- 計算密集（高計算/記憶體比）
```

---

## 對應 COD 章節

本單元對應《Computer Organization and Design》第六章，
介紹 GPU 架構與 GPGPU 運算基礎。
