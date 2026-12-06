import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chip8 import CHIP8


def test_population_count():

    vm = CHIP8()

    # Set V2 = 10110101
    vm.V[2] = 0b10110101

    # Instruction: 8129
    vm.memory[0x200] = 0x81
    vm.memory[0x201] = 0x29

    vm.step()

    # Five bits are set
    assert vm.V[1] == 5


def test_population_count_all_ones():

    vm = CHIP8()

    vm.V[2] = 0xFF

    vm.memory[0x200] = 0x81
    vm.memory[0x201] = 0x29

    vm.step()

    assert vm.V[1] == 8
