"""Pygame front end for the Team B CHIP-8 emulator."""
import argparse
import math
import struct
import sys

import pygame

from chip8 import CHIP8, KEY_MAP


SCALE = 10
BLACK = (0, 0, 0)
GREEN = (0, 255, 0)
WINDOW_SIZE = (64 * SCALE, 32 * SCALE)


def make_beep():
    """Create a short square-wave beep without needing an external audio file."""
    sample_rate = 22050
    frequency = 600
    duration = 0.12
    amplitude = 7000
    samples = int(sample_rate * duration)
    data = bytearray()
    for i in range(samples):
        value = amplitude if math.sin(2 * math.pi * frequency * i / sample_rate) >= 0 else -amplitude
        data.extend(struct.pack("<h", value))
    return pygame.mixer.Sound(buffer=bytes(data))


def main():
    parser = argparse.ArgumentParser(description="Team B CHIP-8 emulator")
    parser.add_argument("rom", help="Path to a CHIP-8 .ch8 game file")
    parser.add_argument("--trace", action="store_true", help="Print CPU trace")
    parser.add_argument("--ips", type=int, default=660,
                        help="Instructions per second (default: 660, about 11/frame)")
    args = parser.parse_args()

    pygame.init()
    try:
        pygame.mixer.init()
        beep = make_beep()
    except pygame.error:
        beep = None

    screen = pygame.display.set_mode(WINDOW_SIZE)
    pygame.display.set_caption("CHIP-8 — Team B (Green on Black)")
    clock = pygame.time.Clock()

    vm = CHIP8()
    vm.load_game(args.rom)
    vm.trace_enabled = args.trace

    paused = False
    step_once = False
    instructions_per_frame = max(1, round(args.ips / 60))
    timer_accumulator = 0.0
    previous_sound_state = False
    font = pygame.font.Font(None, 20)

    while vm.running:
        dt = clock.tick(60) / 1000.0
        timer_accumulator += dt
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                vm.running = False
            elif event.type == pygame.KEYDOWN:
                name = event.unicode.lower()
                if name in KEY_MAP:
                    vm.key_down(KEY_MAP[name])
                elif event.key == pygame.K_ESCAPE:
                    vm.running = False
                elif event.key == pygame.K_p:
                    paused = not paused
                elif event.key == pygame.K_PERIOD:
                    step_once = True
                elif event.key == pygame.K_r:
                    vm = CHIP8()
                    vm.load_game(args.rom)
                    vm.trace_enabled = args.trace
            elif event.type == pygame.KEYUP:
                name = event.unicode.lower()
                if name in KEY_MAP:
                    vm.key_up(KEY_MAP[name])

        if not paused or step_once:
            count = 1 if step_once else instructions_per_frame
            for _ in range(count):
                if vm.waiting_register is None:
                    vm.step()
            step_once = False

        while timer_accumulator >= 1 / 60:
            vm.tick_timers()
            timer_accumulator -= 1 / 60

        sound_now = vm.sound_timer > 0
        if beep:
            if sound_now and not previous_sound_state:
                beep.play(-1)
            elif not sound_now and previous_sound_state:
                beep.stop()
        previous_sound_state = sound_now

        screen.fill(BLACK)
        for y in range(CHIP8.HEIGHT):
            for x in range(CHIP8.WIDTH):
                if vm.display[y][x]:
                    pygame.draw.rect(screen, GREEN,
                                     (x * SCALE, y * SCALE, SCALE, SCALE))
        if paused:
            label = font.render("PAUSED  |  . = step  |  P = resume", True, GREEN)
            screen.blit(label, (5, 5))
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
