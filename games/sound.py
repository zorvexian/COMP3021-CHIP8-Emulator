import pygame
import numpy as np


class Sound:
    def __init__(self):
        pygame.mixer.init(frequency=44100, size=-16, channels=1)

        sample_rate = 44100
        duration = 0.15
        frequency = 440

        samples = np.arange(
            int(sample_rate * duration)
        )

        wave = np.sin(
            2 * np.pi * frequency * samples / sample_rate
        )

        audio = (wave * 12000).astype(np.int16)

        self.beep = pygame.sndarray.make_sound(audio)

    def play(self):
        if not pygame.mixer.get_busy():
            self.beep.play()

    def stop(self):
        self.beep.stop()

