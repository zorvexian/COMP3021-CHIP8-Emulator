import random

FONT = [
    0xF0, 0x90, 0x90, 0x90, 0xF0,
    0x20, 0x60, 0x20, 0x20, 0x70,
    0xF0, 0x10, 0xF0, 0x80, 0xF0,
    0xF0, 0x10, 0xF0, 0x10, 0xF0,
    0x90, 0x90, 0xF0, 0x10, 0x10,
    0xF0, 0x80, 0xF0, 0x10, 0xF0,
    0xF0, 0x80, 0xF0, 0x90, 0xF0,
    0xF0, 0x10, 0x20, 0x40, 0x40,
    0xF0, 0x90, 0xF0, 0x90, 0xF0,
    0xF0, 0x90, 0xF0, 0x10, 0xF0,
    0xF0, 0x90, 0xF0, 0x90, 0x90,
    0xE0, 0x90, 0xE0, 0x90, 0xE0,
    0xF0, 0x80, 0x80, 0x80, 0xF0,
    0xE0, 0x90, 0x90, 0x90, 0xE0,
    0xF0, 0x80, 0xF0, 0x80, 0xF0,
    0xF0, 0x80, 0xF0, 0x80, 0x80,
]


class Chip8:
    WIDTH = 64
    HEIGHT = 32
    FONT_ADDR = 0x050
    PROGRAM_START = 0x200

    def __init__(self, trace=False, stats=None):
        self.memory = [0] * 4096
        self.V = [0] * 16
        self.I = 0
        self.pc = self.PROGRAM_START
        self.stack = []
        self.delay_timer = 0
        self.sound_timer = 0
        self.display = [[0] * self.WIDTH for _ in range(self.HEIGHT)]
        self.keys = [False] * 16
        self.trace = trace
        self.stats = stats
        self.wait_release = None
        self._load_font()

    def _touch(self, addr):
        if self.stats is not None:
            self.stats.access(addr)

    def _load_font(self):
        for offset, byte in enumerate(FONT):
            self.memory[self.FONT_ADDR + offset] = byte

    def load_rom(self, data):
        end = self.PROGRAM_START + len(data)
        if end > len(self.memory):
            raise ValueError("ROM does not fit in 4 KB")
        for offset, byte in enumerate(data):
            self.memory[self.PROGRAM_START + offset] = byte

    def reset(self, data):
        self.memory = [0] * 4096
        self.V = [0] * 16
        self.I = 0
        self.pc = self.PROGRAM_START
        self.stack = []
        self.delay_timer = 0
        self.sound_timer = 0
        self.display = [[0] * self.WIDTH for _ in range(self.HEIGHT)]
        self.keys = [False] * 16
        self.wait_release = None
        self._load_font()
        self.load_rom(data)

    def tick_timers(self):
        if self.delay_timer > 0:
            self.delay_timer -= 1
        if self.sound_timer > 0:
            self.sound_timer -= 1

    def cycle(self):
        pc = self.pc
        opcode = (self.memory[pc] << 8) | self.memory[pc + 1]
        if self.stats is not None:
            self.stats.access(pc)
            self.stats.access((pc + 1) & 0xFFF)
            self.stats.note(self, opcode)
        self.pc = (pc + 2) & 0xFFF
        if self.trace:
            regs = " ".join(f"V{i:X}={self.V[i]:02X}" for i in range(16))
            print(f"PC={pc:03X} OP={opcode:04X} I={self.I:03X} {regs}")
        self.execute(opcode)

    def execute(self, opcode):
        group = (opcode & 0xF000) >> 12
        x = (opcode & 0x0F00) >> 8
        y = (opcode & 0x00F0) >> 4
        n = opcode & 0x000F
        nn = opcode & 0x00FF
        nnn = opcode & 0x0FFF

        if group == 0x0:
            self._group0(opcode)
        elif group == 0x1:
            self.pc = nnn
        elif group == 0x2:
            self._call(nnn)
        elif group == 0x3:
            if self.V[x] == nn:
                self._skip()
        elif group == 0x4:
            if self.V[x] != nn:
                self._skip()
        elif group == 0x5:
            if n == 0 and self.V[x] == self.V[y]:
                self._skip()
        elif group == 0x6:
            self.V[x] = nn
        elif group == 0x7:
            self.V[x] = (self.V[x] + nn) & 0xFF
        elif group == 0x8:
            self._group8(x, y, n)
        elif group == 0x9:
            if n == 0 and self.V[x] != self.V[y]:
                self._skip()
        elif group == 0xA:
            self.I = nnn
        elif group == 0xB:
            self.pc = (nnn + self.V[0]) & 0xFFF
        elif group == 0xC:
            self.V[x] = random.randint(0, 255) & nn
        elif group == 0xD:
            self._draw(x, y, n)
        elif group == 0xE:
            self._group_e(x, nn)
        elif group == 0xF:
            self._group_f(x, nn)

    def _skip(self):
        self.pc = (self.pc + 2) & 0xFFF

    def _call(self, nnn):
        if len(self.stack) >= 16:
            raise RuntimeError("stack overflow")
        self.stack.append(self.pc)
        self.pc = nnn

    def _group0(self, opcode):
        if opcode == 0x00E0:
            self.display = [[0] * self.WIDTH for _ in range(self.HEIGHT)]
        elif opcode == 0x00EE:
            if not self.stack:
                raise RuntimeError("stack underflow")
            self.pc = self.stack.pop()

    def _draw(self, x, y, n):
        x0 = self.V[x] % self.WIDTH
        y0 = self.V[y] % self.HEIGHT
        self.V[0xF] = 0
        for row in range(n):
            py = y0 + row
            if py >= self.HEIGHT:
                break
            addr = (self.I + row) & 0xFFF
            self._touch(addr)
            sprite = self.memory[addr]
            for col in range(8):
                px = x0 + col
                if px >= self.WIDTH:
                    break
                pixel_on = (sprite & (0x80 >> col)) != 0
                if not pixel_on:
                    continue
                if self.display[py][px] == 1:
                    self.V[0xF] = 1
                self.display[py][px] ^= 1

    def _group8(self, x, y, n):
        vx = self.V[x]
        vy = self.V[y]
        if n == 0x0:
            self.V[x] = vy
        elif n == 0x1:
            self.V[x] = vx | vy
            self.V[0xF] = 0
        elif n == 0x2:
            self.V[x] = vx & vy
            self.V[0xF] = 0
        elif n == 0x3:
            self.V[x] = vx ^ vy
            self.V[0xF] = 0
        elif n == 0x4:
            total = vx + vy
            self.V[x] = total & 0xFF
            self.V[0xF] = 1 if total > 0xFF else 0
        elif n == 0x5:
            self.V[x] = (vx - vy) & 0xFF
            self.V[0xF] = 1 if vx >= vy else 0
        elif n == 0x6:
            self.V[x] = vy >> 1
            self.V[0xF] = vy & 1
        elif n == 0x7:
            self.V[x] = (vy - vx) & 0xFF
            self.V[0xF] = 1 if vy >= vx else 0
        elif n == 0xE:
            self.V[x] = (vy << 1) & 0xFF
            self.V[0xF] = (vy >> 7) & 1
        elif n == 0x9:
            bits = vy
            count = 0
            while bits:
                count += bits & 1
                bits >>= 1
            self.V[x] = count

    def _group_e(self, x, nn):
        key = self.V[x] & 0xF
        if nn == 0x9E and self.keys[key]:
            self._skip()
        elif nn == 0xA1 and not self.keys[key]:
            self._skip()

    def _group_f(self, x, nn):
        if nn == 0x07:
            self.V[x] = self.delay_timer & 0xFF
        elif nn == 0x0A:
            if self.wait_release is None:
                pressed = [i for i, down in enumerate(self.keys) if down]
                if pressed:
                    self.wait_release = pressed[0]
                self.pc = (self.pc - 2) & 0xFFF
            elif self.keys[self.wait_release]:
                self.pc = (self.pc - 2) & 0xFFF
            else:
                self.V[x] = self.wait_release
                self.wait_release = None
        elif nn == 0x15:
            self.delay_timer = self.V[x]
        elif nn == 0x18:
            self.sound_timer = self.V[x]
        elif nn == 0x1E:
            self.I = (self.I + self.V[x]) & 0xFFF
        elif nn == 0x29:
            self.I = self.FONT_ADDR + (self.V[x] & 0xF) * 5
        elif nn == 0x33:
            value = self.V[x]
            digits = (value // 100, (value // 10) % 10, value % 10)
            for offset, digit in enumerate(digits):
                addr = (self.I + offset) & 0xFFF
                self._touch(addr)
                self.memory[addr] = digit
        elif nn == 0x55:
            for i in range(x + 1):
                addr = (self.I + i) & 0xFFF
                self._touch(addr)
                self.memory[addr] = self.V[i]
            self.I = (self.I + x + 1) & 0xFFF
        elif nn == 0x65:
            for i in range(x + 1):
                addr = (self.I + i) & 0xFFF
                self._touch(addr)
                self.V[i] = self.memory[addr]
            self.I = (self.I + x + 1) & 0xFFF