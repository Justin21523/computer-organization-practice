#!/usr/bin/env python3  # Allow running this test file directly if desired. 
"""
Unit tests for `cache_simulator.py`.

These tests focus on small, deterministic behaviors:
- Tag/Set/Offset extraction correctness.
- Replacement-policy differences (FIFO vs LRU) on a known access pattern.

Run:
    python3 -m unittest discover -s 05-memory-hierarchy/01-cache-basics/python/tests -p "test_*.py"
"""  # Keep a module docstring so `python -m unittest` output is self-describing. 

from __future__ import annotations  # Enable forward-referenced type hints (consistency with main module). 

import os  # Locate the module under test via filesystem paths. 
import sys  # Update `sys.path` so tests can import the sibling `cache_simulator.py` module. 
import unittest  # Use the standard library's unittest framework (no external dependencies). 


CURRENT_DIR = os.path.dirname(__file__)  # Compute the directory containing this test file. 
PYTHON_DIR = os.path.abspath(os.path.join(CURRENT_DIR, ".."))  # Compute the parent `python/` directory path. 
if PYTHON_DIR not in sys.path:  # Ensure the `python/` directory is importable for the test process. 
    sys.path.insert(0, PYTHON_DIR)  # Prepend path so local module import takes precedence over other paths. 

import cache_simulator  # Import the module under test after sys.path is configured. 


class TestAddressFieldExtraction(unittest.TestCase):  # Group tests related to Tag/Set/Offset extraction. 
    def test_extract_fields_two_way_example(self) -> None:  # Validate field extraction with a small 2-way cache. 
        cache = cache_simulator.SetAssociativeCache(  # Create a tiny cache with predictable derived bit widths. 
            cache_size=256,  # Total lines = 256/64 = 4. 
            block_size=64,  # Offset bits = log2(64) = 6. 
            associativity=2,  # Sets = 4/2 = 2 -> Index bits = log2(2) = 1. 
            replacement_policy="lru",  # Policy does not affect extraction, but keep config explicit. 
            address_bits=16,  # Keep address width small so tags are easy to reason about in tests. 
        )

        self.assertEqual(cache._extract_fields(0), (0, 0, 0))  # Address 0 => tag=0, set=0, offset=0. 
        self.assertEqual(cache._extract_fields(63), (0, 0, 63))  # Address 63 is still in same block => offset=63. 
        self.assertEqual(cache._extract_fields(64), (0, 1, 0))  # Address 64 => next block => set=1, tag=0. 
        self.assertEqual(cache._extract_fields(65), (0, 1, 1))  # Address 65 => same set as 64, offset=1. 
        self.assertEqual(cache._extract_fields(128), (1, 0, 0))  # Address 128 => tag changes, set wraps to 0. 


class TestReplacementPolicyBehavior(unittest.TestCase):  # Group tests related to FIFO/LRU eviction choices. 
    def test_fifo_vs_lru_abaca_pattern(self) -> None:  # Validate known FIFO/LRU divergence on A,B,A,C,A. 
        addresses = [0, 256, 0, 512, 0]  # Use A,B,A,C,A where all map to the same set in this geometry. 

        fifo_cache = cache_simulator.SetAssociativeCache(  # Create a 2-way cache using FIFO replacement. 
            cache_size=256,  # Keep cache size small and consistent with demo/analysis. 
            block_size=64,  # Keep block size consistent so mapping remains predictable. 
            associativity=2,  # Use 2-way so replacement policy matters (there is a choice). 
            replacement_policy="fifo",  # Use FIFO to evict the oldest inserted line when the set is full. 
            address_bits=16,  # Use a small address width for simple tag math. 
        )
        for address in addresses:  # Run the pattern through the FIFO cache. 
            fifo_cache.access(address)  # Record hit/miss and eviction information in access_history. 

        self.assertEqual(fifo_cache.access_history[3]["evicted_tag"], 0)  # FIFO evicts A at the C access. 
        self.assertFalse(fifo_cache.access_history[4]["hit"])  # Final A is a miss because FIFO evicted it earlier. 

        lru_cache = cache_simulator.SetAssociativeCache(  # Create a 2-way cache using LRU replacement. 
            cache_size=256,  # Keep cache size identical so only policy differs. 
            block_size=64,  # Keep block size identical so mapping stays the same. 
            associativity=2,  # Keep associativity identical so decisions are comparable. 
            replacement_policy="lru",  # Use LRU to evict the least recently used line when the set is full. 
            address_bits=16,  # Use the same address width so tag values match FIFO test. 
        )
        for address in addresses:  # Run the pattern through the LRU cache. 
            lru_cache.access(address)  # Record hit/miss and eviction information in access_history. 

        self.assertEqual(lru_cache.access_history[3]["evicted_tag"], 2)  # LRU evicts B at the C access. 
        self.assertTrue(lru_cache.access_history[4]["hit"])  # Final A is a hit because LRU kept A resident. 


class TestWritePolicies(unittest.TestCase):  # Group tests for WT/WB and WA/NWA correctness. 
    def test_write_through_write_allocate_write_miss_allocates_and_writes(self) -> None:  # WT+WA should do read+write. 
        cache = cache_simulator.SetAssociativeCache(  # Create a single-line cache to keep behavior deterministic. 
            cache_size=64,  # Use 64B cache so total_lines=1 when block_size=64. 
            block_size=64,  # Use 64B blocks so offset bits are simple and mapping is trivial. 
            associativity=1,  # Use direct-mapped (1-way) to avoid set/way ambiguity in unit tests. 
            replacement_policy="lru",  # Policy does not matter for 1-way, but keep it explicit. 
            address_bits=16,  # Use a small address width so tags are easy to reason about. 
            write_policy="write-through",  # Enable write-through so every write hits memory. 
            write_allocate_policy="write-allocate",  # Enable write-allocate so write misses fill the cache. 
        )

        cache.access(0, is_write=True)  # Perform a write miss to an empty cache line. 
        entry = cache.access_history[0]  # Grab the first trace entry so assertions are easy to read. 

        self.assertTrue(entry["is_write"])  # Confirm this trace entry is recorded as a write operation. 
        self.assertFalse(entry["hit"])  # A write to an empty cache must be a miss. 
        self.assertTrue(entry["allocated"])  # WA requires allocating/filling the cache on a write miss. 
        self.assertTrue(entry["mem_read"])  # WA requires reading the block from lower level to fill the line. 
        self.assertTrue(entry["mem_write"])  # WT requires writing through to lower level on every write. 
        self.assertFalse(entry["write_back"])  # WT never performs a write-back eviction (no dirty propagation). 
        self.assertEqual(entry["dirty_after"], False)  # WT keeps dirty cleared because memory is updated immediately. 

        self.assertEqual(cache.memory_reads, 1)  # One write-miss fill should generate one lower-level read. 
        self.assertEqual(cache.memory_writes, 1)  # One WT write should generate one lower-level write. 
        self.assertEqual(cache.write_backs, 0)  # WT should never record write-backs. 

    def test_write_through_no_write_allocate_write_miss_bypasses_cache(self) -> None:  # WT+NWA should not fill cache. 
        cache = cache_simulator.SetAssociativeCache(  # Create a single-line cache to keep behavior deterministic. 
            cache_size=64,  # Use 64B cache so total_lines=1 when block_size=64. 
            block_size=64,  # Use 64B blocks so offset bits are simple and mapping is trivial. 
            associativity=1,  # Use direct-mapped (1-way) to avoid set/way ambiguity in unit tests. 
            replacement_policy="lru",  # Policy does not matter for 1-way, but keep it explicit. 
            address_bits=16,  # Use a small address width so tags are easy to reason about. 
            write_policy="write-through",  # Use write-through so writes always reach lower level. 
            write_allocate_policy="no-write-allocate",  # Disable allocation so write misses bypass the cache. 
        )

        cache.access(0, is_write=True)  # Perform a write miss that should bypass cache allocation. 
        entry_write = cache.access_history[0]  # Grab the first trace entry for the write miss. 

        self.assertTrue(entry_write["is_write"])  # Confirm this trace entry is recorded as a write operation. 
        self.assertFalse(entry_write["hit"])  # A write to an empty cache must be a miss. 
        self.assertFalse(entry_write["allocated"])  # NWA must not allocate/fill cache on a write miss. 
        self.assertFalse(entry_write["mem_read"])  # NWA avoids the read-for-ownership/fill on write miss. 
        self.assertTrue(entry_write["mem_write"])  # The write miss still writes to lower level directly. 
        self.assertIsNone(entry_write["way"])  # Bypass writes should not select any cache way (no cache update). 
        self.assertIsNone(entry_write["dirty_after"])  # Dirty is not applicable because cache line was not touched. 

        cache.access(0, is_write=False)  # Read the same address; this should now miss and allocate. 
        entry_read = cache.access_history[1]  # Grab the second trace entry for the read miss. 

        self.assertFalse(entry_read["is_write"])  # Confirm the second entry is recorded as a read operation. 
        self.assertFalse(entry_read["hit"])  # The cache is still cold for this block because NWA did not fill it. 
        self.assertTrue(entry_read["allocated"])  # Read misses always allocate in this simplified simulator. 
        self.assertTrue(entry_read["mem_read"])  # A read miss must fetch the block from lower level. 

        self.assertEqual(cache.memory_reads, 1)  # Exactly one lower-level read should occur (from the read miss). 
        self.assertEqual(cache.memory_writes, 1)  # Exactly one lower-level write should occur (from the bypass write). 

    def test_write_back_write_allocate_dirty_writeback_on_eviction(self) -> None:  # WB+WA should write back dirty evictions. 
        cache = cache_simulator.SetAssociativeCache(  # Create a single-line cache so any new block forces eviction. 
            cache_size=64,  # Use 64B cache so total_lines=1 when block_size=64. 
            block_size=64,  # Use 64B blocks so each unique block replaces the previous one. 
            associativity=1,  # Use direct-mapped (1-way) to force replacement on each new tag. 
            replacement_policy="lru",  # Policy does not matter for 1-way, but keep it explicit. 
            address_bits=16,  # Use a small address width so tags are easy to reason about. 
            write_policy="write-back",  # Use write-back so writes mark dirty and defer memory writes. 
            write_allocate_policy="write-allocate",  # Use write-allocate so write misses fill the cache. 
        )

        cache.access(0, is_write=True)  # Write to block(tag=0) -> miss, fill, dirty. 
        entry_write = cache.access_history[0]  # Grab trace entry for the first write access. 

        self.assertFalse(entry_write["hit"])  # First touch of the block must miss in a cold cache. 
        self.assertTrue(entry_write["allocated"])  # WA must allocate on write miss. 
        self.assertTrue(entry_write["mem_read"])  # WA fill requires a lower-level read. 
        self.assertFalse(entry_write["mem_write"])  # WB should not write to lower level on write (defer via dirty). 
        self.assertEqual(entry_write["dirty_after"], True)  # WB should mark the cached line dirty after the write. 

        cache.access(64, is_write=False)  # Read a different block(tag=1) -> miss, evict dirty, write-back. 
        entry_evict = cache.access_history[1]  # Grab trace entry for the eviction-triggering read miss. 

        self.assertFalse(entry_evict["hit"])  # New block must miss because cache has only one line. 
        self.assertTrue(entry_evict["allocated"])  # Read misses allocate in this simplified simulator. 
        self.assertTrue(entry_evict["mem_read"])  # The miss must read/fill the new block from lower level. 
        self.assertTrue(entry_evict["mem_write"])  # Evicting a dirty line in WB must write back to lower level. 
        self.assertTrue(entry_evict["write_back"])  # Confirm the memory write was specifically a write-back event. 
        self.assertEqual(entry_evict["evicted_tag"], 0)  # Confirm the evicted block was the original tag (0). 
        self.assertEqual(entry_evict["dirty_after"], False)  # The newly filled line from a read miss starts clean. 

        self.assertEqual(cache.evictions, 1)  # Exactly one eviction should have occurred in this 2-access scenario. 
        self.assertEqual(cache.write_backs, 1)  # Exactly one write-back should have occurred due to dirty eviction. 
        self.assertEqual(cache.memory_reads, 2)  # Two fills occurred: one for write miss, one for read miss. 
        self.assertEqual(cache.memory_writes, 1)  # Only the write-back should write to lower level in this scenario. 

    def test_write_back_no_write_allocate_write_miss_bypasses_cache(self) -> None:  # WB+NWA should not fill cache on write miss. 
        cache = cache_simulator.SetAssociativeCache(  # Create a single-line cache to keep behavior deterministic. 
            cache_size=64,  # Use 64B cache so total_lines=1 when block_size=64. 
            block_size=64,  # Use 64B blocks so mapping is trivial for this unit test. 
            associativity=1,  # Use direct-mapped (1-way) to avoid set/way ambiguity in unit tests. 
            replacement_policy="lru",  # Policy does not matter for 1-way, but keep it explicit. 
            address_bits=16,  # Use a small address width so tags are easy to reason about. 
            write_policy="write-back",  # Use write-back semantics for writes that do hit in cache. 
            write_allocate_policy="no-write-allocate",  # Disable allocation so write misses bypass the cache. 
        )

        cache.access(0, is_write=True)  # Perform a write miss that should bypass cache allocation. 
        entry_write = cache.access_history[0]  # Grab the first trace entry for the write miss. 

        self.assertFalse(entry_write["hit"])  # A cold write must miss in a cold cache. 
        self.assertFalse(entry_write["allocated"])  # NWA must not allocate/fill cache on a write miss. 
        self.assertFalse(entry_write["mem_read"])  # NWA avoids the read-for-ownership/fill on write miss. 
        self.assertTrue(entry_write["mem_write"])  # Even with WB, bypass writes must update lower level immediately. 
        self.assertFalse(entry_write["write_back"])  # This is not a write-back eviction; it's a direct bypass write. 
        self.assertIsNone(entry_write["way"])  # Bypass writes should not select any cache way (no cache update). 

        cache.access(0, is_write=False)  # Read the same address; this should now miss and allocate. 
        entry_read = cache.access_history[1]  # Grab the second trace entry for the read miss. 

        self.assertFalse(entry_read["hit"])  # Cache did not contain the block because the write miss bypassed it. 
        self.assertTrue(entry_read["allocated"])  # Read misses allocate in this simplified simulator. 
        self.assertTrue(entry_read["mem_read"])  # A read miss must fetch the block from lower level. 

        self.assertEqual(cache.write_backs, 0)  # No dirty eviction occurred, so no write-backs should be counted. 
        self.assertEqual(cache.memory_reads, 1)  # Exactly one lower-level read should occur (from the read miss). 
        self.assertEqual(cache.memory_writes, 1)  # Exactly one lower-level write should occur (from the bypass write). 


if __name__ == "__main__":  # Allow running tests via `python3 test_cache_simulator.py` as a convenience. 
    unittest.main()  # Execute unittest's CLI test runner. 
