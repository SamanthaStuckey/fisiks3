import time

import pygame

from physics import DT_SLOW, MODES
from scenes import SCREEN_HEIGHT, SCREEN_WIDTH, crowd_scene, tunnel_scene

FPS = 60
MAX_FRAME_TIME = 0.25
SLOW_MOTION_SCALE = 0.1
FONT_SIZE = 18
LINE_HEIGHT = 22
TEXT_MARGIN = 70

BACKGROUND_COLOR = (28, 32, 40)
STATIC_COLOR = (110, 118, 130)
SLOW_COLOR = (120, 160, 200)
FAST_COLOR = (230, 120, 90)
TEXT_COLOR = (230, 230, 230)

SCENES = [tunnel_scene, crowd_scene]


def draw_bodies(screen, bodies, color):
    for body in bodies:
        pygame.draw.rect(screen, color, pygame.Rect(round(body.x), round(body.y), round(body.w), round(body.h)))


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("CCD vs multi-rate")
    font = pygame.font.SysFont("consolas", FONT_SIZE)
    clock = pygame.time.Clock()

    scene_index = 0
    mode_index = 0
    world = SCENES[scene_index]()
    accumulator = 0.0
    slow_motion = False
    paused = False
    ms_per_frame = 0.0
    ms_per_tick = 0.0
    fast_steps_per_frame = 0

    running = True
    while running:
        frame_time = min(clock.tick(FPS) / 1000, MAX_FRAME_TIME)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                restart = False
                if event.key == pygame.K_1:
                    scene_index = 0
                    restart = True
                elif event.key == pygame.K_2:
                    scene_index = 1
                    restart = True
                elif event.key == pygame.K_m:
                    mode_index = (mode_index + 1) % len(MODES)
                    restart = True
                elif event.key == pygame.K_r:
                    restart = True
                elif event.key == pygame.K_s:
                    slow_motion = not slow_motion
                elif event.key == pygame.K_SPACE:
                    paused = not paused
                if restart:
                    world = SCENES[scene_index]()
                    accumulator = 0.0

        if not paused:
            accumulator += frame_time * (SLOW_MOTION_SCALE if slow_motion else 1)

        ticks = 0
        fast_steps = 0
        start = time.perf_counter()
        while accumulator >= DT_SLOW:
            fast_steps += world.tick(MODES[mode_index])
            accumulator -= DT_SLOW
            ticks += 1
        if ticks > 0:
            ms_per_frame = (time.perf_counter() - start) * 1000
            ms_per_tick = ms_per_frame / ticks
            fast_steps_per_frame = fast_steps

        screen.fill(BACKGROUND_COLOR)
        draw_bodies(screen, world.static, STATIC_COLOR)
        draw_bodies(screen, world.slow, SLOW_COLOR)
        draw_bodies(screen, world.fast, FAST_COLOR)

        lines = [
            f"mode: {MODES[mode_index]}",
            f"physics: {ms_per_frame:.3f} ms/frame, {ms_per_tick:.3f} ms/step",
            f"fast steps per frame: {fast_steps_per_frame}",
            f"projectile hits: {world.fast_hits}",
            f"bodies: {len(world.static)} static, {len(world.slow)} slow, {len(world.fast)} fast",
            "1/2 scene  M mode  R restart  S slow motion  SPACE pause",
        ]
        if slow_motion:
            lines.append("SLOW MOTION")
        if paused:
            lines.append("PAUSED")
        for i, line in enumerate(lines):
            screen.blit(font.render(line, True, TEXT_COLOR), (TEXT_MARGIN, TEXT_MARGIN // 2 + i * LINE_HEIGHT))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
