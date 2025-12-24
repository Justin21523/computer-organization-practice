#!/usr/bin/env python3
"""
同步原語模擬器 (Synchronization Primitives Simulator)

本程式展示多處理器系統中的同步機制：
- 原子操作 (Test-and-Set, Compare-and-Swap)
- Spin Lock 實作
- Barrier 實作
- Lock-free 資料結構

This program demonstrates synchronization mechanisms in multiprocessor systems.
"""

import threading
import time
import random
from typing import List, Optional, Callable
from dataclasses import dataclass
from collections import deque
import queue


class AtomicInteger:
    """
    原子整數 (模擬硬體原子操作)
    Atomic Integer (simulates hardware atomic operations)
    """

    def __init__(self, value: int = 0):
        self._value = value
        self._lock = threading.Lock()

    def get(self) -> int:
        return self._value

    def set(self, value: int):
        self._value = value

    def test_and_set(self) -> int:
        """
        Test-and-Set 原子操作
        原子地讀取舊值並設為 1

        Atomically read old value and set to 1
        """
        with self._lock:
            old = self._value
            self._value = 1
            return old

    def compare_and_swap(self, expected: int, new_value: int) -> bool:
        """
        Compare-and-Swap (CAS) 原子操作
        如果當前值等於 expected，則設為 new_value

        Atomically compare and swap if current value equals expected
        """
        with self._lock:
            if self._value == expected:
                self._value = new_value
                return True
            return False

    def fetch_and_add(self, delta: int = 1) -> int:
        """
        Fetch-and-Add 原子操作
        原子地讀取舊值並加上 delta

        Atomically fetch current value and add delta
        """
        with self._lock:
            old = self._value
            self._value += delta
            return old

    def exchange(self, new_value: int) -> int:
        """
        Exchange 原子操作
        原子地交換值

        Atomically exchange value
        """
        with self._lock:
            old = self._value
            self._value = new_value
            return old


class TASSpinLock:
    """
    Test-and-Set Spin Lock

    最簡單的 spin lock 實作
    Simple TAS-based spin lock
    """

    def __init__(self):
        self._lock = AtomicInteger(0)
        self.acquire_count = 0
        self.spin_count = 0

    def acquire(self):
        """取得鎖 (Acquire lock)"""
        while self._lock.test_and_set() == 1:
            self.spin_count += 1
            # 忙等 (Busy wait)
            pass
        self.acquire_count += 1

    def release(self):
        """釋放鎖 (Release lock)"""
        self._lock.set(0)


class TTASSpinLock:
    """
    Test-and-Test-and-Set Spin Lock

    改進版：先讀取再嘗試 TAS，減少 cache line bouncing
    Improved version: test before TAS to reduce cache line bouncing
    """

    def __init__(self):
        self._lock = AtomicInteger(0)
        self.acquire_count = 0
        self.spin_count = 0

    def acquire(self):
        """取得鎖"""
        while True:
            # 先測試（只讀取，不會造成 cache invalidation）
            while self._lock.get() == 1:
                self.spin_count += 1
                pass

            # 嘗試取得
            if self._lock.test_and_set() == 0:
                self.acquire_count += 1
                return

    def release(self):
        """釋放鎖"""
        self._lock.set(0)


class TicketLock:
    """
    Ticket Lock

    公平的 spin lock：先到先服務（FIFO）
    Fair spin lock: First-come-first-served (FIFO)
    """

    def __init__(self):
        self._next_ticket = AtomicInteger(0)
        self._now_serving = AtomicInteger(0)
        self.acquire_count = 0

    def acquire(self):
        """取得鎖"""
        my_ticket = self._next_ticket.fetch_and_add(1)

        while self._now_serving.get() != my_ticket:
            pass

        self.acquire_count += 1

    def release(self):
        """釋放鎖"""
        self._now_serving.fetch_and_add(1)


class Barrier:
    """
    Barrier 同步原語

    所有執行緒必須到達 barrier 才能繼續
    All threads must reach the barrier before any can proceed
    """

    def __init__(self, num_threads: int):
        self.num_threads = num_threads
        self._count = AtomicInteger(0)
        self._sense = AtomicInteger(0)
        self._lock = threading.Lock()

    def wait(self):
        """等待所有執行緒到達"""
        local_sense = 1 - self._sense.get()

        count = self._count.fetch_and_add(1) + 1

        if count == self.num_threads:
            # 最後一個到達的執行緒
            self._count.set(0)
            self._sense.set(local_sense)
        else:
            # 等待其他執行緒
            while self._sense.get() != local_sense:
                pass


class LockFreeStack:
    """
    Lock-Free Stack (無鎖堆疊)

    使用 CAS 實作的無鎖資料結構
    Lock-free data structure using CAS
    """

    @dataclass
    class Node:
        value: int
        next: Optional['LockFreeStack.Node'] = None

    def __init__(self):
        self._top: Optional[LockFreeStack.Node] = None
        self._lock = threading.Lock()  # 用於模擬 CAS
        self.push_count = 0
        self.pop_count = 0
        self.retry_count = 0

    def _cas_top(self, expected: Optional[Node], new_value: Optional[Node]) -> bool:
        """模擬 CAS 操作"""
        with self._lock:
            if self._top is expected:
                self._top = new_value
                return True
            return False

    def push(self, value: int):
        """無鎖 push 操作"""
        new_node = self.Node(value=value)

        while True:
            old_top = self._top
            new_node.next = old_top

            if self._cas_top(old_top, new_node):
                self.push_count += 1
                return

            self.retry_count += 1

    def pop(self) -> Optional[int]:
        """無鎖 pop 操作"""
        while True:
            old_top = self._top
            if old_top is None:
                return None

            new_top = old_top.next

            if self._cas_top(old_top, new_top):
                self.pop_count += 1
                return old_top.value

            self.retry_count += 1


class ProducerConsumerQueue:
    """
    生產者-消費者佇列

    使用 Lock 和 Condition Variable 實作
    Uses Lock and Condition Variable
    """

    def __init__(self, capacity: int = 10):
        self.capacity = capacity
        self._queue: deque = deque()
        self._lock = threading.Lock()
        self._not_empty = threading.Condition(self._lock)
        self._not_full = threading.Condition(self._lock)
        self.produced_count = 0
        self.consumed_count = 0

    def produce(self, item: int):
        """生產者：加入項目"""
        with self._not_full:
            while len(self._queue) >= self.capacity:
                self._not_full.wait()

            self._queue.append(item)
            self.produced_count += 1
            self._not_empty.notify()

    def consume(self) -> int:
        """消費者：取出項目"""
        with self._not_empty:
            while len(self._queue) == 0:
                self._not_empty.wait()

            item = self._queue.popleft()
            self.consumed_count += 1
            self._not_full.notify()
            return item


def demo_spin_locks():
    """示範 Spin Lock 比較"""
    print("=" * 60)
    print("示範 1：Spin Lock 比較")
    print("=" * 60)

    num_threads = 4
    iterations_per_thread = 1000
    counter = [0]  # 使用 list 以便在 closure 中修改

    def test_lock(lock_class, name: str):
        lock = lock_class()
        counter[0] = 0

        def worker():
            for _ in range(iterations_per_thread):
                lock.acquire()
                counter[0] += 1
                lock.release()

        threads = [threading.Thread(target=worker) for _ in range(num_threads)]

        start = time.time()
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        elapsed = time.time() - start

        expected = num_threads * iterations_per_thread
        print(f"\n{name}:")
        print(f"  最終計數: {counter[0]} (預期: {expected})")
        print(f"  執行時間: {elapsed:.4f} 秒")
        if hasattr(lock, 'spin_count'):
            print(f"  Spin 次數: {lock.spin_count}")

    test_lock(TASSpinLock, "TAS Spin Lock")
    test_lock(TTASSpinLock, "TTAS Spin Lock")
    test_lock(TicketLock, "Ticket Lock")


def demo_barrier():
    """示範 Barrier"""
    print("\n" + "=" * 60)
    print("示範 2：Barrier 同步")
    print("=" * 60)

    num_threads = 4
    barrier = Barrier(num_threads)
    results = []
    results_lock = threading.Lock()

    def worker(thread_id: int):
        # 第一階段工作
        work_time = random.uniform(0.01, 0.1)
        time.sleep(work_time)

        with results_lock:
            results.append(f"Thread {thread_id}: 完成第一階段")

        # 等待所有執行緒
        barrier.wait()

        with results_lock:
            results.append(f"Thread {thread_id}: 開始第二階段")

    threads = [threading.Thread(target=worker, args=(i,))
               for i in range(num_threads)]

    for t in threads:
        t.start()
    for t in threads:
        t.join()

    print("\n執行順序：")
    for r in results:
        print(f"  {r}")

    print("\n注意：所有執行緒都完成第一階段後，才開始第二階段")


def demo_lock_free_stack():
    """示範 Lock-Free Stack"""
    print("\n" + "=" * 60)
    print("示範 3：Lock-Free Stack")
    print("=" * 60)

    stack = LockFreeStack()
    num_threads = 4
    operations_per_thread = 100

    def pusher(thread_id: int):
        for i in range(operations_per_thread):
            stack.push(thread_id * 1000 + i)

    def popper():
        count = 0
        while count < operations_per_thread:
            result = stack.pop()
            if result is not None:
                count += 1
            else:
                time.sleep(0.0001)

    # 同時 push 和 pop
    push_threads = [threading.Thread(target=pusher, args=(i,))
                    for i in range(num_threads // 2)]
    pop_threads = [threading.Thread(target=popper)
                   for _ in range(num_threads // 2)]

    start = time.time()
    for t in push_threads + pop_threads:
        t.start()
    for t in push_threads + pop_threads:
        t.join()
    elapsed = time.time() - start

    print(f"\n結果：")
    print(f"  Push 次數: {stack.push_count}")
    print(f"  Pop 次數: {stack.pop_count}")
    print(f"  重試次數: {stack.retry_count}")
    print(f"  執行時間: {elapsed:.4f} 秒")


def demo_producer_consumer():
    """示範生產者-消費者"""
    print("\n" + "=" * 60)
    print("示範 4：生產者-消費者")
    print("=" * 60)

    q = ProducerConsumerQueue(capacity=5)
    num_items = 20

    produced = []
    consumed = []
    produced_lock = threading.Lock()
    consumed_lock = threading.Lock()

    def producer():
        for i in range(num_items):
            q.produce(i)
            with produced_lock:
                produced.append(i)
            time.sleep(random.uniform(0.001, 0.01))

    def consumer():
        for _ in range(num_items):
            item = q.consume()
            with consumed_lock:
                consumed.append(item)
            time.sleep(random.uniform(0.001, 0.02))

    prod_thread = threading.Thread(target=producer)
    cons_thread = threading.Thread(target=consumer)

    start = time.time()
    prod_thread.start()
    cons_thread.start()
    prod_thread.join()
    cons_thread.join()
    elapsed = time.time() - start

    print(f"\n結果：")
    print(f"  生產數量: {len(produced)}")
    print(f"  消費數量: {len(consumed)}")
    print(f"  順序正確: {sorted(consumed) == list(range(num_items))}")
    print(f"  執行時間: {elapsed:.4f} 秒")


def demo_race_condition():
    """示範 Race Condition"""
    print("\n" + "=" * 60)
    print("示範 5：Race Condition")
    print("=" * 60)

    # 無保護的計數器
    counter = [0]
    num_threads = 10
    iterations = 10000

    def unsafe_increment():
        for _ in range(iterations):
            counter[0] += 1

    print("\n無同步保護：")
    counter[0] = 0
    threads = [threading.Thread(target=unsafe_increment)
               for _ in range(num_threads)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    expected = num_threads * iterations
    print(f"  預期結果: {expected}")
    print(f"  實際結果: {counter[0]}")
    print(f"  遺失更新: {expected - counter[0]}")

    # 有保護的計數器
    lock = threading.Lock()

    def safe_increment():
        for _ in range(iterations):
            with lock:
                counter[0] += 1

    print("\n有 Lock 保護：")
    counter[0] = 0
    threads = [threading.Thread(target=safe_increment)
               for _ in range(num_threads)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    print(f"  預期結果: {expected}")
    print(f"  實際結果: {counter[0]}")
    print(f"  遺失更新: {expected - counter[0]}")


def main():
    """主程式"""
    print("=" * 60)
    print("    同步原語模擬器")
    print("    Synchronization Primitives Simulator")
    print("=" * 60)

    demo_race_condition()
    demo_spin_locks()
    demo_barrier()
    demo_lock_free_stack()
    demo_producer_consumer()

    print("\n" + "=" * 60)
    print("模擬完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
