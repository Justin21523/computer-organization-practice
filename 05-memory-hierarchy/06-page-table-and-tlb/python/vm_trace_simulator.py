#!/usr/bin/env python3  # Allow running as an executable script from the terminal. 
"""
Virtual Memory Trace Simulator (TLB + Page Table + Page Replacement)

This script is designed to work like the cache simulator's trace interface:
- Accepts `--addresses ...` or `--addr-file ...`
- Supports optional `r:` / `w:` prefixes (default is read)

It simulates:
- TLB hits/misses with configurable replacement (LRU/FIFO)
- Page table hits/misses (page faults)
- Limited physical frames with configurable page replacement (LRU/FIFO)

Note: This is a teaching model (not cycle-accurate microarchitecture). 
"""  # Keep a top-level docstring so `--help` users understand intent quickly. 

from __future__ import annotations  # Enable forward-referenced type hints for readability. 

import argparse  # Provide a small CLI so users can run experiments without editing code. 
from dataclasses import dataclass  # Use dataclasses to keep state containers concise and explicit. 
from typing import Dict, List, Optional, Tuple  # Use typing to make educational APIs clearer. 


def is_power_of_two(value: int) -> bool:  # Reuse a standard helper for validating page size. 
    """Return True if value is a positive power of two, else False."""  # Keep validation logic reusable. 
    return value > 0 and (value & (value - 1)) == 0  # Use the canonical bit trick for power-of-two checks. 


def normalize_whitespace_and_commas(text: str) -> str:  # Normalize separators so parsing is predictable. 
    """Return text where commas are treated like spaces for easy splitting."""  # Keep parsing consistent. 
    return text.replace(",", " ")  # Replace commas because users often provide CSV-like sequences. 


def parse_int_auto_base(token: str) -> int:  # Parse decimal and hex tokens (e.g., 123 or 0x7b). 
    """Parse an integer token with automatic base detection (supports 0x... hex)."""  # Keep parsing user-friendly. 
    stripped = token.strip()  # Remove whitespace so `int()` sees a clean token. 
    if stripped == "":  # Reject empty input early so errors are easy to understand. 
        raise ValueError("empty address token")  # Provide a direct error message for malformed sequences. 
    value = int(stripped, 0)  # Use base=0 so 0x.. works while normal numbers stay decimal. 
    if value < 0:  # Reject negative addresses to match hardware reality (addresses are non-negative). 
        raise ValueError("address must be non-negative")  # Keep semantics consistent with real machines. 
    return value  # Return parsed integer address value. 


@dataclass  # Use a dataclass to represent one access event (read/write + virtual address). 
class AccessEvent:  # Store a single access operation so the simulator can model reads vs writes. 
    is_write: bool  # True for write operations, False for read operations. 
    address: int  # Virtual byte address of the access (non-negative integer). 


def parse_access_event_token(token: str) -> AccessEvent:  # Parse one token into an AccessEvent. 
    """Parse tokens like '123', '0x40', 'r:123', 'w:0x40' into AccessEvent objects."""  # Document supported formats. 
    stripped = token.strip()  # Remove whitespace so prefix parsing is stable. 
    if stripped == "":  # Reject empty tokens early so failures are understandable. 
        raise ValueError("empty access token")  # Provide a clear error message for malformed inputs. 

    op_text = "r"  # Default operation is read when no prefix is provided. 
    addr_text = stripped  # Default address text is the full token (overridden if prefix exists). 
    if ":" in stripped:  # Support the same prefix style as the cache simulator (r:/w:). 
        op_text, addr_text = stripped.split(":", 1)  # Split once so only the first ':' is treated as delimiter. 

    op_norm = op_text.strip().lower()  # Normalize operation text for case-insensitive matching. 
    if op_norm in {"r", "read"}:  # Accept common read spellings. 
        is_write = False  # Interpret as read operation. 
    elif op_norm in {"w", "write"}:  # Accept common write spellings. 
        is_write = True  # Interpret as write operation. 
    else:  # Reject unknown prefixes so users can fix typos quickly. 
        raise ValueError("access token prefix must be r: or w: (or read:/write:)")  # Explain allowed prefixes. 

    addr_value = parse_int_auto_base(addr_text)  # Parse the address part (decimal or 0x hex). 
    return AccessEvent(is_write=is_write, address=addr_value)  # Return the structured access event. 


def parse_accesses_from_tokens(tokens: List[str]) -> List[AccessEvent]:  # Parse CLI `--addresses` tokens into events. 
    """Parse a list of CLI tokens into a list of AccessEvent objects (supports commas and prefixes)."""  # Document behavior. 
    accesses: List[AccessEvent] = []  # Accumulate events in order so simulation is deterministic. 
    for token in tokens:  # Process each CLI token as provided by argparse. 
        normalized = normalize_whitespace_and_commas(token)  # Treat commas as spaces so CSV input works. 
        for part in normalized.split():  # Split into atomic tokens after normalization. 
            accesses.append(parse_access_event_token(part))  # Convert each token into an AccessEvent. 
    if not accesses:  # Reject empty sequences because simulation would be meaningless. 
        raise ValueError("no addresses provided")  # Match cache simulator's user-facing error wording. 
    return accesses  # Return parsed events to the caller. 


def parse_accesses_from_file(path: str) -> List[AccessEvent]:  # Parse an address/operation trace from a file. 
    """Parse access events from a file (supports '#'-comments, commas, whitespace, and r:/w: prefixes)."""  # Document format. 
    accesses: List[AccessEvent] = []  # Accumulate events across all lines in the input file. 
    with open(path, "r", encoding="utf-8") as handle:  # Open text file with UTF-8 to support comments. 
        for line in handle:  # Read line-by-line so very large traces remain memory-friendly. 
            stripped = line.strip()  # Remove trailing newline and surrounding whitespace. 
            if stripped == "":  # Skip empty lines so files can include spacing. 
                continue  # Continue because there is nothing to parse on this line. 
            if stripped.startswith("#"):  # Allow comment lines for documentation of traces. 
                continue  # Continue because comments are not access events. 
            normalized = normalize_whitespace_and_commas(stripped)  # Normalize commas into whitespace separators. 
            for part in normalized.split():  # Split into tokens on whitespace. 
                accesses.append(parse_access_event_token(part))  # Parse each token into an AccessEvent. 
    if not accesses:  # Reject comment-only or empty files so users notice mistakes. 
        raise ValueError("address file contained no addresses")  # Keep error wording consistent with cache simulator. 
    return accesses  # Return parsed events to the caller. 


@dataclass  # Use a dataclass to keep TLB entry state explicit and readable. 
class TLBEntry:  # Represent one fully-associative TLB entry. 
    valid: bool = False  # Valid bit indicates whether this slot contains a usable translation. 
    vpn: int = 0  # Virtual Page Number stored in this entry. 
    ppn: int = 0  # Physical Page Number stored in this entry. 
    dirty: bool = False  # Dirty bit for write permission / write-back tracking (teaching simplification). 
    inserted_at: int = 0  # Timestamp used for FIFO replacement (smaller means older). 
    last_used: int = 0  # Timestamp used for LRU replacement (smaller means less recently used). 


@dataclass  # Use a dataclass to keep page table entry state explicit and readable. 
class PageTableEntry:  # Represent one page table entry (VPN -> PPN mapping + metadata). 
    valid: bool = False  # Valid indicates whether the page is currently resident in physical memory. 
    ppn: Optional[int] = None  # Physical frame number when valid; None when not resident. 
    dirty: bool = False  # Dirty indicates whether the page has been written since it was loaded. 
    inserted_at: int = 0  # Timestamp used for FIFO page replacement decisions. 
    last_used: int = 0  # Timestamp used for LRU page replacement decisions. 


@dataclass  # Use a dataclass to record a per-access trace row for optional printing. 
class VMTraceRow:  # Store one access outcome for tabular output and debugging. 
    va: int  # Virtual address accessed. 
    vpn: int  # Virtual page number extracted from VA. 
    offset: int  # Page offset extracted from VA. 
    is_write: bool  # Whether the access was a write. 
    tlb_hit: bool  # Whether translation was found in TLB. 
    pt_hit: bool  # Whether translation was found in page table (resident page). 
    page_fault: bool  # Whether a page fault occurred (page not resident). 
    evicted_vpn: Optional[int]  # VPN evicted from physical memory (if any). 
    pa: int  # Physical address produced by translation (after any fault handling). 
    cycles: int  # Simulated cycles spent on translation + fault handling (teaching model). 


class FullyAssociativeTLB:  # Model a small fully-associative TLB with LRU/FIFO replacement. 
    def __init__(self, num_entries: int, replacement_policy: str) -> None:  # Initialize size and replacement policy. 
        self.num_entries = num_entries  # Store configured number of entries. 
        policy = replacement_policy.strip().lower()  # Normalize policy string for robust comparisons. 
        if policy not in {"lru", "fifo"}:  # Validate supported policies early for a clearer UX. 
            raise ValueError("TLB replacement_policy must be 'lru' or 'fifo'")  # Fail fast with clear message. 
        self.replacement_policy = policy  # Store normalized policy for later victim selection. 

        self.entries: List[TLBEntry] = [TLBEntry() for _unused in range(num_entries)]  # Allocate empty entries. 
        self._time = 0  # Global logical time used for LRU/FIFO timestamps. 

        self.hits = 0  # Count TLB hits for hit-rate computation. 
        self.misses = 0  # Count TLB misses for hit-rate computation. 
        self.evictions = 0  # Count TLB evictions (replacement of a valid entry). 

    def lookup(self, vpn: int) -> Optional[TLBEntry]:  # Look up a VPN; return the entry on hit. 
        self._time += 1  # Advance logical time so recency ordering is well-defined. 
        for entry in self.entries:  # Scan all entries because the TLB is fully associative. 
            if entry.valid and entry.vpn == vpn:  # A hit requires valid bit set and VPN match. 
                self.hits += 1  # Increment hit counter for statistics. 
                entry.last_used = self._time  # Update LRU timestamp on every hit. 
                return entry  # Return the entry so the caller can read the PPN. 
        self.misses += 1  # Increment miss counter when no valid matching entry is found. 
        return None  # Return None to indicate a miss. 

    def invalidate(self, vpn: int) -> None:  # Invalidate any TLB entry matching the given VPN. 
        for entry in self.entries:  # Scan all entries because the TLB is fully associative. 
            if entry.valid and entry.vpn == vpn:  # Match by VPN (single-address-space model). 
                entry.valid = False  # Clear valid bit so the entry is not used for future translations. 

    def insert(self, vpn: int, ppn: int, dirty: bool) -> None:  # Insert or update a translation in the TLB. 
        self._time += 1  # Advance logical time so insert timestamps are well-defined. 
        for entry in self.entries:  # First, try to update an existing entry for the same VPN. 
            if entry.valid and entry.vpn == vpn:  # If entry exists, treat this as a refresh/update. 
                entry.ppn = ppn  # Update the stored physical page number. 
                entry.dirty = entry.dirty or dirty  # Preserve dirty if it was ever written in this translation. 
                entry.last_used = self._time  # Update recency because this entry was just used/inserted. 
                return  # Return because we updated an existing entry instead of inserting a new one. 

        victim_index = self._select_victim_index()  # Choose where to place the new entry. 
        victim = self.entries[victim_index]  # Grab victim entry object so we can update it in place. 
        if victim.valid:  # Replacing a valid entry counts as a TLB eviction. 
            self.evictions += 1  # Increment eviction counter for reporting. 

        self.entries[victim_index] = TLBEntry(  # Replace victim entry with the new translation. 
            valid=True,  # Mark entry valid so it can be used for future translations. 
            vpn=vpn,  # Store VPN being translated. 
            ppn=ppn,  # Store corresponding PPN. 
            dirty=dirty,  # Store dirty state (teaching simplification). 
            inserted_at=self._time,  # Record insertion time for FIFO replacement ordering. 
            last_used=self._time,  # Record use time for LRU replacement ordering. 
        )

    def _select_victim_index(self) -> int:  # Choose a TLB entry index for insertion/replacement. 
        for i, entry in enumerate(self.entries):  # Prefer an invalid entry to avoid unnecessary evictions. 
            if not entry.valid:  # An invalid entry is a free slot. 
                return i  # Use the first free slot for deterministic behavior. 

        if self.replacement_policy == "fifo":  # FIFO selects the oldest inserted entry. 
            oldest_time = self.entries[0].inserted_at  # Initialize with first entry's insertion time. 
            oldest_index = 0  # Track index of the current oldest entry. 
            for i, entry in enumerate(self.entries):  # Scan all entries to find minimal inserted_at. 
                if entry.inserted_at < oldest_time:  # Smaller inserted_at means older in FIFO policy. 
                    oldest_time = entry.inserted_at  # Update oldest timestamp tracker. 
                    oldest_index = i  # Update oldest index tracker. 
            return oldest_index  # Return chosen victim index. 

        lru_time = self.entries[0].last_used  # Initialize with first entry's last-used time. 
        lru_index = 0  # Track index of the current least-recently-used entry. 
        for i, entry in enumerate(self.entries):  # Scan all entries to find minimal last_used. 
            if entry.last_used < lru_time:  # Smaller last_used means less recently used in LRU policy. 
                lru_time = entry.last_used  # Update LRU timestamp tracker. 
                lru_index = i  # Update LRU index tracker. 
        return lru_index  # Return chosen victim index. 

    def hit_rate(self) -> float:  # Compute TLB hit rate as hits / (hits + misses). 
        total = self.hits + self.misses  # Compute denominator for hit-rate calculation. 
        return 0.0 if total == 0 else self.hits / total  # Avoid division by zero for empty traces. 


class VirtualMemorySimulator:  # Simulate TLB + page table + limited physical frames for a single process. 
    def __init__(  # Initialize geometry, replacement policies, and latency model. 
        self,  # Keep instance reference explicit. 
        virtual_bits: int,  # Virtual address width in bits (e.g., 32). 
        physical_bits: int,  # Physical address width in bits (e.g., 32). 
        page_size: int,  # Page size in bytes (must be power of two for clean offset extraction). 
        tlb_entries: int,  # Number of TLB entries (fully associative in this model). 
        tlb_replacement: str,  # TLB replacement policy ("lru" or "fifo"). 
        num_frames: int,  # Number of physical frames available (limits resident pages). 
        page_replacement: str,  # Page replacement policy for frames ("lru" or "fifo"). 
        pt_levels: int,  # Page table levels (used for latency model, not structure). 
        tlb_hit_latency: int,  # Latency in cycles for a TLB hit. 
        pt_level_latency: int,  # Latency in cycles per page-table level walked on TLB miss. 
        page_fault_latency: int,  # Latency in cycles for handling a page fault (disk + OS) in teaching model. 
        record_trace: bool = True,  # Whether to record per-access trace rows (needed only for --trace output/debug). 
    ) -> None:  # Return None because __init__ constructs object state. 
        if virtual_bits <= 0:  # Validate virtual address width to prevent nonsensical shifts. 
            raise ValueError("virtual_bits must be positive")  # Provide clear configuration errors. 
        if physical_bits <= 0:  # Validate physical address width to prevent nonsensical shifts. 
            raise ValueError("physical_bits must be positive")  # Provide clear configuration errors. 
        if page_size <= 0 or not is_power_of_two(page_size):  # Require power-of-two page sizes for bit-field extraction. 
            raise ValueError("page_size must be a positive power of two")  # Provide clear configuration errors. 
        if tlb_entries <= 0:  # Require a positive TLB size so the simulator can store translations. 
            raise ValueError("tlb_entries must be positive")  # Provide clear configuration errors. 
        if num_frames <= 0:  # Require at least one physical frame so the simulator can load pages. 
            raise ValueError("num_frames must be positive")  # Provide clear configuration errors. 
        if pt_levels <= 0:  # Require at least one page-table level for meaningful page-table-walk latency. 
            raise ValueError("pt_levels must be positive")  # Provide clear configuration errors. 

        page_policy = page_replacement.strip().lower()  # Normalize page replacement policy string. 
        if page_policy not in {"lru", "fifo"}:  # Validate supported page replacement policies early. 
            raise ValueError("page_replacement must be 'lru' or 'fifo'")  # Fail fast with clear message. 

        self.virtual_bits = virtual_bits  # Store virtual address width for input validation and future extensions. 
        self.physical_bits = physical_bits  # Store physical address width for completeness and PA formatting. 
        self.page_size = page_size  # Store page size for VPN/offset extraction. 
        self.offset_bits = page_size.bit_length() - 1  # Compute log2(page_size) safely for powers of two. 
        self.pt_levels = pt_levels  # Store configured page table depth for latency model. 

        self.tlb = FullyAssociativeTLB(num_entries=tlb_entries, replacement_policy=tlb_replacement)  # Create the TLB. 
        self.page_table: Dict[int, PageTableEntry] = {}  # Sparse page table mapping VPN -> PageTableEntry. 

        self.num_frames = num_frames  # Store total number of physical frames available. 
        self.free_frames: List[int] = list(range(num_frames))  # Maintain a free-list of PPNs for allocation. 
        self.ppn_to_vpn: Dict[int, int] = {}  # Track which VPN is resident in each PPN for eviction bookkeeping. 
        self.page_replacement = page_policy  # Store normalized page replacement policy for victim selection. 

        self.tlb_hit_latency = tlb_hit_latency  # Store configured TLB hit latency (cycles). 
        self.pt_level_latency = pt_level_latency  # Store configured per-level PT walk latency (cycles). 
        self.page_fault_latency = page_fault_latency  # Store configured page fault latency (cycles). 
        self.record_trace = bool(record_trace)  # Store whether to keep per-access trace rows in memory. 

        self._time = 0  # Global logical time used for LRU/FIFO timestamps for pages. 

        self.total_cycles = 0  # Accumulate simulated cycles for all accesses. 
        self.accesses = 0  # Count total accesses for average-cycle computation. 
        self.page_faults = 0  # Count page faults for reporting. 
        self.page_evictions = 0  # Count page evictions due to limited frames. 
        self.disk_writes = 0  # Count "disk writes" when evicting dirty pages (teaching simplification). 

        self.trace: List[VMTraceRow] = []  # Store per-access outcomes for optional trace printing (when enabled). 

    def _split_va(self, virtual_address: int) -> Tuple[int, int]:  # Split VA into VPN and offset. 
        vpn = virtual_address >> self.offset_bits  # Extract VPN by shifting away the offset bits. 
        offset_mask = (1 << self.offset_bits) - 1  # Build a mask selecting the offset bits. 
        offset = virtual_address & offset_mask  # Extract offset using bitwise AND with the mask. 
        return vpn, offset  # Return (vpn, offset) pair to caller. 

    def _pt_walk_cycles(self) -> int:  # Compute page table walk cycles for a TLB miss. 
        return self.pt_levels * self.pt_level_latency  # Model multi-level walk as linear cost per level. 

    def _get_or_create_pte(self, vpn: int) -> PageTableEntry:  # Ensure a PTE object exists for a VPN. 
        if vpn not in self.page_table:  # Create PTE lazily because real page tables are sparse/allocated on demand. 
            self.page_table[vpn] = PageTableEntry(valid=False, ppn=None)  # Start as non-resident (invalid). 
        return self.page_table[vpn]  # Return PTE reference so caller can read/modify it. 

    def _select_page_victim_vpn(self) -> int:  # Select which resident VPN to evict when frames are full. 
        resident_vpns = [vpn for vpn, pte in self.page_table.items() if pte.valid]  # List all resident pages. 
        if not resident_vpns:  # Guard against impossible state (no resident pages but no free frames). 
            raise RuntimeError("no resident pages available for eviction")  # Fail loudly because simulator state is inconsistent. 

        if self.page_replacement == "fifo":  # FIFO evicts the page that has been resident the longest. 
            oldest_vpn = resident_vpns[0]  # Initialize victim as the first resident VPN. 
            oldest_time = self.page_table[oldest_vpn].inserted_at  # Initialize with first resident page's inserted time. 
            for vpn in resident_vpns:  # Scan all resident VPNs to find smallest inserted_at timestamp. 
                if self.page_table[vpn].inserted_at < oldest_time:  # Smaller inserted_at means older resident page. 
                    oldest_vpn = vpn  # Update victim VPN to this older page. 
                    oldest_time = self.page_table[vpn].inserted_at  # Update oldest timestamp tracker. 
            return oldest_vpn  # Return chosen victim VPN for eviction. 

        lru_vpn = resident_vpns[0]  # Initialize victim as the first resident VPN. 
        lru_time = self.page_table[lru_vpn].last_used  # Initialize with first resident page's last-used time. 
        for vpn in resident_vpns:  # Scan all resident VPNs to find smallest last_used timestamp. 
            if self.page_table[vpn].last_used < lru_time:  # Smaller last_used means less recently used page. 
                lru_vpn = vpn  # Update victim VPN to this less recently used page. 
                lru_time = self.page_table[vpn].last_used  # Update LRU timestamp tracker. 
        return lru_vpn  # Return chosen victim VPN for eviction. 

    def _evict_page(self) -> int:  # Evict one resident page and return the freed PPN. 
        victim_vpn = self._select_page_victim_vpn()  # Select victim VPN according to configured replacement policy. 
        victim_pte = self.page_table[victim_vpn]  # Get victim PTE so we can update its fields. 
        if victim_pte.ppn is None:  # Guard against inconsistent state where valid page has no PPN. 
            raise RuntimeError("victim page has no ppn")  # Fail loudly because simulator state is inconsistent. 

        self.page_evictions += 1  # Increment page eviction counter for reporting. 
        if victim_pte.dirty:  # Dirty pages must be written back to disk (teaching simplification). 
            self.disk_writes += 1  # Count one disk write for the dirty victim page. 

        freed_ppn = victim_pte.ppn  # Save PPN to reuse for the new page. 
        victim_pte.valid = False  # Mark victim non-resident (invalid) in the page table. 
        victim_pte.ppn = None  # Clear PPN because the page is no longer resident. 
        victim_pte.dirty = False  # Clear dirty because the page has been written back / no longer tracked in memory. 

        self.tlb.invalidate(victim_vpn)  # Invalidate TLB entry to prevent stale translations after eviction. 
        if freed_ppn in self.ppn_to_vpn:  # Ensure reverse mapping exists before removing it. 
            del self.ppn_to_vpn[freed_ppn]  # Remove reverse mapping because frame is now free. 

        return freed_ppn  # Return freed frame number so fault handler can reuse it immediately. 

    def _allocate_frame_for_vpn(self, vpn: int) -> Tuple[int, Optional[int]]:  # Allocate a frame for vpn; return (ppn, evicted_vpn). 
        if self.free_frames:  # Prefer free frames to avoid evictions when possible. 
            ppn = self.free_frames.pop(0)  # Pop the first free frame for deterministic behavior. 
            return ppn, None  # No eviction occurred, so evicted_vpn is None. 

        evicted_vpn = self._select_page_victim_vpn()  # Determine which VPN will be evicted (for trace reporting). 
        ppn = self._evict_page()  # Evict victim and obtain freed PPN to reuse. 
        return ppn, evicted_vpn  # Return allocated PPN and which VPN was evicted. 

    def access(self, virtual_address: int, is_write: bool) -> int:  # Perform one VM access; return physical address. 
        self._time += 1  # Advance global time for LRU/FIFO tracking in page table metadata. 
        self.accesses += 1  # Increment access counter for average-cycle calculations. 

        vpn, offset = self._split_va(virtual_address)  # Split VA into VPN and offset components. 
        cycles = 0  # Accumulate cycles for this access (translation + fault handling only). 

        tlb_hit = False  # Track whether the TLB produced the translation. 
        pt_hit = False  # Track whether the page table had the page resident. 
        page_fault = False  # Track whether a page fault occurred. 
        evicted_vpn: Optional[int] = None  # Track which VPN was evicted (if any) for trace printing. 

        tlb_entry = self.tlb.lookup(vpn)  # Attempt translation via TLB first. 
        if tlb_entry is not None:  # TLB hit path: translation found in TLB. 
            tlb_hit = True  # Mark TLB hit for trace and statistics. 
            cycles += self.tlb_hit_latency  # Add TLB hit latency (fast path). 

            pte = self._get_or_create_pte(vpn)  # Get PTE to update dirty/recency metadata consistently. 
            pte.valid = True  # Keep PTE valid because TLB hit implies resident translation in this model. 
            pte.ppn = tlb_entry.ppn  # Keep PTE's PPN consistent with TLB translation. 
            pte.last_used = self._time  # Update page recency because it was accessed. 
            if is_write:  # Apply write semantics for dirty tracking. 
                pte.dirty = True  # Mark page dirty in page table on write. 
                tlb_entry.dirty = True  # Mark TLB entry dirty as well (teaching simplification). 
        else:  # TLB miss path: must consult the page table (and possibly fault). 
            cycles += self._pt_walk_cycles()  # Add page-table-walk latency on TLB miss. 
            pte = self._get_or_create_pte(vpn)  # Get (or create) page table entry for this VPN. 

            if pte.valid and pte.ppn is not None:  # Page table hit: translation exists and page is resident. 
                pt_hit = True  # Mark PT hit for trace printing. 
                pte.last_used = self._time  # Update recency because it was accessed. 
                if is_write:  # Apply write semantics for dirty tracking. 
                    pte.dirty = True  # Mark dirty because this access modifies the page. 
                self.tlb.insert(vpn=vpn, ppn=pte.ppn, dirty=pte.dirty)  # Insert translation into TLB for future hits. 
            else:  # Page fault: page not resident, must allocate a frame and "load" the page. 
                page_fault = True  # Mark page fault for trace printing. 
                self.page_faults += 1  # Increment page fault counter for reporting. 
                cycles += self.page_fault_latency  # Add page fault service latency (disk + OS in teaching model). 

                ppn, evicted_vpn = self._allocate_frame_for_vpn(vpn)  # Allocate a frame, evicting if necessary. 
                self.ppn_to_vpn[ppn] = vpn  # Record reverse mapping so future evictions can find victim VPNs. 

                pte.valid = True  # Mark page resident after fault handling. 
                pte.ppn = ppn  # Store assigned physical frame number. 
                pte.inserted_at = self._time  # Record insertion time for FIFO page replacement decisions. 
                pte.last_used = self._time  # Record last use time for LRU page replacement decisions. 
                pte.dirty = bool(is_write)  # Newly loaded page is dirty only if the faulting access is a write. 

                self.tlb.insert(vpn=vpn, ppn=ppn, dirty=pte.dirty)  # Insert translation into TLB after fault handling. 

        ppn_final = self._get_or_create_pte(vpn).ppn  # Read back final PPN from PTE so translation is consistent. 
        if ppn_final is None:  # Guard against impossible state where translation path did not produce a PPN. 
            raise RuntimeError("translation produced no ppn")  # Fail loudly because simulator state is inconsistent. 

        physical_address = (ppn_final << self.offset_bits) | offset  # Combine PPN and offset to produce PA. 
        self.total_cycles += cycles  # Accumulate total cycles across all accesses for reporting. 

        if self.record_trace:  # Only store per-access trace rows when explicitly enabled (saves memory on big traces). 
            self.trace.append(  # Record trace row for optional printing and debugging. 
                VMTraceRow(  # Construct a trace row with all fields needed for understanding the outcome. 
                    va=virtual_address,  # Store original virtual address. 
                    vpn=vpn,  # Store extracted VPN. 
                    offset=offset,  # Store extracted offset. 
                    is_write=is_write,  # Store operation type. 
                    tlb_hit=tlb_hit,  # Store whether translation hit in TLB. 
                    pt_hit=pt_hit or tlb_hit,  # Consider PT hit implied when TLB hit in this simplified model. 
                    page_fault=page_fault,  # Store whether a page fault occurred. 
                    evicted_vpn=evicted_vpn,  # Store which VPN was evicted, if any. 
                    pa=physical_address,  # Store computed physical address. 
                    cycles=cycles,  # Store cycles spent for this access. 
                )
            )

        return physical_address  # Return physical address so callers can chain into cache simulation if desired. 

    def average_cycles(self) -> float:  # Compute average cycles per access for reporting. 
        return 0.0 if self.accesses == 0 else self.total_cycles / self.accesses  # Avoid division by zero for empty traces. 


def build_arg_parser() -> argparse.ArgumentParser:  # Build CLI parser for trace-driven VM simulation. 
    parser = argparse.ArgumentParser(  # Create a parser with a short description for `--help`. 
        description="Virtual memory trace simulator (TLB + Page Table + page replacement).",  # CLI help description. 
    )
    parser.add_argument("--virtual-bits", type=int, default=32, help="Virtual address width in bits (default: 32).")  # VA width. 
    parser.add_argument("--physical-bits", type=int, default=32, help="Physical address width in bits (default: 32).")  # PA width. 
    parser.add_argument("--page-size", type=int, default=4096, help="Page size in bytes (power of two) (default: 4096).")  # Page size. 

    parser.add_argument("--tlb-entries", type=int, default=16, help="Number of TLB entries (default: 16).")  # TLB capacity. 
    parser.add_argument("--tlb-policy", choices=["lru", "fifo"], default="lru", help="TLB replacement policy (default: lru).")  # TLB repl. 

    parser.add_argument("--num-frames", type=int, default=8, help="Number of physical frames available (default: 8).")  # Frame limit. 
    parser.add_argument("--page-policy", choices=["lru", "fifo"], default="lru", help="Page replacement policy (default: lru).")  # Page repl. 

    parser.add_argument("--pt-levels", type=int, default=2, help="Number of page table levels (default: 2).")  # PT depth. 
    parser.add_argument("--tlb-hit-latency", type=int, default=1, help="TLB hit latency in cycles (default: 1).")  # TLB hit cost. 
    parser.add_argument("--pt-level-latency", type=int, default=50, help="Per-level PT walk latency in cycles (default: 50).")  # PT cost. 
    parser.add_argument("--page-fault-latency", type=int, default=1000000, help="Page fault latency in cycles (default: 1000000).")  # PF cost. 

    input_group = parser.add_mutually_exclusive_group(required=True)  # Require exactly one input source for traces. 
    input_group.add_argument("--addresses", nargs="+", help="Access sequence tokens (supports r:/w: and 0x..).")  # CLI sequence. 
    input_group.add_argument("--addr-file", help="Path to a trace file (supports '#' comments).")  # File-based sequence. 

    parser.add_argument("--trace", action="store_true", help="Print per-access trace table.")  # Toggle verbose trace output. 
    parser.add_argument("--max-trace", type=int, default=200, help="Max trace rows to print (default: 200).")  # Limit output volume. 

    return parser  # Return configured parser to the caller. 


def print_trace_rows(rows: List[VMTraceRow], max_rows: int) -> None:  # Print a formatted trace table. 
    to_print = rows if max_rows is None else rows[:max_rows]  # Apply optional truncation for readability. 
    print("\nTrace (VA -> PA)")  # Print a section header for the trace table. 
    print("-" * 120)  # Print a divider sized to table width. 
    print(f"{'VA':>10} | {'Op':>2} | {'VPN':>8} | {'TLB':>4} | {'PT':>4} | {'PF':>2} | {'EvictVPN':>10} | {'PA':>10} | {'Cycles':>8}")  # Header. 
    print("-" * 120)  # Print divider between header and rows. 
    for row in to_print:  # Print each row in a consistent, readable format. 
        op_text = "W" if row.is_write else "R"  # Render operation as a compact code. 
        tlb_text = "Hit" if row.tlb_hit else "Miss"  # Render TLB outcome. 
        pt_text = "Hit" if row.pt_hit else "Miss"  # Render PT outcome. 
        pf_text = "Y" if row.page_fault else "N"  # Render page fault flag. 
        evict_text = "-" if row.evicted_vpn is None else f"{row.evicted_vpn:#x}"  # Render evicted VPN if present. 
        print(f"{row.va:>10} | {op_text:>2} | {row.vpn:>8} | {tlb_text:>4} | {pt_text:>4} | {pf_text:>2} | {evict_text:>10} | {row.pa:>10} | {row.cycles:>8}")  # Row. 
    print("-" * 120)  # Close the table with a divider. 


def main() -> None:  # CLI entry point. 
    parser = build_arg_parser()  # Build CLI parser for argument handling. 
    args = parser.parse_args()  # Parse argv into a structured namespace. 

    if args.addresses is not None:  # Parse access events from CLI tokens when provided. 
        accesses = parse_accesses_from_tokens(args.addresses)  # Convert tokens into structured AccessEvent list. 
    else:  # Otherwise, parse access events from the provided file. 
        accesses = parse_accesses_from_file(args.addr_file)  # Load and parse file-based access events. 

    sim = VirtualMemorySimulator(  # Construct the simulator with user-configured geometry and policies. 
        virtual_bits=args.virtual_bits,  # Pass configured virtual address width. 
        physical_bits=args.physical_bits,  # Pass configured physical address width. 
        page_size=args.page_size,  # Pass configured page size for VPN/offset extraction. 
        tlb_entries=args.tlb_entries,  # Pass configured TLB capacity. 
        tlb_replacement=args.tlb_policy,  # Pass configured TLB replacement policy. 
        num_frames=args.num_frames,  # Pass configured physical frame count. 
        page_replacement=args.page_policy,  # Pass configured page replacement policy. 
        pt_levels=args.pt_levels,  # Pass configured page table levels for latency model. 
        tlb_hit_latency=args.tlb_hit_latency,  # Pass configured TLB hit latency. 
        pt_level_latency=args.pt_level_latency,  # Pass configured PT per-level latency. 
        page_fault_latency=args.page_fault_latency,  # Pass configured page fault latency. 
        record_trace=bool(args.trace),  # Record per-access rows only when user requests trace output (saves memory). 
    )

    for access in accesses:  # Run the trace in order so temporal locality is preserved. 
        sim.access(virtual_address=access.address, is_write=access.is_write)  # Execute each access event. 

    print("\nSummary")  # Print a concise summary section header. 
    print("-" * 60)  # Print divider for readability. 
    print(f"Accesses: {sim.accesses}")  # Print total number of accesses processed. 
    print(f"TLB hits: {sim.tlb.hits}, TLB misses: {sim.tlb.misses}, TLB hit rate: {sim.tlb.hit_rate():.2%}")  # TLB stats. 
    print(f"TLB evictions: {sim.tlb.evictions}")  # Print how often TLB replacements occurred. 
    print(f"Page faults: {sim.page_faults}")  # Print number of page faults (non-resident pages). 
    print(f"Page evictions: {sim.page_evictions} (dirty disk writes: {sim.disk_writes})")  # Print page replacement stats. 
    print(f"Total cycles (model): {sim.total_cycles}")  # Print total simulated cycles for trace. 
    print(f"Average cycles/access: {sim.average_cycles():.2f}")  # Print average translation cost per access. 

    if args.trace:  # Conditionally print the trace table when requested. 
        print_trace_rows(sim.trace, max_rows=args.max_trace)  # Print trace rows with optional truncation. 


if __name__ == "__main__":  # Run main only when executed as a script. 
    main()  # Execute CLI entry point. 
