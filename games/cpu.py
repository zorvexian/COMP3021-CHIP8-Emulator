import random


class Chip8:
    def __init__(self):
        # 4 KB memory
        self.memory = [0] * 4096

        # 16 general-purpose 8-bit registers
        self.V = [0] * 16

        # Index register and program counter
        self.I = 0
        self.PC = 0x200

        # Stack
        self.stack = []
        
        # Timers
        self.delay_timer = 0
        self.sound_timer = 0

        # Display: 64 x 32 pixels
        self.display = [[0] * 64 for _ in range(32)]

        # 16-key keypad
        self.keys = [0] * 16

        # CPU debugging
        self.trace = False
        self.instruction_count = 0

        # Font data
        self.font = [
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
            0xF0, 0x80, 0xF0, 0x80, 0x80   # F
        ]

        # Load font at address 0x050
        for i, value in enumerate(self.font):
            self.memory[0x050 + i] = value

    def load_rom(self, filename):
        """Load a CHIP-8 game into memory starting at 0x200."""
        with open(filename, "rb") as file:
            rom = file.read()

        if len(rom) > 4096 - 0x200:
            raise ValueError("ROM is too large for CHIP-8 memory.")

        for i, byte in enumerate(rom):
            self.memory[0x200 + i] = byte

        self.PC = 0x200

    def fetch(self):
        """Fetch a 2-byte opcode."""
        if self.PC < 0 or self.PC + 1 >= 4096:
            raise RuntimeError("Program counter outside memory.")

        opcode = (self.memory[self.PC] << 8) | self.memory[self.PC + 1]
        self.PC += 2
        return opcode

    def execute(self, opcode):
        """Decode and execute one CHIP-8 instruction."""

        X = (opcode >> 8) & 0xF
        Y = (opcode >> 4) & 0xF
        N = opcode & 0xF
        NN = opcode & 0xFF
        NNN = opcode & 0xFFF

        old_pc = self.PC - 2

        if self.trace:
            print(
                f"PC={old_pc:03X} OPCODE={opcode:04X} "
                f"V={[hex(v) for v in self.V]}"
            )

        self.instruction_count += 1

        # 00E0: Clear screen
        if opcode == 0x00E0:
            self.display = [[0] * 64 for _ in range(32)]

        # 00EE: Return from subroutine
        elif opcode == 0x00EE:
            if not self.stack:
                raise RuntimeError("Stack underflow")
            self.PC = self.stack.pop()

        # 0NNN: Ignore
        elif (opcode & 0xF000) == 0x0000:
            pass

        # 1NNN: Jump
        elif (opcode & 0xF000) == 0x1000:
            self.PC = NNN

        # 2NNN: Call subroutine
        elif (opcode & 0xF000) == 0x2000:
            if len(self.stack) >= 16:
                raise RuntimeError("Stack overflow")
            self.stack.append(self.PC)
            self.PC = NNN

        # 3XNN: Skip if VX == NN
        elif (opcode & 0xF000) == 0x3000:
            if self.V[X] == NN:
                self.PC += 2

        # 4XNN: Skip if VX != NN
        elif (opcode & 0xF000) == 0x4000:
            if self.V[X] != NN:
                self.PC += 2

        # 5XY0: Skip if VX == VY
        elif (opcode & 0xF00F) == 0x5000:
            if self.V[X] == self.V[Y]:
                self.PC += 2

        # 6XNN: Set VX
        elif (opcode & 0xF000) == 0x6000:
            self.V[X] = NN

        # 7XNN: Add NN to VX without carry
        elif (opcode & 0xF000) == 0x7000:
            self.V[X] = (self.V[X] + NN) & 0xFF

        # 8XY_: Arithmetic and logic
        elif (opcode & 0xF000) == 0x8000:

            if N == 0x0:
                self.V[X] = self.V[Y]

            elif N == 0x1:
                self.V[X] |= self.V[Y]
                self.V[0xF] = 0

            elif N == 0x2:
                self.V[X] &= self.V[Y]
                self.V[0xF] = 0

            elif N == 0x3:
                self.V[X] ^= self.V[Y]
                self.V[0xF] = 0

            elif N == 0x4:
                result = self.V[X] + self.V[Y]
                self.V[0xF] = 1 if result > 255 else 0
                self.V[X] = result & 0xFF

            elif N == 0x5:
                self.V[0xF] = 1 if self.V[X] >= self.V[Y] else 0
                self.V[X] = (self.V[X] - self.V[Y]) & 0xFF

            elif N == 0x6:
                value = self.V[Y]
                self.V[0xF] = value & 1
                self.V[X] = value >> 1

            elif N == 0x7:
                self.V[0xF] = 1 if self.V[Y] >= self.V[X] else 0
                self.V[X] = (self.V[Y] - self.V[X]) & 0xFF

            elif N == 0xE:
                value = self.V[Y]
                self.V[0xF] = (value >> 7) & 1
                self.V[X] = (value << 1) & 0xFF

            else:
                raise ValueError(f"Unknown opcode: {opcode:04X}")

        # 9XY0: Skip if VX != VY
        elif (opcode & 0xF00F) == 0x9000:
            if self.V[X] != self.V[Y]:
                self.PC += 2

        # ANNN: Set index register
        elif (opcode & 0xF000) == 0xA000:
            self.I = NNN

        # BNNN: Jump to NNN + V0
        elif (opcode & 0xF000) == 0xB000:
            self.PC = (NNN + self.V[0]) & 0xFFF

        # CXNN: Random number
        elif (opcode & 0xF000) == 0xC000:
            self.V[X] = random.randint(0, 255) & NN

        # DXYN: Draw sprite
        elif (opcode & 0xF000) == 0xD000:
            x_pos = self.V[X] % 64
            y_pos = self.V[Y] % 32

            self.V[0xF] = 0

            for row in range(N):
                sprite = self.memory[self.I + row]

                for col in range(8):
                    pixel = (sprite >> (7 - col)) & 1

                    if pixel:
                        px = x_pos + col
                        py = y_pos + row

                        # Clip pixels outside the screen
                        if px < 64 and py < 32:
                            if self.display[py][px] == 1:
                                self.V[0xF] = 1

                            self.display[py][px] ^= 1

        # EX9E / EXA1: Key operations
        elif (opcode & 0xF0FF) == 0xE09E:
            if self.keys[self.V[X] & 0xF]:
                self.PC += 2

        elif (opcode & 0xF0FF) == 0xE0A1:
            if not self.keys[self.V[X] & 0xF]:
                self.PC += 2

        # FX__: Timer, memory and other operations
        elif (opcode & 0xF000) == 0xF000:

            if NN == 0x07:
                self.V[X] = self.delay_timer

            elif NN == 0x0A:
                # Wait until a key is pressed
                pressed = next(
                    (i for i, state in enumerate(self.keys) if state),
                    None
                )

                if pressed is None:
                    self.PC -= 2
                else:
                    self.V[X] = pressed

            elif NN == 0x15:
                self.delay_timer = self.V[X]

            elif NN == 0x18:
                self.sound_timer = self.V[X]

            elif NN == 0x1E:
                self.I = (self.I + self.V[X]) & 0xFFFF

            elif NN == 0x29:
                self.I = 0x050 + (self.V[X] & 0xF) * 5

            elif NN == 0x33:
                value = self.V[X]
                self.memory[self.I] = value // 100
                self.memory[self.I + 1] = (value // 10) % 10
                self.memory[self.I + 2] = value % 10

            elif NN == 0x55:
                for i in range(X + 1):
                    self.memory[self.I + i] = self.V[i]

            elif NN == 0x65:
                for i in range(X + 1):
                    self.V[i] = self.memory[self.I + i]

            else:
                raise ValueError(f"Unknown opcode: {opcode:04X}")

        else:
            raise ValueError(f"Unknown opcode: {opcode:04X}")

    def cycle(self):
        """One fetch-decode-execute cycle."""
        opcode = self.fetch()
        self.execute(opcode)

    def update_timers(self):
        """Update timers at 60 Hz."""
        if self.delay_timer > 0:
            self.delay_timer -= 1

        if self.sound_timer > 0:
            self.sound_timer -= 1

