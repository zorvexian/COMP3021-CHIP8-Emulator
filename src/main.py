import argparse
import struct
from pathlib import Path

import pygame
from cpu import Chip8
from stats import Stats

SCALE = 10
ON = (0, 255, 0)
OFF = (0, 0, 0)

SCANMAP = {
    pygame.KSCAN_1: 0x1,
    pygame.KSCAN_2: 0x2,
    pygame.KSCAN_3: 0x3,
    pygame.KSCAN_4: 0xC,
    pygame.KSCAN_Q: 0x4,
    pygame.KSCAN_W: 0x5,
    pygame.KSCAN_E: 0x6,
    pygame.KSCAN_R: 0xD,
    pygame.KSCAN_A: 0x7,
    pygame.KSCAN_S: 0x8,
    pygame.KSCAN_D: 0x9,
    pygame.KSCAN_F: 0xE,
    pygame.KSCAN_Z: 0xA,
    pygame.KSCAN_X: 0x0,
    pygame.KSCAN_C: 0xB,
    pygame.KSCAN_V: 0xF,
}


def make_beep(freq=440, sample_rate=44100):
    period = max(2, int(sample_rate / freq))
    amp = 8000
    data = bytearray()
    for i in range(sample_rate // 5):
        sample = amp if (i % period) < (period // 2) else -amp
        data += struct.pack("<h", sample)
    return pygame.mixer.Sound(buffer=bytes(data))


def draw(screen, cpu):
    screen.fill(OFF)
    for y, row in enumerate(cpu.display):
        for x, pixel in enumerate(row):
            if pixel:
                pygame.draw.rect(screen, ON, (x * SCALE, y * SCALE, SCALE, SCALE))
    pygame.display.flip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("rom")
    parser.add_argument("--trace", action="store_true")
    parser.add_argument("--ipf", type=int, default=11)
    parser.add_argument("--minutes", type=float, default=0)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    rom = Path(args.rom).read_bytes()
    stats = Stats() if args.minutes else None
    cpu = Chip8(trace=args.trace, stats=stats)
    cpu.load_rom(rom)
    play_frames = int(round(args.minutes * 60 * 60))
    played = 0

    pygame.mixer.pre_init(44100, -16, 1, 512)
    pygame.init()
    try:
        beep = make_beep()
    except pygame.error:
        beep = None
    beep_on = False

    screen = pygame.display.set_mode((Chip8.WIDTH * SCALE, Chip8.HEIGHT * SCALE))
    clock = pygame.time.Clock()
    paused = False
    running = True

    while running:
        step_once = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.scancode == pygame.KSCAN_ESCAPE:
                    running = False
                elif event.scancode == pygame.KSCAN_SPACE:
                    paused = not paused
                elif event.scancode == pygame.KSCAN_N:
                    paused = True
                    step_once = True
                elif event.scancode == pygame.KSCAN_BACKSPACE:
                    cpu.reset(rom)
                    paused = False
                elif event.scancode in SCANMAP:
                    cpu.keys[SCANMAP[event.scancode]] = True
            elif event.type == pygame.KEYUP and event.scancode in SCANMAP:
                cpu.keys[SCANMAP[event.scancode]] = False

        if not paused:
            for _ in range(args.ipf):
                cpu.cycle()
            if stats is not None:
                stats.frames += 1
                played += 1
        elif step_once:
            cpu.cycle()

        want_beep = beep is not None and (not paused) and cpu.sound_timer > 0
        if want_beep and not beep_on:
            beep.play(loops=-1)
            beep_on = True
        elif not want_beep and beep_on:
            beep.stop()
            beep_on = False

        if not paused:
            cpu.tick_timers()

        title = "CHIP-8"
        if paused:
            title += "  PAUSED"
        if stats is not None:
            title += f"  recording {max(0, play_frames - played) / 60:.0f}s"
        pygame.display.set_caption(title)
        draw(screen, cpu)
        clock.tick(60)
        if stats is not None and played >= play_frames:
            running = False

    if stats is not None:
        stats.save(args.out)
        print(f"saved {args.out}  frames={stats.frames}")
    if beep is not None:
        beep.stop()
    pygame.quit()


if __name__ == "__main__":
    main()