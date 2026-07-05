#!/usr/bin/env python3

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path
import tkinter as tk


WIDTH = 480
HEIGHT = 720
GROUND_HEIGHT = 110
PIPE_WIDTH = 86
PIPE_GAP = 185
PIPE_SPACING = 215
GRAVITY = 0.42
FLAP_VELOCITY = -7.6
MAX_FALL_SPEED = 10.5
PIPE_SPEED = 3.2
FRAME_MS = 16
SCORE_PATH = Path(__file__).with_name(".flappy_score.json")


@dataclass
class Pipe:
    x: float
    gap_y: float
    scored: bool = False


class FlappyGame:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("Flappy")
        self.root.resizable(False, False)
        self.canvas = tk.Canvas(
            self.root,
            width=WIDTH,
            height=HEIGHT,
            bg="#8fd3ff",
            highlightthickness=0,
        )
        self.canvas.pack()

        self.best_score = self.load_best_score()
        self.running = False
        self.paused = False
        self.game_over = False
        self.tick = 0
        self.flash_timer = 0

        self.root.bind("<space>", self.handle_action)
        self.root.bind("<KeyPress-Up>", self.handle_action)
        self.root.bind("<Button-1>", self.handle_action)
        self.root.bind("<KeyPress-p>", self.toggle_pause)
        self.root.bind("<KeyPress-P>", self.toggle_pause)
        self.root.bind("<KeyPress-r>", self.restart)
        self.root.bind("<KeyPress-R>", self.restart)
        self.root.bind("<Escape>", lambda _: self.root.destroy())

        self.reset_game()
        self.loop()

    def load_best_score(self) -> int:
        try:
            data = json.loads(SCORE_PATH.read_text())
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return 0
        if isinstance(data, dict) and isinstance(data.get("best_score"), int):
            return max(0, data["best_score"])
        return 0

    def save_best_score(self) -> None:
        try:
            SCORE_PATH.write_text(json.dumps({"best_score": self.best_score}))
        except OSError:
            pass

    def reset_game(self, *_args) -> None:
        self.running = False
        self.paused = False
        self.game_over = False
        self.tick = 0
        self.flash_timer = 0
        self.score = 0
        self.bird_x = 145
        self.bird_y = HEIGHT / 2 - 20
        self.bird_velocity = 0.0
        self.bird_angle = 0
        self.pipes: list[Pipe] = []
        self.clouds = self.make_clouds()
        self.stars = self.make_stars()
        self.spawn_initial_pipes()

    def make_clouds(self) -> list[dict[str, float]]:
        clouds = []
        for _ in range(5):
            clouds.append(
                {
                    "x": random.uniform(0, WIDTH),
                    "y": random.uniform(55, HEIGHT * 0.42),
                    "size": random.uniform(30, 60),
                    "speed": random.uniform(0.25, 0.7),
                }
            )
        return clouds

    def make_stars(self) -> list[tuple[float, float, float]]:
        return [
            (
                random.uniform(0, WIDTH),
                random.uniform(0, HEIGHT * 0.55),
                random.uniform(1.0, 2.6),
            )
            for _ in range(22)
        ]

    def spawn_initial_pipes(self) -> None:
        start_x = WIDTH + 120
        for index in range(4):
            self.pipes.append(Pipe(x=start_x + index * PIPE_SPACING, gap_y=self.random_gap_y()))

    def random_gap_y(self) -> float:
        return random.uniform(180, HEIGHT - GROUND_HEIGHT - 180)

    def handle_action(self, _event=None) -> None:
        if self.game_over:
            self.reset_game()
            self.running = True
            self.flap()
            return
        if not self.running:
            self.running = True
        if self.paused:
            return
        self.flap()

    def flap(self) -> None:
        self.bird_velocity = FLAP_VELOCITY
        self.bird_angle = 28

    def toggle_pause(self, _event=None) -> None:
        if self.running and not self.game_over:
            self.paused = not self.paused

    def restart(self, _event=None) -> None:
        self.reset_game()

    def loop(self) -> None:
        self.update()
        self.draw()
        self.root.after(FRAME_MS, self.loop)

    def update(self) -> None:
        self.tick += 1
        self.update_clouds()

        if not self.running or self.paused or self.game_over:
            return

        self.bird_velocity = min(self.bird_velocity + GRAVITY, MAX_FALL_SPEED)
        self.bird_y += self.bird_velocity
        self.bird_angle = max(-65, self.bird_angle - 3.5)

        recycle_threshold = -PIPE_WIDTH - 10
        farthest_x = max(pipe.x for pipe in self.pipes)
        for pipe in self.pipes:
            pipe.x -= PIPE_SPEED
            if not pipe.scored and pipe.x + PIPE_WIDTH < self.bird_x:
                pipe.scored = True
                self.score += 1
                if self.score > self.best_score:
                    self.best_score = self.score
                    self.save_best_score()
            if pipe.x < recycle_threshold:
                farthest_x += PIPE_SPACING
                pipe.x = farthest_x
                pipe.gap_y = self.random_gap_y()
                pipe.scored = False

        if self.check_collision():
            self.end_game()

    def update_clouds(self) -> None:
        for cloud in self.clouds:
            cloud["x"] -= cloud["speed"]
            if cloud["x"] < -cloud["size"] * 2:
                cloud["x"] = WIDTH + cloud["size"] * 2
                cloud["y"] = random.uniform(55, HEIGHT * 0.42)

    def check_collision(self) -> bool:
        bird_left = self.bird_x - 18
        bird_right = self.bird_x + 18
        bird_top = self.bird_y - 18
        bird_bottom = self.bird_y + 18

        if bird_top <= 0:
            return True
        if bird_bottom >= HEIGHT - GROUND_HEIGHT:
            return True

        for pipe in self.pipes:
            pipe_left = pipe.x
            pipe_right = pipe.x + PIPE_WIDTH
            if bird_right <= pipe_left or bird_left >= pipe_right:
                continue
            gap_top = pipe.gap_y - PIPE_GAP / 2
            gap_bottom = pipe.gap_y + PIPE_GAP / 2
            if bird_top < gap_top or bird_bottom > gap_bottom:
                return True
        return False

    def end_game(self) -> None:
        self.game_over = True
        self.running = False
        self.flash_timer = 10
        if self.score >= self.best_score:
            self.best_score = self.score
            self.save_best_score()

    def draw(self) -> None:
        self.canvas.delete("all")
        self.draw_background()
        self.draw_pipes()
        self.draw_ground()
        self.draw_bird()
        self.draw_score()
        self.draw_overlays()

    def draw_background(self) -> None:
        progress = (self.tick % 1200) / 1200
        day_sky = self.mix_color("#8fd3ff", "#1d3557", progress)
        horizon = self.mix_color("#b9f3ff", "#364f6b", progress)
        self.canvas.create_rectangle(0, 0, WIDTH, HEIGHT, fill=day_sky, outline=day_sky)
        self.canvas.create_rectangle(0, HEIGHT * 0.55, WIDTH, HEIGHT, fill=horizon, outline=horizon)

        if progress < 0.5:
            sun_x = 90 + progress * 460
            sun_y = 100 + progress * 90
            self.canvas.create_oval(sun_x - 42, sun_y - 42, sun_x + 42, sun_y + 42, fill="#ffd166", outline="")
        else:
            moon_x = 90 + (progress - 0.5) * 460
            moon_y = 170 - (progress - 0.5) * 90
            self.canvas.create_oval(moon_x - 30, moon_y - 30, moon_x + 30, moon_y + 30, fill="#f1faee", outline="")
            self.canvas.create_oval(moon_x - 14, moon_y - 30, moon_x + 36, moon_y + 24, fill=day_sky, outline="")
            for star_x, star_y, size in self.stars:
                self.canvas.create_oval(
                    star_x - size,
                    star_y - size,
                    star_x + size,
                    star_y + size,
                    fill="#f8f9fa",
                    outline="",
                )

        for cloud in self.clouds:
            x = cloud["x"]
            y = cloud["y"]
            size = cloud["size"]
            color = "#f7fbff"
            self.canvas.create_oval(x - size, y - size * 0.2, x, y + size * 0.55, fill=color, outline="")
            self.canvas.create_oval(x - size * 0.2, y - size * 0.45, x + size * 0.75, y + size * 0.45, fill=color, outline="")
            self.canvas.create_oval(x + size * 0.35, y - size * 0.2, x + size * 1.25, y + size * 0.55, fill=color, outline="")

        self.canvas.create_polygon(
            0,
            HEIGHT - GROUND_HEIGHT - 70,
            90,
            HEIGHT - GROUND_HEIGHT - 135,
            190,
            HEIGHT - GROUND_HEIGHT - 70,
            fill="#87b66b",
            outline="",
        )
        self.canvas.create_polygon(
            150,
            HEIGHT - GROUND_HEIGHT - 55,
            290,
            HEIGHT - GROUND_HEIGHT - 160,
            410,
            HEIGHT - GROUND_HEIGHT - 55,
            fill="#6da95b",
            outline="",
        )
        self.canvas.create_polygon(
            310,
            HEIGHT - GROUND_HEIGHT - 48,
            410,
            HEIGHT - GROUND_HEIGHT - 120,
            520,
            HEIGHT - GROUND_HEIGHT - 48,
            fill="#5a944e",
            outline="",
        )

    def draw_pipes(self) -> None:
        for pipe in self.pipes:
            left = pipe.x
            right = pipe.x + PIPE_WIDTH
            gap_top = pipe.gap_y - PIPE_GAP / 2
            gap_bottom = pipe.gap_y + PIPE_GAP / 2

            self.draw_pipe_section(left, right, 0, gap_top, top_cap=True)
            self.draw_pipe_section(left, right, gap_bottom, HEIGHT - GROUND_HEIGHT, top_cap=False)

    def draw_pipe_section(self, left: float, right: float, top: float, bottom: float, top_cap: bool) -> None:
        body_color = "#58b64c"
        edge_color = "#2e7d32"
        shade_color = "#9ee493"
        self.canvas.create_rectangle(left, top, right, bottom, fill=body_color, outline=edge_color, width=3)
        self.canvas.create_rectangle(left + 8, top, left + 20, bottom, fill=shade_color, outline="")

        cap_height = 26
        cap_left = left - 6
        cap_right = right + 6
        if top_cap:
            cap_top = bottom - cap_height
            cap_bottom = bottom
        else:
            cap_top = top
            cap_bottom = top + cap_height
        self.canvas.create_rectangle(cap_left, cap_top, cap_right, cap_bottom, fill=body_color, outline=edge_color, width=3)
        self.canvas.create_rectangle(cap_left + 8, cap_top, cap_left + 20, cap_bottom, fill=shade_color, outline="")

    def draw_ground(self) -> None:
        ground_top = HEIGHT - GROUND_HEIGHT
        self.canvas.create_rectangle(0, ground_top, WIDTH, HEIGHT, fill="#ded895", outline="")
        self.canvas.create_rectangle(0, ground_top, WIDTH, ground_top + 24, fill="#d0bf5a", outline="")

        offset = (self.tick * PIPE_SPEED * 1.2) % 36
        for x in range(-40, WIDTH + 40, 36):
            x0 = x - offset
            self.canvas.create_polygon(
                x0,
                ground_top + 24,
                x0 + 18,
                ground_top + 10,
                x0 + 36,
                ground_top + 24,
                fill="#bea24a",
                outline="",
            )

        for x in range(0, WIDTH + 30, 22):
            blade_height = 6 + ((x // 22) % 4) * 2
            self.canvas.create_line(
                x - (offset * 0.4) % 22,
                ground_top,
                x + 2 - (offset * 0.4) % 22,
                ground_top - blade_height,
                fill="#4f8f42",
                width=2,
            )

    def draw_bird(self) -> None:
        x = self.bird_x
        y = self.bird_y
        wing_lift = min(14, max(-14, -self.bird_velocity * 2.2))

        self.canvas.create_oval(x - 20, y - 16, x + 22, y + 18, fill="#ffd54f", outline="#c48c18", width=3)
        self.canvas.create_oval(x - 6, y - 11, x + 8, y + 3, fill="#fff8e1", outline="")
        self.canvas.create_polygon(x + 14, y - 2, x + 34, y + 4, x + 14, y + 10, fill="#ff8f00", outline="#d26d00")
        self.canvas.create_oval(x + 4, y - 8, x + 12, y, fill="#263238", outline="")

        wing_points = [
            x - 8,
            y + 2,
            x - 22,
            y + wing_lift,
            x - 4,
            y + 14,
        ]
        self.canvas.create_polygon(wing_points, fill="#ffca28", outline="#c48c18", width=2)

    def draw_score(self) -> None:
        self.canvas.create_text(
            WIDTH / 2,
            68,
            text=str(self.score),
            fill="white",
            font=("Helvetica", 34, "bold"),
        )
        self.canvas.create_text(
            WIDTH - 90,
            32,
            text=f"Best {self.best_score}",
            fill="#15324d",
            font=("Helvetica", 14, "bold"),
        )

    def draw_overlays(self) -> None:
        if not self.running and not self.game_over:
            self.canvas.create_text(
                WIDTH / 2,
                HEIGHT * 0.28,
                text="FLAPPY",
                fill="#15324d",
                font=("Helvetica", 42, "bold"),
            )
            self.canvas.create_text(
                WIDTH / 2,
                HEIGHT * 0.35,
                text="Press Space or Click to start",
                fill="#15324d",
                font=("Helvetica", 18, "bold"),
            )
            self.canvas.create_text(
                WIDTH / 2,
                HEIGHT * 0.39,
                text="P pauses   R resets   Esc quits",
                fill="#214d72",
                font=("Helvetica", 14),
            )
            return

        if self.paused:
            self.canvas.create_rectangle(70, 240, WIDTH - 70, 390, fill="#15324d", outline="", stipple="gray50")
            self.canvas.create_text(
                WIDTH / 2,
                295,
                text="Paused",
                fill="white",
                font=("Helvetica", 28, "bold"),
            )
            self.canvas.create_text(
                WIDTH / 2,
                335,
                text="Press P to continue",
                fill="#d8ecff",
                font=("Helvetica", 16),
            )

        if self.game_over:
            self.canvas.create_rectangle(60, 220, WIDTH - 60, 430, fill="#1f3142", outline="")
            self.canvas.create_text(
                WIDTH / 2,
                270,
                text="Game Over",
                fill="white",
                font=("Helvetica", 30, "bold"),
            )
            self.canvas.create_text(
                WIDTH / 2,
                315,
                text=f"Score {self.score}",
                fill="#ffe082",
                font=("Helvetica", 20, "bold"),
            )
            self.canvas.create_text(
                WIDTH / 2,
                350,
                text=f"Best {self.best_score}",
                fill="#d8ecff",
                font=("Helvetica", 18),
            )
            self.canvas.create_text(
                WIDTH / 2,
                390,
                text="Space or click to try again",
                fill="#d8ecff",
                font=("Helvetica", 16),
            )

    @staticmethod
    def mix_color(start: str, end: str, amount: float) -> str:
        amount = max(0.0, min(1.0, amount))
        start_rgb = tuple(int(start[index:index + 2], 16) for index in (1, 3, 5))
        end_rgb = tuple(int(end[index:index + 2], 16) for index in (1, 3, 5))
        mixed = tuple(round(a + (b - a) * amount) for a, b in zip(start_rgb, end_rgb))
        return "#{:02x}{:02x}{:02x}".format(*mixed)

    def run(self) -> None:
        self.root.mainloop()


if __name__ == "__main__":
    FlappyGame().run()
