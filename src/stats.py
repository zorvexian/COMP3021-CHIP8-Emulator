import array
import json
from pathlib import Path


def _vr(index):
    return f"V{index:X}"


class Stats:
    def __init__(self):
        self.addrs = array.array("H")
        self.prev_writes = set()
        self.frames = 0
        self.ic = 0
        self.arithmetic = 0
        self.data = 0
        self.control = 0
        self.cycles = 0
        self.taken_jumps = 0
        self.taken_skips = 0
        self.calls = 0
        self.returns = 0
        self.stalls = 0

    def access(self, addr):
        self.addrs.append(addr & 0xFFF)

    def note(self, cpu, opcode):
        reads, writes, kind, cycles, taken = describe(cpu, opcode)
        if reads & self.prev_writes:
            self.stalls += 1
        self.prev_writes = writes
        self.ic += 1
        self.cycles += cycles
        if kind == "arith":
            self.arithmetic += 1
        elif kind == "data":
            self.data += 1
        else:
            self.control += 1
        if kind == "jump" and taken:
            self.taken_jumps += 1
        elif kind == "skip" and taken:
            self.taken_skips += 1
        elif kind == "call":
            self.calls += 1
        elif kind == "ret":
            self.returns += 1

    def to_dict(self):
        ic = self.ic or 1
        lost = 2 * (self.taken_jumps + self.taken_skips)
        pipeline_cycles = self.ic + lost + self.stalls
        return {
            "frames": self.frames,
            "ic": self.ic,
            "arithmetic": self.arithmetic,
            "data": self.data,
            "control": self.control,
            "cycles": self.cycles,
            "cpi": self.cycles / ic,
            "cpu_time_s": self.cycles * 1e-6,
            "taken_jumps": self.taken_jumps,
            "taken_skips": self.taken_skips,
            "calls": self.calls,
            "returns": self.returns,
            "stalls": self.stalls,
            "pipeline_lost": lost,
            "pipeline_cycles": pipeline_cycles,
            "pipeline_cpi": pipeline_cycles / ic,
            "pipeline_cpu_time_s": pipeline_cycles * 1e-6,
            "trace_length": len(self.addrs),
        }

    def save(self, prefix):
        prefix = Path(prefix)
        prefix.parent.mkdir(parents=True, exist_ok=True)
        prefix.with_suffix(".json").write_text(json.dumps(self.to_dict(), indent=2))
        prefix.with_suffix(".trace").write_bytes(self.addrs.tobytes())


def describe(cpu, opcode):
    hi = (opcode & 0xF000) >> 12
    x = (opcode & 0x0F00) >> 8
    y = (opcode & 0x00F0) >> 4
    n = opcode & 0x000F
    nn = opcode & 0x00FF
    reads = set()
    writes = set()
    kind = "arith"
    cycles = 1
    taken = False

    if opcode == 0x00EE:
        kind, cycles, taken = "ret", 3, True
    elif hi == 0x1:
        kind, cycles, taken = "jump", 2, True
    elif hi == 0x2:
        kind, cycles, taken = "call", 3, True
    elif hi == 0x3:
        kind, cycles = "skip", 2
        reads.add(_vr(x))
        taken = cpu.V[x] == nn
    elif hi == 0x4:
        kind, cycles = "skip", 2
        reads.add(_vr(x))
        taken = cpu.V[x] != nn
    elif hi == 0x5 and n == 0:
        kind, cycles = "skip", 2
        reads.update((_vr(x), _vr(y)))
        taken = cpu.V[x] == cpu.V[y]
    elif hi == 0x6:
        writes.add(_vr(x))
    elif hi == 0x7:
        reads.add(_vr(x))
        writes.add(_vr(x))
    elif hi == 0x8:
        if n == 0x0:
            reads.add(_vr(y))
            writes.add(_vr(x))
        elif n in (0x1, 0x2, 0x3, 0x4, 0x5, 0x7):
            reads.update((_vr(x), _vr(y)))
            writes.update((_vr(x), "VF"))
        elif n in (0x6, 0xE):
            reads.add(_vr(y))
            writes.update((_vr(x), "VF"))
        elif n == 0x9:
            reads.add(_vr(y))
            writes.add(_vr(x))
    elif hi == 0x9 and n == 0:
        kind, cycles = "skip", 2
        reads.update((_vr(x), _vr(y)))
        taken = cpu.V[x] != cpu.V[y]
    elif hi == 0xA:
        writes.add("I")
    elif hi == 0xB:
        kind, cycles, taken = "jump", 2, True
        reads.add("V0")
    elif hi == 0xC:
        writes.add(_vr(x))
    elif hi == 0xD:
        kind = "data"
        cycles = 1 + 2 * n
        reads.update((_vr(x), _vr(y), "I"))
        writes.add("VF")
    elif hi == 0xE and nn == 0x9E:
        kind, cycles = "skip", 2
        reads.add(_vr(x))
        taken = cpu.keys[cpu.V[x] & 0xF]
    elif hi == 0xE and nn == 0xA1:
        kind, cycles = "skip", 2
        reads.add(_vr(x))
        taken = not cpu.keys[cpu.V[x] & 0xF]
    elif hi == 0xF and nn == 0x07:
        writes.add(_vr(x))
    elif hi == 0xF and nn == 0x0A:
        writes.add(_vr(x))
    elif hi == 0xF and nn in (0x15, 0x18):
        reads.add(_vr(x))
    elif hi == 0xF and nn == 0x1E:
        reads.update((_vr(x), "I"))
        writes.add("I")
    elif hi == 0xF and nn == 0x29:
        reads.add(_vr(x))
        writes.add("I")
    elif hi == 0xF and nn == 0x33:
        kind = "data"
        cycles = 1 + 3
        reads.update((_vr(x), "I"))
    elif hi == 0xF and nn in (0x55, 0x65):
        kind = "data"
        cycles = 1 + (x + 1)
        reads.add("I")
        writes.add("I")
        for i in range(x + 1):
            if nn == 0x55:
                reads.add(_vr(i))
            else:
                writes.add(_vr(i))
    return reads, writes, kind, cycles, taken