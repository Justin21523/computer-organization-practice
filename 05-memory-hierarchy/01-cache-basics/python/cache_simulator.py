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


def normalize_whitespace_and_commas(text: str) -> str:  # Normalize common separators for address lists.
    """Return text where commas are treated like spaces for easy splitting."""  # Keep parsing predictable.
    return text.replace(",", " ")  # Replace commas because users often type CSV-like address sequences.


def parse_int_auto_base(token: str) -> int:  # Parse integer tokens that may be decimal or hex (0x...).
    """
    Parse an integer token using Python's automatic base detection.

    Examples:
    - "64"   -> 64
    - "0x40" -> 64
    """
    stripped = token.strip()  # Remove surrounding whitespace so int() receives a clean token.
    if stripped == "":  # Reject empty tokens early to avoid confusing ValueError messages.
        raise ValueError("empty address token")  # Provide a clear error message for malformed input.
    value = int(stripped, 0)  # Use base=0 so "0x.." works while plain numbers stay decimal.
    if value < 0:  # Reject negative values because addresses are non-negative in this model.
        raise ValueError("address must be non-negative")  # Keep semantics aligned with hardware reality.
    return value  # Return parsed integer value to the caller.

@dataclass  # Use a dataclass to represent one access event (read/write + address) for CLI/file inputs. 
class AccessEvent:  # Store a single access operation so the simulator can later support writes. 
    is_write: bool  # True for write operations, False for read operations. 
    address: int  # Byte address of the access (non-negative integer). 


def parse_access_event_token(token: str) -> AccessEvent:  # Parse one token into an AccessEvent.
    """
    Parse a single access token.

    Supported formats:
    - "123"     -> read address 123
    - "0x40"    -> read address 64
    - "r:123"   -> read address 123
    - "w:0x40"  -> write address 64
    """
    stripped = token.strip()  # Remove surrounding whitespace so the parser can reason about the raw token.
    if stripped == "":  # Reject empty tokens early to avoid ambiguous parsing behavior.
        raise ValueError("empty access token")  # Provide a clear error message for malformed input.

    operation_text = "r"  # Default to read when the token has no explicit prefix.
    address_text = stripped  # Default address text is the full token (overridden when prefix is present).
    if ":" in stripped:  # Support an explicit "r:" / "w:" prefix for read/write specification.
        operation_text, address_text = stripped.split(":", 1)  # Split once so we only parse the first prefix.

    operation_normalized = operation_text.strip().lower()  # Normalize operation text for case-insensitive matching.
    if operation_normalized in {"r", "read"}:  # Accept "r" or "read" as a read operation.
        is_write = False  # Mark this AccessEvent as a read.
    elif operation_normalized in {"w", "write"}:  # Accept "w" or "write" as a write operation.
        is_write = True  # Mark this AccessEvent as a write.
    else:  # Reject unknown operation prefixes so users notice mistakes early.
        raise ValueError("access token prefix must be r: or w: (or read:/write:)")  # Explain allowed prefixes.

    address_value = parse_int_auto_base(address_text)  # Parse the address part (supports decimal and 0x hex).
    return AccessEvent(is_write=is_write, address=address_value)  # Return a structured access event to the caller.


def parse_accesses_from_tokens(tokens: List[str]) -> List[AccessEvent]:  # Convert CLI tokens into access events.
    """
    Parse a list of CLI tokens into a list of AccessEvent objects.

    This supports both:
    - `--addresses 0 64 128`
    - `--addresses 0,64,128` (single token with commas)
    - `--addresses w:0 r:64 w:0x80` (explicit read/write)
    """
    accesses: List[AccessEvent] = []  # Accumulate parsed access events in order so simulation is deterministic.
    for token in tokens:  # Iterate through each raw CLI token passed by argparse.
        normalized = normalize_whitespace_and_commas(token)  # Treat commas as spaces to support CSV-like input.
        for part in normalized.split():  # Split on whitespace after normalization to extract atomic values.
            accesses.append(parse_access_event_token(part))  # Parse each token into a structured access event.
    if not accesses:  # Reject empty access lists because simulation would have no meaningful output.
        raise ValueError("no addresses provided")  # Keep CLI error message short and user-facing.
    return accesses  # Return parsed access list to caller.

def parse_accesses_from_file(path: str) -> List[AccessEvent]:  # Load and parse an access list from a text file.
    """
    Parse access events from a file.

    File format:
    - One token per line OR comma-separated / whitespace-separated tokens per line.
    - Supports decimal ("64") and hex ("0x40").
    - Supports optional read/write prefixes: "r:64", "w:0x40".
    - Lines starting with '#' are treated as comments.
    """
    accesses: List[AccessEvent] = []  # Accumulate parsed access events across all lines in the file.
    with open(path, "r", encoding="utf-8") as handle:  # Open file in text mode for simple parsing.
        for line in handle:  # Iterate line-by-line to keep memory usage small and behavior predictable.
            stripped = line.strip()  # Remove newline and surrounding whitespace from each line.
            if stripped == "":  # Skip empty lines so files can be formatted with spacing.
                continue  # Continue to next line because there is nothing to parse here.
            if stripped.startswith("#"):  # Allow comment lines to document input sequences.
                continue  # Continue to next line because comments are not addresses.
            normalized = normalize_whitespace_and_commas(stripped)  # Support comma-separated lists per line.
            for part in normalized.split():  # Split the line into tokens using whitespace as delimiter.
                accesses.append(parse_access_event_token(part))  # Parse each token into a structured access event.
    if not accesses:  # Reject empty files (or comment-only files) as invalid input sequences.
        raise ValueError("address file contained no addresses")  # Provide a clear error message to users.
    return accesses  # Return the parsed access events to the caller.


def parse_addresses_from_tokens(tokens: List[str]) -> List[int]:  # Backwards-compatible helper for read-only inputs.
    """Parse tokens as read-only addresses (legacy helper)."""  # Keep old name available for older materials.
    return [event.address for event in parse_accesses_from_tokens(tokens)]  # Discard op info (assume reads).


def parse_addresses_from_file(path: str) -> List[int]:  # Backwards-compatible helper for read-only inputs.
    """Parse a file as read-only addresses (legacy helper)."""  # Keep old name available for older materials.
    return [event.address for event in parse_accesses_from_file(path)]  # Discard op info (assume reads).


def reconstruct_block_base_address(  # Reconstruct a block-aligned base address from tag/index fields.
    tag: int,  # Tag value of the cache line being referenced.
    set_index: int,  # Set index value of the cache line being referenced.
    offset_bits: int,  # Number of offset bits (log2(block_size)).
    index_bits: int,  # Number of index bits (log2(num_sets)).
) -> int:  # Return a block-aligned byte address representing the start of that cached block.
    """
    Reconstruct a block base address from (tag, set_index) for a given cache geometry.

    This is useful when a cache evicts a line and we want to model a write-back to the next level.
    """
    block_number = (tag << index_bits) | set_index  # Combine tag and index into a single block number.
    return block_number << offset_bits  # Convert block number into byte address by shifting by offset bits.


@dataclass  # Use @dataclass to avoid boilerplate when storing per-line metadata. 
class CacheLine:  # Represent a single cache line (a specific "way" inside one cache set). 
    valid: bool = False  # Track whether the line currently holds a meaningful tag (Valid bit). 
    tag: Optional[int] = None  # Store the tag currently resident in the line (None when invalid). 
    inserted_at: int = 0  # Store the logical time when the line was last filled (for FIFO). 
    last_used: int = 0  # Store the logical time when the line was last accessed (for LRU). 
    dirty: bool = False  # Track whether the line has been modified (needed for write-back policy). 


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
        write_policy: str = "write-back",  # Write policy: write-through or write-back.
        write_allocate_policy: str = "write-allocate",  # Write-miss allocation: write-allocate or no-write-allocate.
        record_history: bool = True,  # Whether to store per-access history entries (needed for trace printing).
    ) -> None:  # Return None because __init__ constructs object state.
        self.cache_size = cache_size  # Store configuration for printing and for later calculations.
        self.block_size = block_size  # Store configuration for printing and for later calculations.
        self.associativity = associativity  # Store configuration so we can derive number of sets.
        self.address_bits = address_bits  # Store configuration used to compute tag bit width.
        self.record_history = bool(record_history)  # Store whether to keep all per-access history entries in memory.

        normalized_policy = replacement_policy.strip().lower()  # Normalize user input for robustness.
        if normalized_policy not in {"lru", "fifo"}:  # Validate supported replacement policies early.
            raise ValueError("replacement_policy must be 'lru' or 'fifo'")  # Fail fast on bad input.
        self.replacement_policy = normalized_policy  # Save normalized policy for consistent comparisons.

        write_policy_raw = write_policy.strip().lower().replace("_", "-")  # Normalize write-policy text for matching.
        if write_policy_raw in {"write-through", "writethrough", "wt"}:  # Accept common spellings for write-through.
            normalized_write_policy = "write-through"  # Store a canonical internal value for comparisons.
        elif write_policy_raw in {"write-back", "writeback", "wb"}:  # Accept common spellings for write-back.
            normalized_write_policy = "write-back"  # Store a canonical internal value for comparisons.
        else:  # Reject unknown write policies early so users can correct typos quickly.
            raise ValueError("write_policy must be 'write-through' or 'write-back'")  # Explain allowed values.
        self.write_policy = normalized_write_policy  # Save normalized write policy for access-path logic.

        allocate_raw = write_allocate_policy.strip().lower().replace("_", "-")  # Normalize allocation-policy text.
        if allocate_raw in {"write-allocate", "writeallocate", "wa"}:  # Accept common spellings for write-allocate.
            normalized_allocate_policy = "write-allocate"  # Store a canonical internal value for comparisons.
        elif allocate_raw in {"no-write-allocate", "no-writeallocate", "nwa"}:  # Accept common spellings for NWA.
            normalized_allocate_policy = "no-write-allocate"  # Store a canonical internal value for comparisons.
        else:  # Reject unknown allocation policies early so users can correct typos quickly.
            raise ValueError("write_allocate_policy must be 'write-allocate' or 'no-write-allocate'")  # Explain allowed.
        self.write_allocate_policy = normalized_allocate_policy  # Save normalized allocation policy for write-miss logic.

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
        self.evictions = 0  # Count how many times a valid line was replaced (i.e., a real eviction occurred).
        self.reads = 0  # Count number of read accesses (used to compute read-only hit/miss metrics).
        self.writes = 0  # Count number of write accesses (used to compute write-only hit/miss metrics).
        self.read_hits = 0  # Count read hits so we can compare read vs write behavior.
        self.read_misses = 0  # Count read misses so we can compare read vs write behavior.
        self.write_hits = 0  # Count write hits so we can compare policy impact on writes.
        self.write_misses = 0  # Count write misses so we can compare policy impact on writes.
        self.memory_reads = 0  # Count main-memory block reads caused by misses/allocations (memory traffic).
        self.memory_writes = 0  # Count main-memory writes caused by write-through/no-allocate/write-back (traffic).
        self.write_backs = 0  # Count write-back events caused by evicting dirty lines (subset of memory_writes).
        self.access_history: List[Dict[str, Any]] = []  # Record each access for educational printing.
        self.last_access: Optional[Dict[str, Any]] = None  # Store the most recent access record for cheap introspection.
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

    def access(self, address: int, is_write: bool = False) -> bool:  # Simulate one read/write access, return hit(True)/miss(False).
        self._time += 1  # Increment logical time so FIFO/LRU metadata can be updated deterministically.

        tag, set_index, offset = self._extract_fields(address)  # Break the address into fields used for cache lookup.
        hit_way_index = self._find_hit_way(set_index, tag)  # Search the set to see whether the tag is already present.

        performed_memory_read = False  # Track whether this access triggers a main-memory block read (fill).
        performed_memory_write = False  # Track whether this access triggers a main-memory write (WT/NWA/WB).
        performed_write_back = False  # Track whether this access triggers a dirty write-back eviction (WB only).
        allocated_on_miss = False  # Track whether a miss allocates/fills a cache line (WA) or not (NWA).

        used_way_index: Optional[int] = None  # Track which way serviced the access (None when NWA write miss). 
        evicted_tag: Optional[int] = None  # Track which tag was evicted (if any) for trace/debug printing.

        if is_write:  # Handle write accesses (write-through/write-back, write-allocate/no-write-allocate).
            self.writes += 1  # Increment write-access count for per-operation statistics.
            if hit_way_index is not None:  # Write hit: the tag exists in the cache set.
                self.hits += 1  # Increment global hit count.
                self.write_hits += 1  # Increment write-hit count for write-specific metrics.
                used_way_index = hit_way_index  # Record the way that contained the matching line.
                cache_line = self.sets[set_index][hit_way_index]  # Select the cache line to update metadata/state.
                cache_line.last_used = self._time  # Update recency because both reads and writes count as "use" in LRU.

                if self.write_policy == "write-through":  # Write-through updates memory immediately on every write.
                    self.memory_writes += 1  # Count a memory write for the store instruction.
                    performed_memory_write = True  # Mark that this access performed a memory write.
                    cache_line.dirty = False  # Dirty is not needed for write-through, keep it cleared for clarity.
                else:  # Write-back defers memory writes until eviction by marking the line dirty.
                    cache_line.dirty = True  # Mark dirty so a future eviction triggers a write-back to memory.

                is_hit = True  # Record hit outcome for return value and history table.
            else:  # Write miss: the tag is not present in the cache set.
                self.misses += 1  # Increment global miss count.
                self.write_misses += 1  # Increment write-miss count for write-specific metrics.

                if self.write_allocate_policy == "write-allocate":  # Write-allocate fetches block into cache on a write miss.
                    allocated_on_miss = True  # Mark that we will allocate/fill a cache line on this miss.
                    victim_way_index = self._select_victim_way(set_index)  # Choose a way to fill (evict if necessary).
                    used_way_index = victim_way_index  # Record which way we are going to fill for history printing.
                    cache_line = self.sets[set_index][victim_way_index]  # Select victim line so we can evict/fill it.

                    if cache_line.valid:  # Only a valid victim represents a real eviction event.
                        evicted_tag = cache_line.tag  # Record evicted tag for trace/debug printing.
                        self.evictions += 1  # Increment eviction counter to quantify replacement activity.
                        if self.write_policy == "write-back" and cache_line.dirty:  # Dirty victims must be written back.
                            self.write_backs += 1  # Increment write-back counter (subset of memory writes).
                            self.memory_writes += 1  # Count the write-back as a memory write operation.
                            performed_memory_write = True  # Mark that memory was written during this access.
                            performed_write_back = True  # Mark specifically that it was a write-back event.

                    self.memory_reads += 1  # Fetch the missed block from memory into the cache (block fill).
                    performed_memory_read = True  # Mark that memory was read during this access.
                    cache_line.valid = True  # Set Valid bit because the line now holds a real cache block.
                    cache_line.tag = tag  # Install the new tag corresponding to the fetched block.
                    cache_line.inserted_at = self._time  # Record fill time for FIFO ordering comparisons.
                    cache_line.last_used = self._time  # Record use time for LRU recency comparisons.

                    if self.write_policy == "write-through":  # After allocation, WT still writes through to memory.
                        self.memory_writes += 1  # Count the actual store as a memory write operation (WT).
                        performed_memory_write = True  # Mark that memory was written during this access.
                        cache_line.dirty = False  # Keep dirty cleared because WT writes are immediately propagated.
                    else:  # With write-back, we update cache and mark dirty without writing to memory now.
                        cache_line.dirty = True  # Mark dirty because the store modified the cached block.

                else:  # No-write-allocate writes directly to memory and does not fill the cache on a write miss.
                    self.memory_writes += 1  # Count the store as a memory write to main memory.
                    performed_memory_write = True  # Mark that memory was written during this access.
                    allocated_on_miss = False  # Explicitly mark that no allocation occurred (cache unchanged).

                is_hit = False  # Record miss outcome for return value and history table.
        else:  # Handle read accesses (always allocate on read miss in this simplified model).
            self.reads += 1  # Increment read-access count for per-operation statistics.
            if hit_way_index is not None:  # Read hit: tag exists in the cache set.
                self.hits += 1  # Increment global hit count.
                self.read_hits += 1  # Increment read-hit count for read-specific metrics.
                used_way_index = hit_way_index  # Record which way contained the matching line.
                cache_line = self.sets[set_index][hit_way_index]  # Select the matching cache line for metadata update.
                cache_line.last_used = self._time  # Update recency because reads count as "use" in LRU.
                is_hit = True  # Record hit outcome for return value and history table.
            else:  # Read miss: tag not present, so we must fetch the block from memory.
                self.misses += 1  # Increment global miss count.
                self.read_misses += 1  # Increment read-miss count for read-specific metrics.
                allocated_on_miss = True  # Reads always allocate in this simplified simulator.

                victim_way_index = self._select_victim_way(set_index)  # Choose a way to fill (evict if necessary).
                used_way_index = victim_way_index  # Record which way we are going to fill for history printing.
                cache_line = self.sets[set_index][victim_way_index]  # Select victim line so we can evict/fill it.

                if cache_line.valid:  # Only a valid victim represents a real eviction event.
                    evicted_tag = cache_line.tag  # Record evicted tag for trace/debug printing.
                    self.evictions += 1  # Increment eviction counter to quantify replacement activity.
                    if self.write_policy == "write-back" and cache_line.dirty:  # Dirty victims must be written back.
                        self.write_backs += 1  # Increment write-back counter (subset of memory writes).
                        self.memory_writes += 1  # Count the write-back as a memory write operation.
                        performed_memory_write = True  # Mark that memory was written during this access.
                        performed_write_back = True  # Mark specifically that it was a write-back event.

                self.memory_reads += 1  # Fetch the missed block from memory into the cache (block fill).
                performed_memory_read = True  # Mark that memory was read during this access.
                cache_line.valid = True  # Set Valid bit because the line now holds a real cache block.
                cache_line.tag = tag  # Install the new tag corresponding to the fetched block.
                cache_line.inserted_at = self._time  # Record fill time for FIFO ordering comparisons.
                cache_line.last_used = self._time  # Record use time for LRU recency comparisons.
                cache_line.dirty = False  # Clear dirty on read fill because memory and cache are now consistent.

                is_hit = False  # Record miss outcome for return value and history table.

        dirty_after: Optional[bool] = None  # Capture dirty state after access for trace printing (None when no line).
        if used_way_index is not None:  # Only accesses that touched a cache line can report dirty state.
            dirty_after = self.sets[set_index][used_way_index].dirty  # Read dirty state from the final line state.

        access_record = {  # Build a structured record so callers can understand what happened on this access.
            "address": address,  # Store the raw byte address being accessed.
            "is_write": is_write,  # Store operation type so traces can show read vs write.
            "tag": tag,  # Store extracted tag field for teaching and debugging.
            "set_index": set_index,  # Store extracted set index for teaching and debugging.
            "offset": offset,  # Store extracted block offset for completeness (not used for hit/miss here).
            "way": used_way_index,  # Store which way was used (None when NWA write misses bypass the cache).
            "hit": is_hit,  # Store whether this access was a hit (True) or miss (False).
            "evicted_tag": evicted_tag,  # Store evicted tag (None if no eviction occurred).
            "allocated": allocated_on_miss,  # Store whether the cache allocated on this miss (WA vs NWA).
            "mem_read": performed_memory_read,  # Store whether a memory read occurred during this access.
            "mem_write": performed_memory_write,  # Store whether a memory write occurred during this access.
            "write_back": performed_write_back,  # Store whether the memory write was specifically a write-back.
            "dirty_after": dirty_after,  # Store dirty state after access for visibility into WB behavior.
        }  # End access_record dict.

        self.last_access = access_record  # Store the latest record even when full history recording is disabled.
        if self.record_history:  # Only keep the full history list when explicitly enabled (saves memory on big traces).
            self.access_history.append(access_record)  # Append record so demos/CLI can print trace tables later.

        return is_hit  # Return hit/miss outcome so callers can compute their own stats if desired.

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
                cache_line.dirty = False  # Clear Dirty bit so write-back state does not leak across experiments.
        self.hits = 0  # Reset hit counter so the next experiment starts from zero.
        self.misses = 0  # Reset miss counter so the next experiment starts from zero.
        self.evictions = 0  # Reset eviction counter so each experiment reports only its own replacements.
        self.reads = 0  # Reset read counter so per-run stats start from zero.
        self.writes = 0  # Reset write counter so per-run stats start from zero.
        self.read_hits = 0  # Reset read-hit counter so per-run stats start from zero.
        self.read_misses = 0  # Reset read-miss counter so per-run stats start from zero.
        self.write_hits = 0  # Reset write-hit counter so per-run stats start from zero.
        self.write_misses = 0  # Reset write-miss counter so per-run stats start from zero.
        self.memory_reads = 0  # Reset memory-read counter so per-run traffic stats start from zero.
        self.memory_writes = 0  # Reset memory-write counter so per-run traffic stats start from zero.
        self.write_backs = 0  # Reset write-back counter so per-run traffic stats start from zero.
        self.access_history = []  # Reset history so printed traces reflect only the new run.
        self.last_access = None  # Clear last-access record so stale per-run metadata cannot leak across experiments.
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
        print(f"寫入策略 (Write Policy):       {self.write_policy.replace('-', '_').upper()}")  # Show write policy knob.
        print(f"寫入配置 (Write Allocate):     {self.write_allocate_policy.replace('-', '_').upper()}")  # Show WA/NWA knob.
        print(f"位址寬度 (Address Width):      {self.address_bits} bits")  # Show the assumed address width.
        print("-" * 60)  # Print a divider before bit-field sizes.
        print(f"Tag 位元數 (Tag bits):         {self.tag_bits}")  # Show derived tag bit width.
        print(f"Index 位元數 (Index bits):     {self.index_bits}")  # Show derived index bit width.
        print(f"Offset 位元數 (Offset bits):   {self.offset_bits}")  # Show derived offset bit width.
        print("=" * 60)  # Close the section with a separator.

    def print_access_history(self, max_entries: Optional[int] = None) -> None:  # Print a trace table of accesses.
        print("\n存取歷史 (Access History)")  # Print a bilingual header for the access trace section.
        print("-" * 140)  # Print a wide divider because the table includes policy/traffic columns.
        print(  # Print the header row describing each field in the trace table.
            f"{'Address':>10} | {'Op':>2} | {'Tag':>8} | {'Set':>4} | {'Off':>4} | {'Way':>3} | "
            f"{'Res':>4} | {'Evicted':>8} | {'Alloc':>5} | {'MemR':>4} | {'MemW':>4} | {'WB':>2} | {'Dirty':>5}"
        )
        print("-" * 140)  # Print another divider to separate header from data rows.

        entries = self.access_history  # Start with the full history list by default.
        if max_entries is not None:  # Allow demos to limit output volume for readability.
            entries = entries[: max_entries]  # Slice the history to the requested number of entries.

        for entry in entries:  # Print each recorded access in a consistent column format.
            op_text = "W" if entry["is_write"] else "R"  # Render operation as a compact single-letter code.
            result_text = "Hit" if entry["hit"] else "Miss"  # Convert boolean into a human-friendly label.
            way_text = "-" if entry["way"] is None else str(entry["way"])  # Render way index or '-' for bypasses.
            evicted_text = "-" if entry["evicted_tag"] is None else str(entry["evicted_tag"])  # Render evicted tag.
            alloc_text = "Yes" if entry["allocated"] else "No"  # Render whether miss allocated a line (WA vs NWA).
            memr_text = "Yes" if entry["mem_read"] else "No"  # Render whether this access performed a memory read.
            memw_text = "Yes" if entry["mem_write"] else "No"  # Render whether this access performed a memory write.
            wb_text = "Y" if entry["write_back"] else "-"  # Render whether the memory write was a write-back (WB only).
            if entry["dirty_after"] is None:  # Handle bypass case where there is no cache line to report on.
                dirty_text = "-"  # Use '-' to mean "not applicable" rather than "clean".
            else:  # When a cache line exists, show whether it is dirty after the access.
                dirty_text = "Yes" if entry["dirty_after"] else "No"  # Render dirty state after the access.
            print(  # Print one formatted table row for this access.
                f"{entry['address']:>10} | {op_text:>2} | {entry['tag']:>8} | {entry['set_index']:>4} | "
                f"{entry['offset']:>4} | {way_text:>3} | {result_text:>4} | {evicted_text:>8} | "
                f"{alloc_text:>5} | {memr_text:>4} | {memw_text:>4} | {wb_text:>2} | {dirty_text:>5}"
            )

        print("-" * 140)  # Close the table with a divider.
        print(f"總存取次數 (Total): {len(self.access_history)}")  # Print total number of accesses recorded.
        print(f"Hit: {self.hits}, Miss: {self.misses}")  # Print aggregate hit/miss counts.
        print(f"命中率 (Hit Rate): {self.get_hit_rate():.2%}")  # Print computed hit rate as a percentage.
        print(f"Reads: {self.reads}, Writes: {self.writes}")  # Print read/write mix so policy tradeoffs are visible.
        print(f"Memory reads: {self.memory_reads}, Memory writes: {self.memory_writes} (write-backs: {self.write_backs})")  # Print traffic.

    def print_cache_state(self) -> None:  # Print current contents of all sets and ways.
        print("\n目前快取狀態 (Current Cache State)")  # Print a bilingual header for cache contents view.
        print("-" * 92)  # Print a divider sized for the wider table including Dirty state.
        print(f"{'Set':>4} | {'Way':>3} | {'Valid':>5} | {'Dirty':>5} | {'Tag':>10} | {'In':>8} | {'Used':>8}")  # Header.
        print("-" * 92)  # Print another divider to separate header from data rows.

        for set_index, cache_set in enumerate(self.sets):  # Iterate over each set to print its ways.
            for way_index, cache_line in enumerate(cache_set):  # Iterate over each way inside the set.
                valid_text = "Yes" if cache_line.valid else "No"  # Convert valid flag into readable text.
                dirty_text = "Yes" if cache_line.dirty else "No"  # Convert dirty flag into readable text.
                tag_text = "-" if cache_line.tag is None else str(cache_line.tag)  # Show tag or '-' when empty.
                print(  # Print one row for each (set, way) pair so learners can see the full mapping.
                    f"{set_index:>4} | {way_index:>3} | {valid_text:>5} | {dirty_text:>5} | {tag_text:>10} | "
                    f"{cache_line.inserted_at:>8} | {cache_line.last_used:>8}"
                )

        print("-" * 92)  # Close the table with a divider.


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
    parser.add_argument(  # Add a cache-size option so users can experiment without editing code.
        "--cache-size",  # Use a descriptive flag name matching common cache terminology.
        type=int,  # Parse as integer bytes to keep configuration explicit and consistent.
        default=256,  # Default to a small cache so printed tables remain readable in demos and CLI runs.
        help="Cache size in bytes (default: 256).",  # Provide a short help string for `--help` output.
    )
    parser.add_argument(  # Add a block-size option so users can see Offset bits change with line size.
        "--block-size",  # Use a descriptive flag name matching common cache terminology.
        type=int,  # Parse as integer bytes for a concrete cache geometry.
        default=64,  # Default to 64B because it is a typical cache-line size on many systems.
        help="Block (cache line) size in bytes (default: 64).",  # Explain meaning and default.
    )
    parser.add_argument(  # Add an associativity option so users can compare 1-way vs N-way behavior.
        "--ways",  # Use a short but standard term (ways) for associativity in caches.
        type=int,  # Parse as integer because associativity is a count of lines per set.
        default=1,  # Default to 1-way (direct-mapped) to preserve simple baseline behavior.
        help="Associativity (N-way). 1 = direct-mapped (default: 1).",  # Explain interpretation.
    )
    parser.add_argument(  # Add a replacement policy option to compare FIFO vs LRU behavior.
        "--policy",  # Use a short flag name because this is a common knob to tweak.
        choices=["lru", "fifo"],  # Restrict to supported policies so errors are caught by argparse.
        default="lru",  # Default to LRU because it is widely discussed and typically performs well.
        help="Replacement policy: lru or fifo (default: lru).",  # Describe allowed values and default.
    )
    parser.add_argument(  # Add a write-policy option to compare write-through vs write-back behavior.
        "--write-policy",  # Keep the flag name explicit because write policies are easy to mix up.
        choices=["write-through", "write-back"],  # Restrict to canonical names; aliases are handled inside the class.
        default="write-back",  # Default to write-back because it is common in modern caches and highlights Dirty.
        help="Write policy: write-through or write-back (default: write-back).",  # Provide short help text.
    )
    parser.add_argument(  # Add a write-allocation option to compare WA vs NWA on write misses.
        "--write-allocate",  # Use explicit naming so the option is self-explanatory in `--help`.
        choices=["write-allocate", "no-write-allocate"],  # Restrict to canonical names for clarity.
        default="write-allocate",  # Default to write-allocate because it pairs naturally with write-back.
        help="Write-miss allocation: write-allocate or no-write-allocate (default: write-allocate).",  # Help text.
    )
    parser.add_argument(  # Add an address-bits option to match textbook-style Tag/Index/Offset calculations.
        "--address-bits",  # Use a descriptive name because address width is central to bit-field breakdown.
        type=int,  # Parse as integer bit width (e.g., 16, 32, 48).
        default=32,  # Default to 32-bit because it is common in textbook examples and embedded contexts.
        help="Address width in bits (default: 32).",  # Provide short help for `--help` output.
    )
    parser.add_argument(  # Add L1 hit latency so users can compute AMAT-like averages from a trace.
        "--l1-hit-latency",  # Use an explicit name because multi-level caches may have different hit times.
        type=int,  # Parse as integer cycles for simple AMAT calculations.
        default=1,  # Default to 1 cycle for typical textbook examples (L1 hit is "fast").
        help="L1 hit latency in cycles (default: 1).",  # Explain meaning and default.
    )
    parser.add_argument(  # Add optional L2 cache size to enable a 2-level cache hierarchy simulation.
        "--l2-cache-size",  # Use an explicit name so users can discover it via `--help`.
        type=int,  # Parse as integer bytes so configuration is consistent with L1 cache_size.
        default=0,  # Default to 0 to disable L2 and keep single-level behavior as the baseline.
        help="L2 cache size in bytes; 0 disables L2 (default: 0).",  # Describe enable/disable behavior.
    )
    parser.add_argument(  # Add an L2 block size option so users can explore different line sizes across levels.
        "--l2-block-size",  # Use explicit naming to avoid confusion with L1 block size.
        type=int,  # Parse as integer bytes so configuration is concrete.
        default=64,  # Default to 64B to match typical cache-line sizes.
        help="L2 block size in bytes (default: 64).",  # Provide short help text.
    )
    parser.add_argument(  # Add an L2 associativity option to explore conflict behavior at L2.
        "--l2-ways",  # Use "ways" to match L1's --ways naming convention.
        type=int,  # Parse as integer because associativity is a count.
        default=8,  # Default to 8-way as a common L2 associativity in many systems.
        help="L2 associativity (N-way) (default: 8).",  # Provide short help text.
    )
    parser.add_argument(  # Add an L2 replacement policy option so users can explore L2 replacement effects.
        "--l2-policy",  # Keep name consistent with L1's --policy option.
        choices=["lru", "fifo"],  # Restrict to supported policies for determinism and clarity.
        default="lru",  # Default to LRU because it is common and tends to perform well.
        help="L2 replacement policy: lru or fifo (default: lru).",  # Provide short help text.
    )
    parser.add_argument(  # Add an L2 write-policy option because write policies can differ across cache levels.
        "--l2-write-policy",  # Use explicit naming to reduce confusion between L1 and L2 knobs.
        choices=["write-through", "write-back"],  # Restrict to canonical names for clarity.
        default="write-back",  # Default to write-back because it is common for lower cache levels.
        help="L2 write policy: write-through or write-back (default: write-back).",  # Provide short help text.
    )
    parser.add_argument(  # Add an L2 write-allocation option to explore WA/NWA at L2 independently.
        "--l2-write-allocate",  # Use explicit naming to match L1's --write-allocate option.
        choices=["write-allocate", "no-write-allocate"],  # Restrict to canonical names for clarity.
        default="write-allocate",  # Default to write-allocate because it pairs naturally with write-back.
        help="L2 write-miss allocation: write-allocate or no-write-allocate (default: write-allocate).",  # Help text.
    )
    parser.add_argument(  # Add L2 hit latency so users can compute 2-level AMAT-like averages from a trace.
        "--l2-hit-latency",  # Use explicit naming because hit time differs by cache level.
        type=int,  # Parse as integer cycles for simple AMAT calculations.
        default=10,  # Default to 10 cycles as a typical "slower than L1" textbook value.
        help="L2 hit latency in cycles (default: 10).",  # Explain meaning and default.
    )
    parser.add_argument(  # Add memory latency to model the miss penalty beyond L2 (or beyond L1 if L2 disabled).
        "--memory-latency",  # Use explicit naming to match AMAT formulas in textbooks.
        type=int,  # Parse as integer cycles so the model stays simple and deterministic.
        default=100,  # Default to 100 cycles as a common simplified DRAM miss penalty figure.
        help="Main memory latency per transaction in cycles (default: 100).",  # Explain meaning and default.
    )
    input_group = parser.add_mutually_exclusive_group()  # Ensure users provide addresses via one input method.
    input_group.add_argument(  # Allow specifying an address sequence directly on the command line.
        "--addresses",  # Provide CLI input without needing a file (useful for quick experiments).
        nargs="+",  # Accept one or more tokens; tokens may include commas (parsed later).
        help="Access sequence, e.g. --addresses 0 64 128 or --addresses w:0 r:64 w:0x80 (supports 0x..).",  # Usage examples.
    )
    input_group.add_argument(  # Allow providing a file containing addresses for longer sequences.
        "--addr-file",  # Keep the name short but explicit to avoid confusion with other file inputs.
        help="Path to a text file containing addresses (supports comments with '#').",  # Describe file format briefly.
    )
    parser.add_argument(  # Add a flag to print the access trace table for the provided sequence.
        "--trace",  # Use a simple boolean flag to opt into verbose per-access tracing.
        action="store_true",  # Store True when flag present; otherwise False.
        help="Print access history (trace table).",  # Explain what this flag controls.
    )
    parser.add_argument(  # Add an option to limit trace output length for large address sequences.
        "--max-trace",  # Keep name explicit to make behavior discoverable via `--help`.
        type=int,  # Parse as integer number of entries.
        default=200,  # Default limit to keep output manageable by default.
        help="Maximum trace entries to print when --trace is enabled (default: 200).",  # Explain default behavior.
    )
    parser.add_argument(  # Add a flag to print final cache state after running a custom sequence.
        "--state",  # Use a short flag name to reduce typing in terminal experiments.
        action="store_true",  # Store True when flag present; otherwise False.
        help="Print final cache state (sets/ways).",  # Explain what this flag controls.
    )
    parser.add_argument(  # Add a flag to print L2 access history when running with an enabled L2 cache.
        "--trace-l2",  # Keep flag explicit so users can choose L1 trace, L2 trace, or both.
        action="store_true",  # Store True when flag present; otherwise False.
        help="Print L2 access history (only meaningful when --l2-cache-size > 0).",  # Explain flag behavior.
    )
    parser.add_argument(  # Add a flag to print final L2 cache state when running with an enabled L2 cache.
        "--state-l2",  # Keep flag explicit so users can choose whether to show L2 contents.
        action="store_true",  # Store True when flag present; otherwise False.
        help="Print final L2 cache state (only meaningful when --l2-cache-size > 0).",  # Explain flag behavior.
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

    if args.addresses is not None or args.addr_file is not None:  # If user provided input addresses, run CLI mode.
        if args.addresses is not None:  # Prefer direct CLI list when provided.
            accesses = parse_accesses_from_tokens(args.addresses)  # Parse tokens into structured read/write accesses.
        else:  # Otherwise, parse from file when --addr-file is used.
            accesses = parse_accesses_from_file(args.addr_file)  # Load and parse file-based read/write accesses.

        l1_cache = SetAssociativeCache(  # Construct L1 cache using CLI-provided geometry and replacement policy.
            cache_size=args.cache_size,  # Use user-specified L1 cache size in bytes.
            block_size=args.block_size,  # Use user-specified L1 block size in bytes.
            associativity=args.ways,  # Use user-specified L1 associativity (ways per set).
            replacement_policy=args.policy,  # Use user-specified L1 replacement policy (lru|fifo).
            address_bits=args.address_bits,  # Use user-specified address width for Tag/Index/Offset calculations.
            write_policy=args.write_policy,  # Use user-specified L1 write policy (write-through|write-back).
            write_allocate_policy=args.write_allocate,  # Use user-specified L1 write-miss allocation (WA|NWA).
            record_history=bool(args.trace),  # Record per-access history only when user requests trace output.
        )

        l2_enabled = args.l2_cache_size > 0  # Enable L2 only when the user provides a positive L2 cache size.
        l2_cache: Optional[SetAssociativeCache] = None  # Default L2 to None so single-level behavior is preserved.
        if l2_enabled:  # Create L2 cache only when explicitly enabled to keep defaults simple.
            l2_cache = SetAssociativeCache(  # Construct L2 cache using CLI-provided L2 geometry and policies.
                cache_size=args.l2_cache_size,  # Use user-specified L2 cache size in bytes.
                block_size=args.l2_block_size,  # Use user-specified L2 block size in bytes.
                associativity=args.l2_ways,  # Use user-specified L2 associativity (ways per set).
                replacement_policy=args.l2_policy,  # Use user-specified L2 replacement policy (lru|fifo).
                address_bits=args.address_bits,  # Reuse the same address width for simplicity (same VA bits).
                write_policy=args.l2_write_policy,  # Use user-specified L2 write policy (write-through|write-back).
                write_allocate_policy=args.l2_write_allocate,  # Use user-specified L2 write-miss allocation (WA|NWA).
                record_history=bool(args.trace_l2),  # Record L2 history only when user explicitly requests L2 trace.
            )

        if l2_enabled:  # Print both L1 and L2 configuration to make the hierarchy explicit to the learner.
            print("\n[L1]")  # Label configuration output so users can distinguish cache levels quickly.
            l1_cache.print_config()  # Print L1 configuration so users can verify derived bit widths.
            print("\n[L2]")  # Label configuration output so users can distinguish cache levels quickly.
            l2_cache.print_config()  # Print L2 configuration so users can verify derived bit widths.
        else:  # If L2 is disabled, print only the single cache configuration (legacy behavior).
            l1_cache.print_config()  # Print L1-only configuration so users can verify derived bit widths.

        l2_accesses = 0  # Count how many L2 accesses are issued by L1 misses/write-through/write-backs.
        if l2_cache is None:  # Single-level mode: each L1 "memory" transaction goes directly to main memory.
            for access in accesses:  # Iterate through the provided access sequence in order.
                l1_cache.access(access.address, is_write=access.is_write)  # Run each read/write access through L1.
        else:  # Two-level mode: translate L1's lower-level traffic into L2 accesses.
            for access in accesses:  # Iterate through the provided access sequence in order.
                l1_cache.access(access.address, is_write=access.is_write)  # Run each read/write access through L1.
                l1_entry = l1_cache.last_access  # Read the last access record to see L1's lower-level traffic.
                if l1_entry is None:  # Guard against impossible state where no access record was produced.
                    raise RuntimeError("L1 produced no last_access record")  # Fail loudly because simulation state is inconsistent.

                if l1_entry["mem_write"] and l1_entry["write_back"]:  # Handle L1 dirty eviction write-back to L2.
                    evicted_tag = l1_entry["evicted_tag"]  # Extract evicted tag so we can reconstruct the block address.
                    if evicted_tag is not None:  # Only valid evictions have a tag; cold fills have no eviction.
                        evicted_base = reconstruct_block_base_address(  # Reconstruct evicted block base for write-back.
                            tag=evicted_tag,  # Provide evicted tag from the trace entry.
                            set_index=l1_entry["set_index"],  # Provide set index from the trace entry.
                            offset_bits=l1_cache.offset_bits,  # Use L1 geometry to reconstruct the correct block address.
                            index_bits=l1_cache.index_bits,  # Use L1 geometry to reconstruct the correct block address.
                        )
                        l2_cache.access(evicted_base, is_write=True)  # Model the write-back as a write into L2.
                        l2_accesses += 1  # Count this L2 access so AMAT-like cycle accounting can include L2 hit time.

                if l1_entry["mem_read"]:  # Handle L1 block fill requests (read miss or write miss with WA).
                    l2_cache.access(access.address, is_write=False)  # Model the fill as a read access into L2.
                    l2_accesses += 1  # Count this L2 access so AMAT-like cycle accounting can include L2 hit time.

                if l1_entry["mem_write"] and not l1_entry["write_back"]:  # Handle write-through or bypass writes to L2.
                    l2_cache.access(access.address, is_write=True)  # Model the lower-level write as a write into L2.
                    l2_accesses += 1  # Count this L2 access so AMAT-like cycle accounting can include L2 hit time.

        print("\n摘要 (Summary)")  # Print a short bilingual summary header after simulation finishes.
        print("-" * 60)  # Print a divider to frame the summary section.
        total_accesses = l1_cache.hits + l1_cache.misses  # Compute total accesses so percentages are easy to interpret.
        eviction_rate = 0.0 if total_accesses == 0 else l1_cache.evictions / total_accesses  # Compute L1 eviction rate.
        print(f"Total accesses: {total_accesses}")  # Print total number of top-level accesses processed.
        print(f"Reads: {l1_cache.reads}, Writes: {l1_cache.writes}")  # Print read/write mix for policy tradeoff understanding.
        print(f"L1 Hits: {l1_cache.hits}, L1 Misses: {l1_cache.misses}, L1 Hit rate: {l1_cache.get_hit_rate():.2%}")  # L1 stats.
        print(f"L1 Evictions: {l1_cache.evictions} (rate: {eviction_rate:.2%})")  # Print L1 eviction count/rate.

        if l2_cache is None:  # Single-level summary: L1 talks directly to main memory.
            memory_transactions = l1_cache.memory_reads + l1_cache.memory_writes  # Count total memory transactions in 1-level mode.
            total_cycles = (  # Compute a simple AMAT-like total-cycle estimate from per-transaction latencies.
                args.l1_hit_latency * total_accesses  # Pay L1 hit latency for every access (tag lookup time).
                + args.memory_latency * memory_transactions  # Pay main-memory latency for each miss fill / memory write.
            )
            avg_cycles = 0.0 if total_accesses == 0 else total_cycles / total_accesses  # Convert total cycles into average cycles.

            print(f"Memory reads: {l1_cache.memory_reads}")  # Print block reads from memory to show miss cost.
            print(f"Memory writes: {l1_cache.memory_writes} (write-backs: {l1_cache.write_backs})")  # Print memory writes breakdown.
            print(f"Latency model: L1={args.l1_hit_latency}cy, Mem={args.memory_latency}cy")  # Echo latency model for reproducibility.
            print(f"Average access time (AMAT-like): {avg_cycles:.2f} cycles")  # Print computed average access time.
        else:  # Two-level summary: L1 talks to L2, and L2 talks to main memory.
            l1_to_l2_reads = l1_cache.memory_reads  # Interpret L1 memory_reads as L1->L2 block read transactions.
            l1_to_l2_writes = l1_cache.memory_writes  # Interpret L1 memory_writes as L1->L2 write transactions.
            l2_to_mem_reads = l2_cache.memory_reads  # Interpret L2 memory_reads as L2->Memory block read transactions.
            l2_to_mem_writes = l2_cache.memory_writes  # Interpret L2 memory_writes as L2->Memory write transactions.

            total_cycles = (  # Compute a simple 2-level AMAT-like total-cycle estimate using observed transactions.
                args.l1_hit_latency * total_accesses  # Pay L1 hit latency for every access (tag lookup time).
                + args.l2_hit_latency * l2_accesses  # Pay L2 hit latency for each L2 access issued by L1 traffic.
                + args.memory_latency * (l2_to_mem_reads + l2_to_mem_writes)  # Pay memory latency for each L2->memory transaction.
            )
            avg_cycles = 0.0 if total_accesses == 0 else total_cycles / total_accesses  # Convert total cycles into average cycles.

            print(f"L1->L2 reads: {l1_to_l2_reads}")  # Print how many block fills L1 requested from L2.
            print(f"L1->L2 writes: {l1_to_l2_writes} (write-backs: {l1_cache.write_backs})")  # Print L1 write traffic breakdown.
            print(f"L2 accesses (derived): {l2_accesses}")  # Print derived L2 accesses for cycle accounting transparency.
            print(f"L2 Hit rate: {l2_cache.get_hit_rate():.2%}")  # Print L2 aggregate hit rate for quick comparison.
            print(f"L2->Mem reads: {l2_to_mem_reads}")  # Print block reads from memory triggered by L2 misses/fills.
            print(f"L2->Mem writes: {l2_to_mem_writes} (write-backs: {l2_cache.write_backs})")  # Print L2 write traffic breakdown.
            print(f"Latency model: L1={args.l1_hit_latency}cy, L2={args.l2_hit_latency}cy, Mem={args.memory_latency}cy")  # Echo model.
            print(f"Average access time (AMAT-like): {avg_cycles:.2f} cycles")  # Print computed average access time.

        if args.trace:  # Optionally print per-access history when requested (L1 trace).
            l1_cache.print_access_history(max_entries=args.max_trace)  # Print L1 trace table, optionally truncated.
        if args.trace_l2 and l2_cache is not None:  # Optionally print L2 trace table when requested and L2 exists.
            l2_cache.print_access_history(max_entries=args.max_trace)  # Print L2 trace table, optionally truncated.
        if args.state:  # Optionally print final L1 cache contents when requested.
            l1_cache.print_cache_state()  # Print L1 set/way state so users can see which tags remain.
        if args.state_l2 and l2_cache is not None:  # Optionally print final L2 cache contents when requested.
            l2_cache.print_cache_state()  # Print L2 set/way state so users can see which tags remain.
    else:  # If no address input was provided, fall back to built-in teaching demos.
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
