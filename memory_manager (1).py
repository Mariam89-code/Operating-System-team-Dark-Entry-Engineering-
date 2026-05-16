"""
Memory Management Module
- Fixed-size memory pool
- First-Fit allocation strategy
- Fragmentation tracking
- Memory map visualization
"""


class MemoryBlock:
    def __init__(self, start, size, pid=None):
        self.start = start
        self.size = size
        self.pid = pid  # None = free

    @property
    def end(self):
        return self.start + self.size - 1

    @property
    def is_free(self):
        return self.pid is None

    def __repr__(self):
        status = f"FREE" if self.is_free else f"PID={self.pid}"
        return f"[{self.start:#06x}-{self.end:#06x} | {self.size}KB | {status}]"


class MemoryManager:
    def __init__(self, total_kb=512):
        self.total_kb = total_kb
        # One big free block
        self.blocks = [MemoryBlock(0, total_kb)]
        self.allocations = {}  # pid -> MemoryBlock

    def allocate(self, pid, size_kb):
        """First-fit allocation"""
        for i, block in enumerate(self.blocks):
            if block.is_free and block.size >= size_kb:
                # Split block
                alloc = MemoryBlock(block.start, size_kb, pid)
                remaining = block.size - size_kb
                self.blocks[i] = alloc
                if remaining > 0:
                    self.blocks.insert(i + 1, MemoryBlock(block.start + size_kb, remaining))
                self.allocations[pid] = alloc
                return alloc.start
        return None  # OOM

    def free(self, pid):
        """Free memory allocated to a process and merge adjacent free blocks"""
        if pid not in self.allocations:
            return False
        block = self.allocations.pop(pid)
        for b in self.blocks:
            if b.pid == pid:
                b.pid = None
                break
        self._merge_free_blocks()
        return True

    def _merge_free_blocks(self):
        merged = []
        i = 0
        while i < len(self.blocks):
            curr = self.blocks[i]
            if curr.is_free and merged and merged[-1].is_free:
                # Merge with previous
                merged[-1] = MemoryBlock(merged[-1].start, merged[-1].size + curr.size)
            else:
                merged.append(MemoryBlock(curr.start, curr.size, curr.pid))
            i += 1
        self.blocks = merged

    def get_map(self):
        return list(self.blocks)

    def get_stats(self):
        used = sum(b.size for b in self.blocks if not b.is_free)
        free = sum(b.size for b in self.blocks if b.is_free)
        free_blocks = [b for b in self.blocks if b.is_free]
        frag = len(free_blocks) - 1 if len(free_blocks) > 1 else 0
        return {
            "Total Memory": f"{self.total_kb} KB",
            "Used": f"{used} KB",
            "Free": f"{free} KB",
            "Usage %": f"{(used/self.total_kb)*100:.1f}%",
            "Free Blocks": len(free_blocks),
            "Fragmentation": frag,
            "Allocations": len(self.allocations),
        }

    def render_bar(self, width=60):
        """ASCII memory bar"""
        bar = []
        for block in self.blocks:
            chars = max(1, int((block.size / self.total_kb) * width))
            if block.is_free:
                bar.append('.' * chars)
            else:
                # Use first letter of PID
                bar.append(str(block.pid % 10) * chars)
        return ''.join(bar)[:width]
