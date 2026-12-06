"""CHIP-8 virtual machine for COMP 3021 Team B.

Implements the instruction set in the project brief plus Team B's 8XY9:
VX = number of set bits in VY.
"""
from __future__ import annotations

import random
from pathlib import Path

FONT = [
    0xF0, 0x90, 0x90, 0x90, 0xF0,  # 0
    0x20, 0x60, 0x20, 0x20, 0x70,  # 1
    0xF0, 0x10, 0xF0, 0x80, 0xF0,  # 2
    0xF0, 0x10, 0xF0, 0x10, 0xF0,  # 3
    0x90, 0x90, 0xF0, 0x10, 0x10,  # 4
    0xF0, 0x80, 0xF0, 0x10, 0xF0,  # 5
    0xF0, 0x80, 0xF0, 0x90, 0xF0,  # 6
    0xF0, 0x10, 0x20, 0x40, 0x40,  # 7
    0xF0, 0x90, 0xF0, 0x90, 0xF0,  # 8
    0xF0, 0x90, 0xF0, 0x10, 0xF0,  # 9
    0xF0, 0x90, 0xF0, 0x90, 0x90,  # A
    0xE0, 0x90, 0xE0, 0x90, 0xE0,  # B
    0xF0, 0x80, 0x80, 0x80, 0xF0,  # C
    0xE0, 0x90, 0x90, 0x90, 0xE0,  # D
    0xF0, 0x80, 0xF0, 0x80, 0xF0,  # E
    0xF0, 0x80, 0xF0, 0x80, 0x80,  # F
]

KEY_MAP = {
    "1": 0x1, "2": 0x2, "3": 0x3, "4": 0xC,
    "q": 0x4, "w": 0x5, "e": 0x6, "r": 0xD,
    "a": 0x7, "s": 0x8, "d": 0x9, "f": 0xE,
    "z": 0xA, "x": 0x0, "c": 0xB, "v": 0xF,
}


class CHIP8:
    WIDTH = 64
    HEIGHT = 32
    START_ADDRESS = 0x200

    def __init__(self, seed: int | None = None):
        self.memory = bytearray(4096)
        self.V = [0] * 16
        self.I = 0
        self.PC = self.START_ADDRESS
        self.stack: list[int] = []
        self.delay_timer = 0
        self.sound_timer = 0
        self.display = [[0] * self.WIDTH for _ in range(self.HEIGHT)]
        self.keys = [0] * 16
        self.rng = random.Random(seed)
        self.running = True
        self.waiting_register: int | None = None
        self.instruction_count = 0
        self.trace_enabled = False
        # Address trace for week 3 cache work: (R/W, address)
        self.memory_trace: list[tuple[str, int]] = []
        self.memory[0x50:0x50 + len(FONT)] = bytes(FONT)

    def reset(self):
        """Reset machine state and reload the built-in font."""
        self.__init__()

    def load_game(self, filename: str | Path):
        data = Path(filename).read_bytes()
        if len(data) > len(self.memory) - self.START_ADDRESS:
            raise ValueError("ROM is too large to fit in CHIP-8 memory.")
        self.memory[self.START_ADDRESS:self.START_ADDRESS + len(data)] = data
        self.PC = self.START_ADDRESS

    def set_key(self, key: int, pressed: bool):
        if 0 <= key < 16:
            self.keys[key] = 1 if pressed else 0

    def _read(self, address: int) -> int:
        address &= 0xFFF
        self.memory_trace.append(("R", address))
        return self.memory[address]

    def _write(self, address: int, value: int):
        address &= 0xFFF
        self.memory_trace.append(("W", address))
        self.memory[address] = value & 0xFF

    def fetch_opcode(self) -> int:
        if self.PC < 0 or self.PC + 1 >= len(self.memory):
            raise RuntimeError(f"Program counter out of range: {self.PC:#05x}")
        high = self._read(self.PC)
        low = self._read(self.PC + 1)
        opcode = (high << 8) | low
        self.PC += 2
        return opcode

    def tick_timers(self):
        if self.delay_timer > 0:
            self.delay_timer -= 1
        if self.sound_timer > 0:
            self.sound_timer -= 1

    def step(self):
        """Fetch, decode and execute one instruction."""
        if not self.running or self.waiting_register is not None:
            return None

        old_pc = self.PC
        opcode = self.fetch_opcode()
        self.instruction_count += 1

        x = (opcode >> 8) & 0xF
        y = (opcode >> 4) & 0xF
        n = opcode & 0xF
        nn = opcode & 0xFF
        nnn = opcode & 0xFFF
        top = (opcode >> 12) & 0xF

        if self.trace_enabled:
            print(f"PC={old_pc:03X} OP={opcode:04X} "
                  f"V=" + " ".join(f"{v:02X}" for v in self.V) +
                  f" I={self.I:03X}")

        if opcode == 0x00E0:                       # CLS
            self.display = [[0] * self.WIDTH for _ in range(self.HEIGHT)]

        elif opcode == 0x00EE:                     # RET
            if not self.stack:
                raise RuntimeError("Stack underflow on 00EE")
            self.PC = self.stack.pop()

        elif top == 0x0:                           # 0NNN: ignore
            pass

        elif top == 0x1:                           # JP addr
            self.PC = nnn

        elif top == 0x2:                           # CALL addr
            if len(self.stack) >= 16:
                raise RuntimeError("CHIP-8 stack overflow")
            self.stack.append(self.PC)
            self.PC = nnn

        elif top == 0x3:                           # SE Vx, byte
            if self.V[x] == nn:
                self.PC += 2

        elif top == 0x4:                           # SNE Vx, byte
            if self.V[x] != nn:
                self.PC += 2

        elif top == 0x5 and n == 0:                # SE Vx, Vy
            if self.V[x] == self.V[y]:
                self.PC += 2

        elif top == 0x6:                           # LD Vx, byte
            self.V[x] = nn

        elif top == 0x7:                           # ADD Vx, byte (no carry)
            self.V[x] = (self.V[x] + nn) & 0xFF

        elif top == 0x8:
            sub = n
            if sub == 0x0:                         # LD Vx, Vy
                self.V[x] = self.V[y]
            elif sub == 0x1:                       # OR
                self.V[x] = self.V[x] | self.V[y]
                self.V[0xF] = 0
            elif sub == 0x2:                       # AND
                self.V[x] = self.V[x] & self.V[y]
                self.V[0xF] = 0
            elif sub == 0x3:                       # XOR
                self.V[x] = self.V[x] ^ self.V[y]
                self.V[0xF] = 0
            elif sub == 0x4:                       # ADD with carry
                result = self.V[x] + self.V[y]
                self.V[0xF] = 1 if result > 0xFF else 0
                self.V[x] = result & 0xFF
            elif sub == 0x5:                       # SUB Vx - Vy
                vx, vy = self.V[x], self.V[y]
                self.V[0xF] = 1 if vx >= vy else 0
                self.V[x] = (vx - vy) & 0xFF
            elif sub == 0x6:                       # SHR Vy (brief's rule)
                value = self.V[y]
                self.V[0xF] = value & 1
                self.V[x] = value >> 1
            elif sub == 0x7:                       # SUBN Vy - Vx
                vx, vy = self.V[x], self.V[y]
                self.V[0xF] = 1 if vy >= vx else 0
                self.V[x] = (vy - vx) & 0xFF
            elif sub == 0x9:                       # TEAM B: population count
                self.V[x] = bin(self.V[y]).count("1")
            elif sub == 0xE:                       # SHL Vy (brief's rule)
                value = self.V[y]
                self.V[0xF] = (value >> 7) & 1
                self.V[x] = (value << 1) & 0xFF
            else:
                raise ValueError(f"Unsupported 8XYN opcode: {opcode:04X}")

        elif top == 0x9 and n == 0:                # SNE Vx, Vy
            if self.V[x] != self.V[y]:
                self.PC += 2

        elif top == 0xA:                           # LD I, addr
            self.I = nnn

        elif top == 0xB:                           # JP V0, addr
            self.PC = (nnn + self.V[0]) & 0xFFF

        elif top == 0xC:                           # RND
            self.V[x] = self.rng.randrange(256) & nn

        elif top == 0xD:                           # DRW Vx, Vy, nibble
            self.V[0xF] = 0
            for row in range(n):
                sprite = self._read(self.I + row)
                for bit in range(8):
                    if sprite & (0x80 >> bit):
                        px = self.V[x] + bit
                        py = self.V[y] + row
                        # The project brief says pixels beyond any screen edge are cut off.
                        if px >= self.WIDTH or py >= self.HEIGHT:
                            continue
                        if self.display[py][px]:
                            self.V[0xF] = 1
                        self.display[py][px] ^= 1

        elif top == 0xE:
            key = self.V[x] & 0xF
            if nn == 0x9E and self.keys[key]:
                self.PC += 2
            elif nn == 0xA1 and not self.keys[key]:
                self.PC += 2
            elif nn not in (0x9E, 0xA1):
                raise ValueError(f"Unsupported EXNN opcode: {opcode:04X}")

        elif top == 0xF:
            if nn == 0x07:                         # LD Vx, DT
                self.V[x] = self.delay_timer
            elif nn == 0x0A:                       # LD Vx, K
                pressed = [i for i, state in enumerate(self.keys) if state]
                if pressed:
                    self.V[x] = pressed[0]
                else:
                    self.PC -= 2
                    self.waiting_register = x
            elif nn == 0x15:                       # LD DT, Vx
                self.delay_timer = self.V[x]
            elif nn == 0x18:                       # LD ST, Vx
                self.sound_timer = self.V[x]
            elif nn == 0x1E:                       # ADD I, Vx
                self.I = (self.I + self.V[x]) & 0xFFFF
            elif nn == 0x29:                       # LD F, Vx
                self.I = 0x50 + (self.V[x] & 0xF) * 5
            elif nn == 0x33:                       # BCD
                value = self.V[x]
                self._write(self.I, value // 100)
                self._write(self.I + 1, (value // 10) % 10)
                self._write(self.I + 2, value % 10)
            elif nn == 0x55:                       # Store V0..Vx
                for register in range(x + 1):
                    self._write(self.I + register, self.V[register])
            elif nn == 0x65:                       # Load V0..Vx
                for register in range(x + 1):
                    self.V[register] = self._read(self.I + register)
            else:
                raise ValueError(f"Unsupported FXNN opcode: {opcode:04X}")

        else:
            raise ValueError(f"Unknown opcode: {opcode:04X}")

        return opcode

    def key_down(self, key: int):
        self.set_key(key, True)
        if self.waiting_register is not None:
            self.V[self.waiting_register] = key
            self.waiting_register = None
            self.PC+=2

    def key_up(self, key: int):
        self.set_key(key, False)
