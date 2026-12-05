import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chip8 import CHIP8


def run_one(vm, opcode):
    vm.memory[0x200] = (opcode >> 8) & 0xFF
    vm.memory[0x201] = opcode & 0xFF
    vm.PC = 0x200
    vm.step()


def test_team_b_8xy9():
    vm = CHIP8()
    vm.V[2] = 0b10110101
    run_one(vm, 0x8129)  # V1 = population_count(V2)
    assert vm.V[1] == 5


def test_team_b_population_count_values():
    cases = [(0x00, 0), (0x03, 2), (0x0F, 4), (0xFF, 8),
             (0x55, 4), (0x81, 2), (0xB5, 5)]
    for value, expected in cases:
        vm = CHIP8()
        vm.V[2] = value
        run_one(vm, 0x8129)
        assert vm.V[1] == expected


def test_add_wraps_to_8_bits():
    vm = CHIP8()
    vm.V[1] = 250
    run_one(vm, 0x710A)
    assert vm.V[1] == 4


def test_fetch_increments_pc():
    vm = CHIP8()
    vm.memory[0x200:0x202] = bytes([0x60, 0x2A])
    assert vm.fetch_opcode() == 0x602A
    assert vm.PC == 0x202
