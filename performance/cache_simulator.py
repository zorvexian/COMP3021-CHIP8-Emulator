"""Small configurable cache simulator for the project's memory address trace."""
from collections import OrderedDict


class CacheSimulator:
    def __init__(self, size_bytes, block_size, associativity=1):
        if size_bytes <= 0 or block_size <= 0 or associativity <= 0:
            raise ValueError("Cache parameters must be positive.")
        if size_bytes % (block_size * associativity) != 0:
            raise ValueError("Cache size must be divisible by block_size * associativity.")
        self.block_size = block_size
        self.associativity = associativity
        self.set_count = size_bytes // (block_size * associativity)
        self.sets = [OrderedDict() for _ in range(self.set_count)]
        self.hits = 0
        self.misses = 0

    def access(self, address):
        block_number = address // self.block_size
        set_index = block_number % self.set_count
        tag = block_number // self.set_count
        cache_set = self.sets[set_index]

        if tag in cache_set:
            self.hits += 1
            cache_set.move_to_end(tag)  # LRU: most recently used at end
            return True

        self.misses += 1
        cache_set[tag] = True
        if len(cache_set) > self.associativity:
            cache_set.popitem(last=False)
        return False

    @property
    def miss_rate(self):
        total = self.hits + self.misses
        return self.misses / total if total else 0.0

    def amat(self, hit_time=1, miss_penalty=30):
        return hit_time + self.miss_rate * miss_penalty


def load_trace(filename):
    """Read lines written as: R 512 or W 1024; return addresses."""
    addresses = []
    with open(filename, "r", encoding="utf-8") as file:
        for line in file:
            parts = line.split()
            if len(parts) >= 2:
                addresses.append(int(parts[1], 0))
    return addresses


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("trace_file")
    args = parser.parse_args()
    addresses = load_trace(args.trace_file)

    print("size,block,ways,hits,misses,miss_rate,AMAT")
    for size in (16, 32, 64, 128, 256, 512):
        for block in (2, 4, 8, 16):
            for ways in (1, 2, 4):
                if size % (block * ways):
                    continue
                cache = CacheSimulator(size, block, ways)
                for address in addresses:
                    cache.access(address)
                print(f"{size},{block},{ways},{cache.hits},{cache.misses},"
                      f"{cache.miss_rate:.4f},{cache.amat():.3f}")
