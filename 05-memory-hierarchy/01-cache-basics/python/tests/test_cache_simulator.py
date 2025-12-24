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


if __name__ == "__main__":  # Allow running tests via `python3 test_cache_simulator.py` as a convenience. 
    unittest.main()  # Execute unittest's CLI test runner. 
