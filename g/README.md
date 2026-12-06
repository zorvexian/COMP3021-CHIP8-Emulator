# COMP 3021 CHIP-8 Emulator

## Team

- Student 1: [Agakhan Abasov]
- Student 2: [Nurkamila Turatkhan]
- Student 3: [Aigerim Turarova]

## Description

This project implements a CHIP-8 emulator in Python for the COMP 3021
Computer Architecture final project.

Week 1 focuses on implementing the CHIP-8 CPU, including:

- 4 KB memory
- 16 general-purpose 8-bit registers
- Index register I
- Program counter PC
- 16-level stack
- Delay and sound timers
- 64 × 32 display
- CHIP-8 instruction fetch, decode and execute
- CHIP-8 font
- CHIP-8 ROM loading
- Trace/debug mode

## Requirements

Python 3 is required.

No external Python packages are required for the Week 1 text-based emulator.

## Running the Emulator

From the project directory:

```bash
python3 main.py roms/ibm_logo.ch8 --steps 20
```

Run with instruction tracing:

```bash
python3 main.py roms/ibm_logo.ch8 --steps 20 --trace
```

Run another CHIP-8 ROM:

```bash
python3 main.py roms/corax+.ch8 --steps 1000
```

## Week 1 Tests

The following CHIP-8 tests were used:

- IBM Logo
- Corax+
- Flags

The IBM Logo test is displayed using the text-based 64 × 32 display.

## Project Structure

```text
.
├── chip8.py
├── main.py
├── roms/
├── tests/
└── README.md
```

## Week 1 Status

- [x] CHIP-8 machine state
- [x] Memory initialization
- [x] Font loading at 0x050
- [x] ROM loading at 0x200
- [x] Fetch/decode/execute cycle
- [x] CHIP-8 instructions
- [x] Text-based display
- [x] Trace/debug mode
- [x] IBM Logo test
- [x] Corax+ test
- [x] Flags test
- [x] Team-specific extra instruction
- [x] Extra instruction test program
```

Replace the student names and make sure the final checklist matches what **your team actually completed**.

---

# 3. What you should show your teacher

Your Week 1 demo should be short and focused.

### Demo 1 — Explain the architecture

Open `chip8.py` and show:

```python
self.memory = [0] * 4096
self.V = [0] * 16
self.I = 0
self.PC = 0x200
```

Explain:

> "CHIP-8 has 4096 bytes of memory, sixteen 8-bit registers, a 16-bit index register, and the program counter starts at 0x200."

Then show:

```python
opcode = (
    (self.memory[self.PC] << 8)
    | self.memory[self.PC + 1]
)

self.PC = (self.PC + 2) & 0xFFF
```

Say:

> "The CPU fetches two bytes, combines them into a 16-bit opcode, and advances the PC by two because every CHIP-8 instruction is two bytes."

Then show your decode:

```python
op = (opcode & 0xF000) >> 12
x = (opcode & 0x0F00) >> 8
y = (opcode & 0x00F0) >> 4
n = opcode & 0x000F
nn = opcode & 0x00FF
nnn = opcode & 0x0FFF
```

Explain that these fields are used to determine what instruction to execute.

---

## Demo 2 — Show the IBM Logo

Run:

```bash
python3 main.py roms/ibm_logo.ch8 --steps 20
```

When the logo appears, explain:

> "The ROM is loaded starting at address 0x200. The CPU fetches and executes the instructions, and DXYN draws the sprite onto the 64×32 display."

This is probably your strongest visual Week 1 demo.

---

## Demo 3 — Show tracing

Run:

```bash
python3 main.py roms/ibm_logo.ch8 --steps 20 --trace
```

Show the professor something like:

```text
PC=200 OPCODE=00E0 ...
PC=202 OPCODE=6000 ...
PC=204 OPCODE=6100 ...
...
```

Explain:

> "I added a trace mode that prints the PC, opcode, registers, and I register for every instruction. This helped us debug the CPU."

---

## Demo 4 — Show the tests

Run the three tests you were assigned:

```text
IBM Logo
Corax+
Flags
```

The important thing isn't just that you ran them. Be prepared to explain **what they are testing**.

For example:

**IBM Logo**

> Tests the basic fetch/decode/execute process and drawing.

**Corax+**

> Tests a broad range of CHIP-8 instructions and CPU behavior.

**Flags**

> Tests arithmetic and logical instructions where VF is used for carry, borrow, and shift results.

---

# 4. Be prepared for the oral exam

Your professor explicitly says:

> "I may ask anyone about any part of the code."

So don't memorize only your own section.

You should be able to answer these:

### "Why does PC start at `0x200`?"

Because CHIP-8 programs are loaded starting at `0x200`; the lower memory area is reserved for the interpreter/font.

### "Why are instructions 2 bytes?"

CHIP-8 instructions are 16-bit, so they occupy two consecutive 8-bit memory locations.

### "How do you fetch an instruction?"

```text
opcode = (memory[PC] << 8) | memory[PC + 1]
PC += 2
```

### "What is `0xF000` doing?"

It extracts the first four bits of the opcode:

```python
op = (opcode & 0xF000) >> 12
```

Those four bits identify the main instruction family.

### "Why do you use `& 0xFF`?"

Because CHIP-8 registers are **8 bits**.

For example:

```python
self.V[x] = (self.V[x] + nn) & 0xFF
```

If the result is greater than `255`, it wraps around.

### "What does VF do?"

`VF` is register 15, but it is also used as a flag for operations such as:

- arithmetic carry
- subtraction borrow
- shift-out bits
- sprite collision

### "How does DXYN work?"

You read `N` bytes from memory starting at `I`.

Each byte represents 8 horizontal pixels.

The sprite is XORed onto the display.

If an existing `1` becomes `0`, set:

```python
VF = 1
```

Otherwise:

```python
VF = 0
```

### "Why XOR?"

Because CHIP-8's sprite drawing instruction is defined as XOR. It also makes it possible to erase a sprite by drawing it again in the same location.

---

# 5. Your Week 1 summary

You can tell your teacher this:

> **"For Week 1, we implemented the CHIP-8 CPU emulator. We created the machine state with 4 KB of memory, 16 8-bit registers, the I register, PC, stack, timers, display, and keypad state. We load the CHIP-8 font at 0x050 and game programs at 0x200. We implemented the fetch, decode, and execute cycle, including opcode field extraction. We implemented the CHIP-8 instruction set according to the project specification, including arithmetic, jumps, calls, skips, memory operations, random numbers, and sprite drawing. We also added an instruction trace mode for debugging. We tested the emulator with the IBM Logo, Corax+, and Flags test programs and implemented our team's additional instruction and its test program."**

That's a good **30–45 second overview**.

---

# 6. One thing to NOT do

Don't start talking about Week 3 yet unless your professor asks.

Your project has three stages:

```text
WEEK 1
CPU
 ↓
WEEK 2
Console + keyboard + sound + games
 ↓
WEEK 3
Performance + CPI + pipeline + cache
```

Right now, your main job is to demonstrate that the **CPU works correctly**.

### Final Week 1 checklist

Before you tell the professor you're finished, verify:

```text
[✓] chip8.py works
[✓] main.py works
[✓] 4096-byte memory
[✓] 16 registers
[✓] I register
[✓] PC starts at 0x200
[✓] stack
[✓] timers
[✓] font at 0x050
[✓] ROM at 0x200
[✓] fetch
[✓] decode
[✓] execute
[✓] all required opcodes
[✓] DXYN
[✓] 8-bit wrapping
[✓] trace mode
[✓] IBM Logo
[✓] Corax+
[✓] Flags
[✓] extra instruction
[✓] extra instruction test
[✓] README
[✓] Git commit
[✓] Git push
```

**One important caveat:** I haven't seen your team's variant sheet, so I can't verify the **extra instruction** portion. Make sure that part is genuinely implemented before submitting Week 1
