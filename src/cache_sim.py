MISS_PENALTY = 30
HIT_TIME = 1
SIZES = [16, 32, 64, 128, 256, 512]
BLOCKS = [2, 4, 8, 16]
WAYS = [1, 2, 4]


class Cache:
    def __init__(self, size, block, ways):
        self.block = block
        self.ways = ways
        self.num_sets = size // (block * ways)
        self.sets = [[] for _ in range(self.num_sets)]
        self.clock = 0
        self.hits = 0
        self.misses = 0

    def access(self, addr):
        block_id = (addr & 0xFFF) // self.block
        index = block_id % self.num_sets
        tag = block_id // self.num_sets
        self.clock += 1
        row = self.sets[index]
        for i, (found, _) in enumerate(row):
            if found == tag:
                row[i] = (found, self.clock)
                self.hits += 1
                return
        self.misses += 1
        if len(row) >= self.ways:
            victim = min(range(len(row)), key=lambda i: row[i][1])
            row[victim] = (tag, self.clock)
        else:
            row.append((tag, self.clock))

    @property
    def miss_rate(self):
        total = self.hits + self.misses
        return self.misses / total if total else 0.0

    @property
    def amat(self):
        return HIT_TIME + self.miss_rate * MISS_PENALTY


def valid(size, block, ways):
    return block * ways <= size and size % (block * ways) == 0


def sweep(addresses):
    rows = []
    for size in SIZES:
        for block in BLOCKS:
            for ways in WAYS:
                if not valid(size, block, ways):
                    continue
                cache = Cache(size, block, ways)
                for addr in addresses:
                    cache.access(addr)
                rows.append({
                    "size": size,
                    "block": block,
                    "ways": ways,
                    "hits": cache.hits,
                    "misses": cache.misses,
                    "miss_rate": cache.miss_rate,
                    "amat": cache.amat,
                })
    return rows