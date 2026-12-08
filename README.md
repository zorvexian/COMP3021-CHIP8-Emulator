# CHIP-8 emulator

Team B. A CHIP-8 machine with a text screen (week 1), a Pygame window (week 2), and a two-minute performance trace (week 3).

Team sheet:

- Extra instruction `8XY9`: `VX` = number of 1-bits in `VY`
- `DXYN` costs 1 cycle + 2 cycles per row
- Cache miss penalty: 30 cycles
- Screen: green on black

## Setup

    pip install -r requirements.txt

`requirements.txt` needs `pygame` and `matplotlib`.

## Layout

    src/cpu.py           machine, opcodes, 8XY9
    src/main.py          window, sound, keypad, two-minute trace
    src/stats.py         instruction groups, CPI, pipeline, address trace
    src/cache_sim.py     direct-mapped / 2-way / 4-way, LRU
    src/cache_report.py  miss rate, AMAT, graphs
    roms/                games and Timendus tests
    results/             traces, week3_numbers.txt, graphs
    tests/make_popcount.py
    popcount_test.ch8    built by the script above

Run every command from the project root.

## Play a ROM

    python src/main.py "roms/Pong (alt).ch8"

The window is 640×320. Each CHIP-8 pixel is a 10×10 green square on black. The machine runs at 60 frames per second, 11 instructions per frame. Both timers decrease once per frame, not once per instruction.

| Key | Action |
|---|---|
| Space | pause / resume |
| N | pause and run one instruction |
| Backspace | reset the ROM |
| Esc | quit |

Keypad, physical keys. The keyboard layout does not matter.

    1 2 3 4     CHIP-8  1 2 3 C
    Q W E R             4 5 6 D
    A S D F             7 8 9 E
    Z X C V             A 0 B F

The sound timer turns on a beep. Pong, Brix and Breakout use it. Maze and Tetris never write the sound timer, so they stay silent.

## Games

    python src/main.py "roms/Pong (alt).ch8"
    python src/main.py "roms/Brix [Andreas Gustafsson, 1990].ch8"
    python src/main.py "roms/Breakout [Carmelo Cortez, 1979].ch8"
    python src/main.py "roms/Maze [David Winter, 199x].ch8"
    python src/main.py "roms/Tetris [Fran Dachille, 1991].ch8"

| Game | Controls |
|---|---|
| Pong | left paddle: `1` up, `Q` down. Right paddle: `4` up, `R` down |
| Brix | `Q` left, `E` right. The ball starts by itself |
| Breakout | press any game key to start, then `Q` left, `E` right |
| Maze | no keys. It draws a maze and then stops on purpose |
| Tetris | `W` left, `E` right, `Q` rotate, `A` drop faster |

The sheet did not name the three games for week 3. Pong, Brix and Breakout were used because each one stays playable for two minutes.

## Tests

    python src/main.py roms/5-quirks.ch8
    python src/main.py roms/6-keypad.ch8

In the quirks ROM, press `1` to select the CHIP-8 target. Expected result for this machine:

| Row | Result | Why |
|---|---|---|
| VF reset | ON, check | `8XY1`, `8XY2` and `8XY3` clear VF |
| Memory | ON, check | `FX55` and `FX65` add to I |
| Display wait | OFF, cross | 11 instructions per frame, not one |
| Clipping | ON, cross | pixels past column 63 or row 31 are cut off. A sprite that starts past the edge is first moved with `x % 64` and `y % 32` |
| Shifting | OFF, check | `8XY6` and `8XYE` shift VY, not VX |
| Jumping | OFF, check | `BNNN` jumps to `NNN + V0` |

The two crosses are the assignment, not a failed test. The CHIP-8 column in that ROM expects the old COSMAC VIP behaviour.

In the keypad ROM, press `1`, then `2`, then `3`, each in a fresh run.

1. The key you hold lights up. Walk `1 2 3 4`, `Q W E R`, `A S D F`, `Z X C V`. The labels on screen are CHIP-8 names (`4` lights `C`, `Q` lights `4`, `X` lights `0`).
2. Every key that is not held stays lit. The held key goes dark.
3. Press one game key and release it. The screen should say the check passed. `FX0A` waits for the press and then for the release. Timers keep running while it waits.

## Extra instruction

`8XY9` sets `VX` to the number of 1-bits in `VY`. `VF` is not changed. The five games above never execute it. `tests/make_popcount.py` builds a ROM that does.

`8XY9` with `X = 0` and `Y = A` is the opcode `80A9`. The ROM stores three values in `VA`, counts the bits into `V0`, and draws that digit:

| Value in VA | Bits set | Digit on screen |
|---|---|---|
| `B3` | 5 | 5 |
| `FF` | 8 | 8 |
| `00` | 0 | 0 |

`tests/make_popcount.py`:

    from pathlib import Path

    # Addresses are from the program start, 0x200.
    # 200: VA = 0xB3
    # 202: V0 = popcount(VA)    opcode 80A9, which is 8XY9 with X=0, Y=A
    # 204: I  = font sprite for V0
    # 206: V1 = x, V2 = y, D125 draws 5 rows
    # Then the same for 0xFF (digit 8) and 0x00 (digit 0).
    # 220: jump to self, so the screen stays up.
    PROGRAM = """
    6A B3
    80 A9
    F0 29
    61 00
    62 00
    D1 25
    6A FF
    80 A9
    F0 29
    61 08
    D1 25
    6A 00
    80 A9
    F0 29
    61 10
    D1 25
    12 20
    """

    data = bytes.fromhex(PROGRAM)
    Path("popcount_test.ch8").write_bytes(data)
    print(f"wrote {len(data)} bytes")

From the project root:

    python tests/make_popcount.py
    python src/main.py popcount_test.ch8

The screen should show `5 8 0` and then stop. A different digit means `8XY9` is wrong.

## Week 3

Play for two minutes. Do not close the window early. The title counts down. Pause stops the countdown. A finished run prints `frames=7200`.

    python src/main.py "roms/Pong (alt).ch8" --minutes 2 --out results/pong
    python src/main.py "roms/Brix [Andreas Gustafsson, 1990].ch8" --minutes 2 --out results/brix
    python src/main.py "roms/Breakout [Carmelo Cortez, 1979].ch8" --minutes 2 --out results/breakout
    python src/cache_report.py results/pong results/brix results/breakout

That writes `results/week3_numbers.txt` and two graphs per game.

- Instruction groups: arithmetic/logic, data transfer (`DXYN`, `FX33`, `FX55`, `FX65`), control (jumps, calls, skips, return).
- Multi-cycle CPI uses the costs above. CPU time uses a 1 MHz clock: `IC × CPI × 1 µs`.
- The pipeline is 5 stages with forwarding. A taken jump or a taken skip costs 2 extra cycles. One stall if this instruction reads a V register or `I` written by the instruction just before it. Calls and returns are not given that 2-cycle penalty.
- The cache is unified LRU. Sizes 16–512 bytes, blocks 2–16 bytes, direct-mapped, 2-way and 4-way. `AMAT = 1 + miss rate × 30`.

Every game records 79,200 instructions, because 11 × 60 × 120 is fixed. Only the mix changes.