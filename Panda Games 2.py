import pygame
import random
import math
import sys

pygame.init()
WIDTH, HEIGHT = 1000, 600
FPS = 60
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("JADE PALACE: SHADOW OF THE BAMBOO")
clock = pygame.time.Clock()

BLACK = (15, 15, 20)
WHITE = (245, 245, 245)
GOLD = (255, 200, 50)
CRIMSON = (220, 40, 60)
JADE = (40, 200, 120)
BAMBOO_DARK = (25, 55, 35)
BAMBOO_LIGHT = (50, 110, 65)
CHI_BLUE = (60, 210, 255)
PURPLE = (180, 70, 255)
SHADOW_COLOR = (10, 12, 15, 140)

font_title = pygame.font.SysFont("impact", 54)
font_hud = pygame.font.SysFont("arial", 22, bold=True)
font_combo = pygame.font.SysFont("impact", 36)
font_small = pygame.font.SysFont("arial", 16)

screen_shake = 0
hit_stop = 0

def add_shake(amount):
    global screen_shake
    screen_shake = min(25, screen_shake + amount)

def trigger_hit_stop(frames):
    global hit_stop
    hit_stop = max(hit_stop, frames)

class Particle:
    def __init__(self, x, y, vx, vy, color, size, life, gravity=0.2):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.color = color
        self.size = size
        self.life = life
        self.max_life = life
        self.gravity = gravity

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += self.gravity
        self.life -= 1
        self.size = max(1, self.size * 0.96)

    def draw(self, surf, ox, oy):
        alpha = int(255 * (self.life / self.max_life))
        s = pygame.Surface((int(self.size * 2), int(self.size * 2)), pygame.SRCALPHA)
        pygame.draw.circle(s, (*self.color, alpha), (int(self.size), int(self.size)), int(self.size))
        surf.blit(s, (self.x - self.size + ox, self.y - self.size + oy))

class FloatingText:
    def __init__(self, x, y, text, color):
        self.x, self.y = x, y
        self.text = text
        self.color = color
        self.life = 55
        self.vy = -1.8

    def update(self):
        self.y += self.vy
        self.vy *= 0.93
        self.life -= 1

    def draw(self, surf, ox, oy):
        alpha = min(255, int(255 * (self.life / 20)))
        txt = font_hud.render(self.text, True, self.color)
        txt.set_alpha(alpha)
        surf.blit(txt, (self.x - txt.get_width() // 2 + ox, self.y + oy))

class LootDrop:
    def __init__(self, x, y, kind, weapon_name=None):
        self.x = x
        self.y = y
        self.kind = kind
        self.weapon_name = weapon_name
        self.tick = random.uniform(0, 6)
        self.life = 600

    def update(self):
        self.tick += 0.1
        self.life -= 1

    def draw(self, surf, ox, oy):
        px = int(self.x + ox)
        py = int(self.y - 16 + math.sin(self.tick) * 5 + oy)
        pygame.draw.ellipse(surf, SHADOW_COLOR, (int(self.x - 16 + ox), int(self.y - 6 + oy), 32, 12))

        if self.kind == "heal":
            pygame.draw.rect(surf, WHITE, (px - 14, py - 14, 28, 28), border_radius=6)
            pygame.draw.rect(surf, JADE, (px - 14, py - 14, 28, 28), 2, border_radius=6)
            pygame.draw.rect(surf, JADE, (px - 3, py - 9, 6, 18))
            pygame.draw.rect(surf, JADE, (px - 9, py - 3, 18, 6))
        elif self.kind == "damage":
            pygame.draw.circle(surf, CRIMSON, (px, py), 15)
            pygame.draw.circle(surf, GOLD, (px, py), 15, 2)
            pygame.draw.polygon(surf, GOLD, [(px, py - 9), (px + 7, py + 7), (px, py + 2), (px - 7, py + 7)])
        else:
            pygame.draw.circle(surf, CHI_BLUE, (px, py), 16)
            pygame.draw.circle(surf, GOLD, (px, py), 16, 2)
            pygame.draw.line(surf, WHITE, (px - 8, py + 8), (px + 8, py - 8), 4)
            pygame.draw.line(surf, GOLD, (px - 5, py + 2), (px - 1, py + 6), 3)

class WeaponEffect:
    def __init__(self, x, y, facing, kind):
        self.x = x
        self.y = y
        self.facing = facing
        self.kind = kind
        self.life = 22 if kind == "lightning" else 16
        self.max_life = self.life
        self.hit_ids = set()

    def update(self):
        if self.kind == "lightning":
            self.x += self.facing * 16
        self.life -= 1

    def draw(self, surf, ox, oy):
        px = int(self.x + ox)
        py = int(self.y - 45 + oy)
        if self.kind == "lightning":
            pts = [
                (px - self.facing * 20, py - 24),
                (px + self.facing * 12, py - 8),
                (px - self.facing * 4, py + 4),
                (px + self.facing * 24, py + 22),
            ]
            pygame.draw.lines(surf, CHI_BLUE, False, pts, 7)
            pygame.draw.lines(surf, WHITE, False, pts, 3)
        elif self.kind == "shockwave":
            prog = 1.0 - (self.life / self.max_life)
            rx = int(35 + prog * 145)
            ry = int(18 + prog * 65)
            ring = pygame.Surface((rx * 2 + 10, ry * 2 + 10), pygame.SRCALPHA)
            alpha = int(220 * (self.life / self.max_life))
            pygame.draw.ellipse(ring, (*JADE, alpha), (5, 5, rx * 2, ry * 2), 6)
            pygame.draw.ellipse(ring, (*WHITE, alpha), (12, 10, max(4, rx * 2 - 14), max(4, ry * 2 - 10)), 2)
            surf.blit(ring, (int(self.x - rx - 5 + ox), int(self.y - ry - 5 + oy)))

particles = []
floating_texts = []
loot_drops = []
weapon_effects = []

def spawn_burst(x, y, color, count=12, speed=6, gravity=0.15):
    for _ in range(count):
        ang = random.uniform(0, math.pi * 2)
        spd = random.uniform(1, speed)
        particles.append(Particle(x, y, math.cos(ang) * spd, math.sin(ang) * spd, color, random.randint(3, 7), random.randint(18, 35), gravity))

class Fighter:
    def __init__(self, x, y, is_player=False, enemy_type="bandit"):
        self.x = x
        self.y = y
        self.z = 0
        self.vx = 0
        self.vy = 0
        self.vz = 0
        self.facing = 1 if is_player else -1
        self.is_player = is_player
        self.enemy_type = enemy_type
        self.is_boss = enemy_type.startswith("boss_")

        if is_player:
            self.max_hp = 160
            self.speed = 5.5
            self.chi = 0
            self.max_chi = 100
        elif enemy_type == "brute":
            self.max_hp = 65
            self.speed = 2.2
        elif enemy_type == "ninja":
            self.max_hp = 30
            self.speed = 4.3
        elif enemy_type == "jade_guard":
            self.max_hp = 50
            self.speed = 3.0
        elif enemy_type == "jade_monk":
            self.max_hp = 42
            self.speed = 4.5
        elif enemy_type == "blossom_assassin":
            self.max_hp = 45
            self.speed = 5.0
        elif enemy_type == "petal_spirit":
            self.max_hp = 70
            self.speed = 2.7
        elif enemy_type == "cosmic_wraith":
            self.max_hp = 65
            self.speed = 4.8
        elif enemy_type == "star_titan":
            self.max_hp = 95
            self.speed = 2.5
        elif enemy_type == "boss_tai_lung":
            self.max_hp = 260
            self.speed = 4.2
        elif enemy_type == "boss_shen":
            self.max_hp = 320
            self.speed = 4.6
        elif enemy_type == "boss_kai":
            self.max_hp = 400
            self.speed = 3.6
        elif enemy_type == "boss_chameleon":
            self.max_hp = 480
            self.speed = 5.0
        else:
            self.max_hp = 38
            self.speed = 2.9

        self.hp = self.max_hp
        self.state = "IDLE"
        self.state_timer = 0
        self.combo_step = 0
        self.combo_window = 0
        self.anim_tick = random.uniform(0, 10)
        self.hit_flash = 0
        self.invuln = 0
        self.attack_has_hit = False

    def get_hitbox(self):
        if self.state == "ULT":
            width = 440
            hx = self.x - width // 2
        else:
            extra_reach = 50 if (self.is_player and getattr(self, "weapon", None)) else 0
            width = 70 + extra_reach
            hx = self.x + (self.facing * (45 + extra_reach // 2)) - (width // 2)
        return pygame.Rect(hx, self.y - 70 - self.z, width, 75)

    def take_damage(self, dmg, knockback_x):
        if self.invuln > 0 or self.hp <= 0:
            return False
        self.hp -= dmg
        self.vx = knockback_x * (0.45 if self.is_boss else 1.0)
        self.vz = 2 if self.is_boss else 4
        if not self.is_boss or self.state not in ["ATTACK"]:
            self.state = "HURT"
            self.state_timer = 10 if self.is_boss else 14
        self.hit_flash = 8
        self.invuln = 8

        color = GOLD if dmg >= 25 else WHITE
        floating_texts.append(FloatingText(self.x, self.y - 90 - self.z, f"-{dmg}", color))
        spawn_burst(self.x, self.y - 45 - self.z, CRIMSON if not self.is_player else GOLD, count=14, speed=7)

        if self.hp <= 0:
            self.hp = 0
            spawn_burst(self.x, self.y - 40, GOLD if self.is_boss else WHITE, count=40 if self.is_boss else 25, speed=11 if self.is_boss else 9)
            if not self.is_player and not self.is_boss and random.random() < 0.25:
                roll = random.random()
                if roll < 0.38:
                    loot_drops.append(LootDrop(self.x, self.y, "heal"))
                elif roll < 0.70:
                    loot_drops.append(LootDrop(self.x, self.y, "damage"))
                else:
                    wpn = random.choice(["SWORD OF HEROES", "STAFF OF WISDOM", "BLADES OF CHAOS"])
                    loot_drops.append(LootDrop(self.x, self.y, "weapon", wpn))
        return True

    def update_physics(self):
        self.anim_tick += 0.2
        if self.hit_flash > 0:
            self.hit_flash -= 1
        if self.invuln > 0:
            self.invuln -= 1
        if self.combo_window > 0:
            self.combo_window -= 1
        else:
            self.combo_step = 0

        self.x += self.vx
        self.y += self.vy
        self.z += self.vz

        if self.z > 0 or self.vz != 0:
            self.vz -= 0.65
            if self.z <= 0:
                self.z = 0
                self.vz = 0

        self.vx *= 0.80
        self.vy *= 0.80

        self.x = max(50, min(WIDTH - 50, self.x))
        self.y = max(310, min(HEIGHT - 45, self.y))

        if self.state_timer > 0:
            self.state_timer -= 1
            if self.state_timer == 0:
                self.state = "IDLE"
                self.attack_has_hit = False

    def draw_panda(self, surf, ox, oy):
        px = int(self.x + ox)
        py = int(self.y - self.z + oy)
        bob = math.sin(self.anim_tick) * 3 if self.state in ["IDLE", "WALK"] else 0

        shadow_surf = pygame.Surface((70, 24), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow_surf, SHADOW_COLOR, (0, 0, 70, 24))
        surf.blit(shadow_surf, (int(self.x - 35 + ox), int(self.y - 10 + oy)))

        enemy_styles = {
            "bandit":           ((210, 195, 180), (60, 25, 25),    (120, 40, 180),  1.0),
            "ninja":            ((140, 145, 160), (30, 30, 45),    (120, 40, 180),  1.0),
            "brute":            ((140, 145, 160), (30, 30, 45),    CRIMSON,         1.25),
            "jade_guard":       ((160, 235, 190), (20, 80, 50),    GOLD,            1.1),
            "jade_monk":        ((245, 220, 140), (35, 110, 70),   JADE,            1.0),
            "blossom_assassin": ((255, 205, 225), (130, 35, 75),   (255, 90, 150),  1.0),
            "petal_spirit":     ((250, 235, 245), (165, 50, 95),   GOLD,            1.2),
            "cosmic_wraith":    ((130, 110, 230), (30, 15, 70),    CHI_BLUE,        1.1),
            "star_titan":       ((85, 65, 165),   (20, 10, 45),    (255, 100, 255), 1.35),
            "boss_tai_lung":    ((165, 175, 195), (45, 50, 70),    PURPLE,          1.55),
            "boss_shen":        ((250, 250, 255), (180, 20, 45),   GOLD,            1.55),
            "boss_kai":         ((95, 115, 95),   (25, 45, 30),    JADE,            1.65),
            "boss_chameleon":   ((75, 210, 185),  (85, 25, 140),   CHI_BLUE,        1.65),
        }

        if self.is_player:
            fur_main, fur_dark, belt_color, scale = WHITE, BLACK, GOLD, 1.0
        else:
            fur_main, fur_dark, belt_color, scale = enemy_styles.get(
                self.enemy_type, ((210, 195, 180), (60, 25, 25), (120, 40, 180), 1.0)
            )

        if self.hit_flash > 0:
            fur_main = WHITE
            fur_dark = CRIMSON

        if self.state == "ULT" or self.is_boss or (self.is_player and getattr(self, "dmg_boost_timer", 0) > 0):
            aura_r = int((80 if self.state == "ULT" else 58) + math.sin(self.anim_tick * 3) * 10)
            aura = pygame.Surface((aura_r * 2, aura_r * 2), pygame.SRCALPHA)
            a_col = CHI_BLUE if self.state == "ULT" else (CRIMSON if not self.is_boss else belt_color)
            pygame.draw.circle(aura, (*a_col, 75), (aura_r, aura_r), aura_r)
            if self.state == "ULT":
                pygame.draw.circle(aura, (*GOLD, 140), (aura_r, aura_r), aura_r - 15, 4)
            surf.blit(aura, (px - aura_r, py - 45 * scale - aura_r))

        leg_offset = math.sin(self.anim_tick * 1.5) * 8 if self.state == "WALK" else 0
        pygame.draw.ellipse(surf, fur_dark, (px - 22 * scale + leg_offset, py - 18 * scale, 18 * scale, 20 * scale))
        pygame.draw.ellipse(surf, fur_dark, (px + 4 * scale - leg_offset, py - 18 * scale, 18 * scale, 20 * scale))

        torso_rect = pygame.Rect(px - 28 * scale, py - 62 * scale + bob, 56 * scale, 50 * scale)
        pygame.draw.ellipse(surf, fur_main, torso_rect)
        pygame.draw.ellipse(surf, BLACK, torso_rect, 2)

        pygame.draw.rect(surf, belt_color, (px - 26 * scale, py - 32 * scale + bob, 52 * scale, 8 * scale), border_radius=4)
        tail_x = px - self.facing * (28 * scale)
        pygame.draw.line(surf, belt_color, (tail_x, py - 28 * scale + bob), (tail_x - self.facing * 18, py - 16 * scale + math.sin(self.anim_tick) * 5), 5)

        head_y = py - 78 * scale + bob
        pygame.draw.circle(surf, fur_main, (px, int(head_y)), int(22 * scale))
        pygame.draw.circle(surf, BLACK, (px, int(head_y)), int(22 * scale), 2)

        pygame.draw.circle(surf, fur_dark, (int(px - 17 * scale), int(head_y - 16 * scale)), int(8 * scale))
        pygame.draw.circle(surf, fur_dark, (int(px + 17 * scale), int(head_y - 16 * scale)), int(8 * scale))

        if self.is_player or self.enemy_type in ["brute", "jade_guard", "star_titan", "boss_shen", "boss_kai"]:
            hat_color = (225, 190, 95) if self.is_player else (belt_color if self.is_boss else (90, 75, 65))
            hat_pts = [(px - 36 * scale, head_y - 10 * scale), (px + 36 * scale, head_y - 10 * scale), (px, head_y - 30 * scale)]
            pygame.draw.polygon(surf, hat_color, hat_pts)
            pygame.draw.polygon(surf, BLACK, hat_pts, 2)
        eye_x = px + (self.facing * 7 * scale)
        pygame.draw.ellipse(surf, fur_dark, (eye_x - 11 * scale, head_y - 6 * scale, 9 * scale, 11 * scale))
        pygame.draw.ellipse(surf, fur_dark, (eye_x + 3 * scale, head_y - 6 * scale, 9 * scale, 11 * scale))
        eye_glow = CHI_BLUE if (self.is_player and self.chi >= self.max_chi) else (GOLD if self.is_boss else WHITE)
        pygame.draw.circle(surf, eye_glow, (int(eye_x - 6 * scale), int(head_y - 1 * scale)), 2)
        pygame.draw.circle(surf, eye_glow, (int(eye_x + 7 * scale), int(head_y - 1 * scale)), 2)

        arm_y = py - 48 * scale + bob
        wpn = getattr(self, "weapon", None) if self.is_player else None

        if self.state == "ATTACK":
            punch_ext = self.facing * (42 * scale)
            hand_x = int(px + punch_ext)
            pygame.draw.circle(surf, fur_dark, (hand_x, int(arm_y)), int(12 * scale))

            if wpn == "SWORD OF HEROES":
                tip_x, tip_y = hand_x + self.facing * 78, int(arm_y - 16)
                pygame.draw.line(surf, WHITE, (hand_x, int(arm_y)), (tip_x, tip_y), 10)
                pygame.draw.line(surf, CHI_BLUE, (hand_x, int(arm_y)), (tip_x, tip_y), 5)
                pygame.draw.line(surf, GOLD, (hand_x - self.facing * 4, int(arm_y - 14)), (hand_x + self.facing * 4, int(arm_y + 14)), 5)
                pygame.draw.circle(surf, GOLD, (hand_x - self.facing * 10, int(arm_y + 2)), 5)
            elif wpn == "STAFF OF WISDOM":
                back_x, back_y = hand_x - self.facing * 35, int(arm_y + 24)
                tip_x, tip_y = hand_x + self.facing * 85, int(arm_y - 30)
                pygame.draw.line(surf, (175, 110, 45), (back_x, back_y), (tip_x, tip_y), 7)
                pygame.draw.line(surf, GOLD, (back_x, back_y), (tip_x, tip_y), 2)
                pygame.draw.circle(surf, JADE, (tip_x, tip_y), 11)
                pygame.draw.circle(surf, WHITE, (tip_x, tip_y), 5)
                pygame.draw.circle(surf, JADE, (back_x, back_y), 7)
            elif wpn == "BLADES OF CHAOS":
                pygame.draw.line(surf, CRIMSON, (px, int(arm_y)), (hand_x, int(arm_y)), 3)
                pygame.draw.polygon(surf, JADE, [(hand_x, int(arm_y - 12)), (hand_x + self.facing * 68, int(arm_y - 26)), (hand_x + self.facing * 48, int(arm_y - 6))])
                pygame.draw.polygon(surf, CHI_BLUE, [(hand_x, int(arm_y + 12)), (hand_x + self.facing * 68, int(arm_y + 22)), (hand_x + self.facing * 48, int(arm_y + 4))])

            arc_color = JADE if wpn else (GOLD if self.combo_step == 3 else CHI_BLUE)
            reach = 100 if wpn else 70
            arc_rect = pygame.Rect(px + (self.facing * 20) - reach // 2, arm_y - reach // 2, reach, reach)
            start_ang = -0.8 if self.facing == 1 else math.pi - 0.8
            end_ang = start_ang + 1.6
            pygame.draw.arc(surf, arc_color, arc_rect, start_ang, end_ang, 5)
        else:
            pygame.draw.circle(surf, fur_dark, (int(px - 24 * scale), int(arm_y)), int(10 * scale))
            hand_x = int(px + 24 * scale)
            pygame.draw.circle(surf, fur_dark, (hand_x, int(arm_y)), int(10 * scale))
            if wpn == "SWORD OF HEROES":
                tip_x, tip_y = hand_x + self.facing * 52, int(arm_y - 46)
                pygame.draw.line(surf, WHITE, (hand_x, int(arm_y)), (tip_x, tip_y), 8)
                pygame.draw.line(surf, CHI_BLUE, (hand_x, int(arm_y)), (tip_x, tip_y), 4)
                pygame.draw.line(surf, GOLD, (hand_x - 8, int(arm_y - 6)), (hand_x + 8, int(arm_y + 6)), 4)
            elif wpn == "STAFF OF WISDOM":
                back_x, back_y = hand_x - self.facing * 16, int(arm_y + 34)
                tip_x, tip_y = hand_x + self.facing * 28, int(arm_y - 56)
                pygame.draw.line(surf, (175, 110, 45), (back_x, back_y), (tip_x, tip_y), 6)
                pygame.draw.circle(surf, JADE, (tip_x, tip_y), 9)
                pygame.draw.circle(surf, WHITE, (tip_x, tip_y), 4)
            elif wpn == "BLADES OF CHAOS":
                pygame.draw.polygon(surf, JADE, [(hand_x, int(arm_y - 4)), (hand_x + self.facing * 44, int(arm_y - 32)), (hand_x + self.facing * 32, int(arm_y - 10))])
                pygame.draw.polygon(surf, CHI_BLUE, [(int(px - 24 * scale), int(arm_y - 4)), (int(px - 24 * scale) + self.facing * 36, int(arm_y - 26)), (int(px - 24 * scale) + self.facing * 24, int(arm_y - 8))])

        if not self.is_player and self.hp < self.max_hp:
            bw = 90 if self.is_boss else 44
            pygame.draw.rect(surf, BLACK, (px - bw // 2, head_y - 38 * scale, bw, 8 if self.is_boss else 6))
            pygame.draw.rect(surf, GOLD if self.is_boss else CRIMSON, (px - bw // 2 + 1, head_y - 37 * scale, int((bw - 2) * (self.hp / self.max_hp)), 6 if self.is_boss else 4))

class Player(Fighter):
    def __init__(self, x, y):
        super().__init__(x, y, is_player=True)
        self.combo_count = 0
        self.combo_reset_timer = 0
        self.dash_cooldown = 0
        self.dmg_boost_timer = 0
        self.weapon = None
        self.weapon_hp = 0
        self.weapon_max_hp = 15

    def handle_input(self, keys):
        if self.dash_cooldown > 0:
            self.dash_cooldown -= 1
        if self.dmg_boost_timer > 0:
            self.dmg_boost_timer -= 1

        if self.state in ["HURT", "ULT"]:
            return

        dx, dy = 0, 0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            dx -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            dx += 1
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            dy -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            dy += 1

        if dx != 0 and dy != 0:
            dx *= 0.7071
            dy *= 0.7071

        if self.state in ["IDLE", "WALK"]:
            if dx != 0 or dy != 0:
                self.vx = dx * self.speed
                self.vy = dy * (self.speed * 0.75)
                self.state = "WALK"
                if dx > 0:
                    self.facing = 1
                elif dx < 0:
                    self.facing = -1
            else:
                self.state = "IDLE"

    def attack(self):
        if self.state in ["HURT", "DASH", "ULT"]:
            return
        if self.state == "ATTACK" and self.state_timer > 6:
            return

        self.combo_step = (self.combo_step % 3) + 1
        self.combo_window = 35
        self.state = "ATTACK"
        self.state_timer = 14 if self.combo_step < 3 else 20
        self.attack_has_hit = False
        self.vx = self.facing * (7 if self.combo_step < 3 else 13)

        if self.weapon == "SWORD OF HEROES":
            weapon_effects.append(WeaponEffect(self.x + self.facing * 50, self.y, self.facing, "lightning"))
        elif self.weapon == "STAFF OF WISDOM":
            weapon_effects.append(WeaponEffect(self.x, self.y, self.facing, "shockwave"))

        p_col = JADE if self.weapon else (GOLD if self.combo_step == 3 else WHITE)
        for _ in range(4):
            particles.append(Particle(self.x + self.facing * 20, self.y - 45 - self.z + random.randint(-15, 15), self.facing * random.uniform(6, 12), random.uniform(-1, 1), p_col, 4, 12, gravity=0))

    def jump(self):
        if self.z == 0 and self.state not in ["HURT", "ULT"]:
            self.vz = 11.5
            spawn_burst(self.x, self.y, WHITE, count=6, speed=3, gravity=0)

    def dash(self):
        if self.dash_cooldown == 0 and self.state not in ["HURT", "ULT"]:
            self.state = "DASH"
            self.state_timer = 10
            self.dash_cooldown = 40
            self.invuln = 14

    def unleash_skadoosh(self):
        if self.chi >= self.max_chi and self.state not in ["HURT", "ULT"]:
            self.chi = 0
            self.state = "ULT"
            self.state_timer = 35
            self.invuln = 45
            self.attack_has_hit = False
            add_shake(20)
            trigger_hit_stop(6)
            spawn_burst(self.x, self.y - 40, GOLD, count=45, speed=14, gravity=0)
            spawn_burst(self.x, self.y - 40, CHI_BLUE, count=35, speed=10, gravity=0)
            floating_texts.append(FloatingText(self.x, self.y - 120, "SKADOOSH!!", GOLD))

class Enemy(Fighter):
    def __init__(self, x, y, enemy_type="bandit"):
        super().__init__(x, y, is_player=False, enemy_type=enemy_type)
        self.ai_cooldown = random.randint(20, 60)

    def update_ai(self, player):
        if self.hp <= 0 or self.state in ["HURT", "ATTACK"]:
            return
        dx = player.x - self.x
        dy = player.y - self.y
        self.facing = 1 if dx >= 0 else -1

        if self.ai_cooldown > 0:
            self.ai_cooldown -= 1

        reach = 80 if self.is_boss else 65
        if abs(dx) > reach or abs(dy) > 18:
            ang = math.atan2(dy, dx)
            self.vx = math.cos(ang) * self.speed
            self.vy = math.sin(ang) * (self.speed * 0.7)
            self.state = "WALK"
        else:
            self.state = "IDLE"
            if self.ai_cooldown == 0:
                self.state = "ATTACK"
                self.state_timer = 18
                self.attack_has_hit = False
                self.vx = self.facing * (7 if self.is_boss else 5)
                self.ai_cooldown = random.randint(45, 75) if self.is_boss else random.randint(55, 95)

def get_stage_info(wave):
    if wave <= 6:
        return "BAMBOO FOREST"
    elif wave <= 10:
        return "JADE PALACE"
    elif wave <= 14:
        return "BLOSSOM FOREST"
    else:
        return "COSMIC REALM"

def draw_stage_background(surf, wave, ox, oy):
    if wave <= 6:
        surf.fill((18, 28, 36))
        pygame.draw.circle(surf, (255, 245, 210), (WIDTH - 160 + ox // 3, 110 + oy // 3), 55)
        for i in range(0, WIDTH + 80, 75):
            bx = i + (ox // 2)
            pygame.draw.rect(surf, BAMBOO_DARK, (bx, 0, 16, 310))
            for seg in range(40, 310, 65):
                pygame.draw.line(surf, (15, 35, 22), (bx, seg), (bx + 16, seg), 3)
        for i in range(30, WIDTH + 80, 130):
            bx = i + ox
            pygame.draw.rect(surf, BAMBOO_LIGHT, (bx, 0, 22, 310))
            for seg in range(25, 310, 80):
                pygame.draw.line(surf, BAMBOO_DARK, (bx, seg), (bx + 22, seg), 3)
        floor_col, line_col = (45, 48, 54), (35, 38, 44)

    elif wave <= 10:
        surf.fill((15, 45, 38))
        pygame.draw.rect(surf, (25, 75, 60), (0, 60 + oy // 3, WIDTH, 240))
        for i in range(60, WIDTH + 100, 180):
            px = i + ox // 2
            pygame.draw.rect(surf, (30, 135, 90), (px, 20, 38, 285))
            pygame.draw.rect(surf, GOLD, (px - 5, 20, 48, 14))
            pygame.draw.rect(surf, GOLD, (px - 5, 285, 48, 16))
        pygame.draw.circle(surf, GOLD, (WIDTH // 2 + ox // 3, 140 + oy // 3), 55, 5)
        floor_col, line_col = (32, 85, 68), (210, 175, 55)

    elif wave <= 14:
        surf.fill((58, 28, 48))
        pygame.draw.circle(surf, (255, 215, 230), (200 + ox // 3, 110 + oy // 3), 65)
        for i in range(20, WIDTH + 80, 160):
            tx = i + ox // 2
            pygame.draw.rect(surf, (75, 42, 48), (tx, 90, 24, 215))
            pygame.draw.circle(surf, (235, 115, 165), (tx + 12, 95), 68)
            pygame.draw.circle(surf, (255, 165, 200), (tx - 22, 115), 48)
            pygame.draw.circle(surf, (255, 165, 200), (tx + 44, 115), 48)
        floor_col, line_col = (75, 52, 68), (165, 90, 125)

    else:
        surf.fill((10, 8, 26))
        pygame.draw.circle(surf, (95, 50, 175), (WIDTH - 220 + ox // 4, 120 + oy // 4), 75)
        pygame.draw.ellipse(surf, CHI_BLUE, (WIDTH - 330 + ox // 4, 105 + oy // 4, 220, 32), 3)
        for s in range(35):
            sx = ((s * 197) + ox // 2) % WIDTH
            sy = ((s * 89) + oy // 2) % 295
            pygame.draw.circle(surf, WHITE if s % 2 == 0 else CHI_BLUE, (sx, sy), 2)
        floor_col, line_col = (26, 20, 58), (85, 75, 175)

    pygame.draw.rect(surf, floor_col, (0, 300 + oy, WIDTH, HEIGHT - 300))
    for row in range(340, HEIGHT, 55):
        pygame.draw.line(surf, line_col, (0, row + oy), (WIDTH, row + oy), 2)
    for col in range(-100, WIDTH + 200, 140):
        pygame.draw.line(surf, line_col, (col + ox, 300 + oy), (col - 80 + ox, HEIGHT + oy), 2)

def main():
    global screen_shake, hit_stop

    loot_drops.clear()
    particles.clear()
    floating_texts.clear()
    weapon_effects.clear()

    player = Player(250, 440)
    wave = 1
    score = 0
    wave_banner_timer = 90
    banner_subtext = ""
    game_over = False

    def spawn_wave(w):
        nonlocal banner_subtext
        new_enemies = []
        banner_subtext = ""

        if w == 6:
            new_enemies.append(Enemy(WIDTH + 50, 440, "boss_tai_lung"))
            banner_subtext = "BOSS: TAI LUNG"
        elif w == 10:
            new_enemies.append(Enemy(WIDTH + 50, 440, "boss_shen"))
            banner_subtext = "BOSS: LORD SHEN"
        elif w == 14:
            new_enemies.append(Enemy(WIDTH + 50, 440, "boss_kai"))
            banner_subtext = "BOSS: GENERAL KAI"
        elif w >= 20 and w % 5 == 0:
            new_enemies.append(Enemy(WIDTH + 50, 440, "boss_chameleon"))
            banner_subtext = "BOSS: THE CHAMELEON"

        count = (2 + w // 3) if banner_subtext else (2 + w)
        for i in range(count):
            side = random.choice([-40, WIDTH + 40])
            ey = random.randint(330, HEIGHT - 60)
            if w <= 6:
                etype = "bandit"
                if w >= 2 and i % 3 == 0:
                    etype = "ninja"
                if w >= 4 and i % 4 == 0:
                    etype = "brute"
            elif w <= 10:
                etype = "jade_guard" if i % 2 == 0 else "jade_monk"
            elif w <= 14:
                etype = "blossom_assassin" if i % 3 != 0 else "petal_spirit"
            else:
                etype = "cosmic_wraith" if i % 3 != 0 else "star_titan"
            new_enemies.append(Enemy(side + random.randint(-50, 50), ey, etype))
        return new_enemies

    enemies = spawn_wave(wave)

    running = True
    while running:
        clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if game_over and event.key == pygame.K_r:
                    return main()
                if not game_over:
                    if event.key in [pygame.K_j, pygame.K_z, pygame.K_SPACE]:
                        player.attack()
                    elif event.key in [pygame.K_k, pygame.K_x]:
                        player.jump()
                    elif event.key in [pygame.K_l, pygame.K_c, pygame.K_LSHIFT]:
                        player.dash()
                    elif event.key in [pygame.K_u, pygame.K_v, pygame.K_RETURN]:
                        player.unleash_skadoosh()

        if hit_stop > 0:
            hit_stop -= 1
            pygame.display.flip()
            continue

        if not game_over:
            keys = pygame.key.get_pressed()
            player.handle_input(keys)
            player.update_physics()

            for item in loot_drops[:]:
                item.update()
                if item.life <= 0:
                    loot_drops.remove(item)
                    continue
                if abs(player.x - item.x) < 42 and abs(player.y - item.y) < 35:
                    if item.kind == "heal":
                        player.hp = min(player.max_hp, player.hp + 45)
                        floating_texts.append(FloatingText(player.x, player.y - 105, "+45 HP PACK!", JADE))
                        spawn_burst(item.x, item.y - 15, JADE, count=15, speed=6)
                    elif item.kind == "damage":
                        player.dmg_boost_timer = 720
                        floating_texts.append(FloatingText(player.x, player.y - 105, "2X DAMAGE BOOST!", CRIMSON))
                        spawn_burst(item.x, item.y - 15, CRIMSON, count=15, speed=6)
                    elif item.kind == "weapon":
                        player.weapon = item.weapon_name
                        player.weapon_hp = player.weapon_max_hp
                        floating_texts.append(FloatingText(player.x, player.y - 105, f"{item.weapon_name}!", CHI_BLUE))
                        spawn_burst(item.x, item.y - 15, CHI_BLUE, count=22, speed=8)
                    loot_drops.remove(item)
            if player.combo_reset_timer > 0:
                player.combo_reset_timer -= 1
            else:
                player.combo_count = 0

            if player.state in ["ATTACK", "ULT"] and not player.attack_has_hit:
                hbox = player.get_hitbox()
                hit_anyone = False
                for e in enemies:
                    if e.hp > 0 and abs(e.y - player.y) < 35:
                        e_rect = pygame.Rect(e.x - 25, e.y - 80 - e.z, 50, 80)
                        if hbox.colliderect(e_rect):
                            if player.state == "ULT":
                                dmg = 95
                                kb = (1 if e.x >= player.x else -1) * 22
                            else:
                                dmg = 18 if player.combo_step < 3 else 34
                                if player.weapon:
                                    dmg += 14
                                if player.dmg_boost_timer > 0:
                                    dmg *= 2
                                kb = player.facing * (8 if player.combo_step < 3 else 18)

                            if e.take_damage(dmg, kb):
                                hit_anyone = True
                                player.combo_count += 1
                                player.combo_reset_timer = 110
                                player.chi = min(player.max_chi, player.chi + 14)
                                score += dmg * max(1, player.combo_count // 3)

                                if player.weapon == "BLADES OF CHAOS" and player.state == "ATTACK" and e.hp > 0:
                                    bonus_dmg = max(8, dmg // 2)
                                    e.hp = max(0, e.hp - bonus_dmg)
                                    player.combo_count += 1
                                    floating_texts.append(FloatingText(e.x + 15, e.y - 110 - e.z, f"-{bonus_dmg}", JADE))
                                    spawn_burst(e.x, e.y - 45 - e.z, JADE, count=8, speed=6)
                                    if e.hp == 0:
                                        spawn_burst(e.x, e.y - 40, WHITE, count=25, speed=9)

                if hit_anyone:
                    player.attack_has_hit = True
                    if player.weapon and player.state == "ATTACK":
                        player.weapon_hp -= 1
                        spawn_burst(player.x + player.facing * 55, player.y - 45, CHI_BLUE, count=8, speed=6)
                        if player.weapon_hp <= 0:
                            broken_name = player.weapon
                            player.weapon = None
                            add_shake(14)
                            trigger_hit_stop(4)
                            spawn_burst(player.x + player.facing * 50, player.y - 50, GOLD, count=30, speed=11)
                            spawn_burst(player.x + player.facing * 50, player.y - 50, WHITE, count=20, speed=9)
                            floating_texts.append(FloatingText(player.x, player.y - 115, f"{broken_name} BROKE!", CRIMSON))
                    if player.combo_step == 3 or player.state == "ULT":
                        add_shake(10)
                        trigger_hit_stop(3)
                    else:
                        add_shake(4)

            for fx in weapon_effects[:]:
                fx.update()
                if fx.life <= 0:
                    weapon_effects.remove(fx)
                    continue
                for e in enemies:
                    if e.hp > 0 and id(e) not in fx.hit_ids:
                        if fx.kind == "lightning" and abs(e.x - fx.x) < 42 and abs(e.y - fx.y) < 35:
                            fx.hit_ids.add(id(e))
                            ldmg = 24 if player.dmg_boost_timer > 0 else 12
                            if e.take_damage(ldmg, fx.facing * 6):
                                player.combo_count += 1
                                player.combo_reset_timer = 110
                                player.chi = min(player.max_chi, player.chi + 6)
                                score += ldmg
                        elif fx.kind == "shockwave" and math.hypot(e.x - fx.x, (e.y - fx.y) * 1.8) < 165:
                            fx.hit_ids.add(id(e))
                            sdmg = 20 if player.dmg_boost_timer > 0 else 10
                            kb_dir = 1 if e.x >= fx.x else -1
                            if e.take_damage(sdmg, kb_dir * 16):
                                player.combo_count += 1
                                player.combo_reset_timer = 110
                                player.chi = min(player.max_chi, player.chi + 6)
                                score += sdmg

            for e in enemies:
                e.update_ai(player)
                e.update_physics()
                if e.state == "ATTACK" and not e.attack_has_hit and e.state_timer == 10:
                    hbox = e.get_hitbox()
                    p_rect = pygame.Rect(player.x - 22, player.y - 80 - player.z, 44, 80)
                    if abs(e.y - player.y) < 28 and hbox.colliderect(p_rect):
                        dmg = 22 if e.is_boss else (16 if e.enemy_type in ["brute", "petal_spirit", "star_titan"] else 10)
                        if player.take_damage(dmg, e.facing * 10):
                            e.attack_has_hit = True
                            player.combo_count = 0
                            add_shake(8)

            enemies = [e for e in enemies if e.hp > 0]

            if len(enemies) == 0:
                wave += 1
                wave_banner_timer = 100
                player.hp = min(player.max_hp, player.hp + 25)
                floating_texts.append(FloatingText(player.x, player.y - 100, "+25 HP HEAL", JADE))
                enemies = spawn_wave(wave)

            if player.hp <= 0:
                game_over = True

        for p in particles[:]:
            p.update()
            if p.life <= 0:
                particles.remove(p)
        for ft in floating_texts[:]:
            ft.update()
            if ft.life <= 0:
                floating_texts.remove(ft)

        ox, oy = 0, 0
        if screen_shake > 0:
            ox = random.randint(-int(screen_shake), int(screen_shake))
            oy = random.randint(-int(screen_shake), int(screen_shake))
            screen_shake *= 0.85
            if screen_shake < 0.5:
                screen_shake = 0

        draw_stage_background(screen, wave, ox, oy)

        for item in loot_drops:
            item.draw(screen, ox, oy)

        for fx in weapon_effects:
            fx.draw(screen, ox, oy)

        all_fighters = [player] + enemies
        all_fighters.sort(key=lambda f: f.y)
        for f in all_fighters:
            f.draw_panda(screen, ox, oy)

        for p in particles:
            p.draw(screen, ox, oy)
        for ft in floating_texts:
            ft.draw(screen, ox, oy)

        pygame.draw.rect(screen, BLACK, (25, 22, 260, 24), border_radius=6)
        hp_w = int(254 * (player.hp / player.max_hp))
        pygame.draw.rect(screen, JADE if player.hp > 45 else CRIMSON, (28, 25, hp_w, 18), border_radius=4)
        screen.blit(font_hud.render(f"HP: {player.hp}/{player.max_hp}", True, WHITE), (35, 24))

        pygame.draw.rect(screen, BLACK, (25, 52, 260, 18), border_radius=5)
        chi_w = int(254 * (player.chi / player.max_chi))
        bar_col = GOLD if player.chi >= player.max_chi else CHI_BLUE
        pygame.draw.rect(screen, bar_col, (28, 55, chi_w, 12), border_radius=4)
        chi_label = "SKADOOSH READY! [U / ENTER]" if player.chi >= player.max_chi else "CHI ENERGY"
        screen.blit(font_small.render(chi_label, True, GOLD if player.chi >= player.max_chi else WHITE), (32, 73))

        buff_y = 95
        if player.weapon:
            screen.blit(font_small.render(f"{player.weapon}", True, GOLD), (32, buff_y))
            pygame.draw.rect(screen, BLACK, (32, buff_y + 19, 180, 10), border_radius=3)
            dur_w = int(176 * (player.weapon_hp / player.weapon_max_hp))
            dur_col = CHI_BLUE if player.weapon_hp > 4 else CRIMSON
            pygame.draw.rect(screen, dur_col, (34, buff_y + 21, dur_w, 6), border_radius=2)
            buff_y += 36
        if player.dmg_boost_timer > 0:
            d_secs = math.ceil(player.dmg_boost_timer / 60)
            screen.blit(font_small.render(f"2X DAMAGE BOOST ({d_secs}s)", True, CRIMSON), (32, buff_y))

        stage_name = get_stage_info(wave)
        wave_txt = font_hud.render(f"{stage_name} - WAVE {wave}   |   SCORE: {score}", True, GOLD)
        screen.blit(wave_txt, (WIDTH - wave_txt.get_width() - 30, 24))

        if player.combo_count > 1:
            c_txt = font_combo.render(f"{player.combo_count} HIT COMBO!", True, GOLD)
            screen.blit(c_txt, (WIDTH - c_txt.get_width() - 30, 60))

        controls = font_small.render("MOVE: WASD/Arrows | PUNCH COMBO: J/Z/Space | JUMP: K/X | DASH: L/Shift | ULTIMATE: U/Enter", True, (180, 190, 200))
        screen.blit(controls, (WIDTH // 2 - controls.get_width() // 2, HEIGHT - 26))

        if wave_banner_timer > 0:
            wave_banner_timer -= 1
            b_txt = font_title.render(f"{get_stage_info(wave)} - WAVE {wave}", True, GOLD)
            screen.blit(b_txt, (WIDTH // 2 - b_txt.get_width() // 2, 150))
            if banner_subtext:
                sub_txt = font_combo.render(banner_subtext, True, CRIMSON)
                screen.blit(sub_txt, (WIDTH // 2 - sub_txt.get_width() // 2, 215))

        if game_over:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 175))
            screen.blit(overlay, (0, 0))
            go_txt = font_title.render(f"DEFEATED IN THE {get_stage_info(wave)}", True, CRIMSON)
            sc_txt = font_hud.render(f"Final Score: {score}  |  Waves Survived: {wave}", True, WHITE)
            rs_txt = font_hud.render("Press [R] to Fight Again", True, GOLD)
            screen.blit(go_txt, (WIDTH // 2 - go_txt.get_width() // 2, 210))
            screen.blit(sc_txt, (WIDTH // 2 - sc_txt.get_width() // 2, 285))
            screen.blit(rs_txt, (WIDTH // 2 - rs_txt.get_width() // 2, 335))

        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
