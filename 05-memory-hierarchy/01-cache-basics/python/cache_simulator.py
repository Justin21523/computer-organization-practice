#!/usr/bin/env python3
"""
Set-Associative Cache Simulator (Direct-Mapped = 1-way Set-Associative)

This script models a cache and helps you learn how:
- A memory address is split into Tag / Index(Set) / Offset fields.
- Cache Hit / Miss decisions are made.
- Replacement policies (LRU / FIFO) affect conflict behavior.

Usage:
    python3 cache_simulator.py

Import as a module:
    from cache_simulator import SetAssociativeCache, DirectMappedCache
"""

from __future__ import annotations  # Allow forward references in type hints (Python 3.7+). 

import argparse  # Parse optional CLI arguments for running specific demos. 
from dataclasses import dataclass  # Use dataclasses for readable cache-line state containers. 
from typing import Any, Dict, List, Optional, Tuple  # Use typing for clearer educational APIs. 


def is_power_of_two(value: int) -> bool:  # Provide a tiny helper for cache-geometry validation.
    """Return True if value is a positive power of two, else False."""  # Keep validation logic reusable.
    return value > 0 and (value & (value - 1)) == 0  # Use a standard bit trick to test powers of two.


@dataclass  # Use @dataclass to avoid boilerplate when storing per-line metadata. 
class CacheLine:  # Represent a single cache line (a specific "way" inside one cache set). 
    valid: bool = False  # Track whether the line currently holds a meaningful tag (Valid bit). 
    tag: Optional[int] = None  # Store the tag currently resident in the line (None when invalid). 
    inserted_at: int = 0  # Store the logical time when the line was last filled (for FIFO). 
    last_used: int = 0  # Store the logical time when the line was last accessed (for LRU). 


class SetAssociativeCache:  # Implement a configurable N-way set-associative cache simulator.
    """
    A teaching-oriented cache simulator supporting:
    - N-way set associativity (Direct-Mapped is associativity=1).
    - Replacement policies: LRU (least recently used) and FIFO (first-in first-out).
    """

    def __init__(  # Initialize cache geometry, address breakdown, and replacement policy.
        self,  # Keep instance reference explicit for educational clarity.
        cache_size: int,  # Total cache capacity in bytes (data store only, not metadata overhead).
        block_size: int,  # Cache block size in bytes (a.k.a. cache line size in many texts).
        associativity: int = 1,  # Number of ways per set (1=direct-mapped, lines=fully associative).
        replacement_policy: str = "lru",  # Replacement policy used when a set is full (lru|fifo).
        address_bits: int = 32,  # Address width used for Tag/Index/Offset bit calculations.
    ) -> None:  # Return None because __init__ constructs object state.
        self.cache_size = cache_size  # Store configuration for printing and for later calculations.
        self.block_size = block_size  # Store configuration for printing and for later calculations.
        self.associativity = associativity  # Store configuration so we can derive number of sets.
        self.address_bits = address_bits  # Store configuration used to compute tag bit width.

        normalized_policy = replacement_policy.strip().lower()  # Normalize user input for robustness.
        if normalized_policy not in {"lru", "fifo"}:  # Validate supported replacement policies early.
            raise ValueError("replacement_policy must be 'lru' or 'fifo'")  # Fail fast on bad input.
        self.replacement_policy = normalized_policy  # Save normalized policy for consistent comparisons.

        if cache_size <= 0:  # Reject non-positive cache sizes because geometry would be meaningless.
            raise ValueError("cache_size must be a positive integer")  # Provide clear configuration errors.
        if block_size <= 0:  # Reject non-positive block sizes because offset calculation would break.
            raise ValueError("block_size must be a positive integer")  # Provide clear configuration errors.
        if associativity <= 0:  # Reject non-positive associativity because sets/ways must be >= 1.
            raise ValueError("associativity must be a positive integer")  # Provide clear configuration errors.
        if address_bits <= 0:  # Reject non-positive address widths to keep bit math consistent.
            raise ValueError("address_bits must be a positive integer")  # Provide clear configuration errors.

        if cache_size % block_size != 0:  # Ensure cache holds an integer number of blocks/lines.
            raise ValueError("cache_size must be divisible by block_size")  # Keep line count integral.
        if not is_power_of_two(block_size):  # Enforce power-of-two blocks for standard bit-field splits.
            raise ValueError("block_size must be a power of two")  # Keep Offset bits an integer.

        self.total_lines = cache_size // block_size  # Compute total number of cache lines in the cache.
        if associativity > self.total_lines:  # Prevent configurations with more ways than total lines.
            raise ValueError("associativity cannot exceed total number of cache lines")  # Keep geometry valid.
        if self.total_lines % associativity != 0:  # Ensure sets count is an integer (lines = sets * ways).
            raise ValueError("total_lines must be divisible by associativity")  # Keep set count integral.

        self.num_sets = self.total_lines // associativity  # Derive number of sets from lines and ways.
        if not is_power_of_two(self.num_sets):  # Enforce power-of-two sets for clean Index bit extraction.
            raise ValueError("number of sets must be a power of two")  # Avoid modulo-based indexing here.

        self.offset_bits = block_size.bit_length() - 1  # Compute log2(block_size) safely for powers of two.
        self.index_bits = self.num_sets.bit_length() - 1  # Compute log2(num_sets) safely for powers of two.
        self.tag_bits = address_bits - self.index_bits - self.offset_bits  # Compute remaining tag width.
        if self.tag_bits <= 0:  # Ensure Tag field has a meaningful positive width.
            raise ValueError("address_bits too small for given cache geometry")  # Guard against nonsense configs.

        self.sets: List[List[CacheLine]] = [  # Build a 2D structure: sets[set_index][way_index].
            [CacheLine() for _unused_way in range(self.associativity)]  # Allocate each way as an empty CacheLine.
            for _unused_set in range(self.num_sets)  # Allocate each set as a list of ways.
        ]

        self.hits = 0  # Count cache hits across all accesses.
        self.misses = 0  # Count cache misses across all accesses.
        self.access_history: List[Dict[str, Any]] = []  # Record each access for educational printing.
        self._time = 0  # Maintain a monotonically increasing logical clock for LRU/FIFO metadata.

    def _extract_fields(self, address: int) -> Tuple[int, int, int]:  # Convert a raw address into fields.
        """
        Extract (tag, set_index, offset) from a byte address.

        Address layout (conceptually):
            |<--------- Tag --------->|<-- Set Index -->|<-- Offset -->|
        """
        if address < 0:  # Reject negative addresses because bit extraction would be confusing.
            raise ValueError("address must be a non-negative integer")  # Keep model aligned with hardware reality.

        offset_mask = (1 << self.offset_bits) - 1  # Build a mask selecting the lowest offset_bits bits.
        offset = address & offset_mask  # Extract Offset as the lowest bits of the address.

        if self.index_bits == 0:  # Handle fully-associative case (only one set) without shifting/masking.
            set_index = 0  # Force set index to 0 because there is only one set.
        else:  # Use shifting and masking for standard power-of-two set indexing.
            set_index_mask = (1 << self.index_bits) - 1  # Build a mask selecting the Index bits region.
            set_index = (address >> self.offset_bits) & set_index_mask  # Extract Set Index above the offset.

        tag = address >> (self.offset_bits + self.index_bits)  # Extract Tag from the remaining high bits.
        return tag, set_index, offset  # Return a 3-tuple matching the docstring order.

    def _find_hit_way(self, set_index: int, tag: int) -> Optional[int]:  # Search a set for a matching tag.
        cache_set = self.sets[set_index]  # Fetch the set (list of ways) we want to search.
        for way_index, cache_line in enumerate(cache_set):  # Scan each way to see if it holds the tag.
            if cache_line.valid and cache_line.tag == tag:  # A hit requires Valid==1 and Tag match.
                return way_index  # Return the way index where the match was found.
        return None  # Return None if no way in this set contains the requested tag.

    def _select_victim_way(self, set_index: int) -> int:  # Choose which way to fill/evict on a miss.
        cache_set = self.sets[set_index]  # Fetch the set (list of ways) where replacement will occur.

        for way_index, cache_line in enumerate(cache_set):  # First, prefer any invalid line (cold/empty way).
            if not cache_line.valid:  # An invalid line can be used without eviction (no replacement needed).
                return way_index  # Use the first empty way to keep behavior deterministic for learning.

        victim_way_index = 0  # Default victim selection starting point (will be refined by policy comparison).
        if self.replacement_policy == "fifo":  # FIFO evicts the line that has been in the set the longest.
            victim_metric = cache_set[0].inserted_at  # Use "inserted_at" as FIFO's age metric (smaller=older).
            for candidate_way_index, candidate_line in enumerate(cache_set):  # Compare each way to find oldest.
                if candidate_line.inserted_at < victim_metric:  # Select the smallest inserted_at (oldest resident).
                    victim_metric = candidate_line.inserted_at  # Update best metric so far with older timestamp.
                    victim_way_index = candidate_way_index  # Update victim choice to the older candidate way.
        else:  # LRU evicts the line that was used least recently (oldest last_used timestamp).
            victim_metric = cache_set[0].last_used  # Use "last_used" as LRU's recency metric (smaller=older).
            for candidate_way_index, candidate_line in enumerate(cache_set):  # Compare each way to find LRU.
                if candidate_line.last_used < victim_metric:  # Select the smallest last_used (least recently used).
                    victim_metric = candidate_line.last_used  # Update best metric so far with older usage time.
                    victim_way_index = candidate_way_index  # Update victim choice to the older candidate way.

        return victim_way_index  # Return the selected way index to be filled (evicting if necessary).

    def access(self, address: int) -> bool:  # Perform one cache access and return hit(True)/miss(False).
        self._time += 1  # Increment logical time so we can timestamp FIFO/LRU metadata consistently.

        tag, set_index, offset = self._extract_fields(address)  # Break the address into fields.
        hit_way_index = self._find_hit_way(set_index, tag)  # Check whether any way in the set contains the tag.

        evicted_tag: Optional[int] = None  # Track what tag was evicted (if any) for access-history printing.
        if hit_way_index is not None:  # Handle cache hit path (tag found in one of the ways).
            self.hits += 1  # Update hit counter for hit-rate calculation.
            cache_line = self.sets[set_index][hit_way_index]  # Select the matching cache line in the set.
            cache_line.last_used = self._time  # Update recency for LRU (FIFO does not care, but harmless).
            is_hit = True  # Record access result for both return value and history bookkeeping.
            used_way_index = hit_way_index  # Record which way serviced the hit for history printing.
        else:  # Handle cache miss path (tag not found in the set).
            self.misses += 1  # Update miss counter for hit-rate calculation.
            victim_way_index = self._select_victim_way(set_index)  # Choose a way to fill (or evict+fill).
            cache_line = self.sets[set_index][victim_way_index]  # Select the victim cache line object to modify.
            evicted_tag = cache_line.tag if cache_line.valid else None  # Record evicted tag only if line was valid.
            cache_line.valid = True  # Mark line valid because we are "loading" a new block into this way.
            cache_line.tag = tag  # Install the new tag into the selected way.
            cache_line.inserted_at = self._time  # Timestamp fill time for FIFO (defines arrival order).
            cache_line.last_used = self._time  # Timestamp use time for LRU (defines recency order).
            is_hit = False  # Record miss result for both return value and history bookkeeping.
            used_way_index = victim_way_index  # Record which way was filled for history printing.

        self.access_history.append(  # Append a structured record so demos can print a nice trace table.
            {
                "address": address,  # Store the raw byte address being accessed.
                "tag": tag,  # Store extracted tag field for teaching and debugging.
                "set_index": set_index,  # Store extracted set index for teaching and debugging.
                "offset": offset,  # Store extracted block offset for completeness (not used for hit/miss here).
                "way": used_way_index,  # Store the way used (hit way or victim way) for transparency.
                "hit": is_hit,  # Store whether this access was a hit (True) or miss (False).
                "evicted_tag": evicted_tag,  # Store evicted tag (None if no eviction occurred).
            }
        )

        return is_hit  # Return the hit/miss outcome so callers can compute their own stats if desired.

    def get_hit_rate(self) -> float:  # Compute hit rate as hits / (hits + misses).
        total_accesses = self.hits + self.misses  # Compute denominator for hit-rate calculation.
        return 0.0 if total_accesses == 0 else self.hits / total_accesses  # Avoid division by zero early.

    def reset(self) -> None:  # Clear cache contents and statistics to allow repeatable experiments.
        for cache_set in self.sets:  # Walk through each set to reset per-line state.
            for cache_line in cache_set:  # Walk through each way (cache line) to reset.
                cache_line.valid = False  # Clear Valid bit so the line is considered empty.
                cache_line.tag = None  # Clear stored tag because the line no longer holds a block.
                cache_line.inserted_at = 0  # Reset FIFO timestamp to a neutral default.
                cache_line.last_used = 0  # Reset LRU timestamp to a neutral default.
        self.hits = 0  # Reset hit counter so the next experiment starts from zero.
        self.misses = 0  # Reset miss counter so the next experiment starts from zero.
        self.access_history = []  # Reset history so printed traces reflect only the new run.
        self._time = 0  # Reset logical time to keep timestamps small and deterministic across runs.

    def print_config(self) -> None:  # Print configuration so learners can confirm Tag/Index/Offset math.
        print("=" * 60)  # Print a visual separator for readability in terminal output.
        print("快取配置 (Cache Configuration)")  # Print a bilingual header for the configuration section.
        print("=" * 60)  # Print another separator line to frame the section.
        print(f"快取大小 (Cache Size):         {self.cache_size} Bytes")  # Show configured cache capacity.
        print(f"區塊大小 (Block Size):         {self.block_size} Bytes")  # Show configured cache block size.
        print(f"總 Cache Lines:               {self.total_lines}")  # Show derived total number of lines.
        print(f"相連度 (Associativity / Ways): {self.associativity}-way")  # Show associativity in standard form.
        print(f"Set 數量 (Number of Sets):     {self.num_sets}")  # Show derived number of sets.
        print(f"替換策略 (Replacement):        {self.replacement_policy.upper()}")  # Show replacement policy used.
        print(f"位址寬度 (Address Width):      {self.address_bits} bits")  # Show the assumed address width.
        print("-" * 60)  # Print a divider before bit-field sizes.
        print(f"Tag 位元數 (Tag bits):         {self.tag_bits}")  # Show derived tag bit width.
        print(f"Index 位元數 (Index bits):     {self.index_bits}")  # Show derived index bit width.
        print(f"Offset 位元數 (Offset bits):   {self.offset_bits}")  # Show derived offset bit width.
        print("=" * 60)  # Close the section with a separator.

    def print_access_history(self, max_entries: Optional[int] = None) -> None:  # Print a trace table of accesses.
        print("\n存取歷史 (Access History)")  # Print a bilingual header for the access trace section.
        print("-" * 90)  # Print a wide divider because the table has many columns.
        print(  # Print the header row describing each field in the trace table.
            f"{'Address':>10} | {'Tag':>8} | {'Set':>6} | {'Off':>4} | {'Way':>3} | {'Result':>6} | {'Evicted':>8}"
        )
        print("-" * 90)  # Print another divider to separate header from data rows.

        entries = self.access_history  # Start with the full history list by default.
        if max_entries is not None:  # Allow demos to limit output volume for readability.
            entries = entries[: max_entries]  # Slice the history to the requested number of entries.

        for entry in entries:  # Print each recorded access in a consistent column format.
            result_text = "Hit" if entry["hit"] else "Miss"  # Convert boolean into a human-friendly label.
            evicted_text = "-" if entry["evicted_tag"] is None else str(entry["evicted_tag"])  # Show evicted tag.
            print(  # Print one formatted table row for this access.
                f"{entry['address']:>10} | {entry['tag']:>8} | {entry['set_index']:>6} | "
                f"{entry['offset']:>4} | {entry['way']:>3} | {result_text:>6} | {evicted_text:>8}"
            )

        print("-" * 90)  # Close the table with a divider.
        print(f"總存取次數 (Total): {len(self.access_history)}")  # Print total number of accesses recorded.
        print(f"Hit: {self.hits}, Miss: {self.misses}")  # Print aggregate hit/miss counts.
        print(f"命中率 (Hit Rate): {self.get_hit_rate():.2%}")  # Print computed hit rate as a percentage.

    def print_cache_state(self) -> None:  # Print current contents of all sets and ways.
        print("\n目前快取狀態 (Current Cache State)")  # Print a bilingual header for cache contents view.
        print("-" * 80)  # Print a divider sized for the table we are about to print.
        print(f"{'Set':>4} | {'Way':>3} | {'Valid':>5} | {'Tag':>10} | {'In':>8} | {'Used':>8}")  # Print header.
        print("-" * 80)  # Print another divider to separate header from data rows.

        for set_index, cache_set in enumerate(self.sets):  # Iterate over each set to print its ways.
            for way_index, cache_line in enumerate(cache_set):  # Iterate over each way inside the set.
                valid_text = "Yes" if cache_line.valid else "No"  # Convert valid flag into readable text.
                tag_text = "-" if cache_line.tag is None else str(cache_line.tag)  # Show tag or '-' when empty.
                print(  # Print one row for each (set, way) pair so learners can see the full mapping.
                    f"{set_index:>4} | {way_index:>3} | {valid_text:>5} | {tag_text:>10} | "
                    f"{cache_line.inserted_at:>8} | {cache_line.last_used:>8}"
                )

        print("-" * 80)  # Close the table with a divider.


class DirectMappedCache(SetAssociativeCache):  # Keep backwards compatibility: DirectMappedCache = 1-way.
    """A convenience wrapper where associativity is fixed to 1 (direct-mapped)."""  # Preserve old import path.

    def __init__(self, cache_size: int, block_size: int, address_bits: int = 32) -> None:  # Mirror old signature.
        super().__init__(  # Delegate to the generalized SetAssociativeCache constructor.
            cache_size=cache_size,  # Pass through cache capacity.
            block_size=block_size,  # Pass through block size.
            associativity=1,  # Force 1-way associativity to model direct-mapped behavior.
            replacement_policy="lru",  # Policy is irrelevant for 1-way, but keep a deterministic value.
            address_bits=address_bits,  # Pass through address width for Tag/Index/Offset calculations.
        )


def demo_basic() -> None:  # Demonstrate basic operation of an N-way set-associative cache.
    print("\n" + "=" * 70)  # Print a divider so the demo output is visually separated.
    print("示範 1：基本快取運作（N-way Set-Associative）")  # Print demo title in Traditional Chinese.
    print("Demo 1: Basic Cache Operation (N-way Set-Associative)")  # Print English subtitle for clarity.
    print("=" * 70)  # Close the header block with another divider.

    cache = SetAssociativeCache(  # Create a small cache so we can easily track sets/ways by hand.
        cache_size=256,  # Use 256 bytes total cache size for compact demonstration tables.
        block_size=64,  # Use 64-byte blocks (typical cache line size on many systems).
        associativity=2,  # Use 2-way associativity to demonstrate reduced conflicts vs direct-mapped.
        replacement_policy="lru",  # Use LRU because it is common and easy to reason about.
        address_bits=16,  # Use a small address width to make Tag/Index/Offset sizes easy to inspect.
    )
    cache.print_config()  # Print derived Tag/Index/Offset geometry so learners can verify calculations.

    addresses = [0, 64, 128, 0, 64, 192, 0, 256, 0]  # Use an access sequence with repetition and conflicts.
    print("\n開始存取序列 (Access sequence begins)...")  # Announce start so the trace is easier to follow.
    for address in addresses:  # Iterate through the address sequence in order.
        cache.access(address)  # Perform each access and update cache state/history internally.

    cache.print_access_history()  # Print the full trace table so learners can see hits, misses, and evictions.
    cache.print_cache_state()  # Print the final cache contents so learners can confirm where tags ended up.


def demo_conflict_miss() -> None:  # Demonstrate conflict misses and how associativity reduces them.
    print("\n" + "=" * 70)  # Print a divider so the demo output is visually separated.
    print("示範 2：Conflict Miss 與相連度的影響")  # Print demo title in Traditional Chinese.
    print("Demo 2: Conflict Miss vs Associativity")  # Print English subtitle for clarity.
    print("=" * 70)  # Close the header block with another divider.

    addresses = [0, 256, 0, 256, 0, 256]  # Choose two addresses mapping to the same set for this geometry.
    print("存取序列：0, 256, 0, 256, 0, 256")  # Print the exact access sequence to keep the demo reproducible.
    print("重點：兩個位址的 Set Index 相同，但 Tag 不同 → 會互相取代")  # Explain conflict miss at a high level.

    direct_mapped = SetAssociativeCache(  # Create a direct-mapped cache (associativity=1) for baseline behavior.
        cache_size=256,  # Keep cache size identical so only associativity changes.
        block_size=64,  # Keep block size identical so mapping differences are easy to reason about.
        associativity=1,  # 1-way means direct-mapped: only one line per set.
        replacement_policy="lru",  # Policy does not matter for 1-way, but we keep it explicit.
        address_bits=16,  # Use same address width as other demos for consistency.
    )
    for address in addresses:  # Run the same sequence against the direct-mapped cache.
        direct_mapped.access(address)  # Record the resulting hit/miss behavior and evictions.
    print("\n[Direct-Mapped (1-way)]")  # Label this output block to compare against 2-way later.
    direct_mapped.print_access_history()  # Print the trace to show frequent misses due to conflicts.
    print(f"命中率: {direct_mapped.get_hit_rate():.2%}")  # Print hit rate so the improvement is quantitative.

    two_way = SetAssociativeCache(  # Create a 2-way set-associative cache to show reduced conflict misses.
        cache_size=256,  # Keep cache size identical so only associativity changes.
        block_size=64,  # Keep block size identical so mapping differences are easy to reason about.
        associativity=2,  # 2-way means each set can hold two competing tags simultaneously.
        replacement_policy="lru",  # Use LRU for deterministic, common behavior.
        address_bits=16,  # Use same address width as other demos for consistency.
    )
    for address in addresses:  # Run the same sequence against the 2-way cache.
        two_way.access(address)  # Record the resulting hit/miss behavior and evictions.
    print("\n[2-way Set-Associative]")  # Label this output block to compare against direct-mapped.
    two_way.print_access_history()  # Print the trace to show hits after the first two compulsory misses.
    print(f"命中率: {two_way.get_hit_rate():.2%}")  # Print hit rate so the improvement is quantitative.

    print("\n觀察：2-way 讓同一個 Set 可以同時容納兩個 Tag，因此衝突未命中大幅下降")  # Summarize learning point.


def demo_sequential_access() -> None:  # Demonstrate spatial locality with sequential vs strided access.
    print("\n" + "=" * 70)  # Print a divider so the demo output is visually separated.
    print("示範 3：循序存取 vs 跳躍存取（空間局部性）")  # Print demo title in Traditional Chinese.
    print("Demo 3: Sequential vs Strided Access (Spatial Locality)")  # Print English subtitle for clarity.
    print("=" * 70)  # Close the header block with another divider.

    cache = SetAssociativeCache(  # Use a small cache to keep output readable.
        cache_size=256,  # Keep cache small so derived bit fields are easy to verify.
        block_size=64,  # Use 64-byte blocks to match the explanation in the README.
        associativity=1,  # Use direct-mapped here because locality concepts apply regardless of policy.
        replacement_policy="lru",  # Keep policy explicit even though 1-way makes it irrelevant.
        address_bits=16,  # Use a small address width for easy Tag/Index/Offset inspection.
    )

    print("\n循序存取 (Sequential): 存取位址 0..63（都在同一個 Block）")  # Describe sequential access pattern.
    cache.reset()  # Reset cache so the experiment starts from a cold cache.
    for address in range(64):  # Access consecutive bytes that all live within the same 64-byte block.
        cache.access(address)  # Only the first access should miss; subsequent accesses should hit.
    print(f"命中率: {cache.get_hit_rate():.2%}")  # Print hit rate to quantify spatial locality benefit.

    print("\n跳躍存取 (Stride=64): 存取 0, 64, 128, 192, 0, 64, 128, 192")  # Describe strided access pattern.
    cache.reset()  # Reset cache so the experiment starts from a cold cache again.
    strided_addresses = [0, 64, 128, 192, 0, 64, 128, 192]  # Use one block per access to reduce locality.
    for address in strided_addresses:  # Iterate over the strided address sequence.
        cache.access(address)  # Expect more misses because each access touches a different block initially.
    print(f"命中率: {cache.get_hit_rate():.2%}")  # Print hit rate to compare against sequential access.


def demo_replacement_policies() -> None:  # Demonstrate the behavioral difference between FIFO and LRU.
    print("\n" + "=" * 70)  # Print a divider so the demo output is visually separated.
    print("示範 4：LRU vs FIFO（替換策略差異）")  # Print demo title in Traditional Chinese.
    print("Demo 4: LRU vs FIFO (Replacement Policy Difference)")  # Print English subtitle for clarity.
    print("=" * 70)  # Close the header block with another divider.

    addresses = [0, 256, 0, 512, 0]  # A,B,A,C,A pattern where LRU and FIFO behave differently in 2-way.
    print("存取序列：A, B, A, C, A（其中 A=0, B=256, C=512，皆映射到同一個 Set）")  # Explain the pattern.
    print("預期：FIFO 可能把「最早進來的 A」換掉；LRU 會把「最久沒用的 B」換掉")  # State the key difference.

    fifo_cache = SetAssociativeCache(  # Create a 2-way cache using FIFO policy.
        cache_size=256,  # Keep cache size small and consistent with other demos.
        block_size=64,  # Keep block size consistent with other demos.
        associativity=2,  # Use 2-way to create a real replacement choice within a set.
        replacement_policy="fifo",  # Use FIFO to demonstrate "arrival-order" eviction.
        address_bits=16,  # Use a small address width for easier inspection.
    )
    for address in addresses:  # Run the address pattern on FIFO cache.
        fifo_cache.access(address)  # Record FIFO's hit/miss behavior and which tag gets evicted.
    print("\n[FIFO]")  # Label this output block to compare against LRU later.
    fifo_cache.print_access_history()  # Print trace to observe FIFO eviction choice and its consequence.
    print(f"命中率: {fifo_cache.get_hit_rate():.2%}")  # Print hit rate to quantify FIFO outcome.

    lru_cache = SetAssociativeCache(  # Create a 2-way cache using LRU policy.
        cache_size=256,  # Keep cache size identical so only policy changes.
        block_size=64,  # Keep block size identical so mapping stays the same.
        associativity=2,  # Keep associativity identical so both policies face the same decisions.
        replacement_policy="lru",  # Use LRU to demonstrate "recency-based" eviction.
        address_bits=16,  # Use a small address width for easier inspection.
    )
    for address in addresses:  # Run the address pattern on LRU cache.
        lru_cache.access(address)  # Record LRU's hit/miss behavior and which tag gets evicted.
    print("\n[LRU]")  # Label this output block to compare against FIFO.
    lru_cache.print_access_history()  # Print trace to observe LRU eviction choice and its consequence.
    print(f"命中率: {lru_cache.get_hit_rate():.2%}")  # Print hit rate to quantify LRU outcome.

    print("\n觀察：在 A,B,A,C,A 這種模式下，LRU 通常能保留『剛用過的 A』，因此最後一次 A 更容易 Hit")  # Summarize.


def build_arg_parser() -> argparse.ArgumentParser:  # Provide a small CLI to run selected demos if desired.
    parser = argparse.ArgumentParser(  # Build an argparse parser for selecting which demo to run.
        description="Set-Associative Cache Simulator demos (includes Direct-Mapped as 1-way).",  # CLI help text.
    )
    parser.add_argument(  # Add an option to select which demo(s) to run.
        "--demo",  # Use a clear flag name that communicates intent.
        choices=["all", "basic", "conflict", "sequential", "policy"],  # Restrict to known demo keys.
        default="all",  # Preserve previous behavior by running everything by default.
        help="Which demo to run (default: all).",  # Provide helpful CLI description for learners.
    )
    return parser  # Return the configured parser so main() can parse argv.


def main() -> None:  # Entry point that runs demos in a deterministic order.
    parser = build_arg_parser()  # Build the CLI parser so we can parse optional arguments.
    args = parser.parse_args()  # Parse command-line args so users can select a specific demo.

    print("=" * 70)  # Print a divider for the program banner.
    print("快取模擬器 (Set-Associative Cache Simulator)")  # Print banner title in Traditional Chinese.
    print("=" * 70)  # Close the banner with another divider.
    print("本程式示範 N-way Set-Associative Cache（包含 Direct-Mapped 作為 1-way 特例）。")  # Provide short intro.
    print("你可以觀察 Hit/Miss、Set/Way、以及 LRU/FIFO 替換行為的差異。")  # Explain what to look for.

    if args.demo in {"all", "basic"}:  # Decide whether to run the basic demo based on CLI selection.
        demo_basic()  # Run demo 1: basic cache operation with 2-way associativity.
    if args.demo in {"all", "conflict"}:  # Decide whether to run the conflict demo based on CLI selection.
        demo_conflict_miss()  # Run demo 2: conflict misses vs associativity.
    if args.demo in {"all", "sequential"}:  # Decide whether to run the locality demo based on CLI selection.
        demo_sequential_access()  # Run demo 3: sequential vs strided access.
    if args.demo in {"all", "policy"}:  # Decide whether to run the policy demo based on CLI selection.
        demo_replacement_policies()  # Run demo 4: LRU vs FIFO behavior.

    print("\n" + "=" * 70)  # Print a divider to visually separate the ending from demo outputs.
    print("實驗完成！")  # Print a completion message to indicate the script finished successfully.
    print("=" * 70)  # Close the ending banner with another divider.
    print("建議練習：改變 cache_size/block_size/associativity，並自己設計存取序列來預測 Hit/Miss。")  # Suggest next steps.


if __name__ == "__main__":  # Ensure the demos run only when executed as a script, not on import.
    main()  # Run the main entry point.
