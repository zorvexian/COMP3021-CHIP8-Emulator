import pygame


class Display:
    def __init__(self, scale=10):
        pygame.init()

        self.scale = scale
        self.width = 64 * scale
        self.height = 32 * scale

        self.screen = pygame.display.set_mode(
            (self.width, self.height)
        )

        pygame.display.set_caption("CHIP-8 Retro Console")

        self.clock = pygame.time.Clock()

        self.background = (0, 0, 0)
        self.foreground = (0, 255, 0)

    def draw(self, pixels):
        self.screen.fill(self.background)

        for y in range(32):
            for x in range(64):

                if pixels[y][x]:
                    pygame.draw.rect(
                        self.screen,
                        self.foreground,
                        (
                            x * self.scale,
                            y * self.scale,
                            self.scale,
                            self.scale
                        )
                    )

        pygame.display.flip()

    def tick(self, fps=60):
        self.clock.tick(fps)

