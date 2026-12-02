"""Phone Memory — Scene 2: Coding Session. A playable PyCharm-themed shooter."""

import math
import random
import sys
from pathlib import Path

import pygame

from sound_fx import SoundBank


WIDTH, HEIGHT = 1280, 720
FPS = 60
FLOOR_Y = 617
WAVE_DURATION = 5 * FPS
BOSS_DURATION = 15 * FPS
TOTAL_DURATION = WAVE_DURATION + BOSS_DURATION
BOSS_WARNING_FRAMES = 45
BOSS_ENTRANCE_FRAMES = 24
BOSS_DEATH_FRAMES = 75
BOSS_MAX_HP = 320
BG = (38, 40, 48)
PANEL = (49, 51, 59)
PURPLE = (178, 128, 255)
CYAN = (90, 235, 255)
GOLD = (255, 207, 89)
WHITE = (238, 241, 248)
RED = (255, 76, 96)
ERROR_NAMES = ("SyntaxError", "IndentationError", "NameError", "TypeError", "ZeroDivisionError")
CODE_LINES = (
    "def calculator(a, b, op):",
    "    if op == '+':",
    "        return a + b",
    "    elif op == '-':",
    "        return a - b",
    "    elif op == '*':",
    "        return a * b",
    "    else:",
    "        return 'Invalid operator'",
    "print(calculator(8, 2, '+'))",
)
BEAM_SNIPPETS = ("if op == '+':", "return True", "elif hp <= 0:", "fix()")
BOSS_RUNES = ("ERR!", "FAIL", "else:", "0/100", "SYNTAX")
CALCULATOR_ANSWERS = ("return 10", "return 6", "return 16", "return 'Invalid operator'")


def clamp(value, low, high):
    return max(low, min(high, value))


def point_to_segment_dist(px, py, x1, y1, x2, y2):
    """Return shortest Euclidean distance from point (px, py) to segment (x1, y1)-(x2, y2)."""
    dx, dy = x2 - x1, y2 - y1
    seg_len_sq = dx * dx + dy * dy
    if seg_len_sq <= 1e-6:
        return math.hypot(px - x1, py - y1)
    t = clamp(((px - x1) * dx + (py - y1) * dy) / seg_len_sq, 0.0, 1.0)
    proj_x = x1 + t * dx
    proj_y = y1 + t * dy
    return math.hypot(px - proj_x, py - proj_y)


class SpriteLibrary:
    """Load prepared transparent sprites or generate readable procedural stand-ins."""

    def __init__(self):
        self.root = Path(__file__).resolve().parent / "assets"
        self.cache = {}

    def _load_raw(self, name):
        key = ("__raw__", name)
        if key in self.cache:
            return self.cache[key]
        path = self.root / name
        image = None
        if path.is_file():
            try:
                image = pygame.image.load(str(path)).convert_alpha()
            except pygame.error as exc:
                print(f"Could not load {path.name}: {exc}")
        if image is None:
            image = self._fallback(name)
        self.cache[key] = image
        return image

    def get(self, name, size=None):
        key = (name, size)
        if key in self.cache:
            return self.cache[key]
        image = self._load_raw(name)
        if size:
            image = pygame.transform.smoothscale(image, size)
        self.cache[key] = image
        return image

    def get_by_height(self, name, target_height):
        raw = self._load_raw(name)
        w, h = raw.get_size()
        target_width = max(1, round(w * (target_height / max(1, h))))
        return self.get(name, (target_width, target_height))

    def get_fitted(self, name, max_width, max_height):
        raw = self._load_raw(name)
        w, h = raw.get_size()
        scale = min(max_width / max(1, w), max_height / max(1, h))
        size = (max(1, round(w * scale)), max(1, round(h * scale)))
        return self.get(name, size)

    def get_soft_background(self, size):
        key = ("__soft_bg__", size)
        if key in self.cache:
            return self.cache[key]
        path = self.root / "bg_pycharm.png"
        if not path.is_file():
            return None
        raw = self._load_raw("bg_pycharm.png")
        # Soft-defocus the IDE screenshot so foreground gameplay stays crisp and readable.
        tiny = pygame.transform.smoothscale(raw, (320, 180))
        soft = pygame.transform.smoothscale(tiny, size)
        self.cache[key] = soft
        return soft

    @staticmethod
    def _fallback(name):
        if name.startswith("karen_"):
            surface = pygame.Surface((112, 176), pygame.SRCALPHA)
            pygame.draw.ellipse(surface, (245, 204, 170), (41, 5, 34, 36))
            pygame.draw.ellipse(surface, (50, 30, 25), (37, 1, 43, 26))
            pygame.draw.rect(surface, (94, 89, 190), (31, 40, 52, 73), border_radius=13)
            pygame.draw.rect(surface, (240, 197, 161), (35, 108, 19, 57), border_radius=8)
            pygame.draw.rect(surface, (240, 197, 161), (62, 108, 19, 57), border_radius=8)
            pygame.draw.rect(surface, (48, 46, 65), (29, 158, 26, 13), border_radius=5)
            pygame.draw.rect(surface, (48, 46, 65), (59, 158, 26, 13), border_radius=5)
            pygame.draw.rect(surface, (60, 60, 72), (64, 67, 45, 9), border_radius=4)
            pygame.draw.rect(surface, (190, 195, 205), (102, 63, 10, 4))
            return surface
        if name == "ryza_boss.png":
            surface = pygame.Surface((210, 250), pygame.SRCALPHA)
            pygame.draw.ellipse(surface, (239, 191, 157), (72, 10, 66, 75))
            pygame.draw.ellipse(surface, (47, 31, 28), (66, 5, 78, 35))
            pygame.draw.polygon(surface, (70, 54, 105), [(62, 78), (147, 78), (188, 236), (28, 236)])
            pygame.draw.rect(surface, (56, 61, 80), (27, 192, 156, 42), border_radius=7)
            pygame.draw.rect(surface, (83, 218, 243), (39, 200, 132, 25), border_radius=3)
            pygame.draw.line(surface, (225, 228, 245), (55, 207), (150, 207), 2)
            return surface
        if name == "shield.png":
            surface = pygame.Surface((76, 84), pygame.SRCALPHA)
            pts = [(38, 6), (68, 18), (64, 52), (38, 78), (12, 52), (8, 18)]
            pygame.draw.polygon(surface, (42, 156, 224), pts)
            inner = [(38, 13), (60, 22), (57, 49), (38, 69), (19, 49), (16, 22)]
            pygame.draw.polygon(surface, (90, 235, 255), inner)
            pygame.draw.polygon(surface, (235, 252, 255), pts, 3)
            pygame.draw.line(surface, (235, 252, 255), (38, 16), (38, 66), 3)
            pygame.draw.line(surface, (235, 252, 255), (20, 36), (56, 36), 3)
            return surface
        if name.startswith("mag_"):
            surface = pygame.Surface((72, 86), pygame.SRCALPHA)
            color = (239, 177, 69) if name == "mag_single.png" else (227, 91, 94)
            pygame.draw.rect(surface, color, (13, 22, 46, 56), border_radius=9)
            pygame.draw.rect(surface, (64, 51, 45), (20, 12, 32, 18), border_radius=4)
            for y in range(34, 68, 9):
                pygame.draw.line(surface, (255, 225, 147), (21, y), (51, y), 3)
            return surface
        if name == "gun_gauge.png":
            surface = pygame.Surface((230, 74), pygame.SRCALPHA)
            pygame.draw.rect(surface, (176, 185, 202), (12, 20, 184, 28), border_radius=8)
            pygame.draw.rect(surface, (137, 147, 168), (140, 38, 42, 34), border_radius=5)
            pygame.draw.rect(surface, (95, 105, 124), (193, 26, 34, 15), border_radius=3)
            return surface
        surface = pygame.Surface((48, 40), pygame.SRCALPHA)
        pygame.draw.rect(surface, GOLD, (5, 8, 38, 26), border_radius=5)
        pygame.draw.line(surface, (255, 255, 255), (10, 14), (39, 14), 2)
        return surface


class Bullet:
    def __init__(self, x, y, vx, vy, dual=False, golden=False, answer="return 10", damage=2):
        self.x, self.y = float(x), float(y)
        self.vx, self.vy = float(vx), float(vy)
        self.dual = dual
        self.golden = golden
        self.damage = damage
        self.word = answer
        self.angle = math.degrees(math.atan2(-self.vy, self.vx))
        w = min(210, max(72, len(self.word) * 8 + 14))
        self.rect = pygame.Rect(0, 0, w, 22)
        self.rect.center = (round(self.x), round(self.y))

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.rect.center = (round(self.x), round(self.y))
        return self.x < -80 or self.x > WIDTH + 80 or self.y < -60 or self.y > HEIGHT + 60

    def draw(self, screen, font):
        color = GOLD if self.golden else CYAN
        if self.dual:
            color = (255, 182, 87)
        w, h = self.rect.size
        pill = pygame.Surface((w + 16, h + 16), pygame.SRCALPHA)
        pygame.draw.ellipse(pill, (*color, 95), pill.get_rect())
        inner = pygame.Rect(8, 8, w, h)
        pygame.draw.rect(pill, (18, 26, 42), inner, border_radius=8)
        pygame.draw.rect(pill, color, inner, 2, border_radius=8)
        txt = font.render(self.word, True, WHITE)
        pill.blit(txt, (inner.centerx - txt.get_width() // 2, inner.centery - txt.get_height() // 2))
        rotated = pygame.transform.rotate(pill, self.angle)
        screen.blit(rotated, rotated.get_rect(center=(round(self.x), round(self.y))))


class EnemyShot:
    def __init__(self, x, y, tx, ty, label="!", speed=5.0):
        self.x, self.y = float(x), float(y)
        dx, dy = tx - x, ty - y
        length = max(1, math.hypot(dx, dy))
        self.vx, self.vy = dx / length * speed, dy / length * speed
        self.label = label
        w = 34 if len(label) <= 1 else 46
        self.rect = pygame.Rect(round(x - w // 2), round(y - 13), w, 26)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.rect.center = (round(self.x), round(self.y))
        return self.x < -40 or self.x > WIDTH + 40 or self.y < 35 or self.y > HEIGHT + 40

    def draw(self, screen, font):
        glow = pygame.Surface((self.rect.width + 16, self.rect.height + 16), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, (255, 65, 95, 95), glow.get_rect())
        screen.blit(glow, (self.rect.x - 8, self.rect.y - 8))
        pygame.draw.ellipse(screen, (118, 24, 42), self.rect)
        pygame.draw.ellipse(screen, (255, 120, 130), self.rect, 2)
        txt = font.render(self.label, True, (255, 242, 200))
        screen.blit(txt, (self.rect.centerx - txt.get_width() // 2, self.rect.centery - txt.get_height() // 2))


class ErrorEnemy:
    """Flying syntax/runtime error that actively homes toward Karen until shot down."""

    def __init__(self, x, y, name=None, hp=4, speed=None):
        self.x, self.y = float(x), float(y)
        self.name = name or random.choice(ERROR_NAMES)
        self.max_hp = hp
        self.hp = hp
        self.speed = speed if speed is not None else random.uniform(1.85, 2.45)
        self.vx = 0.0
        self.vy = 0.0
        self.age = random.random() * 6
        self.flash = 0
        self.fire_timer = random.randint(55, 115)
        self.rect = pygame.Rect(round(x), round(y), 184, 64)

    def bounce_from(self, target_x, target_y):
        dx = self.rect.centerx - target_x
        dy = self.rect.centery - target_y
        dist = max(1.0, math.hypot(dx, dy))
        self.x += (dx / dist) * 110
        self.y = clamp(self.y + (dy / dist) * 70, 58, FLOOR_Y - self.rect.height - 10)
        self.rect.topleft = (round(self.x), round(self.y))

    def update(self, player, shots):
        self.age += 0.08
        tx, ty = player.rect.centerx, player.rect.centery
        dx = tx - self.rect.centerx
        dy = ty - self.rect.centery
        dist = max(1.0, math.hypot(dx, dy))

        desired_vx = (dx / dist) * self.speed
        desired_vy = (dy / dist) * self.speed + math.sin(self.age * 2.4) * 0.75
        self.vx += (desired_vx - self.vx) * 0.09
        self.vy += (desired_vy - self.vy) * 0.09

        self.x = clamp(self.x + self.vx, -190, WIDTH + 20)
        self.y = clamp(self.y + self.vy, 52, FLOOR_Y - self.rect.height - 4)
        self.rect.topleft = (round(self.x), round(self.y))

        self.fire_timer -= 1
        if self.fire_timer <= 0:
            if dist > 230:
                shots.append(EnemyShot(self.rect.centerx, self.rect.centery, tx, ty))
            self.fire_timer = random.randint(135, 200)
        self.flash = max(0, self.flash - 1)

    def draw(self, screen, font):
        # High-contrast crimson aura so flying errors never blend into the background.
        aura = pygame.Surface((self.rect.width + 52, self.rect.height + 34), pygame.SRCALPHA)
        pygame.draw.ellipse(aura, (255, 58, 95, 58), aura.get_rect())
        screen.blit(aura, (self.rect.x - 26, self.rect.y - 17))

        wing_flap = math.sin(self.age * 5.2) * 9
        wing_color = (255, 146, 166) if not self.flash else WHITE
        left_wing = [
            (self.rect.left + 12, self.rect.centery - 4),
            (self.rect.left - 20, self.rect.centery - 20 + int(wing_flap)),
            (self.rect.left - 11, self.rect.centery + 9),
        ]
        right_wing = [
            (self.rect.right - 12, self.rect.centery - 4),
            (self.rect.right + 20, self.rect.centery - 20 + int(wing_flap)),
            (self.rect.right + 11, self.rect.centery + 9),
        ]
        pygame.draw.polygon(screen, (116, 36, 56), left_wing)
        pygame.draw.polygon(screen, wing_color, left_wing, 2)
        pygame.draw.polygon(screen, (116, 36, 56), right_wing)
        pygame.draw.polygon(screen, wing_color, right_wing, 2)

        color = (255, 224, 226) if self.flash else (74, 28, 44)
        pygame.draw.rect(screen, color, self.rect, border_radius=9)
        pygame.draw.rect(screen, (255, 108, 128) if not self.flash else WHITE, self.rect, 2, border_radius=9)
        label_surface = font.render(self.name, True, (255, 236, 240))
        screen.blit(label_surface, (self.rect.centerx - label_surface.get_width() // 2, self.rect.y + 9))
        pygame.draw.rect(
            screen,
            (46, 22, 32),
            (self.rect.x + 8, self.rect.bottom - 14, self.rect.width - 16, 7),
            border_radius=3,
        )
        pygame.draw.rect(
            screen,
            (255, 104, 124),
            (
                self.rect.x + 8,
                self.rect.bottom - 14,
                int((self.rect.width - 16) * max(0.0, self.hp) / self.max_hp),
                7,
            ),
            border_radius=3,
        )


class Magazine:
    """Collectible power-up (rapid-fire mag, double overclock, or firewall shield)."""

    def __init__(self, x, y, kind=None):
        self.x, self.y = float(x), float(y)
        self.kind = kind or random.choice(("mag_single.png", "mag_double.png", "shield.png"))
        self.vy = 0.0
        self.age = random.random() * 6
        self.rect = pygame.Rect(round(x), round(y), 52, 58)

    def update(self, platforms):
        self.age += 0.07
        self.vy = min(7, self.vy + 0.35)
        self.y += self.vy
        self.rect.topleft = (round(self.x), round(self.y))
        for platform in platforms:
            if self.vy > 0 and self.rect.colliderect(platform):
                self.y = platform.top - self.rect.height
                self.vy = 0
                self.rect.top = round(self.y)
                break
        if self.rect.bottom >= FLOOR_Y:
            self.y = FLOOR_Y - self.rect.height
            self.vy = 0
            self.rect.top = round(self.y)

    def draw(self, screen, sprites, small_font):
        bob = int(math.sin(self.age * 3) * 5)
        is_shield = self.kind == "shield.png"
        accent = CYAN if is_shield else GOLD
        center = (self.rect.centerx, self.rect.centery + bob)

        # Bright badge backing so dark metallic sprites stay clearly visible over the IDE background.
        glow = pygame.Surface((86, 86), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*accent, 75), (43, 43), 38)
        pygame.draw.circle(glow, (255, 255, 255, 120), (43, 43), 29, 2)
        pygame.draw.circle(glow, (22, 28, 42, 210), (43, 43), 27)
        screen.blit(glow, (center[0] - 43, center[1] - 43))

        icon = sprites.get_fitted(self.kind, 44, 48)
        screen.blit(icon, icon.get_rect(center=center))

        if self.kind == "mag_single.png":
            label = "ATK SPD +"
        elif self.kind == "mag_double.png":
            label = "DOUBLE SHOT"
        else:
            label = "SHIELD +3"
        text = small_font.render(label, True, accent)
        pill = pygame.Rect(
            self.rect.centerx - text.get_width() // 2 - 6,
            self.rect.bottom + bob,
            text.get_width() + 12,
            text.get_height() + 4,
        )
        pygame.draw.rect(screen, (18, 22, 34), pill, border_radius=5)
        pygame.draw.rect(screen, accent, pill, 1, border_radius=5)
        screen.blit(text, (pill.x + 6, pill.y + 2))


class Player:
    def __init__(self, sprites):
        self.sprites = sprites
        self.hitbox_size = (72, 176)
        self.x, self.y = 148.0, FLOOR_Y - self.hitbox_size[1]
        self.vx = self.vy = 0.0
        self.facing = 1
        self.hp = 100
        self.invuln = 0
        self.shoot_cooldown = 0
        self.shoot_pose_timer = 0
        self.answer_index = 0
        self.anim = 0
        self.on_ground = True
        self.drop_timer = 0
        self.rect = pygame.Rect(round(self.x), round(self.y), *self.hitbox_size)

    def muzzle_pos(self):
        shoot_sprite = self.sprites.get_by_height("karen_shoot.png", self.hitbox_size[1])
        sprite_w = shoot_sprite.get_width()
        muzzle_y = self.rect.top + int(self.hitbox_size[1] * 0.175)
        if self.facing > 0:
            muzzle_x = self.rect.left - 4 + sprite_w
        else:
            muzzle_x = self.rect.right + 4 - sprite_w
        return muzzle_x, muzzle_y

    def update(self, keys, platforms, aim_pos=None):
        moving = False
        self.vx = 0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            self.vx = -5
            self.facing = -1
            moving = True
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            self.vx = 5
            self.facing = 1
            moving = True
        if aim_pos is not None:
            self.facing = 1 if aim_pos[0] >= self.rect.centerx else -1

        self.x = clamp(self.x + self.vx, 24, WIDTH - self.hitbox_size[0] - 24)
        self.rect.x = round(self.x)
        self.vy += 0.65
        self.vy = min(self.vy, 13)
        old_bottom = self.rect.bottom
        self.y += self.vy
        self.rect.y = round(self.y)
        self.on_ground = False
        if self.drop_timer:
            self.drop_timer -= 1
        elif self.vy >= 0:
            for platform in platforms:
                horiz_overlap = self.rect.right > platform.left + 8 and self.rect.left < platform.right - 8
                if horiz_overlap and old_bottom <= platform.top + 8 and self.rect.bottom >= platform.top:
                    self.rect.bottom = platform.top
                    self.y = float(self.rect.y)
                    self.vy = 0
                    self.on_ground = True
                    break
        if self.rect.bottom >= FLOOR_Y:
            self.rect.bottom = FLOOR_Y
            self.y = float(self.rect.y)
            self.vy = 0
            self.on_ground = True
        self.anim += 1 if moving else 0
        self.invuln = max(0, self.invuln - 1)
        self.shoot_cooldown = max(0, self.shoot_cooldown - 1)
        self.shoot_pose_timer = max(0, self.shoot_pose_timer - 1)

    def jump(self):
        if self.on_ground:
            self.vy = -15.5
            self.on_ground = False

    def drop(self):
        self.drop_timer = 18
        self.vy = max(3, self.vy)

    def shoot(self, bullets, buff_kind, aim_pos=None):
        if self.shoot_cooldown:
            return False
        double = buff_kind == "mag_double.png"
        golden = buff_kind is not None
        if aim_pos is not None:
            self.facing = 1 if aim_pos[0] >= self.rect.centerx else -1
        muzzle_x, muzzle_y = self.muzzle_pos()
        answer = CALCULATOR_ANSWERS[self.answer_index]
        self.answer_index = (self.answer_index + 1) % len(CALCULATOR_ANSWERS)
        if aim_pos is not None:
            dx = aim_pos[0] - muzzle_x
            dy = aim_pos[1] - muzzle_y
            dist = math.hypot(dx, dy)
            if dist < 8:
                dx, dy, dist = float(self.facing), 0.0, 1.0
        else:
            dx, dy, dist = float(self.facing), 0.0, 1.0
        speed = 15.0
        ux, uy = dx / dist, dy / dist
        vx, vy = ux * speed, uy * speed
        if double:
            px, py = -uy * 12, ux * 12
            bullets.append(
                Bullet(muzzle_x + px, muzzle_y + py, vx, vy, dual=True, golden=True, answer=answer, damage=2)
            )
            bullets.append(
                Bullet(muzzle_x - px, muzzle_y - py, vx, vy, dual=True, golden=True, answer=answer, damage=2)
            )
        else:
            bullets.append(Bullet(muzzle_x, muzzle_y, vx, vy, golden=golden, answer=answer, damage=2))
        self.shoot_cooldown = 8 if double else (5 if buff_kind else 10)
        self.shoot_pose_timer = max(self.shoot_pose_timer, 12)
        return True

    def draw(self, screen, shooting, buff_kind, shield_hits=0, frame=0):
        if self.invuln and self.invuln % 8 < 4:
            return
        # Subtle rim halo & floor contact shadow so Karen separates cleanly from dark backgrounds.
        shadow = pygame.Surface((86, 18), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (8, 10, 16, 145), shadow.get_rect())
        screen.blit(shadow, (self.rect.centerx - 43, self.rect.bottom - 9))

        rim = pygame.Surface((self.rect.width + 42, self.rect.height + 28), pygame.SRCALPHA)
        rim_color = (255, 204, 84, 52) if buff_kind else (110, 215, 255, 32)
        pygame.draw.ellipse(rim, rim_color, rim.get_rect())
        screen.blit(rim, (self.rect.x - 21, self.rect.y - 14))

        if shooting or self.shoot_pose_timer > 0:
            name = "karen_shoot.png"
        elif abs(self.vx) > 0:
            name = "karen_walk1.png" if self.anim // 9 % 2 == 0 else "karen_walk2.png"
        else:
            name = "karen_idle.png"
        image = self.sprites.get_by_height(name, self.hitbox_size[1])
        if self.facing < 0:
            image = pygame.transform.flip(image, True, False)
            draw_rect = image.get_rect(bottomright=(self.rect.right + 4, self.rect.bottom))
        else:
            draw_rect = image.get_rect(bottomleft=(self.rect.left - 4, self.rect.bottom))
        screen.blit(image, draw_rect)

        if shield_hits > 0:
            pulse = 120 + int(45 * math.sin(frame * 0.14))
            bubble = pygame.Surface((self.rect.width + 58, self.rect.height + 34), pygame.SRCALPHA)
            brect = bubble.get_rect()
            pygame.draw.ellipse(bubble, (55, 210, 255, 38), brect)
            pygame.draw.ellipse(bubble, (125, 245, 255, pulse), brect, 3)
            screen.blit(bubble, (self.rect.x - 29, self.rect.y - 17))
            for i in range(shield_hits):
                ang = frame * 0.06 + i * (math.tau / max(1, shield_hits))
                px = self.rect.centerx + int(math.cos(ang) * 48)
                py = self.rect.centery + int(math.sin(ang) * 82)
                pygame.draw.circle(screen, CYAN, (px, py), 5)
                pygame.draw.circle(screen, WHITE, (px, py), 5, 1)


class FinalStrikeBeam:
    """Hyper-beam aligned with Karen's gun muzzle and mouse aim angle."""

    def __init__(self, muzzle_x, muzzle_y, aim_pos):
        self.age = 0
        self.duration = 150
        self.origin = (float(muzzle_x), float(muzzle_y))
        self.angle = self._compute_angle(muzzle_x, muzzle_y, aim_pos)
        self.end_point = self.origin
        self.half_width = 0.0
        self.dmg_accum = 0.0
        self.dmg_popup_timer = 0
        self.hitting_boss = False

    @staticmethod
    def _compute_angle(mx, my, aim_pos):
        dx = aim_pos[0] - mx
        dy = aim_pos[1] - my
        if math.hypot(dx, dy) < 10:
            return 0.0
        return math.atan2(dy, dx)

    def begin_fade(self):
        """Taper off smoothly when the boss is defeated instead of snapping off."""
        self.age = max(self.age, self.duration - 18)

    def update(self, muzzle_x, muzzle_y, aim_pos):
        self.age += 1
        self.origin = (float(muzzle_x), float(muzzle_y))
        self.angle = self._compute_angle(muzzle_x, muzzle_y, aim_pos)
        progress = min(1.0, self.age / 12.0, (self.duration - self.age) / 18.0)
        self.half_width = 100.0 * clamp(progress, 0.0, 1.0)
        length = 1600.0
        self.end_point = (
            self.origin[0] + math.cos(self.angle) * length,
            self.origin[1] + math.sin(self.angle) * length,
        )
        self.dmg_popup_timer = max(0, self.dmg_popup_timer - 1)
        self.hitting_boss = False
        return self.age >= self.duration

    def hits_rect(self, rect):
        if self.half_width <= 2:
            return False
        radius = min(rect.width, rect.height) * 0.45
        dist = point_to_segment_dist(
            rect.centerx,
            rect.centery,
            self.origin[0],
            self.origin[1],
            self.end_point[0],
            self.end_point[1],
        )
        return dist <= self.half_width + radius

    def _beam_polygon(self, half_w):
        ox, oy = self.origin
        ex, ey = self.end_point
        nx = -math.sin(self.angle) * half_w
        ny = math.cos(self.angle) * half_w
        return [
            (ox + nx, oy + ny),
            (ex + nx, ey + ny),
            (ex - nx, ey - ny),
            (ox - nx, oy - ny),
        ]

    def draw(self, screen, mono_font, offset):
        if self.half_width <= 2:
            return
        ox, oy = self.origin
        beam_layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        pygame.draw.polygon(beam_layer, (30, 180, 235, 78), self._beam_polygon(self.half_width))
        pygame.draw.polygon(beam_layer, (255, 200, 78, 108), self._beam_polygon(self.half_width * 0.7))
        pygame.draw.polygon(beam_layer, (238, 255, 255, 170), self._beam_polygon(self.half_width * 0.38))
        screen.blit(beam_layer, (0, 0))

        flare_radius = max(12, int(self.half_width * 0.42))
        flare = pygame.Surface((flare_radius * 2 + 8, flare_radius * 2 + 8), pygame.SRCALPHA)
        center = (flare.get_width() // 2, flare.get_height() // 2)
        pygame.draw.circle(flare, (90, 235, 255, 155), center, flare_radius)
        pygame.draw.circle(flare, (255, 240, 190, 230), center, max(5, flare_radius // 2))
        screen.blit(flare, (int(ox) - center[0], int(oy) - center[1]))

        ux, uy = math.cos(self.angle), math.sin(self.angle)
        nx, ny = -uy, ux
        for i, snippet in enumerate(BEAM_SNIPPETS):
            dist = (offset * 7 + i * 240) % 1180 + 70
            lateral = ((i % 2) * 26) - 13
            tx = ox + ux * dist + nx * lateral
            ty = oy + uy * dist + ny * lateral
            if 0 <= tx <= WIDTH and 36 <= ty <= FLOOR_Y:
                text = mono_font.render(snippet, True, (22, 92, 125))
                rotated = pygame.transform.rotate(text, -math.degrees(self.angle))
                screen.blit(rotated, rotated.get_rect(center=(int(tx), int(ty))))


class Game:
    def __init__(self):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.canvas = pygame.Surface((WIDTH, HEIGHT))
        pygame.display.set_caption("PyCharm | calculator.py — Week 3 BSCS Coding Session")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas", 18)
        self.small = pygame.font.SysFont("consolas", 14)
        self.medium = pygame.font.SysFont("consolas", 25, bold=True)
        self.large = pygame.font.SysFont("consolas", 46, bold=True)
        self.sprites = SpriteLibrary()
        self.sound = SoundBank()
        self.reset()

    def reset(self):
        self.player = Player(self.sprites)
        self.platforms = [
            pygame.Rect(310, 480, 270, 22),
            pygame.Rect(680, 375, 280, 22),
            pygame.Rect(60, 520, 220, 22),
            pygame.Rect(1010, 520, 220, 22),
            pygame.Rect(430, 320, 220, 22),
            pygame.Rect(995, 360, 220, 22),
        ]
        self.bullets = []
        self.enemy_shots = []
        self.enemies = []
        self.pickups = []
        self.particles = []
        self.events = []
        self.kills = 0
        self.boss = None
        self.boss_state = "wave"
        self.boss_warning = 0
        self.enrage_announced = False
        self.critical_announced = False
        self.phase2_banner = 0
        self.wave_timer = 42
        self.wave_time_left = WAVE_DURATION
        self.boss_time_left = BOSS_DURATION
        self.elapsed_frames = 0
        self.boss_elapsed_frames = 0
        self.gameover_reason = ""
        self.wave_quiz_timer = 120
        self.wave_quiz_warning = 0
        self.wave_quiz_lanes = []
        self.gauge = 0.0
        self.gauge_ready_played = False
        self.buff_kind = None
        self.buff_timer = 0
        self.buff_duration = 0
        self.shield_hits = 0
        self.shield_timer = 0
        self.pickup_timer = 90
        self.beam = None
        self.aim_pos = (WIDTH * 0.75, FLOOR_Y - 130)
        self.state = "playing"
        self.frame = 0
        self.bg_scroll = 0.0
        self.shake = 0
        self.death_flash = 0
        self.boss_bar_trail = float(BOSS_MAX_HP)
        self.spawn_enemy(WIDTH - 250, 210, hp=4)
        self.spawn_enemy(WIDTH - 110, 355, hp=4)
        self.spawn_event("Wave 1 (5s): Clear flying errors in calculator.py!", CYAN)

    def spawn_event(self, message, color=WHITE):
        self.events.append((message, color))
        self.events = self.events[-3:]

    def add_gauge(self, amount):
        old = self.gauge
        self.gauge = clamp(self.gauge + amount, 0, 100.0)
        if old < 100 <= self.gauge and not self.gauge_ready_played:
            self.sound.play("gauge_ready")
            self.gauge_ready_played = True
            self.spawn_event("FINAL STRIKE READY! Unleash Hyper Beam [E / F / R-CLICK]!", GOLD)

    def spawn_enemy(self, x=None, y=None, name=None, hp=None, speed=None):
        if x is None:
            x = WIDTH + 15 if self.player.rect.centerx < WIDTH * 0.55 else -185
        y = y if y is not None else random.randint(105, 420)
        if hp is None:
            hp = 4
        if speed is None:
            speed = random.uniform(1.9, 2.55)
        self.enemies.append(ErrorEnemy(x, y, name, hp, speed))

    def start_boss(self):
        if self.boss_state != "wave":
            return
        self.wave_time_left = 0
        self.boss_state = "warning"
        self.boss_warning = BOSS_WARNING_FRAMES
        self.shake = 10
        self.sound.play("boss_alarm")
        self.spawn_event("BOSS PHASE (15s)! Ma'am Ryza's Final Exam approaches!", RED)

    def spawn_magazine(self, x=None, y=None, kind=None):
        x = self.player.rect.centerx + self.player.facing * 95 if x is None else x
        y = self.player.rect.bottom - 80 if y is None else y
        self.pickups.append(Magazine(x, y, kind))
        self.spawn_event("Power-up dropped into the IDE.", GOLD)

    def activate_pickup(self, pickup):
        if pickup.kind == "shield.png":
            self.shield_hits = 3
            self.shield_timer = 480
            self.add_gauge(8)
            self.sound.play("pickup")
            self.spawn_event("FIREWALL SHIELD active (blocks 3 hits) — Final Strike +8%.", CYAN)
            self.float_text("SHIELD +3", self.player.rect.centerx, self.player.rect.top - 22, CYAN)
            return

        self.buff_kind = pickup.kind
        self.buff_duration = 270 if pickup.kind == "mag_double.png" else 240
        self.buff_timer = self.buff_duration
        gauge_gain = 12 if pickup.kind == "mag_double.png" else 10
        self.add_gauge(gauge_gain)
        label = "DOUBLE SHOT" if pickup.kind == "mag_double.png" else "RAPID FIRE"
        self.spawn_event(f"{label} active — Final Strike gauge +{gauge_gain}%.", GOLD)
        self.sound.play("pickup")
        self.float_text(label, self.player.rect.centerx, self.player.rect.top - 22, GOLD)

    def float_text(self, text, x, y, color):
        self.particles.append({"x": float(x), "y": float(y), "vx": 0.0, "vy": -1.1, "life": 65, "text": text, "color": color})

    def burst(self, x, y, color, amount=22):
        for _ in range(amount):
            angle = random.random() * math.tau
            speed = random.uniform(1, 4)
            self.particles.append({
                "x": float(x), "y": float(y), "vx": math.cos(angle) * speed,
                "vy": math.sin(angle) * speed, "life": random.randint(24, 58),
                "text": None, "color": color,
            })

    def damage_enemy(self, enemy, amount=1, from_beam=False):
        enemy.hp -= amount
        enemy.flash = 5
        if not from_beam:
            self.add_gauge(1.2)
            self.sound.play("hit")
        if enemy.hp <= 0:
            if enemy in self.enemies:
                self.enemies.remove(enemy)
            self.kills += 1
            if not from_beam:
                self.add_gauge(3.0)
            self.burst(enemy.rect.centerx, enemy.rect.centery, (255, 106, 125), 18)
            self.sound.play("explode")
            self.spawn_event(
                f"{enemy.name} fixed! ({self.kills} errors debugged)",
                (255, 151, 164),
            )
            if random.random() < 0.50:
                self.spawn_magazine(enemy.rect.centerx, enemy.rect.centery)

    def damage_player(self):
        if self.player.invuln or self.state != "playing" or self.boss_state == "dying":
            return
        if self.shield_hits > 0:
            self.shield_hits -= 1
            if self.shield_hits <= 0:
                self.shield_timer = 0
            self.player.invuln = 36
            self.shake = 5
            self.sound.play("hit")
            self.burst(self.player.rect.centerx, self.player.rect.centery, CYAN, 16)
            self.float_text("BLOCKED!", self.player.rect.centerx, self.player.rect.top - 18, CYAN)
            self.spawn_event(f"Firewall Shield absorbed the hit! ({self.shield_hits} left)", CYAN)
            return

        self.player.hp -= 13
        self.player.invuln = 78
        self.shake = 12
        self.sound.play("player_hurt")
        self.spawn_event("Runtime exception! Karen took damage.", RED)
        if self.player.hp <= 0:
            self.player.hp = 0
            self.gameover_reason = "Karen's coding session has terminated."
            self.state = "gameover"
            self.sound.play("gameover")

    def damage_boss(self, amount, from_beam=False):
        if not self.boss or self.boss_state != "fight":
            return
        self.boss["hp"] = max(0.0, self.boss["hp"] - amount)
        self.boss["flash"] = 4
        if not from_beam:
            self.add_gauge(1.2)
        if not self.enrage_announced and 0 < self.boss["hp"] <= self.boss["max_hp"] * 0.5:
            self.enrage_announced = True
            self.phase2_banner = 75
            self.shake = max(self.shake, 18)
            self.boss["flash"] = 15
            self.boss["shockwaves"].append(
                {"x": self.boss["rect"].centerx, "y": self.boss["rect"].centery, "r": 25.0, "max_r": 460.0, "color": RED}
            )
            self.burst(self.boss["rect"].centerx, self.boss["rect"].centery, RED, 52)
            self.sound.play("boss_alarm")
            self.spawn_event("MA'AM RYZA ENRAGED! Strict Grading Mode activated!", RED)
        if not self.critical_announced and 0 < self.boss["hp"] <= self.boss["max_hp"] * 0.25:
            self.critical_announced = True
            self.phase2_banner = 75
            self.shake = max(self.shake, 20)
            self.boss["flash"] = 18
            self.boss["shockwaves"].append(
                {"x": self.boss["rect"].centerx, "y": self.boss["rect"].centery, "r": 18.0, "max_r": 520.0, "color": GOLD}
            )
            self.burst(self.boss["rect"].centerx, self.boss["rect"].centery, GOLD, 48)
            self.sound.play("boss_alarm")
            self.spawn_event("CRITICAL EXCEPTION! Ma'am Ryza's final grading phase begins!", GOLD)
        if self.boss["hp"] <= 0:
            self.boss["hp"] = 0.0
            self.boss_state = "dying"
            self.boss["phase"] = "dying"
            self.boss["death_timer"] = BOSS_DEATH_FRAMES
            self.boss["burst_done"] = False
            self.boss["flash"] = 12
            if self.beam:
                self.beam.begin_fade()
            self.enemy_shots.clear()
            for enemy in self.enemies:
                self.burst(enemy.rect.centerx, enemy.rect.centery, CYAN, 16)
            self.enemies.clear()
            self.shake = 16
            self.boss["shockwaves"].append(
                {"x": self.boss["rect"].centerx, "y": self.boss["rect"].centery, "r": 20.0, "max_r": 380.0, "color": CYAN}
            )
            self.sound.play("explode")
            self.spawn_event("CRITICAL ERROR RESOLVED! Ma'am Ryza is bursting!", CYAN)

    def activate_final_strike(self):
        if self.state != "playing" or self.gauge < 100 or self.beam:
            return
        self.gauge = 0.0
        self.gauge_ready_played = False
        muzzle_x, muzzle_y = self.player.muzzle_pos()
        self.beam = FinalStrikeBeam(muzzle_x, muzzle_y, self.aim_pos)
        self.shake = max(self.shake, 8)
        self.sound.play("final_strike")
        self.spawn_event("FINAL STRIKE: HYPER BEAM! Draining Ma'am Ryza's HP...", CYAN)

    def _fire_player_weapon(self):
        if self.player.shoot(self.bullets, self.buff_kind, self.aim_pos):
            self.sound.play("shoot_fast" if self.buff_kind else "shoot")

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.MOUSEMOTION:
            self.aim_pos = event.pos
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_v:
                muted = self.sound.toggle_mute()
                self.spawn_event("Sound muted." if muted else "Sound enabled.", GOLD)
            if self.state in ("victory", "gameover") and event.key == pygame.K_r:
                self.reset()
            elif self.state == "playing":
                if event.key in (pygame.K_w, pygame.K_UP):
                    self.player.jump()
                elif event.key in (pygame.K_s, pygame.K_DOWN):
                    self.player.drop()
                elif event.key in (pygame.K_e, pygame.K_f):
                    self.activate_final_strike()
                elif event.key == pygame.K_b:
                    self.enemies.clear()
                    self.wave_time_left = 0
                    self.start_boss()
                elif event.key == pygame.K_m:
                    self.spawn_magazine()
                elif event.key == pygame.K_u:
                    self.add_gauge(100)
        if event.type == pygame.MOUSEBUTTONDOWN and self.state == "playing":
            self.aim_pos = event.pos
            if event.button == 1:
                self._fire_player_weapon()
            elif event.button == 3:
                self.activate_final_strike()
        return True

    def update(self):
        self.frame += 1
        self.bg_scroll = (self.bg_scroll + 0.45) % 46
        if self.shake:
            self.shake -= 1
        if self.death_flash:
            self.death_flash -= 1
        if self.phase2_banner:
            self.phase2_banner -= 1
        if self.state != "playing":
            for particle in self.particles:
                self._update_particle(particle)
            self.particles = [p for p in self.particles if p["life"] > 0]
            return

        if self.boss_state != "dying":
            self.elapsed_frames += 1

        if pygame.mouse.get_focused():
            self.aim_pos = pygame.mouse.get_pos()

        keys = pygame.key.get_pressed()
        self.player.update(keys, self.platforms, self.aim_pos)
        firing = keys[pygame.K_SPACE] or pygame.mouse.get_pressed()[0]
        if firing:
            self._fire_player_weapon()

        if self.buff_timer:
            self.buff_timer -= 1
            if self.buff_timer <= 0:
                self.buff_kind = None
                self.spawn_event("Magazine boost expired.", GOLD)

        if self.shield_timer:
            self.shield_timer -= 1
            if self.shield_timer <= 0:
                self.shield_hits = 0
                self.spawn_event("Firewall Shield expired.", CYAN)

        if self.boss_state in ("wave", "fight") and not self.beam:
            self.add_gauge(2.5 / FPS)

        if self.boss_state == "wave":
            self.wave_time_left = max(0, self.wave_time_left - 1)
            self.wave_timer -= 1
            if self.wave_timer <= 0 and len(self.enemies) < 4:
                self.spawn_enemy()
                self.wave_timer = 45
            if self.wave_quiz_warning:
                self.wave_quiz_warning -= 1
                if self.wave_quiz_warning == 0:
                    for lane_x in self.wave_quiz_lanes:
                        self.enemy_shots.append(
                            EnemyShot(lane_x, 42, lane_x, FLOOR_Y, "BUG", speed=4.8)
                        )
                    self.wave_quiz_timer = 999
                    self.spawn_event("COMPILE STORM: Watch the marked lanes!", GOLD)
            else:
                self.wave_quiz_timer -= 1
                if self.wave_quiz_timer <= 0:
                    self.wave_quiz_lanes = (190, 490, 790, 1090)
                    self.wave_quiz_warning = 45
                    self.spawn_event("COMPILER ALERT: Move out of the marked lanes!", GOLD)
            self.pickup_timer -= 1
            if self.pickup_timer <= 0:
                self.spawn_magazine(random.randint(240, 820), 55)
                self.pickup_timer = random.randint(240, 320)
            if self.wave_time_left <= 0:
                self.start_boss()
        elif self.boss_state == "warning":
            self.boss_elapsed_frames += 1
            self.boss_time_left = max(0, self.boss_time_left - 1)
            self.boss_warning -= 1
            if self.boss_warning % 15 == 0:
                self.shake = max(self.shake, 5)
            if self.boss_time_left <= 0:
                self.state = "gameover"
                self.gameover_reason = f"15s boss deadline expired — Ma'am Ryza had {BOSS_MAX_HP} HP left."
                self.sound.play("gameover")
                self.spawn_event("TIME'S UP! 15s boss phase deadline expired.", RED)
                return
            if self.boss_warning <= 0:
                self.boss_state = "fight"
                self.boss = {
                    "x": WIDTH + 30.0,
                    "y": 210.0,
                    "hp": float(BOSS_MAX_HP),
                    "max_hp": BOSS_MAX_HP,
                    "age": 0.0,
                    "phase": "entrance",
                    "phase_timer": BOSS_ENTRANCE_FRAMES,
                    "attack": 0,
                    "attack_timer": 30,
                    "summon_timer": 95,
                    "anchor_x": float(WIDTH - 295),
                    "laser_y": 320.0,
                    "dash_dir": -1,
                    "dash_y": 340.0,
                    "afterimages": [],
                    "shockwaves": [{"x": WIDTH - 180, "y": 335, "r": 25.0, "max_r": 420.0, "color": PURPLE}],
                    "flash": 0,
                    "rect": pygame.Rect(WIDTH + 30, 210, 220, 250),
                }
                self.boss_bar_trail = float(BOSS_MAX_HP)
                self.pickup_timer = min(self.pickup_timer, 120)
                self.shake = 18
                self.sound.play("explode")
                self.spawn_event("FINAL EXAM: MA'AM RYZA IS ENTERING THE IDE!", RED)
        elif self.boss_state == "fight" and self.boss:
            self.boss_elapsed_frames += 1
            self.boss_time_left = max(0, self.boss_time_left - 1)
            if self.boss_time_left <= 0:
                rem_hp = math.ceil(self.boss["hp"])
                self.state = "gameover"
                self.gameover_reason = f"15s boss deadline expired — Ma'am Ryza had {rem_hp} HP left."
                self.sound.play("gameover")
                self.spawn_event("TIME'S UP! 15s boss phase deadline expired.", RED)
                return
            self.update_boss()
            self.pickup_timer -= 1
            if self.pickup_timer <= 0:
                self.spawn_magazine(random.randint(240, 860), 55)
                self.pickup_timer = random.randint(240, 320)
        elif self.boss_state == "dying" and self.boss:
            self.update_boss_death()

        for enemy in self.enemies[:]:
            enemy.update(self.player, self.enemy_shots)
            if enemy.rect.colliderect(self.player.rect):
                self.damage_player()
                enemy.bounce_from(self.player.rect.centerx, self.player.rect.centery)

        for bullet in self.bullets[:]:
            if bullet.update():
                self.bullets.remove(bullet)
                continue
            hit_shot = False
            for shot in self.enemy_shots[:]:
                if bullet.rect.colliderect(shot.rect):
                    self.bullets.remove(bullet)
                    self.enemy_shots.remove(shot)
                    self.burst(shot.rect.centerx, shot.rect.centery, GOLD, 8)
                    self.sound.play("hit")
                    self.add_gauge(1.0)
                    hit_shot = True
                    break
            if hit_shot:
                continue
            for enemy in self.enemies[:]:
                if bullet.rect.colliderect(enemy.rect):
                    if bullet in self.bullets:
                        self.bullets.remove(bullet)
                    self.damage_enemy(enemy, bullet.damage)
                    break
            if self.boss and bullet in self.bullets and bullet.rect.colliderect(self.boss["rect"]):
                self.bullets.remove(bullet)
                self.damage_boss(bullet.damage)

        for shot in self.enemy_shots[:]:
            if shot.update():
                self.enemy_shots.remove(shot)
            elif shot.vy > 0 and any(shot.rect.colliderect(platform) for platform in self.platforms):
                self.enemy_shots.remove(shot)
                self.burst(shot.rect.centerx, shot.rect.centery, GOLD, 5)
            elif shot.rect.colliderect(self.player.rect):
                self.enemy_shots.remove(shot)
                self.damage_player()
        for pickup in self.pickups[:]:
            pickup.update(self.platforms)
            if pickup.rect.colliderect(self.player.rect):
                self.pickups.remove(pickup)
                self.activate_pickup(pickup)

        if self.beam:
            muzzle_x, muzzle_y = self.player.muzzle_pos()
            expired = self.beam.update(muzzle_x, muzzle_y, self.aim_pos)
            self.player.shoot_pose_timer = max(self.player.shoot_pose_timer, 2)
            self.enemy_shots = [s for s in self.enemy_shots if not self.beam.hits_rect(s.rect)]
            for enemy in self.enemies[:]:
                if self.beam.hits_rect(enemy.rect):
                    self.damage_enemy(enemy, 0.35, from_beam=True)
            if self.boss and self.boss_state == "fight" and self.beam.hits_rect(self.boss["rect"]):
                self.beam.hitting_boss = True
                drain_per_frame = 1.3
                self.damage_boss(drain_per_frame, from_beam=True)
                self.beam.dmg_accum += drain_per_frame
                if self.beam.dmg_popup_timer <= 0 and self.beam.dmg_accum >= 1.0:
                    shown = round(self.beam.dmg_accum)
                    self.beam.dmg_accum = 0.0
                    self.beam.dmg_popup_timer = 10
                    px = self.boss["rect"].centerx + random.randint(-36, 20)
                    py = self.boss["rect"].top + random.randint(25, 85)
                    self.float_text(f"-{shown}", px, py, CYAN)
                if self.frame % 4 == 0 and self.boss and self.state == "playing":
                    self.burst(self.boss["rect"].centerx - 20, self.boss["rect"].centery, CYAN, 7)
            if expired:
                self.beam = None

        for particle in self.particles:
            self._update_particle(particle)
        self.particles = [p for p in self.particles if p["life"] > 0]

    def update_boss_death(self):
        boss = self.boss
        boss["age"] += 1
        boss["flash"] = max(0, boss["flash"] - 1)
        for ring in boss["shockwaves"]:
            ring["r"] += 7.5
        boss["shockwaves"] = [r for r in boss["shockwaves"] if r["r"] < r["max_r"]]
        for ghost in boss["afterimages"]:
            ghost["life"] -= 1
        boss["afterimages"] = [g for g in boss["afterimages"] if g["life"] > 0]

        boss["death_timer"] -= 1
        t = boss["death_timer"]
        target_x = WIDTH / 2 - boss["rect"].width / 2
        target_y = HEIGHT / 2 - boss["rect"].height / 2
        if t > 55:
            boss["x"] += (target_x - boss["x"]) * 0.16
            boss["y"] += (target_y - boss["y"]) * 0.16
            boss["rect"].topleft = (round(boss["x"]), round(boss["y"]))
            self.shake = max(self.shake, 2)
        elif t == 55:
            boss["x"], boss["y"] = target_x, target_y
            boss["rect"].topleft = (round(target_x), round(target_y))
        cx, cy = boss["rect"].center

        if 28 < t <= 55:
            self.shake = max(self.shake, 3)
            if t % 6 == 0:
                bx = cx + random.randint(-90, 90)
                by = cy + random.randint(-100, 100)
                boss["flash"] = 5
                self.burst(bx, by, random.choice((CYAN, GOLD, RED, WHITE)), 14)
                boss["shockwaves"].append({"x": bx, "y": by, "r": 8.0, "max_r": 165.0, "color": random.choice((CYAN, GOLD))})
                self.sound.play("explode" if t % 12 == 0 else "hit")
                self.particles.append({
                    "x": float(bx),
                    "y": float(by),
                    "vx": random.uniform(-2.5, 2.5),
                    "vy": random.uniform(-3.0, -0.8),
                    "life": 42,
                    "text": random.choice(("0", "FIXED!", "PASS", "exit 0")),
                    "color": random.choice((CYAN, GOLD, WHITE)),
                })
        elif t == 28 and not boss.get("burst_done"):
            boss["burst_done"] = True
            self.death_flash = 28
            self.shake = 22
            self.sound.play("explode")
            self.sound.play("victory")
            for color, max_r in ((WHITE, 620.0), (CYAN, 510.0), (GOLD, 400.0)):
                boss["shockwaves"].append({"x": cx, "y": cy, "r": 24.0, "max_r": max_r, "color": color})
            for _ in range(180):
                angle = random.random() * math.tau
                speed = random.uniform(1.8, 8.5)
                self.particles.append({
                    "x": float(cx),
                    "y": float(cy),
                    "vx": math.cos(angle) * speed,
                    "vy": math.sin(angle) * speed,
                    "life": random.randint(36, 80),
                    "text": None,
                    "color": random.choice((CYAN, GOLD, WHITE, (255, 104, 138))),
                })
            for label in ("exit 0", "PASSED!", "if True:", "return 0", "100%", "OK", "DONE"):
                angle = random.random() * math.tau
                speed = random.uniform(2.5, 6.0)
                self.particles.append({
                    "x": float(cx),
                    "y": float(cy),
                    "vx": math.cos(angle) * speed,
                    "vy": math.sin(angle) * speed - 1.5,
                    "life": 65,
                    "text": label,
                    "color": random.choice((CYAN, GOLD, WHITE)),
                })
        elif t <= 0:
            self.state = "victory"
            self.boss_state = "defeated"
            self.spawn_event("Ma'am Ryza's exam defeated. Process finished with exit code 0.", CYAN)

    def update_boss(self):
        boss = self.boss
        boss["age"] += 1
        boss["flash"] = max(0, boss["flash"] - 1)
        enraged = boss["hp"] <= boss["max_hp"] * 0.5
        speed = 1.45 if enraged else 1.0

        # Expand shockwave rings and fade dash afterimages.
        for ring in boss["shockwaves"]:
            ring["r"] += 11.0
        boss["shockwaves"] = [r for r in boss["shockwaves"] if r["r"] < r["max_r"]]
        for ghost in boss["afterimages"]:
            ghost["life"] -= 1
        boss["afterimages"] = [g for g in boss["afterimages"] if g["life"] > 0]

        phase = boss["phase"]
        if phase == "entrance":
            boss["x"] += (boss["anchor_x"] - boss["x"]) * 0.16
            boss["y"] += (220.0 - boss["y"]) * 0.18
            boss["afterimages"].append({"x": boss["x"], "y": boss["y"], "life": 12})
            boss["phase_timer"] -= 1
            if boss["phase_timer"] <= 0:
                boss["x"] = boss["anchor_x"]
                boss["phase"] = "hover"
                boss["attack_timer"] = 30
                self.shake = max(self.shake, 16)
                self.sound.play("explode")
                boss["shockwaves"].append(
                    {"x": boss["anchor_x"] + 110, "y": 350, "r": 20.0, "max_r": 500.0, "color": RED}
                )
                self.burst(boss["anchor_x"] + 110, 340, RED, 44)
                self.spawn_event("MA'AM RYZA: FINAL EXAM STARTS NOW!", GOLD)
        elif phase == "hover":
            boss["x"] += (boss["anchor_x"] - boss["x"]) * 0.06
            target_y = 215 + math.sin(boss["age"] * 0.03 * speed) * 65
            boss["y"] += (target_y - boss["y"]) * 0.1
        elif phase == "laser_charge":
            boss["x"] += (WIDTH - 285 - boss["x"]) * 0.12
            target_y = clamp(boss["laser_y"] - 125, 95, FLOOR_Y - 255)
            boss["y"] += (target_y - boss["y"]) * 0.18
            boss["phase_timer"] -= 1
            if boss["phase_timer"] <= 0:
                boss["phase"] = "laser_fire"
                boss["phase_timer"] = 28
                self.shake = max(self.shake, 10)
                self.sound.play("final_strike")
                boss["shockwaves"].append(
                    {"x": boss["rect"].left, "y": int(boss["laser_y"]), "r": 12.0, "max_r": 220.0, "color": RED}
                )
        elif phase == "laser_fire":
            boss["phase_timer"] -= 1
            beam_rect = pygame.Rect(0, int(boss["laser_y"]) - 32, boss["rect"].left + 12, 64)
            if beam_rect.colliderect(self.player.rect):
                self.damage_player()
            if boss["phase_timer"] <= 0:
                boss["phase"] = "hover"
                boss["attack_timer"] = int(52 / speed)
        elif phase == "radial_charge":
            boss["phase_timer"] -= 1
            if boss["phase_timer"] <= 0:
                origin_x, origin_y = boss["rect"].center
                for index in range(8):
                    angle = index * (math.tau / 8)
                    self.enemy_shots.append(
                        EnemyShot(
                            origin_x,
                            origin_y,
                            origin_x + math.cos(angle) * 100,
                            origin_y + math.sin(angle) * 100,
                            "ORB",
                            speed=3.2 if enraged else 2.8,
                        )
                    )
                boss["phase"] = "hover"
                boss["attack_timer"] = int(68 / speed)
                self.spawn_event("STRICT GRADING: Dodge the radial burst!", RED)
        elif phase == "dash_charge":
            start_x = WIDTH - 270 if boss["dash_dir"] < 0 else 50
            boss["x"] += (start_x - boss["x"]) * 0.2
            boss["y"] += (boss["dash_y"] - boss["y"]) * 0.2
            boss["phase_timer"] -= 1
            if boss["phase_timer"] <= 0:
                boss["phase"] = "dash"
                boss["phase_timer"] = 42
                self.shake = max(self.shake, 8)
                self.sound.play("shoot_fast")
        elif phase == "dash":
            boss["afterimages"].append({"x": boss["x"], "y": boss["y"], "life": 12})
            boss["x"] += boss["dash_dir"] * (25 if enraged else 21)
            boss["phase_timer"] -= 1
            hit_end = (boss["dash_dir"] < 0 and boss["x"] <= 55) or (boss["dash_dir"] > 0 and boss["x"] >= WIDTH - 275)
            if hit_end or boss["phase_timer"] <= 0:
                boss["x"] = clamp(boss["x"], 55, WIDTH - 275)
                boss["phase"] = "hover"
                boss["anchor_x"] = float(WIDTH - 295)
                boss["attack_timer"] = int(58 / speed)
                self.shake = max(self.shake, 13)
                self.sound.play("explode")
                slam_x = boss["x"] + 110
                boss["shockwaves"].append({"x": slam_x, "y": FLOOR_Y - 10, "r": 18.0, "max_r": 360.0, "color": RED})
                # Twin ground-skimming stack-overflow shockwave bolts.
                self.enemy_shots.append(EnemyShot(slam_x, FLOOR_Y - 20, 0, FLOOR_Y - 20, "STACK", speed=6.2))
                self.enemy_shots.append(EnemyShot(slam_x, FLOOR_Y - 20, WIDTH, FLOOR_Y - 20, "STACK", speed=6.2))

        boss["rect"] = pygame.Rect(round(boss["x"]), round(boss["y"]), 220, 250)
        if boss["rect"].inflate(-28, -22).colliderect(self.player.rect):
            self.damage_player()

        boss["summon_timer"] -= 1
        enemy_limit = 4 if enraged else 3
        if boss["summon_timer"] <= 0 and len(self.enemies) < enemy_limit:
            self.spawn_enemy(boss["rect"].left - 195, random.randint(180, 430), random.choice(ERROR_NAMES), 2, 2.35)
            boss["summon_timer"] = 80 if enraged else 110
            self.spawn_event("Ma'am Ryza compiled another flying error!", RED)

        if boss["phase"] != "hover":
            return

        boss["attack_timer"] -= 1
        if boss["attack_timer"] > 0:
            return

        pattern = boss["attack"] % (5 if enraged else 4)
        origin_x, origin_y = boss["rect"].left, boss["rect"].centery
        if pattern == 0:
            angles = (-0.7, -0.45, -0.22, 0, 0.22, 0.45, 0.7) if enraged else (-0.55, -0.28, 0, 0.28, 0.55)
            for angle in angles:
                self.enemy_shots.append(
                    EnemyShot(
                        origin_x,
                        origin_y,
                        self.player.rect.centerx,
                        self.player.rect.centery + int(angle * 300),
                        "ERR",
                        speed=5.2,
                    )
                )
            boss["anchor_x"] = float(random.choice((WIDTH - 295, WIDTH - 410)))
            boss["attack_timer"] = int(52 / speed)
            self.spawn_event("Ma'am Ryza: syntax is not a suggestion!", RED)
        elif pattern == 1:
            boss["phase"] = "laser_charge"
            boss["phase_timer"] = 28 if enraged else 34
            boss["laser_y"] = clamp(float(self.player.rect.centery), 170.0, float(FLOOR_Y - 42))
            self.sound.play("boss_alarm")
            self.spawn_event("WARNING: Ma'am Ryza is charging EXCEPTION LASER!", RED)
        elif pattern == 2:
            count = 7 if enraged else 5
            for i in range(count):
                drop_x = 130 + i * ((WIDTH - 260) // max(1, count - 1)) + random.randint(-28, 28)
                label = random.choice(("FAIL", "0/100", "BUG"))
                self.enemy_shots.append(EnemyShot(drop_x, 48, drop_x, FLOOR_Y, label, speed=4.1 if enraged else 3.5))
            boss["shockwaves"].append({"x": boss["rect"].centerx, "y": boss["rect"].top, "r": 16.0, "max_r": 240.0, "color": GOLD})
            boss["attack_timer"] = int(58 / speed)
            self.spawn_event("POP QUIZ RAIN: Shoot or dodge the falling grades!", GOLD)
        elif pattern == 3:
            boss["phase"] = "dash_charge"
            boss["phase_timer"] = 24 if enraged else 30
            boss["dash_dir"] = -1 if boss["x"] > WIDTH * 0.45 else 1
            boss["dash_y"] = clamp(float(self.player.rect.top - 20), 220.0, 365.0)
            self.spawn_event("DEADLINE RUSH: Ma'am Ryza is lunging across the IDE!", RED)
        else:
            boss["phase"] = "radial_charge"
            boss["phase_timer"] = 34
            self.spawn_event("RADIAL ERROR: Find a gap before the burst!", RED)
        boss["attack"] += 1

    @staticmethod
    def _update_particle(particle):
        particle["x"] += particle["vx"]
        particle["y"] += particle["vy"]
        particle["vy"] += 0.04
        particle["life"] -= 1

    def draw_background(self):
        soft_bg = self.sprites.get_soft_background((WIDTH, HEIGHT))
        if soft_bg is not None:
            self.screen.blit(soft_bg, (0, 0))
            tint = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            tint.fill((16, 18, 28, 194))
            self.screen.blit(tint, (0, 0))
        else:
            self.screen.fill(BG)

        # IDE top bar
        pygame.draw.rect(self.screen, (42, 44, 54), (0, 0, WIDTH, 36))
        pygame.draw.circle(self.screen, (255, 95, 86), (16, 18), 5)
        pygame.draw.circle(self.screen, (255, 190, 70), (33, 18), 5)
        pygame.draw.circle(self.screen, (92, 201, 111), (50, 18), 5)
        title = self.font.render("PyCharm | calculator.py — Week 3 BSCS Coding Session", True, (220, 224, 236))
        self.screen.blit(title, (78, 8))
        status = "MUTED [V]" if self.sound.muted else "AUDIO ON [V]"
        self.screen.blit(self.small.render(status, True, (175, 180, 196)), (WIDTH - 125, 11))

        if soft_bg is None:
            pygame.draw.rect(self.screen, (32, 34, 41), (0, 36, 54, FLOOR_Y - 36))
            for y in range(62, FLOOR_Y, 24):
                number = (y // 24) % 99 + 1
                self.screen.blit(self.small.render(f"{number:02}", True, (102, 105, 116)), (17, y))
            for i, line in enumerate(CODE_LINES):
                y = 81 + i * 43 - int(self.bg_scroll)
                if y < 38:
                    y += 430
                color = (127, 131, 146) if "return" not in line else (113, 174, 138)
                self.screen.blit(self.font.render(line, True, color), (78 + (i % 3) * 18, y))

        # High-contrast floating walkable if / elif platforms.
        for index, platform in enumerate(self.platforms):
            glow = pygame.Surface((platform.width + 20, platform.height + 16), pygame.SRCALPHA)
            pygame.draw.rect(glow, (178, 128, 255, 48), glow.get_rect(), border_radius=9)
            self.screen.blit(glow, (platform.x - 10, platform.y - 6))
            pygame.draw.rect(self.screen, (52, 42, 86), platform, border_radius=6)
            pygame.draw.rect(self.screen, PURPLE, platform, 2, border_radius=6)
            pygame.draw.line(self.screen, (225, 198, 255), (platform.left + 6, platform.top + 1), (platform.right - 6, platform.top + 1), 2)
            label = (
                "if op == '+':",
                "elif op == '-':",
                "elif op == '*':",
                "else:",
                "return a + b",
                "return 'Invalid op'",
            )[index]
            self.screen.blit(self.small.render(label, True, (240, 224, 255)), (platform.x + 12, platform.y + 4))

        # Terminal floor and bottom HUD dock.
        pygame.draw.rect(self.screen, (22, 24, 32), (0, FLOOR_Y, WIDTH, HEIGHT - FLOOR_Y))
        pygame.draw.line(self.screen, (125, 136, 162), (0, FLOOR_Y), (WIDTH, FLOOR_Y), 2)

    def draw_aim_reticle(self):
        if self.state != "playing":
            return
        ax, ay = int(self.aim_pos[0]), int(self.aim_pos[1])
        mx, my = self.player.muzzle_pos()
        sight_color = GOLD if self.buff_kind else CYAN
        sight = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        pygame.draw.line(sight, (*sight_color, 55), (mx, my), (ax, ay), 1)
        self.screen.blit(sight, (0, 0))

        pygame.draw.circle(self.screen, (18, 22, 34), (ax, ay), 13)
        pygame.draw.circle(self.screen, sight_color, (ax, ay), 12, 2)
        pygame.draw.circle(self.screen, WHITE, (ax, ay), 2)
        for dx, dy in ((17, 0), (-17, 0), (0, 17), (0, -17)):
            sx = 8 if dx > 0 else (-8 if dx < 0 else 0)
            sy = 8 if dy > 0 else (-8 if dy < 0 else 0)
            pygame.draw.line(self.screen, sight_color, (ax + sx, ay + sy), (ax + dx, ay + dy), 2)

    def draw_hud(self):
        # Bottom-left Karen HP + Gun Gauge dock (y = 622..714).
        dock = pygame.Rect(14, FLOOR_Y + 6, 330, 92)
        pygame.draw.rect(self.screen, (28, 31, 42), dock, border_radius=9)
        pygame.draw.rect(self.screen, CYAN if self.gauge >= 100 else (84, 98, 120), dock, 1, border_radius=9)

        # Karen HP bar (bottom-left top strip)
        hp_bg = pygame.Rect(22, FLOOR_Y + 12, 314, 20)
        pygame.draw.rect(self.screen, (52, 58, 72), hp_bg, border_radius=5)
        hp_color = (96, 226, 138) if self.player.hp > 35 else RED
        pygame.draw.rect(
            self.screen,
            hp_color,
            (hp_bg.x, hp_bg.y, int(hp_bg.width * self.player.hp / 100), hp_bg.height),
            border_radius=5,
        )
        self.screen.blit(self.small.render(f"KAREN  {self.player.hp:03}/100 HP", True, (16, 20, 28) if self.player.hp > 35 else WHITE), (hp_bg.x + 8, hp_bg.y + 3))

        # Gun gauge silhouette & fill (bottom-left)
        gun = self.sprites.get_fitted("gun_gauge.png", 98, 58)
        gun_x = 24
        gun_y = FLOOR_Y + 37 + (58 - gun.get_height()) // 2
        mask = pygame.mask.from_surface(gun)
        silhouette = mask.to_surface(setcolor=(48, 60, 76), unsetcolor=(0, 0, 0, 0))
        self.screen.blit(silhouette, (gun_x, gun_y))
        fill_width = int(gun.get_width() * self.gauge / 100)
        if fill_width > 0:
            energy = mask.to_surface(setcolor=(78, 228, 255), unsetcolor=(0, 0, 0, 0))
            energy.set_clip(pygame.Rect(0, 0, fill_width, gun.get_height()))
            self.screen.blit(energy, (gun_x, gun_y))
            markings = gun.copy()
            markings.set_alpha(95)
            self.screen.blit(markings, (gun_x, gun_y), area=pygame.Rect(0, 0, fill_width, gun.get_height()))
        outline = mask.outline()
        if outline:
            pygame.draw.lines(self.screen, (170, 190, 204), True, [(gun_x + x, gun_y + y) for x, y in outline], 1)

        text_x = gun_x + gun.get_width() + 14
        self.screen.blit(self.small.render("FINAL STRIKE GAUGE", True, WHITE), (text_x, FLOOR_Y + 40))
        self.screen.blit(
            self.medium.render(f"{int(self.gauge):03}%", True, GOLD if self.gauge >= 100 else CYAN),
            (text_x, FLOOR_Y + 59),
        )
        if self.gauge >= 100:
            pulse = 175 + int(75 * math.sin(self.frame * 0.16))
            ready_bg = pygame.Rect(14, FLOOR_Y - 30, 330, 24)
            pygame.draw.rect(self.screen, (18, 28, 44), ready_bg, border_radius=6)
            pygame.draw.rect(self.screen, (255, pulse, 91), ready_bg, 1, border_radius=6)
            prompt = self.small.render("FINAL STRIKE READY! [E / F / R-CLICK]", True, (255, pulse, 91))
            self.screen.blit(prompt, (ready_bg.centerx - prompt.get_width() // 2, ready_bg.y + 4))

        # Active power-up & shield card (bottom-left-center, beside gun gauge)
        status_x = 354
        if self.shield_hits > 0:
            sbox = pygame.Rect(status_x, FLOOR_Y + 6, 178, 42)
            pygame.draw.rect(self.screen, (22, 34, 48), sbox, border_radius=7)
            pygame.draw.rect(self.screen, CYAN, sbox, 1, border_radius=7)
            s_icon = self.sprites.get_fitted("shield.png", 28, 30)
            self.screen.blit(s_icon, (sbox.x + 8, sbox.centery - s_icon.get_height() // 2))
            self.screen.blit(self.small.render(f"SHIELD: {self.shield_hits} HITS", True, CYAN), (sbox.x + 44, sbox.y + 6))
            self.screen.blit(self.small.render(f"{self.shield_timer / FPS:0.1f}s", True, WHITE), (sbox.x + 44, sbox.y + 22))

        if self.buff_timer and self.buff_kind:
            bbox = pygame.Rect(status_x, FLOOR_Y + 54, 178, 44)
            pygame.draw.rect(self.screen, (40, 34, 24), bbox, border_radius=7)
            pygame.draw.rect(self.screen, GOLD, bbox, 1, border_radius=7)
            label = "DOUBLE SHOT" if self.buff_kind == "mag_double.png" else "RAPID FIRE"
            self.screen.blit(self.small.render(f"{label} {self.buff_timer / FPS:0.1f}s", True, GOLD), (bbox.x + 10, bbox.y + 7))
            bar_w = int(158 * self.buff_timer / self.buff_duration)
            pygame.draw.rect(self.screen, (64, 52, 32), (bbox.x + 10, bbox.y + 27, 158, 8), border_radius=4)
            pygame.draw.rect(self.screen, GOLD, (bbox.x + 10, bbox.y + 27, bar_w, 8), border_radius=4)

        # Terminal event log (bottom-right)
        term_x = 544
        self.screen.blit(self.font.render("Run: calculator.py  |  Terminal", True, (110, 211, 144)), (term_x, FLOOR_Y + 8))
        for index, (message, color) in enumerate(self.events[-3:]):
            self.screen.blit(self.small.render("> " + message[:82], True, color), (term_x, FLOOR_Y + 34 + index * 20))

        # Top-center Wave Progress bar before boss arrives
        if self.boss_state == "wave":
            wave_box = pygame.Rect(WIDTH // 2 - 230, 46, 460, 34)
            pygame.draw.rect(self.screen, (26, 28, 38), wave_box, border_radius=8)
            pygame.draw.rect(self.screen, CYAN, wave_box, 1, border_radius=8)
            pct = clamp(self.wave_time_left / WAVE_DURATION, 0.0, 1.0)
            if pct > 0:
                pygame.draw.rect(
                    self.screen,
                    (62, 138, 205),
                    (wave_box.x + 4, wave_box.y + 4, int((wave_box.width - 8) * pct), wave_box.height - 8),
                    border_radius=6,
                )
            w_txt = self.small.render(
                f"WAVE 1: CLEAR ERRORS  |  {self.wave_time_left / FPS:0.1f}s LEFT  |  FIXED: {self.kills}",
                True,
                WHITE,
            )
            self.screen.blit(w_txt, (wave_box.centerx - w_txt.get_width() // 2, wave_box.centery - w_txt.get_height() // 2))

        # Top-right 20s Run & Phase Countdown Card
        timer_box = pygame.Rect(1084, 42, 182, 68)
        pygame.draw.rect(self.screen, (24, 24, 36), timer_box, border_radius=10)
        if self.boss_state == "wave":
            border_col = CYAN
            phase_label = "WAVE 1 (5s)"
            phase_secs = self.wave_time_left / FPS
            time_col = CYAN
        elif self.boss_state in ("warning", "fight"):
            low_time = self.boss_time_left <= 4 * FPS
            border_col = RED if (low_time and self.frame % 12 < 6) else GOLD
            phase_label = "BOSS PHASE (15s)"
            phase_secs = self.boss_time_left / FPS
            time_col = RED if low_time else GOLD
        else:
            border_col = CYAN
            phase_label = "BOSS CLEARED!"
            phase_secs = self.boss_elapsed_frames / FPS
            time_col = CYAN
        pygame.draw.rect(self.screen, border_col, timer_box, 2, border_radius=10)
        p_txt = self.small.render(phase_label, True, WHITE)
        t_txt = self.medium.render(f"{phase_secs:0.1f}s", True, time_col)
        tot_txt = self.small.render(f"TOTAL {self.elapsed_frames / FPS:0.1f} / {TOTAL_DURATION / FPS:0.0f}s", True, (185, 195, 215))
        self.screen.blit(p_txt, (timer_box.centerx - p_txt.get_width() // 2, timer_box.y + 6))
        self.screen.blit(t_txt, (timer_box.centerx - t_txt.get_width() // 2, timer_box.y + 22))
        self.screen.blit(tot_txt, (timer_box.centerx - tot_txt.get_width() // 2, timer_box.y + 49))

    def draw_boss(self):
        if not self.boss:
            return
        boss = self.boss
        max_hp = boss["max_hp"]
        enraged = boss["hp"] <= max_hp * 0.5
        rect = boss["rect"]
        phase = boss["phase"]

        # Expanding shockwaves
        for ring in boss["shockwaves"]:
            alpha = int(190 * (1.0 - ring["r"] / ring["max_r"]))
            r_int = max(2, int(ring["r"]))
            rsurf = pygame.Surface((r_int * 2 + 8, r_int * 2 + 8), pygame.SRCALPHA)
            pygame.draw.circle(rsurf, (*ring["color"], alpha), (r_int + 4, r_int + 4), r_int, 4)
            self.screen.blit(rsurf, (int(ring["x"]) - r_int - 4, int(ring["y"]) - r_int - 4))

        # Dash corridor telegraph & afterimages
        if phase == "dash_charge":
            corridor = pygame.Surface((WIDTH, 180), pygame.SRCALPHA)
            flash_a = 45 + int(35 * math.sin(self.frame * 0.5))
            corridor.fill((255, 45, 70, flash_a))
            dy = int(boss["dash_y"]) + 35
            self.screen.blit(corridor, (0, dy))
            pygame.draw.line(self.screen, RED, (0, dy), (WIDTH, dy), 2)
            pygame.draw.line(self.screen, RED, (0, dy + 180), (WIDTH, dy + 180), 2)
            warn = self.medium.render("<< DEADLINE RUSH >>", True, GOLD if self.frame % 10 < 5 else RED)
            self.screen.blit(warn, (WIDTH // 2 - warn.get_width() // 2, dy + 75))
        elif phase == "radial_charge":
            telegraph = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            for index in range(8):
                angle = index * (math.tau / 8)
                endpoint = (
                    rect.centerx + math.cos(angle) * 430,
                    rect.centery + math.sin(angle) * 430,
                )
                pygame.draw.line(telegraph, (255, 76, 96, 95), rect.center, endpoint, 3)
            radius = 30 + max(0, 34 - boss["phase_timer"]) * 2.5
            pygame.draw.circle(telegraph, (255, 110, 125, 150), rect.center, radius, 3)
            self.screen.blit(telegraph, (0, 0))
            warning = self.medium.render("RADIAL ERROR - MOVE BETWEEN THE RAYS", True, GOLD)
            self.screen.blit(warning, (WIDTH // 2 - warning.get_width() // 2, 135))

        image = self.sprites.get_fitted("ryza_boss.png", 242, 246)
        for ghost in boss["afterimages"]:
            g_img = image.copy()
            g_img.set_alpha(int(14 * ghost["life"]))
            g_rect = g_img.get_rect(midbottom=(round(ghost["x"]) + 110, round(ghost["y"]) + 250))
            self.screen.blit(g_img, g_rect)

        # Exception laser telegraph & active crimson boss beam
        if phase == "laser_charge":
            ly = int(boss["laser_y"])
            lane = pygame.Surface((rect.left + 10, 64), pygame.SRCALPHA)
            lane.fill((255, 48, 72, 42 + int(30 * math.sin(self.frame * 0.6))))
            self.screen.blit(lane, (0, ly - 32))
            pygame.draw.line(self.screen, GOLD if self.frame % 8 < 4 else RED, (0, ly), (rect.left + 10, ly), 3)
            orb_r = 12 + int(max(0, 34 - boss["phase_timer"]) * 0.6)
            pygame.draw.circle(self.screen, RED, (rect.left, ly), max(10, orb_r))
            pygame.draw.circle(self.screen, WHITE, (rect.left, ly), max(4, orb_r // 2))
            l_txt = self.small.render("SYNTAX LOCK! JUMP OR DUCK!", True, GOLD)
            self.screen.blit(l_txt, (max(40, rect.left - 240), ly - 24))
        elif phase == "laser_fire":
            ly = int(boss["laser_y"])
            bw = max(1, rect.left + 12)
            beam = pygame.Surface((bw, 76), pygame.SRCALPHA)
            pygame.draw.rect(beam, (255, 36, 68, 130), (0, 0, bw, 76))
            pygame.draw.rect(beam, (255, 145, 95, 185), (0, 14, bw, 48))
            pygame.draw.rect(beam, (255, 245, 245, 235), (0, 26, bw, 24))
            self.screen.blit(beam, (0, ly - 38))
            b_txt = self.font.render("ZeroDivisionError: DIVISION BY ZERO!!", True, (90, 12, 24))
            self.screen.blit(b_txt, ((self.frame * 14) % max(200, bw), ly - 10))

        if phase == "dying":
            if not boss.get("burst_done"):
                jitter = (random.randint(-8, 8), random.randint(-6, 6))
                dying_rect = rect.move(*jitter)
                image_rect = image.get_rect(midbottom=dying_rect.midbottom)
                self.screen.blit(image, image_rect)
                if boss["flash"] > 0 or boss["death_timer"] % 6 < 3:
                    flash_color = (255, 255, 255, 175) if boss["death_timer"] % 8 < 4 else (90, 235, 255, 150)
                    flash_mask = pygame.mask.from_surface(image).to_surface(setcolor=flash_color, unsetcolor=(0, 0, 0, 0))
                    self.screen.blit(flash_mask, image_rect)
                # Swelling destabilized energy core before the final burst
                charge_frac = clamp((BOSS_DEATH_FRAMES - boss["death_timer"]) / 47.0, 0.0, 1.0)
                core_r = max(10, int(18 + 95 * charge_frac))
                core = pygame.Surface((core_r * 2 + 8, core_r * 2 + 8), pygame.SRCALPHA)
                c_pos = (core.get_width() // 2, core.get_height() // 2)
                pygame.draw.circle(core, (90, 235, 255, 110), c_pos, core_r)
                pygame.draw.circle(core, (255, 255, 255, 215), c_pos, max(5, core_r // 2))
                self.screen.blit(core, (dying_rect.centerx - c_pos[0], dying_rect.centery - c_pos[1]))
        else:
            # Menacing dark crimson/violet aura + jagged lightning & orbiting runes
            aura_color = (255, 36, 58) if enraged else (130, 56, 220)
            aura = pygame.Surface((rect.width + 90, rect.height + 80), pygame.SRCALPHA)
            pulse_alpha = 65 + int(28 * math.sin(self.frame * 0.14))
            pygame.draw.ellipse(aura, (*aura_color, pulse_alpha), aura.get_rect())
            pygame.draw.ellipse(aura, (255, 70, 95, 90 if enraged else 45), aura.get_rect().inflate(-26, -24), 3)
            self.screen.blit(aura, (rect.x - 45, rect.y - 38))

            for i in range(4 if enraged else 2):
                ang = self.frame * (0.09 if enraged else 0.05) + i * (math.tau / (4 if enraged else 2))
                rx = rect.centerx + int(math.cos(ang) * 135)
                ry = rect.centery + int(math.sin(ang) * 110)
                pygame.draw.line(self.screen, (255, 86, 120) if enraged else PURPLE, rect.center, (rx, ry), 1)
                rune = self.small.render(BOSS_RUNES[(i + self.frame // 30) % len(BOSS_RUNES)], True, RED if enraged else (215, 175, 255))
                self.screen.blit(rune, (rx - rune.get_width() // 2, ry - rune.get_height() // 2))

            image_rect = image.get_rect(midbottom=rect.midbottom)
            self.screen.blit(image, image_rect)
            if boss["flash"] > 0:
                flash_mask = pygame.mask.from_surface(image).to_surface(setcolor=(255, 255, 255, 150), unsetcolor=(0, 0, 0, 0))
                self.screen.blit(flash_mask, image_rect)

            platform = pygame.Rect(rect.x - 30, rect.bottom - 20, rect.width + 60, 28)
            pygame.draw.ellipse(self.screen, (48, 26, 48), platform)
            pygame.draw.ellipse(self.screen, RED if enraged else PURPLE, platform, 2)

            # Overhead compact bar
            mini_w = 190
            mini_x = rect.centerx - mini_w // 2
            mini_y = rect.top - 18
            fraction = boss["hp"] / max_hp
            pygame.draw.rect(self.screen, (24, 18, 28), (mini_x - 2, mini_y - 2, mini_w + 4, 12), border_radius=4)
            pygame.draw.rect(
                self.screen,
                CYAN if (self.beam and self.beam.hitting_boss) else (RED if enraged else (225, 76, 105)),
                (mini_x, mini_y, int(mini_w * fraction), 8),
                border_radius=3,
            )

        fraction = boss["hp"] / max_hp
        draining = bool(self.beam and self.beam.hitting_boss and self.boss_state == "fight")

        # HUGE Top-Center Boss Health Bar
        panel = pygame.Rect(210, 42, 860, 68)
        pygame.draw.rect(self.screen, (24, 18, 28), panel, border_radius=10)
        pygame.draw.rect(self.screen, CYAN if draining else (RED if enraged else (220, 74, 108)), panel, 2, border_radius=10)

        # Menacing warning emblem on left of boss HP panel
        tri = [(panel.x + 28, panel.y + 14), (panel.x + 12, panel.y + 46), (panel.x + 44, panel.y + 46)]
        pygame.draw.polygon(self.screen, RED, tri)
        pygame.draw.polygon(self.screen, WHITE, tri, 2)
        excl = self.font.render("!", True, WHITE)
        self.screen.blit(excl, (panel.x + 24, panel.y + 23))

        title = "FINAL BOSS: MA'AM RYZA  [IF-ELSE EXAM]"
        if boss["hp"] <= max_hp * 0.25:
            title += "  —  CRITICAL: FINAL GRADING"
        elif enraged:
            title += "  —  ENRAGED: STRICT GRADING"
        title_surf = self.font.render(title, True, GOLD if boss["hp"] <= max_hp * 0.25 else ((255, 130, 145) if enraged else (255, 206, 214)))
        self.screen.blit(title_surf, (panel.x + 58, panel.y + 7))

        displayed_hp = max(0, math.ceil(boss["hp"]))
        hp_label = f"{displayed_hp} / {max_hp} HP" + ("  ▼" if draining else "")
        hp_text = self.font.render(hp_label, True, CYAN if draining else WHITE)
        self.screen.blit(hp_text, (panel.right - hp_text.get_width() - 16, panel.y + 7))

        bar_x, bar_y, bar_w, bar_h = panel.x + 58, panel.y + 34, panel.width - 74, 24
        pygame.draw.rect(self.screen, (56, 32, 44), (bar_x, bar_y, bar_w, bar_h), border_radius=6)
        self.boss_bar_trail = max(fraction, self.boss_bar_trail / max_hp - 0.0025) * max_hp
        pygame.draw.rect(
            self.screen,
            CYAN if draining else (240, 243, 250),
            (bar_x, bar_y, int(bar_w * self.boss_bar_trail / max_hp), bar_h),
            border_radius=6,
        )
        bar_color = (255, 48, 72) if enraged else (225, 68, 102)
        fill_w = int(bar_w * fraction)
        pygame.draw.rect(self.screen, bar_color, (bar_x, bar_y, fill_w, bar_h), border_radius=6)
        if draining and fill_w > 4:
            pygame.draw.rect(self.screen, WHITE, (bar_x + fill_w - 4, bar_y + 1, 5, bar_h - 2), border_radius=2)
        pygame.draw.rect(self.screen, (255, 190, 202), (bar_x, bar_y, bar_w, bar_h), 1, border_radius=6)
        pygame.draw.line(self.screen, CYAN, (bar_x + bar_w // 4, bar_y - 2), (bar_x + bar_w // 4, bar_y + bar_h + 2), 2)
        pygame.draw.line(self.screen, WHITE, (bar_x + bar_w // 2, bar_y - 2), (bar_x + bar_w // 2, bar_y + bar_h + 2), 2)

        if phase == "entrance":
            pulse = 90 + int(70 * (0.5 + 0.5 * math.sin(self.frame * 0.45)))
            alert = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(alert, (255, 42, 68, pulse), (5, 40, WIDTH - 10, FLOOR_Y - 45), 5)
            self.screen.blit(alert, (0, 0))
            banner = pygame.Rect(WIDTH // 2 - 300, 128, 600, 64)
            pygame.draw.rect(self.screen, (30, 8, 20), banner, border_radius=10)
            pygame.draw.rect(self.screen, RED if self.frame % 12 < 6 else GOLD, banner, 3, border_radius=10)
            title = self.medium.render("MA'AM RYZA // FINAL EXAM", True, WHITE)
            subtitle = self.small.render("INCOMING - PREPARE TO DEBUG", True, GOLD)
            self.screen.blit(title, (banner.centerx - title.get_width() // 2, banner.y + 7))
            self.screen.blit(subtitle, (banner.centerx - subtitle.get_width() // 2, banner.y + 39))
        elif enraged and self.frame % 12 < 6:
            alert = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(alert, (255, 42, 68, 115), (5, 40, WIDTH - 10, FLOOR_Y - 45), 4)
            self.screen.blit(alert, (0, 0))

        if self.boss_state == "fight":
            if draining:
                status_text = "FINAL STRIKE: HYPER BEAM DRAINING MA'AM RYZA'S HP!"
                status_col = GOLD if self.frame % 10 < 5 else CYAN
            else:
                status_text = "KAREN FIRES CALCULATOR ANSWERS - RYZA FIRES ERRORS"
                status_col = CYAN
            status = self.small.render(status_text, True, status_col)
            self.screen.blit(status, (WIDTH // 2 - status.get_width() // 2, 125))

    def draw_boss_warning(self):
        if self.boss_state != "warning" or self.boss_warning <= 0:
            return
        pulse = 0.5 + 0.5 * math.sin(self.frame * 0.28)
        veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        veil.fill((40, 6, 14, int(90 + 60 * pulse)))
        # Pulsing red alarm border vignette
        pygame.draw.rect(veil, (255, 40, 65, int(110 + 110 * pulse)), (0, 0, WIDTH, HEIGHT), 14)
        self.screen.blit(veil, (0, 0))

        # Scrolling hazard caution bars
        for bar_y in (120, FLOOR_Y - 76):
            pygame.draw.rect(self.screen, (42, 14, 22), (0, bar_y, WIDTH, 34))
            pygame.draw.line(self.screen, RED, (0, bar_y), (WIDTH, bar_y), 2)
            pygame.draw.line(self.screen, RED, (0, bar_y + 34), (WIDTH, bar_y + 34), 2)
            offset_x = (self.frame * 5) % 280
            for x in range(-280 + offset_x, WIDTH + 280, 280):
                warn_line = self.small.render("WARNING // FINAL EXAM COMPILING", True, GOLD)
                self.screen.blit(warn_line, (x, bar_y + 9))

        # Dramatic central warning icon + display card
        card = pygame.Rect(WIDTH // 2 - 340, 195, 680, 210)
        pygame.draw.rect(self.screen, (22, 12, 20), card, border_radius=14)
        pygame.draw.rect(self.screen, RED if self.frame % 16 < 10 else GOLD, card, 3, border_radius=14)

        cx, cy = WIDTH // 2, 252
        tri = [(cx, cy - 36), (cx - 40, cy + 30), (cx + 40, cy + 30)]
        pygame.draw.polygon(self.screen, RED if self.frame % 16 < 10 else (235, 130, 40), tri)
        pygame.draw.polygon(self.screen, WHITE, tri, 3)
        bang = self.large.render("!", True, WHITE)
        self.screen.blit(bang, (cx - bang.get_width() // 2, cy - 22))

        h1 = self.medium.render("CRITICAL EXCEPTION: MA'AM RYZA APPROACHES!", True, RED)
        h2 = self.font.render("FINAL BOSS PROTOCOL — IF-ELSE EXAMINATION", True, GOLD)
        h3 = self.small.render("Prepare your bullets, shield, and Final Strike gauge!", True, WHITE)
        self.screen.blit(h1, (WIDTH // 2 - h1.get_width() // 2, 300))
        self.screen.blit(h2, (WIDTH // 2 - h2.get_width() // 2, 338))
        self.screen.blit(h3, (WIDTH // 2 - h3.get_width() // 2, 368))

    def draw_wave_telegraph(self):
        if self.boss_state != "wave" or not self.wave_quiz_warning:
            return
        for lane_x in self.wave_quiz_lanes:
            lane = pygame.Surface((82, FLOOR_Y - 36), pygame.SRCALPHA)
            lane.fill((255, 76, 96, 55))
            self.screen.blit(lane, (lane_x - 41, 36))
            pygame.draw.line(self.screen, GOLD, (lane_x, 38), (lane_x, FLOOR_Y - 4), 2)
            marker = self.small.render("DODGE", True, GOLD)
            self.screen.blit(marker, (lane_x - marker.get_width() // 2, 105))

    def draw_particles(self):
        for particle in self.particles:
            if particle["text"]:
                image = self.small.render(particle["text"], True, particle["color"])
                self.screen.blit(image, (int(particle["x"]), int(particle["y"])))
            else:
                radius = max(1, min(4, particle["life"] // 8))
                pygame.draw.circle(self.screen, particle["color"], (int(particle["x"]), int(particle["y"])), radius)

    def draw(self):
        display = self.screen
        self.screen = self.canvas
        offset = (random.randint(-self.shake, self.shake), random.randint(-self.shake, self.shake)) if self.shake else (0, 0)
        self.draw_background()
        self.draw_wave_telegraph()
        for pickup in self.pickups:
            pickup.draw(self.screen, self.sprites, self.small)
        for enemy in self.enemies:
            enemy.draw(self.screen, self.font)
        for shot in self.enemy_shots:
            shot.draw(self.screen, self.font)
        for bullet in self.bullets:
            bullet.draw(self.screen, self.small)
        firing_pose = bool(pygame.key.get_pressed()[pygame.K_SPACE] or pygame.mouse.get_pressed()[0] or self.beam)
        self.player.draw(self.screen, firing_pose, self.buff_kind, self.shield_hits, self.frame)
        self.draw_boss()
        self.draw_particles()
        if self.beam:
            self.beam.draw(self.screen, self.small, self.frame)
        if self.death_flash > 0:
            flash_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            alpha = int(225 * self.death_flash / 30)
            flash_surf.fill((245, 252, 255, alpha))
            self.screen.blit(flash_surf, (0, 0))
        self.draw_boss_warning()
        if self.phase2_banner and self.frame % 14 < 10:
            critical = self.boss and self.boss["hp"] <= self.boss["max_hp"] * 0.25
            banner_text = "CRITICAL: FINAL GRADING!" if critical else "PHASE 2: STRICT GRADING MODE!"
            p2 = self.medium.render(banner_text, True, GOLD if critical else RED)
            box = pygame.Rect(WIDTH // 2 - 230, 130, 460, 44)
            pygame.draw.rect(self.screen, (28, 12, 20), box, border_radius=8)
            pygame.draw.rect(self.screen, RED, box, 2, border_radius=8)
            self.screen.blit(p2, (WIDTH // 2 - p2.get_width() // 2, box.y + 9))
        self.draw_hud()
        self.draw_aim_reticle()
        if self.state in ("victory", "gameover"):
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((8, 10, 17, 205))
            self.screen.blit(overlay, (0, 0))
            if self.state == "victory":
                headline = "STAGE CLEARED!"
                subtitle = (
                    f"Process finished with exit code 0  |  "
                    f"{self.elapsed_frames / FPS:0.1f}s / 20.0s (Boss: {self.boss_elapsed_frames / FPS:0.1f}s)"
                )
                color = CYAN
            else:
                headline = (
                    "DEADLINE EXPIRED — TIME'S UP!"
                    if "deadline" in self.gameover_reason.lower()
                    else "SYNTAX ERROR — DEFEATED"
                )
                subtitle = self.gameover_reason or "Karen's coding session has terminated."
                color = RED
            title = self.large.render(headline, True, color)
            self.screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 270))
            sub = self.font.render(subtitle, True, WHITE)
            self.screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, 334))
            prompt = self.font.render("Press R to restart", True, GOLD)
            self.screen.blit(prompt, (WIDTH // 2 - prompt.get_width() // 2, 382))
        display.fill(BG)
        display.blit(self.canvas, offset)
        self.screen = display
        pygame.display.flip()

    def run(self):
        running = True
        while running:
            self.clock.tick(FPS)
            for event in pygame.event.get():
                running = self.handle_event(event) and running
            self.update()
            self.draw()
        pygame.quit()


def main():
    try:
        Game().run()
    except pygame.error as exc:
        print(f"Could not start the game: {exc}", file=sys.stderr)
        pygame.quit()
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
