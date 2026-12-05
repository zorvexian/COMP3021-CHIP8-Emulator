# COMP 3021 CHIP-8 Emulator — Team B

Python/Pygame implementation for the COMP 3021 Computer Architecture final project.

## Team B variant requirements
- Custom opcode `8XY9`: `VX = number of 1 bits in VY` (population count).
- Cache miss penalty: 30 cycles.
- DXYN cost per row: 2 cycles, so cost = `1 + 2*N`.
- Display colours: green on black.

## Setup
Use Python 3.10 or newer.

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

## Run a game
Put a CHIP-8 ROM in the `games/` folder, then run:

```bash
python main.py games/pong.ch8
```

Optional CPU trace:

```bash
python main.py games/pong.ch8 --trace
```

## Controls
CHIP-8 keypad mapping:

```text
CHIP-8:  1 2 3 C       Keyboard: 1 2 3 4
         4 5 6 D                  Q W E R
         7 8 9 E                  A S D F
         A 0 B F                  Z X C V
```

- `P`: pause/resume
- `.` (period): execute one instruction while paused
- `R`: reset/reload ROM
- `Esc`: quit

The emulator runs approximately 11 instructions per frame by default (about 660 instructions/second). Change this with `--ips`.

## Tests
```bash
python -m pytest -q
```

## Export memory trace for cache analysis
```bash
python performance/export_trace.py games/pong.ch8 --instructions 10000 --output memory_trace.txt
python performance/cache_simulator.py memory_trace.txt
```

The trace records instruction fetches and data reads/writes performed by the emulator.
For a real game analysis, run each game for the same two-minute play period and
collect a representative trace. A fixed instruction-count run is useful for
repeatable debugging but is not identical to two minutes of human gameplay.

## Important implementation notes
- The implementation follows the opcode meanings in the COMP 3021 project brief.
- `FX55` and `FX65` leave `I` unchanged because the brief does not specify incrementing it.
- The `8XY6` and `8XYE` instructions shift `VY` and store the result in `VX`, as specified.
- Horizontal sprite coordinates wrap; rows beyond the bottom of the display are clipped.
- The project brief's exact test-suite expectations should be checked against the emulator.
- Team B's custom instruction is implemented in the `8XYN` decoder as sub-opcode `9`.
