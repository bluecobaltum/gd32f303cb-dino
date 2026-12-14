"""Desktop preview of the GD32 128x32 Dino game (no board required)."""

from time import monotonic
import tkinter as tk

SCALE = 6
WIDTH, HEIGHT = 128, 32
FRAME_INTERVAL_MS = 40
JUMP_BUFFER_FRAMES = 3
LANDING_FRAMES = 2
COIN_SPARK_FRAMES = 5
REWARD_FRAMES = 15
CRITICAL_POINTS = 8
SCORE_LIMIT = 9999
BACKGROUND = "#081018"
FOREGROUND = "#d8f7ff"
GLYPHS = {
    "A": (30, 5, 30),
    "B": (31, 21, 10),
    "C": (14, 17, 17),
    "D": (31, 17, 14),
    "E": (31, 21, 17),
    "I": (17, 31, 17),
    "K": (31, 4, 27),
    "M": (31, 6, 31),
    "N": (31, 14, 31),
    "O": (31, 17, 31),
    "R": (31, 5, 26),
    "S": (22, 21, 13),
    "T": (1, 31, 1),
    "U": (31, 16, 31),
    "V": (15, 16, 15),
    "X": (27, 4, 27),
    "Y": (3, 28, 3),
    "+": (4, 14, 4),
}
TITLE_GLYPHS = {
    "D": (127, 65, 65, 65, 62),
    "E": (127, 73, 73, 73, 65),
    "I": (65, 65, 127, 65, 65),
    "N": (127, 6, 8, 48, 127),
    "O": (62, 65, 65, 65, 62),
    "R": (127, 9, 25, 41, 70),
    "U": (63, 64, 64, 64, 63),
    "V": (31, 32, 64, 32, 31),
}
DIGITS = ((31, 17, 31), (0, 31, 0), (29, 21, 23), (21, 21, 31),
          (7, 4, 31), (23, 21, 29), (31, 21, 29), (1, 1, 31),
          (31, 21, 31), (23, 21, 31))


class DinoPreview:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("GD32 Dino - OLED 128x32 preview")
        self.canvas = tk.Canvas(self.root, width=WIDTH * SCALE,
                                height=HEIGHT * SCALE, bg=BACKGROUND,
                                highlightthickness=0)
        self.canvas.pack(padx=12, pady=(12, 4))
        tk.Label(self.root, text="Space / ↑ (K4): Start or jump     ↓: Duck     R (K3): Retry     P: Pause",
                 font=("Segoe UI", 11)).pack(pady=(0, 10))
        self.keys = set()
        self.last_jump = False
        self.last_restart = False
        self.last_pause = False
        self.game_started = False
        self.best_score = 0
        self.reset()
        self.root.bind("<KeyPress>", self.key_down)
        self.root.bind("<KeyRelease>", self.key_up)
        self.root.focus_force()
        self.tick()

    def reset(self):
        self.obstacle_x = 127
        self.coin_x = 95
        self.coin_active = True
        self.coin_multiplier = 1
        self.obstacles_cleared = 0
        self.jump_y = 0
        self.jump_velocity = 0
        self.score = 0
        self.game_over = False
        self.game_paused = False
        self.duck_pose = False
        self.pause_cooldown = 0
        self.jump_buffer = 0
        self.run_tick = 0
        self.landing_frames = 0
        self.reward_frames = 0
        self.reward_points = 0
        self.coin_spark_x = 0

    def key_down(self, event):
        self.keys.add(event.keysym.lower())

    def key_up(self, event):
        self.keys.discard(event.keysym.lower())

    def pixel(self, x, y, color=FOREGROUND):
        if 0 <= x < WIDTH and 0 <= y < HEIGHT:
            self.canvas.create_rectangle(x * SCALE, y * SCALE,
                                         (x + 1) * SCALE, (y + 1) * SCALE,
                                         fill=color, outline="")

    def rect(self, x, y, w, h):
        if w and h:
            self.canvas.create_rectangle(x * SCALE, y * SCALE,
                                         (x + w) * SCALE, (y + h) * SCALE,
                                         fill=FOREGROUND, outline="")

    def columns(self, columns, height, x, y, scale):
        for col, bits in enumerate(columns):
            for row in range(height):
                if bits & (1 << row):
                    self.rect(x + col * scale, y + row * scale, scale, scale)

    def glyph(self, glyph, x, y):
        columns = DIGITS[int(glyph)] if "0" <= glyph <= "9" else GLYPHS.get(glyph, ())
        self.columns(columns, 5, x, y, 1)

    def text(self, text, x, y):
        for char in text:
            self.glyph(char, x, y)
            x += 4

    def title(self, text, y):
        x = (WIDTH + 2 - 12 * len(text)) // 2
        for char in text:
            self.columns(TITLE_GLYPHS.get(char, ()), 7, x, y, 2)
            x += 12

    def number(self, value, x, y):
        for offset in (15, 10, 5, 0):
            self.glyph(str(value % 10), x + offset, y)
            value //= 10

    def update(self, jump, duck, restart, pause):
        jump_edge = jump and not self.last_jump
        restart_edge = restart and not self.last_restart
        pause_edge = pause and not self.last_pause
        self.last_jump, self.last_restart = jump, restart
        self.last_pause = pause
        if not self.game_started:
            if jump_edge or restart_edge:
                self.game_started = True
                self.reset()
            return
        if restart_edge:
            self.reset()
            return
        if self.pause_cooldown:
            self.pause_cooldown -= 1
        elif pause_edge and not self.game_over:
            self.game_paused = not self.game_paused
            self.pause_cooldown = 4
        if self.game_paused:
            return
        if self.game_over:
            return
        self.run_tick = (self.run_tick + 1) % 256
        self.landing_frames = max(0, self.landing_frames - 1)
        self.reward_frames = max(0, self.reward_frames - 1)
        self.duck_pose = duck
        if duck:
            self.jump_buffer = 0
        elif jump_edge:
            self.jump_buffer = JUMP_BUFFER_FRAMES
        if self.jump_buffer and self.jump_y == 0:
            self.jump_velocity = 11
            self.jump_buffer = 0
            self.landing_frames = 0
        elif self.jump_buffer:
            self.jump_buffer -= 1
        if duck and self.jump_y > 0 and self.jump_velocity > -10:
            self.jump_velocity = -10
        if self.jump_y > 0 or self.jump_velocity > 0:
            next_y = self.jump_y + self.jump_velocity
            self.jump_velocity -= 2
            if next_y <= 0:
                self.jump_y = self.jump_velocity = 0
                self.landing_frames = LANDING_FRAMES
            else:
                self.jump_y = next_y
        speed = min(7, 3 + self.obstacles_cleared // 4)
        self.obstacle_x -= speed
        self.coin_x -= speed
        if self.obstacle_x < -8:
            self.obstacle_x = 127
            self.coin_x = 95
            self.coin_active = True
            self.obstacles_cleared += 1
        if self.obstacle_x < 25 and self.obstacle_x + 8 > 12:
            if self.obstacles_cleared % 2 == 0:
                self.game_over = self.jump_y < 18
            elif not (duck and self.jump_y == 0) and self.jump_y < 26:
                self.game_over = True
        if self.coin_active and not self.game_over:
            if self.coin_x < 25 and self.coin_x + 5 > 12 and self.jump_y >= 6:
                self.score = min(SCORE_LIMIT, self.score + self.coin_multiplier)
                self.best_score = max(self.best_score, self.score)
                self.coin_active = False
                self.coin_spark_x = self.coin_x + 2
                self.reward_frames = REWARD_FRAMES
                self.reward_points = self.coin_multiplier
                self.coin_multiplier = min(8, self.coin_multiplier * 2)
            elif self.coin_x < 8:
                self.coin_active = False
                self.coin_multiplier = 1

    def draw_dino(self):
        top = 18 - self.jump_y // 2
        stride = (self.run_tick >> 1) & 1
        if self.duck_pose and self.jump_y == 0:
            self.rect(12, 25, 12, 3)
            self.rect(19, 23, 6, 3)
            self.rect(13 + stride, 28, 5, 1)
            self.rect(5 + stride * 2, 27, 3, 1)
            self.pixel(3 + stride * 2, 28)
            return

        if self.landing_frames:
            top += 2
        self.rect(13, top + 3, 7, 6 if self.landing_frames else 8)
        self.rect(17, top, 8, 5)
        self.rect(10, top + 8, 4, 2)
        self.pixel(22, top + 1, BACKGROUND)
        if self.jump_y > 0:
            if self.jump_velocity > 0:
                self.rect(13, top + 10, 4, 2)
                self.rect(19, top + 9, 3, 2)
            else:
                self.rect(12, top + 10, 3, 2)
                self.rect(20, top + 11, 2, 2)
        elif self.landing_frames:
            self.rect(12, 27, 9, 2)
            self.pixel(6, 27)
            self.pixel(9, 28)
        else:
            self.rect(13 + stride * 2, 27, 3, 2)
            self.rect(20 - stride * 2, 26, 2, 2)

    def draw_reward(self):
        if not self.reward_frames:
            return
        age = REWARD_FRAMES - self.reward_frames
        if age < COIN_SPARK_FRAMES:
            radius = age + 2
            self.pixel(self.coin_spark_x - radius, 14)
            self.pixel(self.coin_spark_x + radius, 14)
            self.pixel(self.coin_spark_x, 14 - radius)
            self.pixel(self.coin_spark_x, 14 + radius)
            if self.reward_points == CRITICAL_POINTS:
                for dx in (-radius, radius):
                    for dy in (-radius, radius):
                        self.pixel(self.coin_spark_x + dx, 14 + dy)

        if self.reward_points == CRITICAL_POINTS:
            flare = min(age, 3)
            self.text("CRIT +8", 50, 3)
            self.rect(47, 1, 33, 1)
            self.rect(47, 9, 33, 1)
            self.rect(43 - flare, 5, 3, 1)
            self.rect(81 + flare, 5, 3, 1)
        elif self.reward_points > 1:
            self.text(f"COMBO X{self.reward_points}", 48, 3)

    def draw(self):
        self.canvas.delete("all")
        if not self.game_started:
            self.title("DINO RUN", 2)
            self.text("K4 START", 48, 21)
            self.rect(0, 29, 128, 1)
            self.draw_dino()
            return
        if self.game_over:
            self.title("RUN OVER", 1)
            self.text("SCORE", 7, 16)
            self.number(self.score, 32, 16)
            self.text("BEST", 70, 16)
            self.number(self.best_score, 91, 16)
            self.text("K3 RETRY", 48, 25)
            return
        self.rect(0, 29, 128, 1)
        self.draw_dino()
        if self.obstacles_cleared % 2 == 0:
            self.rect(self.obstacle_x, 20, 5, 9)
            self.rect(self.obstacle_x - 2, 22, 2, 4)
        else:
            self.rect(self.obstacle_x, 18, 8, 3)
            wing_y = 21 if self.run_tick & 4 else 16
            self.rect(self.obstacle_x + 2, wing_y, 3, 2)
        if self.coin_active:
            for dx, dy in ((2, 12), (1, 13), (3, 13), (0, 14),
                           (4, 14), (1, 15), (3, 15), (2, 16)):
                self.pixel(self.coin_x + dx, dy)
        self.draw_reward()
        for x, y in ((1, 2), (3, 4), (1, 4), (3, 2)):
            self.pixel(x, y)
        self.glyph(str(self.coin_multiplier), 5, 2)
        self.number(self.score, 106, 2)
        if self.game_paused:
            self.rect(59, 10, 3, 12)
            self.rect(66, 10, 3, 12)

    def tick(self):
        started = monotonic()
        jump = bool(self.keys & {"space", "up"})
        duck = "down" in self.keys
        restart = "r" in self.keys
        pause = "p" in self.keys
        self.update(jump, duck, restart, pause)
        self.draw()
        elapsed_ms = int((monotonic() - started) * 1000)
        self.root.after(max(1, FRAME_INTERVAL_MS - elapsed_ms), self.tick)


if __name__ == "__main__":
    preview = DinoPreview()
    preview.root.mainloop()
