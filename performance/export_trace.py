"""Run a ROM for a selected number of instructions and export its memory trace."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chip8 import CHIP8


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("rom")
    parser.add_argument("--instructions", type=int, default=10000)
    parser.add_argument("--output", default="memory_trace.txt")
    args = parser.parse_args()

    vm = CHIP8()
    vm.load_game(args.rom)
    for _ in range(args.instructions):
        if not vm.running or vm.waiting_register is not None:
            break
        vm.step()

    with open(args.output, "w", encoding="utf-8") as out:
        for operation, address in vm.memory_trace:
            out.write(f"{operation} {address}\n")
    print(f"Saved {len(vm.memory_trace)} memory accesses to {args.output}")


if __name__ == "__main__":
    main()
