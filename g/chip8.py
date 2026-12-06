import random


# Standard CHIP-8 fontset.
# Each character is 5 bytes tall.
FONTSET = [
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


class Chip8:
    MEMORY_SIZE = 4096
    DISPLAY_WIDTH = 64
    DISPLAY_HEIGHT = 32
    PROGRAM_START = 0x200
    FONT_START = 0x050

    def __init__(self, trace=False):
        self.memory = [0] * self.MEMORY_SIZE

        # 16 8-bit registers: V0 ... VF
        self.V = [0] * 16

        # Index register
        self.I = 0

        # Program counter
        self.PC = self.PROGRAM_START

        # 16-level stack
        self.stack = []
        self.stack_limit = 16

        # Timers
        self.delay_timer = 0
        self.sound_timer = 0

        # 64 x 32 monochrome display
        self.display = [
            [0] * self.DISPLAY_WIDTH
            for _ in range(self.DISPLAY_HEIGHT)
        ]

        # 16-key keypad
        self.keys = [0] * 16

        self.trace = trace

        self.load_font()

    def reset(self):
        """Reset the machine to its initial state."""
        self.__init__(trace=self.trace)

    def load_font(self):
        """Load the CHIP-8 font into memory starting at 0x050."""
        for i, value in enumerate(FONTSET):
            self.memory[self.FONT_START + i] = value

    def load_rom(self, filename):
        """Load a CHIP-8 ROM starting at address 0x200."""
        with open(filename, "rb") as f:
            rom = f.read()

        if self.PROGRAM_START + len(rom) > self.MEMORY_SIZE:
            raise ValueError("ROM is too large for CHIP-8 memory.")

        for i, byte in enumerate(rom):
            self.memory[self.PROGRAM_START + i] = byte

    def fetch(self):
        """
        Fetch a 16-bit opcode.

        High byte is stored first:
            opcode = (mem[PC] << 8) | mem[PC + 1]

        PC is advanced by 2 immediately.
        """
        opcode = (
            (self.memory[self.PC] << 8)
            | self.memory[self.PC + 1]
        )

        self.PC = (self.PC + 2) & 0xFFF

        return opcode

    def decode(self, opcode):
        """Extract the standard CHIP-8 opcode fields."""
        return {
            "op": (opcode & 0xF000) >> 12,
            "x": (opcode & 0x0F00) >> 8,
            "y": (opcode & 0x00F0) >> 4,
            "n": opcode & 0x000F,
            "nn": opcode & 0x00FF,
            "nnn": opcode & 0x0FFF,
        }

    def execute(self, opcode):
        """Decode and execute one CHIP-8 instruction."""

        fields = self.decode(opcode)

        op = fields["op"]
        x = fields["x"]
        y = fields["y"]
        n = fields["n"]
        nn = fields["nn"]
        nnn = fields["nnn"]

        # ---------------------------------------------------------
        # 0NNN group
        # ---------------------------------------------------------

        if op == 0x0:

            if opcode == 0x00E0:
                # Clear screen
                self.clear_screen()

            elif opcode == 0x00EE:
                # Return from subroutine
                if not self.stack:
                    raise RuntimeError("Stack underflow on 00EE")

                self.PC = self.stack.pop()

            else:
                # 0NNN: ignored according to project specification
                pass

        # ---------------------------------------------------------
        # 1NNN - Jump
        # ---------------------------------------------------------

        elif op == 0x1:
            self.PC = nnn

        # ---------------------------------------------------------
        # 2NNN - Call subroutine
        # ---------------------------------------------------------

        elif op == 0x2:
            if len(self.stack) >= self.stack_limit:
                raise RuntimeError("Stack overflow")

            self.stack.append(self.PC)
            self.PC = nnn

        # ---------------------------------------------------------
        # 3XNN - Skip if VX == NN
        # ---------------------------------------------------------

        elif op == 0x3:
            if self.V[x] == nn:
                self.PC = (self.PC + 2) & 0xFFF

        # ---------------------------------------------------------
        # 4XNN - Skip if VX != NN
        # ---------------------------------------------------------

        elif op == 0x4:
            if self.V[x] != nn:
                self.PC = (self.PC + 2) & 0xFFF

        # ---------------------------------------------------------
        # 5XY0 - Skip if VX == VY
        # ---------------------------------------------------------

        elif op == 0x5:
            if n != 0:
                raise RuntimeError(
                    f"Unknown opcode: {opcode:04X}"
                )

            if self.V[x] == self.V[y]:
                self.PC = (self.PC + 2) & 0xFFF

        # ---------------------------------------------------------
        # 6XNN - VX = NN
        # ---------------------------------------------------------

        elif op == 0x6:
            self.V[x] = nn

        # ---------------------------------------------------------
        # 7XNN - VX += NN
        # ---------------------------------------------------------

        elif op == 0x7:
            self.V[x] = (self.V[x] + nn) & 0xFF

        # ---------------------------------------------------------
        # 8XY0 - VX = VY
        # 8XY1 - OR
        # 8XY2 - AND
        # 8XY3 - XOR
        # 8XY4 - ADD
        # 8XY5 - SUB
        # 8XY6 - SHR
        # 8XY7 - SUBN
        # 8XYE - SHL
        # ---------------------------------------------------------

        elif op == 0x8:

            if n == 0x0:
                self.V[x] = self.V[y]

            elif n == 0x1:
                self.V[x] |= self.V[y]
                self.V[x] &= 0xFF
                self.V[0xF] = 0

            elif n == 0x2:
                self.V[x] &= self.V[y]
                self.V[x] &= 0xFF
                self.V[0xF] = 0

            elif n == 0x3:
                self.V[x] ^= self.V[y]
                self.V[x] &= 0xFF
                self.V[0xF] = 0

            elif n == 0x4:
                result = self.V[x] + self.V[y]

                self.V[0xF] = 1 if result > 0xFF else 0
                self.V[x] = result & 0xFF

            elif n == 0x5:
                self.V[0xF] = (
                    1 if self.V[x] >= self.V[y]
                    else 0
                )

                self.V[x] = (
                    self.V[x] - self.V[y]
                ) & 0xFF

            elif n == 0x6:
                # Project specification:
                # VX = VY >> 1
                # VF = bit shifted out
                self.V[0xF] = self.V[y] & 0x01
                self.V[x] = self.V[y] >> 1

            elif n == 0x7:
                self.V[0xF] = (
                    1 if self.V[y] >= self.V[x]
                    else 0
                )

                self.V[x] = (
                    self.V[y] - self.V[x]
                ) & 0xFF

            elif n == 0xE:
                # Project specification:
                # VX = VY << 1
                # VF = bit shifted out
                self.V[0xF] = (
                    (self.V[y] >> 7) & 0x01
                )

                self.V[x] = (
                    (self.V[y] << 1) & 0xFF
                )

            else:
                raise RuntimeError(
                    f"Unknown 8XYN opcode: {opcode:04X}"
                )

        # ---------------------------------------------------------
        # 9XY0 - Skip if VX != VY
        # ---------------------------------------------------------

        elif op == 0x9:
            if n != 0:
                raise RuntimeError(
                    f"Unknown opcode: {opcode:04X}"
                )

            if self.V[x] != self.V[y]:
                self.PC = (self.PC + 2) & 0xFFF

        # ---------------------------------------------------------
        # ANNN - I = NNN
        # ---------------------------------------------------------

        elif op == 0xA:
            self.I = nnn

        # ---------------------------------------------------------
        # BNNN - Jump to NNN + V0
        # ---------------------------------------------------------

        elif op == 0xB:
            self.PC = (nnn + self.V[0]) & 0xFFF

        # ---------------------------------------------------------
        # CXNN - Random byte AND NN
        # ---------------------------------------------------------

        elif op == 0xC:
            random_byte = random.randint(0, 255)
            self.V[x] = random_byte & nn

        # ---------------------------------------------------------
        # DXYN - Draw sprite
        # ---------------------------------------------------------

        elif op == 0xD:
            self.draw_sprite(
                self.V[x],
                self.V[y],
                n
            )

        # ---------------------------------------------------------
        # EX9E / EXA1
        # ---------------------------------------------------------

        elif op == 0xE:

            if nn == 0x9E:
                key = self.V[x] & 0xF

                if self.keys[key]:
                    self.PC = (self.PC + 2) & 0xFFF

            elif nn == 0xA1:
                key = self.V[x] & 0xF

                if not self.keys[key]:
                    self.PC = (self.PC + 2) & 0xFFF

            else:
                raise RuntimeError(
                    f"Unknown EXNN opcode: {opcode:04X}"
                )

        # ---------------------------------------------------------
        # FX07 - VX = delay timer
        # FX0A - Wait for key press
        # FX15 - delay timer = VX
        # FX18 - sound timer = VX
        # FX1E - I += VX
        # FX29 - I = font address
        # FX33 - decimal conversion
        # FX55 - store registers
        # FX65 - load registers
        # ---------------------------------------------------------

        elif op == 0xF:

            if nn == 0x07:
                self.V[x] = self.delay_timer

            elif nn == 0x0A:
                # Simple blocking implementation.
                # Week 2 will replace this with proper event handling.
                key = self.wait_for_key()

                if key is None:
                    # Repeat the same instruction.
                    self.PC = (self.PC - 2) & 0xFFF
                else:
                    self.V[x] = key

            elif nn == 0x15:
                self.delay_timer = self.V[x]

            elif nn == 0x18:
                self.sound_timer = self.V[x]

            elif nn == 0x1E:
                self.I = (self.I + self.V[x]) & 0xFFF

            elif nn == 0x29:
                # Each font character occupies 5 bytes.
                digit = self.V[x] & 0x0F
                self.I = self.FONT_START + (digit * 5)

            elif nn == 0x33:
                value = self.V[x]

                hundreds = value // 100
                tens = (value // 10) % 10
                ones = value % 10

                self.memory[self.I] = hundreds
                self.memory[self.I + 1] = tens
                self.memory[self.I + 2] = ones

            elif nn == 0x55:
                for i in range(x + 1):
                    self.memory[self.I + i] = self.V[i]

            elif nn == 0x65:
                for i in range(x + 1):
                    self.V[i] = self.memory[self.I + i]

            else:
                raise RuntimeError(
                    f"Unknown FXNN opcode: {opcode:04X}"
                )

        else:
            raise RuntimeError(
                f"Unknown opcode: {opcode:04X}"
            )

    def clear_screen(self):
        """Clear all 64x32 display pixels."""
        for y in range(self.DISPLAY_HEIGHT):
            for x in range(self.DISPLAY_WIDTH):
                self.display[y][x] = 0

    def draw_sprite(self, x, y, height):
        """
        Draw an 8-pixel-wide sprite from memory[I].

        Pixels are XORed with the existing screen.
        Pixels outside the 64x32 screen are clipped.

        VF = 1 if any existing pixel was turned off.
        """
        self.V[0xF] = 0

        for row in range(height):
            sprite_byte = self.memory[self.I + row]

            screen_y = y + row

            if screen_y >= self.DISPLAY_HEIGHT:
                continue

            for bit in range(8):
                screen_x = x + bit

                if screen_x >= self.DISPLAY_WIDTH:
                    continue

                sprite_pixel = (
                    sprite_byte >> (7 - bit)
                ) & 1

                if sprite_pixel == 0:
                    continue

                old_pixel = self.display[screen_y][screen_x]

                new_pixel = old_pixel ^ sprite_pixel

                if old_pixel == 1 and new_pixel == 0:
                    self.V[0xF] = 1

                self.display[screen_y][screen_x] = new_pixel

    def wait_for_key(self):
        """
        Week 1 placeholder for FX0A.

        The actual keyboard implementation will be added in Week 2.
        """
        return None

    def update_timers(self):
        """
        Decrease timers once.

        Week 2 will call this at 60 Hz.
        """
        if self.delay_timer > 0:
            self.delay_timer -= 1

        if self.sound_timer > 0:
            self.sound_timer -= 1

    def step(self):
        """
        Execute exactly one instruction.
        """
        old_pc = self.PC

        opcode = self.fetch()

        if self.trace:
            print(
                f"PC={old_pc:03X} "
                f"OPCODE={opcode:04X} "
                f"V={[f'{v:02X}' for v in self.V]} "
                f"I={self.I:03X}"
            )

        self.execute(opcode)

        return opcode

    def print_screen(self):
        """
        Print the 64x32 display using text.
        """
        print("\n" + "-" * 66)

        for row in self.display:
            print(
                "".join(
                    "##" if pixel else "  "
                    for pixel in row
                )
            )

        print("-" * 66)

