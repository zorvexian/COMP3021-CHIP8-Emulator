import argparse
import time

from chip8 import Chip8


def main():
    parser = argparse.ArgumentParser(
        description="CHIP-8 emulator - COMP 3021 Week 1"
    )

    parser.add_argument(
        "rom",
        help="Path to CHIP-8 ROM"
    )

    parser.add_argument(
        "--trace",
        action="store_true",
        help="Print PC, opcode and registers for every instruction"
    )

    parser.add_argument(
        "--steps",
        type=int,
        default=1000,
        help="Number of instructions to execute"
    )

    parser.add_argument(
        "--screen-every",
        type=int,
        default=20,
        help="Print screen every N instructions"
    )

    args = parser.parse_args()

    cpu = Chip8(trace=args.trace)
    cpu.load_rom(args.rom)

    print(f"Loaded ROM: {args.rom}")
    print(f"Starting PC: 0x{cpu.PC:03X}")
    print(f"Executing {args.steps} instructions...\n")

    for i in range(args.steps):
        try:
            cpu.step()

        except Exception as e:
            print("\nCPU ERROR")
            print(f"Instruction: {i}")
            print(f"PC: 0x{cpu.PC:03X}")
            print(f"Error: {e}")
            break

        if (
            args.screen_every > 0
            and (i + 1) % args.screen_every == 0
        ):
            cpu.print_screen()

    print("\nExecution finished.")

    print("\nRegisters:")
    for i, value in enumerate(cpu.V):
        print(f"V{i:X} = {value:02X}")

    print(f"I  = {cpu.I:03X}")
    print(f"PC = {cpu.PC:03X}")


if __name__ == "__main__":
    main()
