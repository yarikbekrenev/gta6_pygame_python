import pygame
import random
import math
import sys
import json
import os
import time
import uuid

pygame.init()

WIDTH, HEIGHT = 1280, 720
FPS = 60
TILE = 40

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("GTA VI Python Prototype")
clock = pygame.time.Clock()

font_small = pygame.font.SysFont("consolas", 18)
font_mid = pygame.font.SysFont("consolas", 24, bold=True)
font_big = pygame.font.SysFont("consolas", 64, bold=True)

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
ROAD = (60, 60, 60)
ROAD_LINE = (200, 200, 100)
BUILDING = (120, 90, 70)
BUILDING_TOP = (150, 120, 95)
GRASS = (70, 130, 70)
PLAYER_COLOR = (60, 160, 255)
COP_COLOR = (30, 30, 220)
MILITARY_COLOR = (30, 80, 30)
BULLET_COLOR = (255, 220, 60)
RIFLE_BULLET_COLOR = (255, 150, 50)
STAR_COLOR = (255, 200, 0)
HEALTH_COLOR = (50, 220, 50)
AMMO_COLOR = (220, 220, 50)
RIFLE_AMMO_COLOR = (180, 140, 80)
GRENADE_COLOR = (100, 200, 100)
HELI_COLOR = (80, 80, 80)
TANK_COLOR = (100, 120, 80)
RPG_COLOR = (200, 50, 200)
BLOOD_COLOR = (180, 0, 0)
FIRE_COLOR = (255, 100, 0)

SHOP_COLOR = (50, 100, 200)
FUEL_COLOR = (200, 50, 50)
HOSPITAL_COLOR = (240, 240, 240)
HOSPITAL_CROSS = (220, 30, 30)

NPC_COLORS = [(200, 100, 100), (100, 200, 100), (200, 200, 100), (150, 100, 200), (100, 150, 200), (220, 150, 100)]
CAR_COLORS = [(200, 50, 50), (50, 200, 80), (230, 180, 40), (180, 60, 200), (240, 240, 240), (100, 100, 100)]

MAP_W, MAP_H = 60, 40
world = [[0 for _ in range(MAP_W)] for _ in range(MAP_H)]
traffic_lights = []

SAVE_DIR = "saves"
if not os.path.exists(SAVE_DIR):
    os.makedirs(SAVE_DIR)

SETTINGS_FILE = "settings.json"
DIFFICULTIES = ["Лёгкий", "Нормальный", "Сложный"]
DIFFICULTY_INDEX = 1
BLOOD_ENABLED = True


def load_settings():
    global DIFFICULTY_INDEX, BLOOD_ENABLED
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                DIFFICULTY_INDEX = data.get("difficulty", 1)
                BLOOD_ENABLED = data.get("blood", True)
        except:
            DIFFICULTY_INDEX = 1
            BLOOD_ENABLED = True


def save_settings():
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump({"difficulty": DIFFICULTY_INDEX, "blood": BLOOD_ENABLED}, f, ensure_ascii=False, indent=2)


def generate_city():
    global world, traffic_lights
    world = [[0 for _ in range(MAP_W)] for _ in range(MAP_H)]
    for y in range(MAP_H):
        for x in range(MAP_W):
            if x % 8 == 0 or x % 8 == 7 or y % 8 == 0 or y % 8 == 7:
                world[y][x] = 1
            else:
                r = random.random()
                if r < 0.85:
                    world[y][x] = 2
                elif r < 0.92:
                    world[y][x] = 3
                elif r < 0.97:
                    world[y][x] = 4
                elif r < 0.99:
                    world[y][x] = 5
                else:
                    world[y][x] = 0
    traffic_lights = []
    for y in range(8, MAP_H, 8):
        for x in range(8, MAP_W, 8):
            traffic_lights.append({"x": x, "y": y, "state": random.choice([0, 1]), "timer": random.randint(0, 180)})


def resolve_circle_rect(cx, cy, r, rx, ry, rw, rh):
    closest_x = max(rx, min(cx, rx + rw))
    closest_y = max(ry, min(cy, ry + rh))
    dx, dy = cx - closest_x, cy - closest_y
    dist = math.hypot(dx, dy)
    if dist < r:
        if dist == 0: return cx - (rx + rw / 2), cy - (ry + rh / 2)
        overlap = r - dist
        return cx + (dx / dist) * overlap, cy + (dy / dist) * overlap
    return cx, cy


def resolve_car_rect(car, rx, ry, rw, rh):
    c, s = math.cos(car.angle), math.sin(car.angle)
    local_corners = [(-car.w / 2, -car.h / 2), (car.w / 2, -car.h / 2), (car.w / 2, car.h / 2), (-car.w / 2, car.h / 2)]
    corners = [(car.x + dx * c - dy * s, car.y + dx * s + dy * c) for dx, dy in local_corners]
    push_x, push_y = 0, 0
    for px, py in corners:
        closest_x, closest_y = max(rx, min(px, rx + rw)), max(ry, min(py, ry + rh))
        dx, dy = px - closest_x, py - closest_y
        dist = math.hypot(dx, dy)
        if dist < 1.0:
            if dist == 0:
                dx, dy = px - (rx + rw / 2), py - (ry + rh / 2)
                dist = math.hypot(dx, dy) or 1
            overlap = 1.0 - dist
            push_x += (dx / dist) * overlap
            push_y += (dy / dist) * overlap
    if push_x != 0 or push_y != 0:
        car.x += push_x * 2.5;
        car.y += push_y * 2.5;
        car.speed *= 0.5
        return True
    return False


def collides_wall(x, y, r):
    min_tx, max_tx = int((x - r) // TILE), int((x + r) // TILE)
    min_ty, max_ty = int((y - r) // TILE), int((y + r) // TILE)
    for ty in range(min_ty, max_ty + 1):
        for tx in range(min_tx, max_tx + 1):
            if 0 <= tx < MAP_W and 0 <= ty < MAP_H and world[ty][tx] in (2, 3, 4, 5, 6):
                nx, ny = resolve_circle_rect(x, y, r, tx * TILE, ty * TILE, TILE, TILE)
                if nx != x or ny != y: return nx, ny, True
    return x, y, False


def car_collides_wall(car):
    min_tx, max_tx = int((car.x - car.w) // TILE), int((car.x + car.w) // TILE)
    min_ty, max_ty = int((car.y - car.h) // TILE), int((car.y + car.h) // TILE)
    for ty in range(min_ty, max_ty + 1):
        for tx in range(min_tx, max_tx + 1):
            if 0 <= tx < MAP_W and 0 <= ty < MAP_H and world[ty][tx] in (2, 3, 4, 5, 6):
                if resolve_car_rect(car, tx * TILE, ty * TILE, TILE, TILE): return True
    return False


def get_road_dir(tx, ty):
    dirs = []
    if 0 <= tx < MAP_W and 0 <= ty < MAP_H and world[ty][tx] == 1:
        if ty > 0 and world[ty - 1][tx] == 1: dirs.append((0, -1))
        if ty < MAP_H - 1 and world[ty + 1][tx] == 1: dirs.append((0, 1))
        if tx > 0 and world[ty][tx - 1] == 1: dirs.append((-1, 0))
        if tx < MAP_W - 1 and world[ty][tx + 1] == 1: dirs.append((1, 0))
    return dirs


def find_free_spot():
    while True:
        x, y = random.randint(0, MAP_W - 1), random.randint(0, MAP_H - 1)
        if world[y][x] in (0, 1): return x * TILE + TILE // 2, y * TILE + TILE // 2


class Camera:
    def __init__(self):
        self.x, self.y = 0, 0

    def update(self, tx, ty):
        self.x += (tx - WIDTH // 2 - self.x) * 0.1
        self.y += (ty - HEIGHT // 2 - self.y) * 0.1
        self.x = max(0, min(self.x, MAP_W * TILE - WIDTH))
        self.y = max(0, min(self.y, MAP_H * TILE - HEIGHT))


camera = Camera()


class BloodSplatter:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.radius = random.randint(8, 15)
        self.alpha = 255

    def update(self):
        self.alpha -= 1
        return self.alpha > 0

    def draw(self, surf, cam):
        if not BLOOD_ENABLED: return
        s = pygame.Surface((self.radius * 2, self.radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*BLOOD_COLOR, min(255, self.alpha)), (self.radius, self.radius), self.radius)
        surf.blit(s, (self.x - cam.x - self.radius, self.y - cam.y - self.radius))


class Explosion:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.radius = 10
        self.max_radius = random.randint(50, 80)
        self.alpha = 255

    def update(self):
        self.radius += 4
        self.alpha -= 10
        return self.alpha > 0 and self.radius < self.max_radius

    def draw(self, surf, cam):
        # Защита от отрицательных значений, чтобы не вылетала ошибка
        current_radius = max(1, int(self.radius))  # Радиус не может быть меньше 1
        current_alpha = max(0, min(255, int(self.alpha)))  # Альфа от 0 до 255

        if current_alpha <= 0:
            return

        s = pygame.Surface((current_radius * 2, current_radius * 2), pygame.SRCALPHA)
        color = (255, int(max(0, 100 + current_alpha)), 0)
        # Убедимся, что цвет в допустимых пределах
        color = (max(0, min(255, color[0])), max(0, min(255, color[1])), max(0, min(255, color[2])))

        pygame.draw.circle(s, (*color, current_alpha), (current_radius, current_radius), current_radius)
        surf.blit(s, (self.x - cam.x - current_radius, self.y - cam.y - current_radius))

class Player:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.speed = 4
        self.radius = 12
        self.angle = 0
        self.in_car = None
        self.health = 100
        self.max_health = 100
        self.money = 500
        self.wanted = 0
        self.cooldown = 0
        self.punch_cooldown = 0
        self.pistol_mag = 15
        self.pistol_mag_size = 15
        self.pistol_reserve = 30
        self.rifle_mag = 0
        self.rifle_mag_size = 30
        self.rifle_reserve = 0
        self.rockets = 0
        self.rocket_mag_size = 3
        self.grenades = 3
        self.grenade_mag_size = 3
        self.medkits = 3
        self.weapon = 'pistol'
        self.has_rifle = False
        self.reloading = False
        self.reload_timer = 0

    def move(self, keys, dt):
        if self.in_car: return
        dx = dy = 0
        if keys[pygame.K_w] or keys[pygame.K_UP]: dy -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]: dy += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]: dx -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]: dx += 1
        if dx or dy:
            length = math.hypot(dx, dy)
            dx, dy = dx / length, dy / length
            nx, ny, _ = collides_wall(self.x + dx * self.speed * dt * 60, self.y + dy * self.speed * dt * 60,
                                      self.radius)
            self.x, self.y = nx, ny
            self.angle = math.atan2(dy, dx)

    def draw(self, surf, cam):
        sx, sy = self.x - cam.x, self.y - cam.y
        pygame.draw.circle(surf, (0, 0, 0), (int(sx) + 2, int(sy) + 2), self.radius)
        pygame.draw.circle(surf, PLAYER_COLOR, (int(sx), int(sy)), self.radius)
        pygame.draw.circle(surf, WHITE, (int(sx), int(sy)), self.radius, 2)
        hx, hy = sx + math.cos(self.angle) * self.radius, sy + math.sin(self.angle) * self.radius
        pygame.draw.line(surf, WHITE, (sx, sy), (hx, hy), 3)

    def get_ammo_display(self):
        if self.weapon == 'pistol':
            return f"{self.pistol_mag}/{self.pistol_mag_size}"
        elif self.weapon == 'rifle':
            return f"{self.rifle_mag}/{self.rifle_mag_size}"
        elif self.weapon == 'rpg':
            return f"{self.rockets}/{self.rocket_mag_size}"
        elif self.weapon == 'grenade':
            return f"{self.grenades}/{self.grenade_mag_size}"
        elif self.weapon == 'fist':
            return "∞"
        return ""

    def reload(self):
        if self.reloading: return
        if self.weapon == 'pistol' and self.pistol_reserve > 0 and self.pistol_mag < self.pistol_mag_size:
            take = min(self.pistol_mag_size - self.pistol_mag, self.pistol_reserve)
            self.pistol_mag += take;
            self.pistol_reserve -= take;
            self.reloading, self.reload_timer = True, 30
        elif self.weapon == 'rifle' and self.rifle_reserve > 0 and self.rifle_mag < self.rifle_mag_size:
            take = min(self.rifle_mag_size - self.rifle_mag, self.rifle_reserve)
            self.rifle_mag += take;
            self.rifle_reserve -= take;
            self.reloading, self.reload_timer = True, 45

    def to_dict(self):
        return {k: getattr(self, k) for k in
                ["x", "y", "health", "money", "wanted", "pistol_mag", "pistol_reserve", "rifle_mag", "rifle_reserve",
                 "rockets", "grenades", "medkits", "weapon", "has_rifle"]}

    def from_dict(self, data):
        for k, v in data.items():
            if hasattr(self, k): setattr(self, k, v)


class NPC:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.speed = 1.5
        self.radius = 10
        self.color = random.choice(NPC_COLORS)
        self.dir = random.uniform(0, math.tau)
        self.timer = random.randint(60, 180)
        self.health = 50
        self.max_health = 50

    def update(self, dt, player):
        self.timer -= 1
        if self.timer <= 0:
            self.dir = random.uniform(0, math.tau)
            self.timer = random.randint(60, 180)
        if player.wanted >= 2:
            dx, dy = self.x - player.x, self.y - player.y
            d = math.hypot(dx, dy)
            if d < 400:
                self.dir = math.atan2(dy, dx); self.speed = 4.0
            else:
                self.speed = 1.5
        else:
            self.speed = 1.5
        nx = self.x + math.cos(self.dir) * self.speed * dt * 60
        ny = self.y + math.sin(self.dir) * self.speed * dt * 60
        nx, ny, hit = collides_wall(nx, ny, self.radius)
        if hit: self.dir += math.pi + random.uniform(-1, 1)
        self.x, self.y = nx, ny

    def draw(self, surf, cam):
        sx, sy = self.x - cam.x, self.y - cam.y
        pygame.draw.circle(surf, (0, 0, 0), (int(sx) + 1, int(sy) + 1), self.radius)
        pygame.draw.circle(surf, self.color, (int(sx), int(sy)), self.radius)
        pygame.draw.circle(surf, BLACK, (int(sx), int(sy)), self.radius, 1)
        bar_w, bar_h = 20, 3
        hp_w = int(bar_w * self.health / self.max_health)
        pygame.draw.rect(surf, (100, 0, 0), (sx - bar_w // 2, sy - self.radius - 8, bar_w, bar_h))
        pygame.draw.rect(surf, (255, 0, 0), (sx - bar_w // 2, sy - self.radius - 8, hp_w, bar_h))


class Car:
    def __init__(self, x, y, is_traffic=False):
        self.x, self.y = x, y
        self.angle = random.uniform(0, math.tau)
        self.speed = 0
        self.steer = 0
        self.max_speed = 7
        self.color = random.choice(CAR_COLORS)
        self.w, self.h = 50, 26
        self.driver = None
        self.is_traffic = is_traffic
        self.target_angle = self.angle
        self.wander_timer = 0

    def update(self, dt):
        if self.driver is not None:
            keys = pygame.key.get_pressed()
            accel = 0.2 if (keys[pygame.K_w] or keys[pygame.K_UP]) else (
                -0.15 if (keys[pygame.K_s] or keys[pygame.K_DOWN]) else 0)
            self.speed += accel
            self.speed *= 0.92
            self.speed = max(-self.max_speed * 0.4, min(self.max_speed, self.speed))
            if keys[pygame.K_a] or keys[pygame.K_LEFT]:
                self.steer = max(-1.0, self.steer - 0.1)
            elif keys[pygame.K_d] or keys[pygame.K_RIGHT]:
                self.steer = min(1.0, self.steer + 0.1)
            else:
                self.steer *= 0.8
            if abs(self.speed) > 0.1: self.angle += self.steer * 0.06 * (self.speed / self.max_speed)
        elif self.is_traffic:
            tx, ty = int(self.x // TILE), int(self.y // TILE)
            if self.wander_timer <= 0:
                dirs = get_road_dir(tx, ty)
                if dirs:
                    d = random.choice(dirs)
                    self.target_angle = math.atan2(d[1], d[0])
                self.wander_timer = 60
            self.wander_timer -= 1
            diff = (self.target_angle - self.angle + math.pi) % math.tau - math.pi
            if abs(diff) > 0.1:
                self.angle += math.copysign(0.06, diff)
                self.speed = max(1.0, self.speed - 0.1)
            else:
                self.speed = min(4.0, self.speed + 0.05)

        nx = self.x + math.cos(self.angle) * self.speed * dt * 60
        ny = self.y + math.sin(self.angle) * self.speed * dt * 60
        old_x, old_y = self.x, self.y
        self.x, self.y = nx, ny
        if car_collides_wall(self):
            self.x, self.y = old_x, old_y
            self.speed *= -0.3
            if self.driver is None: self.angle += math.pi

    def draw(self, surf, cam):
        sx, sy = self.x - cam.x, self.y - cam.y
        c, s = math.cos(self.angle), math.sin(self.angle)
        shadow_pts = [(sx + dx * c - dy * s + 4, sy + dx * s + dy * c + 4) for dx, dy in
                      [(-self.w / 2, -self.h / 2), (self.w / 2, -self.h / 2), (self.w / 2, self.h / 2),
                       (-self.w / 2, self.h / 2)]]
        pygame.draw.polygon(surf, (30, 30, 30), shadow_pts)
        pts = [(sx + dx * c - dy * s, sy + dx * s + dy * c) for dx, dy in
               [(-self.w / 2, -self.h / 2), (self.w / 2, -self.h / 2), (self.w / 2, self.h / 2),
                (-self.w / 2, self.h / 2)]]
        pygame.draw.polygon(surf, self.color, pts)
        pygame.draw.polygon(surf, BLACK, pts, 2)
        glass_pts = [(sx + dx * c - dy * s, sy + dx * s + dy * c) for dx, dy in
                     [(-self.w / 4, -self.h / 2 + 2), (self.w / 4, -self.h / 2 + 2), (self.w / 4, -self.h / 4),
                      (-self.w / 4, -self.h / 4)]]
        pygame.draw.polygon(surf, (150, 200, 255), glass_pts)
        pygame.draw.polygon(surf, BLACK, glass_pts, 1)
        hl = (sx + (self.w / 2) * c - (-self.h / 3) * s, sy + (self.w / 2) * s + (-self.h / 3) * c)
        hr = (sx + (self.w / 2) * c - (self.h / 3) * s, sy + (self.w / 2) * s + (self.h / 3) * c)
        pygame.draw.circle(surf, (255, 255, 200), (int(hl[0]), int(hl[1])), 3)
        pygame.draw.circle(surf, (255, 255, 200), (int(hr[0]), int(hr[1])), 3)


class Cop:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.speed = 3.5
        self.radius = 12
        self.angle = 0
        self.health = 100
        self.max_health = 100

    def update(self, player, dt, bullets):
        dx, dy = player.x - self.x, player.y - self.y
        d = math.hypot(dx, dy)
        if d > 25:
            dx, dy = dx / d, dy / d
            nx, ny, _ = collides_wall(self.x + dx * self.speed * dt * 60, self.y + dy * self.speed * dt * 60,
                                      self.radius)
            self.x, self.y = nx, ny
            self.angle = math.atan2(dy, dx)
        elif player.health > 0:
            player.health -= 1.0

    def draw(self, surf, cam):
        sx, sy = self.x - cam.x, self.y - cam.y
        pygame.draw.circle(surf, (0, 0, 0), (int(sx) + 2, int(sy) + 2), self.radius)
        pygame.draw.circle(surf, COP_COLOR, (int(sx), int(sy)), self.radius)
        pygame.draw.circle(surf, WHITE, (int(sx), int(sy)), self.radius, 2)
        bar_w, bar_h = 30, 4
        hp_w = int(bar_w * self.health / self.max_health)
        pygame.draw.rect(surf, (100, 0, 0), (sx - bar_w // 2, sy - self.radius - 10, bar_w, bar_h))
        pygame.draw.rect(surf, (255, 0, 0), (sx - bar_w // 2, sy - self.radius - 10, hp_w, bar_h))


class Military:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.speed = 3.0
        self.radius = 13
        self.angle = 0
        self.health = 80
        self.max_health = 80
        self.shoot_timer = 0

    def update(self, player, dt, bullets):
        dx, dy = player.x - self.x, player.y - self.y
        d = math.hypot(dx, dy)
        if d > 150:
            dx, dy = dx / d, dy / d
            nx, ny, _ = collides_wall(self.x + dx * self.speed * dt * 60, self.y + dy * self.speed * dt * 60,
                                      self.radius)
            self.x, self.y = nx, ny
            self.angle = math.atan2(dy, dx)
        else:
            self.angle = math.atan2(dy, dx)
        self.shoot_timer -= 1
        if self.shoot_timer <= 0 and d < 450 and player.health > 0:
            bullets.append(Bullet(self.x, self.y, self.angle, is_enemy=True, is_rifle=True))
            self.shoot_timer = 45

    def draw(self, surf, cam):
        sx, sy = self.x - cam.x, self.y - cam.y
        pygame.draw.circle(surf, (0, 0, 0), (int(sx) + 2, int(sy) + 2), self.radius)
        pygame.draw.circle(surf, MILITARY_COLOR, (int(sx), int(sy)), self.radius)
        pygame.draw.circle(surf, WHITE, (int(sx), int(sy)), self.radius, 2)
        bar_w, bar_h = 30, 4
        hp_w = int(bar_w * self.health / self.max_health)
        pygame.draw.rect(surf, (100, 0, 0), (sx - bar_w // 2, sy - self.radius - 10, bar_w, bar_h))
        pygame.draw.rect(surf, (255, 0, 0), (sx - bar_w // 2, sy - self.radius - 10, hp_w, bar_h))


class Helicopter:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.speed = 2.5
        self.angle = 0
        self.radius = 20
        self.health = 150
        self.max_health = 150
        self.shoot_timer = 0
        self.rotor_angle = 0

    def update(self, player, dt, bullets):
        dx, dy = player.x - self.x, player.y - self.y
        d = math.hypot(dx, dy)
        if d > 200:
            dx, dy = dx / d, dy / d
            self.x += dx * self.speed * dt * 60
            self.y += dy * self.speed * dt * 60
        self.angle = math.atan2(dy, dx)
        self.rotor_angle += 0.5
        self.shoot_timer -= 1
        if self.shoot_timer <= 0 and d < 600:
            bullets.append(Bullet(self.x, self.y, self.angle, is_enemy=True))
            self.shoot_timer = 60

    def draw(self, surf, cam):
        sx, sy = self.x - cam.x, self.y - cam.y
        pygame.draw.circle(surf, (0, 0, 0), (int(sx) + 4, int(sy) + 4), self.radius)
        pygame.draw.circle(surf, HELI_COLOR, (int(sx), int(sy)), self.radius)
        pygame.draw.circle(surf, BLACK, (int(sx), int(sy)), self.radius, 2)
        r = 35
        rx, ry = sx + math.cos(self.rotor_angle) * r, sy + math.sin(self.rotor_angle) * r
        rx2, ry2 = sx + math.cos(self.rotor_angle + math.pi) * r, sy + math.sin(self.rotor_angle + math.pi) * r
        pygame.draw.line(surf, (30, 30, 30), (sx, sy), (rx, ry), 4)
        pygame.draw.line(surf, (30, 30, 30), (sx, sy), (rx2, ry2), 4)
        bar_w, bar_h = 40, 5
        hp_w = int(bar_w * self.health / self.max_health)
        pygame.draw.rect(surf, (100, 0, 0), (sx - bar_w // 2, sy - self.radius - 15, bar_w, bar_h))
        pygame.draw.rect(surf, (255, 0, 0), (sx - bar_w // 2, sy - self.radius - 15, hp_w, bar_h))


class Tank:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.speed = 1.8
        self.angle = 0
        self.radius = 20
        self.health = 400
        self.max_health = 400
        self.shoot_timer = 0
        self.turret_angle = 0
        self.dead = False
        self.dead_timer = 0

    def update(self, player, dt, bullets):
        if self.dead:
            self.dead_timer += 1
            return
        dx, dy = player.x - self.x, player.y - self.y
        d = math.hypot(dx, dy)
        if d > 150:
            dx, dy = dx / d, dy / d
            nx, ny, _ = collides_wall(self.x + dx * self.speed * dt * 60, self.y + dy * self.speed * dt * 60,
                                      self.radius)
            self.x, self.y = nx, ny
            self.angle = math.atan2(dy, dx)
        self.turret_angle = math.atan2(dy, dx)
        self.shoot_timer -= 1
        if self.shoot_timer <= 0 and d < 800:
            bullets.append(Bullet(self.x, self.y, self.turret_angle, is_enemy=True, is_shell=True))
            self.shoot_timer = 120

    def draw(self, surf, cam):
        sx, sy = self.x - cam.x, self.y - cam.y
        c, s = math.cos(self.angle), math.sin(self.angle)

        if self.dead:
            # Мертвый танк выглядит как обгоревшее здание (черный)
            pts = [(sx + dx * c - dy * s, sy + dx * s + dy * c) for dx, dy in
                   [(-20, -18), (20, -18), (20, 18), (-20, 18)]]
            pygame.draw.polygon(surf, (40, 40, 40), pts)
            pygame.draw.polygon(surf, BLACK, pts, 2)
            # Огонь
            if (self.dead_timer // 10) % 2 == 0:
                pygame.draw.circle(surf, FIRE_COLOR,
                                   (int(sx + random.randint(-10, 10)), int(sy + random.randint(-10, 10))),
                                   random.randint(5, 12))
            bar_w, bar_h = 50, 6
            hp_w = 0
            pygame.draw.rect(surf, (100, 0, 0), (sx - bar_w // 2, sy - self.radius - 20, bar_w, bar_h))
            pygame.draw.rect(surf, (255, 0, 0), (sx - bar_w // 2, sy - self.radius - 20, hp_w, bar_h))
            return

        pts = [(sx + dx * c - dy * s, sy + dx * s + dy * c) for dx, dy in [(-25, -20), (25, -20), (25, 20), (-25, 20)]]
        pygame.draw.polygon(surf, (0, 0, 0), [(p[0] + 3, p[1] + 3) for p in pts])
        pygame.draw.polygon(surf, TANK_COLOR, pts)
        pygame.draw.polygon(surf, BLACK, pts, 2)
        tc, ts = math.cos(self.turret_angle), math.sin(self.turret_angle)
        tx, ty = sx + tc * 30, sy + ts * 30
        pygame.draw.line(surf, BLACK, (sx, sy), (tx, ty), 8)
        pygame.draw.circle(surf, TANK_COLOR, (int(sx), int(sy)), 12)
        pygame.draw.circle(surf, BLACK, (int(sx), int(sy)), 12, 2)
        bar_w, bar_h = 50, 6
        hp_w = int(bar_w * self.health / self.max_health)
        pygame.draw.rect(surf, (100, 0, 0), (sx - bar_w // 2, sy - self.radius - 20, bar_w, bar_h))
        pygame.draw.rect(surf, (255, 0, 0), (sx - bar_w // 2, sy - self.radius - 20, hp_w, bar_h))


class Bullet:
    def __init__(self, x, y, angle, is_enemy=False, is_shell=False, is_rocket=False, is_rifle=False):
        self.x, self.y = x, y
        self.is_enemy = is_enemy
        self.is_shell = is_shell
        self.is_rocket = is_rocket
        self.is_rifle = is_rifle
        speed = 14 + (4 if is_rifle else 0) - (2 if is_rocket else 0) - (4 if is_shell else 0)
        self.vx, self.vy = math.cos(angle) * speed, math.sin(angle) * speed
        self.life = 100 if is_shell else 60
        self.radius = 6 if is_shell else (5 if is_rocket else (4 if is_rifle else 3))
        if is_enemy:
            self.color = (255, 50, 50)
        elif is_rocket:
            self.color = RPG_COLOR
        elif is_rifle:
            self.color = RIFLE_BULLET_COLOR
        else:
            self.color = BULLET_COLOR

    def update(self, world_grid):
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        if collides_wall(self.x, self.y, self.radius)[2]:
            self.life = 0
            tx, ty = int(self.x // TILE), int(self.y // TILE)
            if 0 <= tx < MAP_W and 0 <= ty < MAP_H and world_grid[ty][tx] in (2, 3, 4, 5):
                world_grid[ty][tx] = 6  # Горящее здание

    def draw(self, surf, cam):
        pygame.draw.circle(surf, self.color, (int(self.x - cam.x), int(self.y - cam.y)), self.radius)


class Grenade:
    def __init__(self, x, y, angle):
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(angle) * 8, math.sin(angle) * 8
        self.timer = 90
        self.exploded = False
        self.radius = 5
        self.world_grid = None

    def update(self, world_grid):
        self.world_grid = world_grid
        self.x += self.vx
        self.y += self.vy
        self.vx *= 0.95;
        self.vy *= 0.95
        self.timer -= 1
        if collides_wall(self.x, self.y, 2)[2]:
            self.vx *= -0.5;
            self.vy *= -0.5
            tx, ty = int(self.x // TILE), int(self.y // TILE)
            if 0 <= tx < MAP_W and 0 <= ty < MAP_H and world_grid[ty][tx] in (2, 3, 4, 5):
                world_grid[ty][tx] = 6
        if self.timer <= 0: self.exploded = True

    def draw(self, surf, cam):
        sx, sy = int(self.x - cam.x), int(self.y - cam.y)
        pygame.draw.circle(surf, GRENADE_COLOR, (sx, sy), self.radius)
        if self.timer < 30 and self.timer % 10 < 5:
            pygame.draw.circle(surf, (255, 50, 50), (sx, sy), self.radius, 2)


class Pickup:
    def __init__(self, x, y, ptype):
        self.x, self.y = x, y
        self.type = ptype
        self.radius = 10
        self.timer = 600

    def update(self):
        self.timer -= 1
        return self.timer > 0

    def draw(self, surf, cam):
        sx, sy = self.x - cam.x, self.y - cam.y
        colors = {'health': HEALTH_COLOR, 'pistol_ammo': AMMO_COLOR, 'rifle_ammo': RIFLE_AMMO_COLOR,
                  'grenade': GRENADE_COLOR, 'rifle': (120, 80, 40), 'rpg': RPG_COLOR}
        color = colors.get(self.type, WHITE)
        pygame.draw.circle(surf, color, (int(sx), int(sy)), self.radius)
        pygame.draw.circle(surf, BLACK, (int(sx), int(sy)), self.radius, 2)
        if self.type == 'health':
            pygame.draw.rect(surf, BLACK, (sx - 6, sy - 2, 12, 4));
            pygame.draw.rect(surf, BLACK, (sx - 2, sy - 6, 4, 12))
        elif self.type == 'pistol_ammo':
            pygame.draw.rect(surf, BLACK, (sx - 4, sy - 6, 8, 12))
        elif self.type == 'rifle_ammo':
            pygame.draw.rect(surf, BLACK, (sx - 6, sy - 4, 12, 8))
        elif self.type == 'grenade':
            pygame.draw.circle(surf, BLACK, (int(sx), int(sy)), 6, 2); pygame.draw.line(surf, BLACK, (sx - 4, sy - 4),
                                                                                        (sx + 4, sy + 4), 2)
        elif self.type == 'rifle':
            pygame.draw.line(surf, BLACK, (sx - 8, sy - 4), (sx + 8, sy + 4), 3); pygame.draw.line(surf, BLACK,
                                                                                                   (sx - 8, sy + 4),
                                                                                                   (sx + 8, sy - 4), 3)
        else:
            pygame.draw.line(surf, BLACK, (sx - 6, sy + 6), (sx + 6, sy - 6), 4); pygame.draw.line(surf, BLACK,
                                                                                                   (sx + 6, sy + 6),
                                                                                                   (sx - 6, sy - 6), 4)


def draw_world(surf, cam):
    for y in range(MAP_H):
        for x in range(MAP_W):
            sx, sy = x * TILE - cam.x, y * TILE - cam.y
            if sx < -TILE or sy < -TILE or sx > WIDTH or sy > HEIGHT: continue
            t = world[y][x]
            if t == 0:
                pygame.draw.rect(surf, GRASS, (sx, sy, TILE, TILE))
            elif t == 1:
                pygame.draw.rect(surf, ROAD, (sx, sy, TILE, TILE))
                pygame.draw.line(surf, ROAD_LINE, (sx, sy + TILE // 2), (sx + TILE, sy + TILE // 2), 2)
            elif t == 2:
                pygame.draw.rect(surf, BUILDING, (sx + 2, sy + 2, TILE - 4, TILE - 4))
                pygame.draw.rect(surf, BUILDING_TOP, (sx + 4, sy + 4, TILE - 8, TILE - 8))
            elif t == 3:
                pygame.draw.rect(surf, SHOP_COLOR, (sx + 2, sy + 2, TILE - 4, TILE - 4))
                pygame.draw.rect(surf, (30, 60, 140), (sx + 4, sy + 4, TILE - 8, TILE - 8))
                pygame.draw.rect(surf, WHITE, (sx + 8, sy + 12, TILE - 16, 6))
                pygame.draw.rect(surf, WHITE, (sx + 8, sy + 22, TILE - 16, 6))
            elif t == 4:
                pygame.draw.rect(surf, FUEL_COLOR, (sx + 2, sy + 2, TILE - 4, TILE - 4))
                pygame.draw.rect(surf, (140, 30, 30), (sx + 4, sy + 4, TILE - 8, TILE - 8))
                pygame.draw.rect(surf, WHITE, (sx + 8, sy + 8, TILE - 16, 10))
                pygame.draw.rect(surf, WHITE, (sx + 8, sy + 22, TILE - 16, 10))
            elif t == 5:
                pygame.draw.rect(surf, HOSPITAL_COLOR, (sx + 2, sy + 2, TILE - 4, TILE - 4))
                pygame.draw.rect(surf, (200, 200, 200), (sx + 4, sy + 4, TILE - 8, TILE - 8))
                pygame.draw.rect(surf, HOSPITAL_CROSS, (sx + 14, sy + 10, 12, 20))
                pygame.draw.rect(surf, HOSPITAL_CROSS, (sx + 10, sy + 14, 20, 12))
            elif t == 6: # Горящее здание
                pygame.draw.rect(surf, (20, 20, 20), (sx + 2, sy + 2, TILE - 4, TILE - 4))
                if (pygame.time.get_ticks() // 100 + x + y) % 4 < 2:
                    fire_r = max(2, random.randint(4, 10))
                    fx = sx + TILE//2 + random.randint(-5, 5)
                    fy = sy + TILE//2 + random.randint(-5, 5)
                    pygame.draw.circle(surf, FIRE_COLOR, (fx, fy), fire_r)

    for tl in traffic_lights:
        tx, ty = tl["x"] * TILE - cam.x, tl["y"] * TILE - cam.y
        pygame.draw.rect(surf, (50, 50, 50), (tx + 14, ty + 14, 12, 12))
        if tl["state"] == 0:
            pygame.draw.circle(surf, (255, 0, 0), (tx + 20, ty + 18), 3)
            pygame.draw.circle(surf, (50, 50, 50), (tx + 20, ty + 24), 3)
        else:
            pygame.draw.circle(surf, (50, 50, 50), (tx + 20, ty + 18), 3)
            pygame.draw.circle(surf, (0, 255, 0), (tx + 20, ty + 24), 3)


def draw_hud(surf, player):
    bar_w = 220
    pygame.draw.rect(surf, (40, 40, 40), (20, 20, bar_w, 22))
    pygame.draw.rect(surf, (220, 40, 40), (20, 20, int(bar_w * max(0, player.health) / player.max_health), 22))
    pygame.draw.rect(surf, WHITE, (20, 20, bar_w, 22), 2)
    surf.blit(font_small.render(f"HP {int(player.health)}", True, WHITE), (25, 22))

    w_name = 'КУЛАКИ' if player.weapon == 'fist' else ('ПИСТОЛЕТ' if player.weapon == 'pistol' else (
        'ВИНТОВКА' if player.weapon == 'rifle' else ('РПГ' if player.weapon == 'rpg' else 'ГРАНАТЫ')))
    w_color = WHITE if player.weapon == 'fist' else (AMMO_COLOR if player.weapon == 'pistol' else (
        RIFLE_AMMO_COLOR if player.weapon == 'rifle' else (RPG_COLOR if player.weapon == 'rpg' else GRENADE_COLOR)))

    weapon_rect = pygame.Rect(20 + bar_w + 20, 20, 220, 22)
    pygame.draw.rect(surf, (40, 40, 40), weapon_rect)
    pygame.draw.rect(surf, w_color, weapon_rect, 2)
    surf.blit(font_small.render(f"{w_name}: {player.get_ammo_display()}", True, w_color),
              (weapon_rect.x + 8, weapon_rect.y + 2))

    surf.blit(font_mid.render(f"${player.money}", True, (80, 220, 80)), (20, 50))
    surf.blit(font_small.render(f"АПТЕЧКИ: {player.medkits} [H]", True, HEALTH_COLOR), (20, 90))

    for i in range(player.wanted):
        x, y = WIDTH - 60 - i * 45, 25
        pygame.draw.polygon(surf, STAR_COLOR,
                            [(x, y - 15), (x + 5, y - 5), (x + 16, y - 5), (x + 8, y + 3), (x + 11, y + 15), (x, y + 8),
                             (x - 11, y + 15), (x - 8, y + 3), (x - 16, y - 5), (x - 5, y - 5)])

    hint = "WASD-движение | E-машина | ЛКМ-удар/стрельба | R-перезарядка | T-оружие | H-аптечка | ESC-пауза"
    surf.blit(font_small.render(hint, True, (220, 220, 220)), (20, HEIGHT - 30))


def try_enter_car(player, cars):
    for car in cars:
        if math.hypot(car.x - player.x, car.y - player.y) < 50:
            if player.in_car is None:
                player.in_car = car;
                car.driver = player;
                car.is_traffic = False;
                player.x, player.y = car.x, car.y
            else:
                car = player.in_car;
                car.driver = None
                player.x, player.y = car.x + math.cos(car.angle + math.pi / 2) * 50, car.y + math.sin(
                    car.angle + math.pi / 2) * 50
                player.in_car = None
            return


def spawn_cops(cops, player, count):
    for _ in range(count):
        x, y = player.x + random.randint(-700, 700), player.y + random.randint(-700, 700)
        x, y = max(TILE, min(x, MAP_W * TILE - TILE)), max(TILE, min(y, MAP_H * TILE - TILE))
        if not collides_wall(x, y, 12)[2]: cops.append(Cop(x, y))


def spawn_military(military, player, count):
    for _ in range(count):
        x, y = player.x + random.randint(-700, 700), player.y + random.randint(-700, 700)
        x, y = max(TILE, min(x, MAP_W * TILE - TILE)), max(TILE, min(y, MAP_H * TILE - TILE))
        if not collides_wall(x, y, 13)[2]: military.append(Military(x, y))


def get_saves_list():
    saves = []
    if not os.path.exists(SAVE_DIR): return saves
    for f in os.listdir(SAVE_DIR):
        if f.endswith(".json"):
            path = os.path.join(SAVE_DIR, f)
            try:
                with open(path, "r", encoding="utf-8") as file:
                    data = json.load(file)
                    saves.append(
                        {"filename": f, "path": path, "name": data.get("name", f), "time": data.get("time", 0)})
            except:
                pass
    saves.sort(key=lambda x: x["time"], reverse=True)
    return saves


def save_game_to_slot(save_data, name):
    filename = f"{uuid.uuid4().hex[:8]}.json"
    path = os.path.join(SAVE_DIR, filename)
    save_data["name"] = name
    save_data["time"] = time.time()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(save_data, f, ensure_ascii=False, indent=2)


def load_game_from_path(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return None


def game_loop(save_data=None):
    global DIFFICULTY_INDEX
    generate_city()

    if save_data and "world" in save_data:
        for y in range(MAP_H):
            for x in range(MAP_W): world[y][x] = save_data["world"][y][x]
        if "traffic_lights" in save_data:
            traffic_lights.clear();
            traffic_lights.extend(save_data["traffic_lights"])
        player = Player(save_data["player"]["x"], save_data["player"]["y"]);
        player.from_dict(save_data["player"])
        cars = [Car(c["x"], c["y"], c["is_traffic"]) for c in save_data.get("cars", [])]
        for c, cd in zip(cars, save_data.get("cars", [])):
            c.angle = cd["angle"];
            c.color = tuple(cd["color"])
        npcs = [NPC(n["x"], n["y"]) for n in save_data.get("npcs", [])]
        for n, nd in zip(npcs, save_data.get("npcs", [])):
            n.color = tuple(nd["color"]);
            n.health = nd.get("health", 50)
        pickups = [Pickup(p["x"], p["y"], p["type"]) for p in save_data.get("pickups", [])]
        cops = [Cop(c["x"], c["y"]) for c in save_data.get("cops", [])]
        military = [Military(m["x"], m["y"]) for m in save_data.get("military", [])]
        helis = [Helicopter(h["x"], h["y"]) for h in save_data.get("helis", [])]
        tanks = [Tank(t["x"], t["y"]) for t in save_data.get("tanks", [])]
    else:
        px, py = find_free_spot()
        player = Player(px, py)
        cars = [Car(*find_free_spot()) for _ in range(20)]
        cars.extend([Car(*find_free_spot(), is_traffic=True) for _ in range(20)])
        npcs = [NPC(*find_free_spot()) for _ in range(40)]
        pickups = [Pickup(*find_free_spot(), random.choice(['health', 'pistol_ammo', 'grenade'])) for _ in range(15)]
        cops, military, helis, tanks = [], [], [], []

    bullets, grenades = [], []
    explosions, blood_splatters = [], []
    running, game_over = True, False
    rifle_spawned, rpg_spawned = False, False
    spawn_timer = 0
    difficulty_mult = [0.5, 1.0, 1.5][DIFFICULTY_INDEX]
    save_notification_timer = 0
    auto_save_timer = 0
    pause_requested = False

    while running:
        dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT: return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pause_requested = True
                if event.key == pygame.K_e: try_enter_car(player, cars)
                if event.key == pygame.K_h:
                    if player.medkits > 0 and player.health < player.max_health:
                        player.medkits -= 1
                        player.health = min(player.max_health, player.health + 50)
                if event.key == pygame.K_r: player.reload()
                if event.key == pygame.K_t:
                    weapons = ['fist', 'pistol']
                    if player.has_rifle: weapons.append('rifle')
                    weapons.append('grenade')
                    if player.rockets > 0: weapons.append('rpg')
                    idx = weapons.index(player.weapon)
                    player.weapon = weapons[(idx + 1) % len(weapons)]
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if player.weapon == 'fist':
                    if player.punch_cooldown <= 0:
                        player.punch_cooldown = 30
                        mx, my = pygame.mouse.get_pos()
                        wx, wy = mx + camera.x, my + camera.y
                        angle = math.atan2(wy - player.y, wx - player.x)
                        for npc in npcs[:]:
                            if math.hypot(npc.x - player.x, npc.y - player.y) < 50:
                                if abs((math.atan2(npc.y - player.y,
                                                   npc.x - player.x) - angle + math.pi) % math.tau - math.pi) < 1.0:
                                    npc.health -= 25
                                    if BLOOD_ENABLED: blood_splatters.append(BloodSplatter(npc.x, npc.y))
                                    if npc.health <= 0:
                                        npcs.remove(npc)
                                        player.money += random.randint(0, 100)
                                break
                elif player.cooldown <= 0 and not player.reloading:
                    mx, my = pygame.mouse.get_pos()
                    wx, wy = mx + camera.x, my + camera.y
                    angle = math.atan2(wy - player.y, wx - player.x)
                    if player.weapon == 'pistol' and player.pistol_mag > 0:
                        bullets.append(Bullet(player.x, player.y, angle))
                        player.cooldown = 10;
                        player.pistol_mag -= 1;
                        player.wanted = min(5, player.wanted + 1)
                    elif player.weapon == 'rifle' and player.rifle_mag > 0:
                        bullets.append(Bullet(player.x, player.y, angle, is_rifle=True))
                        player.cooldown = 5;
                        player.rifle_mag -= 1;
                        player.wanted = min(5, player.wanted + 1)
                    elif player.weapon == 'grenade' and player.grenades > 0:
                        grenades.append(Grenade(player.x, player.y, angle))
                        player.cooldown = 30;
                        player.grenades -= 1;
                        player.wanted = min(5, player.wanted + 1)
                    elif player.weapon == 'rpg' and player.rockets > 0:
                        bullets.append(Bullet(player.x, player.y, angle, is_rocket=True))
                        player.cooldown = 60;
                        player.rockets -= 1;
                        player.wanted = min(5, player.wanted + 1)

        if game_over:
            if keys[pygame.K_r]: return game_loop()  # Перезапуск игры
            continue

        if pause_requested:
            return "PAUSE", player, cars, npcs, pickups, cops, military, helis, tanks

        keys = pygame.key.get_pressed()
        if player.in_car:
            player.in_car.update(dt); player.x, player.y = player.in_car.x, player.in_car.y
        else:
            player.move(keys, dt)

        if player.reloading:
            player.reload_timer -= 1
            if player.reload_timer <= 0: player.reloading = False
        if player.punch_cooldown > 0: player.punch_cooldown -= 1

        auto_save_timer += 1
        if auto_save_timer >= 15 * FPS: auto_save_timer = 0; save_notification_timer = 120

        spawn_timer += 1
        if spawn_timer > 120:
            spawn_timer = 0
            if len(npcs) < 60: npcs.append(NPC(*find_free_spot()))
            if len(cars) < 40:
                cx, cy = find_free_spot()
                if not car_collides_wall(Car(cx, cy)): cars.append(Car(cx, cy, is_traffic=True))

        if player.wanted == 3 and not rifle_spawned:
            rifle_spawned = True
            for _ in range(3):
                cx, cy = find_free_spot()
                pickups.extend(
                    [Pickup(cx, cy, 'rifle'), Pickup(cx + 30, cy, 'rifle_ammo'), Pickup(cx - 30, cy, 'rifle_ammo')])
        if player.wanted >= 4 and not rpg_spawned:
            rpg_spawned = True
            for _ in range(5): pickups.append(Pickup(*find_free_spot(), 'rpg'))

        for npc in npcs: npc.update(dt, player)
        for car in cars:
            if car is not player.in_car: car.update(dt)
        for cop in cops: cop.update(player, dt, bullets)
        for mil in military: mil.update(player, dt, bullets)
        for heli in helis[:]:
            heli.update(player, dt, bullets)
            if heli.health <= 0:
                helis.remove(heli);
                player.money += 500;
                explosions.append(Explosion(heli.x, heli.y))
        for tank in tanks[:]:
            tank.update(player, dt, bullets)
            if tank.health <= 0 and not tank.dead:
                tank.dead = True;
                tank.dead_timer = 0;
                explosions.append(Explosion(tank.x, tank.y))
                player.money += 1000
                # Танк можно убрать из списка, если хотим чтобы он исчез. Сейчас он остается как памятник.

        for g in grenades[:]:
            g.update(world)
            if g.exploded:
                grenades.remove(g)
                explosions.append(Explosion(g.x, g.y))
                for cop in cops[:]:
                    if math.hypot(cop.x - g.x, cop.y - g.y) < 80:
                        cops.remove(cop);
                        player.money += 50
                        if BLOOD_ENABLED: blood_splatters.append(BloodSplatter(cop.x, cop.y))
                for mil in military[:]:
                    if math.hypot(mil.x - g.x, mil.y - g.y) < 80:
                        military.remove(mil);
                        player.money += 100
                        if BLOOD_ENABLED: blood_splatters.append(BloodSplatter(mil.x, mil.y))
                for npc in npcs[:]:
                    if math.hypot(npc.x - g.x, npc.y - g.y) < 80:
                        npcs.remove(npc);
                        player.money += random.randint(0, 100)
                        if BLOOD_ENABLED: blood_splatters.append(BloodSplatter(npc.x, npc.y))
                if math.hypot(player.x - g.x, player.y - g.y) < 80: player.health -= 50

        for b in bullets[:]:
            b.update(world)
            if b.life <= 0:
                bullets.remove(b)
                if b.is_shell and math.hypot(player.x - b.x, player.y - b.y) < 60: player.health -= 30 * difficulty_mult
                if b.is_rocket or b.is_shell: explosions.append(Explosion(b.x, b.y))
                continue

            if not b.is_enemy:
                for target_list in [cops, military, helis, tanks, npcs]:
                    for obj in target_list[:]:
                        if math.hypot(obj.x - b.x, obj.y - b.y) < obj.radius + b.radius:
                            obj.health -= 50 if b.is_rocket else (40 if b.is_rifle else 25)
                            bullets.remove(b)
                            if obj.health <= 0:
                                target_list.remove(obj)
                                player.money += random.randint(0, 100) if obj in npcs else (1000 if obj in tanks else (
                                    500 if obj in helis else (100 if obj in military else 50)))
                                if BLOOD_ENABLED and obj in npcs + cops + military: blood_splatters.append(
                                    BloodSplatter(obj.x, obj.y))
                                if b.is_rocket or b.is_shell: explosions.append(Explosion(obj.x, obj.y))
                            break
                    if b not in bullets: break
            else:
                if math.hypot(player.x - b.x, player.y - b.y) < player.radius + b.radius:
                    player.health -= 10 * difficulty_mult;
                    bullets.remove(b)
                    if BLOOD_ENABLED: blood_splatters.append(BloodSplatter(player.x, player.y))

        for p in pickups[:]:
            if not p.update():
                pickups.remove(p);
                pickups.append(Pickup(*find_free_spot(), random.choice(['health', 'pistol_ammo', 'grenade'])))
                continue
            if math.hypot(player.x - p.x, player.y - p.y) < player.radius + p.radius:
                if p.type == 'health':
                    player.medkits += 1
                elif p.type == 'pistol_ammo':
                    player.pistol_reserve += 30
                elif p.type == 'rifle_ammo':
                    player.rifle_reserve += 60
                elif p.type == 'grenade':
                    player.grenades = min(player.grenades + 3, player.grenade_mag_size)
                elif p.type == 'rifle':
                    player.has_rifle = True; player.weapon = 'rifle'; player.rifle_mag = player.rifle_mag_size; player.rifle_reserve += 60
                elif p.type == 'rpg':
                    player.rockets = min(player.rockets + 3, player.rocket_mag_size); player.weapon = 'rpg'
                pickups.remove(p);
                pickups.append(Pickup(*find_free_spot(), random.choice(['health', 'pistol_ammo', 'grenade'])))

        for e in explosions[:]:
            if not e.update(): explosions.remove(e)
        for bs in blood_splatters[:]:
            if not bs.update(): blood_splatters.remove(bs)

        if player.cooldown > 0: player.cooldown -= 1
        if save_notification_timer > 0: save_notification_timer -= 1

        if player.wanted > 0 and len(cops) < player.wanted * 2 and random.random() < 0.01 * difficulty_mult: spawn_cops(
            cops, player, 1)
        if player.wanted >= 4 and len(military) < (
                player.wanted - 3) * 2 and random.random() < 0.01 * difficulty_mult: spawn_military(military, player, 1)
        if player.wanted >= 3 and len(helis) < player.wanted - 2 and random.random() < 0.01 * difficulty_mult:
            helis.append(Helicopter(player.x + random.randint(-600, 600), player.y + random.randint(-600, 600)))
        if player.wanted >= 5 and len(tanks) < player.wanted // 2 and random.random() < 0.01 * difficulty_mult:
            tx, ty = player.x + random.randint(-700, 700), player.y + random.randint(-700, 700)
            if not collides_wall(tx, ty, 20)[2]: tanks.append(Tank(tx, ty))

        if player.health <= 0: game_over = True
        camera.update(player.x, player.y)

        screen.fill(GRASS)
        draw_world(screen, camera)
        for p in pickups: p.draw(screen, camera)
        for car in cars: car.draw(screen, camera)
        for npc in npcs: npc.draw(screen, camera)
        for bs in blood_splatters: bs.draw(screen, camera)
        if not player.in_car: player.draw(screen, camera)
        for cop in cops: cop.draw(screen, camera)
        for mil in military: mil.draw(screen, camera)
        for heli in helis: heli.draw(screen, camera)
        for tank in tanks: tank.draw(screen, camera)
        for b in bullets: b.draw(screen, camera)
        for g in grenades: g.draw(screen, camera)
        for e in explosions: e.draw(screen, camera)

        draw_hud(screen, player)

        if save_notification_timer > 0:
            s = font_mid.render("ИГРА СОХРАНЕНА", True, (100, 255, 100));
            s.set_alpha(min(255, save_notification_timer * 3))
            screen.blit(s, (WIDTH // 2 - s.get_width() // 2, 200))

        if game_over:
            overlay = pygame.Surface((WIDTH, HEIGHT));
            overlay.set_alpha(180);
            overlay.fill(BLACK)
            screen.blit(overlay, (0, 0))
            msg = font_big.render("WASTED", True, (220, 30, 30))
            screen.blit(msg, (WIDTH // 2 - msg.get_width() // 2, HEIGHT // 2 - 60))
            sub = font_mid.render("Нажми R чтобы начать заново", True, WHITE)
            screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, HEIGHT // 2 + 30))

        pygame.display.flip()

    return None


def draw_main_menu(surf, rects, has_saves):
    surf.fill((20, 20, 30))
    title = font_big.render("GTA VI PYTHON", True, STAR_COLOR)
    surf.blit(title, (WIDTH // 2 - title.get_width() // 2, 100))
    for (rect, text) in rects:
        color = (100, 100, 150) if rect.collidepoint(pygame.mouse.get_pos()) else (50, 50, 70)
        pygame.draw.rect(surf, color, rect);
        pygame.draw.rect(surf, WHITE, rect, 3)
        t = font_mid.render(text, True, WHITE)
        surf.blit(t, (rect.centerx - t.get_width() // 2, rect.centery - t.get_height() // 2))
    hint = font_small.render("ESC - выход", True, (150, 150, 150))
    surf.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT - 40))


def draw_saves_menu(surf, save_rects, saves, back_rect):
    surf.fill((20, 20, 30))
    title = font_mid.render("ВЫБЕРИТЕ СОХРАНЕНИЕ", True, STAR_COLOR)
    surf.blit(title, (WIDTH // 2 - title.get_width() // 2, 50))
    for i, (rect, save) in enumerate(save_rects):
        if i >= len(saves): break
        color = (100, 100, 150) if rect.collidepoint(pygame.mouse.get_pos()) else (50, 50, 70)
        pygame.draw.rect(surf, color, rect);
        pygame.draw.rect(surf, WHITE, rect, 2)
        t_name = font_small.render(save["name"], True, WHITE)
        t_time = font_small.render(time.strftime('%Y-%m-%d %H:%M', time.localtime(save["time"])), True, (150, 150, 150))
        surf.blit(t_name, (rect.x + 10, rect.y + 5));
        surf.blit(t_time, (rect.x + 10, rect.y + 25))
    color = (100, 100, 150) if back_rect.collidepoint(pygame.mouse.get_pos()) else (50, 50, 70)
    pygame.draw.rect(surf, color, back_rect);
    pygame.draw.rect(surf, WHITE, back_rect, 2)
    t = font_mid.render("НАЗАД", True, WHITE)
    surf.blit(t, (back_rect.centerx - t.get_width() // 2, back_rect.centery - t.get_height() // 2))


def main():
    global DIFFICULTY_INDEX, BLOOD_ENABLED  # <--- ДОБАВЛЕНА ЭТА СТРОКА
    load_settings()
    state = "main"
    player_obj = None
    cars_data, npcs_data, pickups_data, cops_data, mil_data, helis_data, tanks_data = [], [], [], [], [], [], []

    rects = [
        (pygame.Rect(WIDTH // 2 - 150, 280, 300, 60), "НОВАЯ ИГРА"),
        (pygame.Rect(WIDTH // 2 - 150, 360, 300, 60), "ЗАГРУЗИТЬ"),
        (pygame.Rect(WIDTH // 2 - 150, 440, 300, 60), "НАСТРОЙКИ")
    ]
    back_rect = pygame.Rect(WIDTH // 2 - 100, HEIGHT - 100, 200, 50)
    save_rects = [(pygame.Rect(WIDTH // 2 - 200, 100 + i * 60, 400, 50), None) for i in range(7)]

    input_active = False
    input_text = ""
    input_rect = pygame.Rect(WIDTH // 2 - 150, 300, 300, 50)
    save_btn_rect = pygame.Rect(WIDTH // 2 - 100, 370, 200, 50)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if state in ["main", "settings"]:
                        pygame.quit(); sys.exit()
                    elif state in ["load_menu", "settings"]:
                        state = "main"
                if state == "save_input":
                    if event.key == pygame.K_BACKSPACE:
                        input_text = input_text[:-1]
                    elif event.key == pygame.K_RETURN:
                        pass
                    else:
                        input_text += event.unicode

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if state == "main":
                    if rects[0][0].collidepoint(event.pos):
                        state = "game"
                        res = game_loop()
                        if res and res[0] == "PAUSE":
                            player_obj, cars_data, npcs_data, pickups_data, cops_data, mil_data, helis_data, tanks_data = res[
                                                                                                                          1:]
                            state = "pause"
                        else:
                            state = "main"
                    elif rects[1][0].collidepoint(event.pos):
                        state = "load_menu"
                    elif rects[2][0].collidepoint(event.pos):
                        state = "settings"
                elif state == "load_menu":
                    if back_rect.collidepoint(event.pos): state = "main"
                    saves = get_saves_list()
                    for i, (r, _) in enumerate(save_rects):
                        if i < len(saves) and r.collidepoint(event.pos):
                            data = load_game_from_path(saves[i]["path"])
                            if data:
                                state = "game"
                                res = game_loop(data)
                                if res and res[0] == "PAUSE":
                                    player_obj, cars_data, npcs_data, pickups_data, cops_data, mil_data, helis_data, tanks_data = res[
                                                                                                                                  1:]
                                    state = "pause"
                                else:
                                    state = "main"
                elif state == "pause":
                    pause_rects = [
                        (pygame.Rect(WIDTH // 2 - 150, 200, 300, 50), "ПРОДОЛЖИТЬ"),
                        (pygame.Rect(WIDTH // 2 - 150, 270, 300, 50), "СОХРАНИТЬ"),
                        (pygame.Rect(WIDTH // 2 - 150, 340, 300, 50), "ЗАГРУЗИТЬ"),
                        (pygame.Rect(WIDTH // 2 - 150, 410, 300, 50), "В ГЛАВНОЕ МЕНЮ"),
                    ]
                    if pause_rects[0][0].collidepoint(event.pos):
                        state = "game"
                        res = game_loop({
                            "world": world, "traffic_lights": traffic_lights,
                            "player": player_obj.to_dict() if player_obj else {},
                            "cars": [
                                {"x": c.x, "y": c.y, "angle": c.angle, "color": c.color, "is_traffic": c.is_traffic} for
                                c in cars_data],
                            "npcs": [{"x": n.x, "y": n.y, "color": n.color, "health": n.health} for n in npcs_data],
                            "pickups": [{"x": p.x, "y": p.y, "type": p.type} for p in pickups_data],
                            "cops": [{"x": c.x, "y": c.y} for c in cops_data],
                            "military": [{"x": m.x, "y": m.y} for m in mil_data],
                            "helis": [{"x": h.x, "y": h.y} for h in helis_data],
                            "tanks": [{"x": t.x, "y": t.y} for t in tanks_data]
                        })
                        if res and res[0] == "PAUSE":
                            player_obj, cars_data, npcs_data, pickups_data, cops_data, mil_data, helis_data, tanks_data = res[
                                                                                                                          1:]
                            state = "pause"
                        else:
                            state = "main"
                    elif pause_rects[1][0].collidepoint(event.pos):
                        state = "save_input"
                    elif pause_rects[2][0].collidepoint(event.pos):
                        state = "load_menu"
                    elif pause_rects[3][0].collidepoint(event.pos):
                        state = "main"
                elif state == "save_input":
                    if save_btn_rect.collidepoint(event.pos) and input_text:
                        save_data = {
                            "world": world, "traffic_lights": traffic_lights,
                            "player": player_obj.to_dict() if player_obj else {},
                            "cars": [
                                {"x": c.x, "y": c.y, "angle": c.angle, "color": c.color, "is_traffic": c.is_traffic} for
                                c in cars_data],
                            "npcs": [{"x": n.x, "y": n.y, "color": n.color, "health": n.health} for n in npcs_data],
                            "pickups": [{"x": p.x, "y": p.y, "type": p.type} for p in pickups_data],
                            "cops": [{"x": c.x, "y": c.y} for c in cops_data],
                            "military": [{"x": m.x, "y": m.y} for m in mil_data],
                            "helis": [{"x": h.x, "y": h.y} for h in helis_data],
                            "tanks": [{"x": t.x, "y": t.y} for t in tanks_data]
                        }
                        save_game_to_slot(save_data, input_text)
                        state = "main"

        if state == "main":
            draw_main_menu(screen, rects, bool(get_saves_list()))
        elif state == "load_menu":
            draw_saves_menu(screen, save_rects, get_saves_list(), back_rect)
        elif state == "settings":
            surf = screen
            surf.fill((20, 20, 30))
            title = font_big.render("НАСТРОЙКИ", True, STAR_COLOR)
            surf.blit(title, (WIDTH // 2 - title.get_width() // 2, 100))
            surf.blit(font_mid.render("Уровень сложности:", True, WHITE), (WIDTH // 2 - 150, 200))
            diff_rects = [pygame.Rect(WIDTH // 2 - 300, 250, 180, 60), pygame.Rect(WIDTH // 2 - 90, 250, 180, 60),
                          pygame.Rect(WIDTH // 2 + 120, 250, 180, 60)]
            for i, r in enumerate(diff_rects):
                active = (i == DIFFICULTY_INDEX)
                color = (100, 200, 100) if active else (
                    (100, 100, 150) if r.collidepoint(pygame.mouse.get_pos()) else (50, 50, 70))
                pygame.draw.rect(surf, color, r);
                pygame.draw.rect(surf, WHITE, r, 3)
                t = font_mid.render(DIFFICULTIES[i], True, WHITE)
                surf.blit(t, (r.centerx - t.get_width() // 2, r.centery - t.get_height() // 2))

            surf.blit(font_mid.render("Кровь:", True, WHITE), (WIDTH // 2 - 150, 350))
            blood_rect = pygame.Rect(WIDTH // 2 - 50, 350, 100, 50)
            pygame.draw.rect(surf, (100, 200, 100) if BLOOD_ENABLED else (50, 50, 70), blood_rect)
            pygame.draw.rect(surf, WHITE, blood_rect, 3)
            surf.blit(font_mid.render("ВКЛ" if BLOOD_ENABLED else "ВЫКЛ", True, WHITE),
                      (blood_rect.centerx - 30, blood_rect.centery - 15))

            pygame.draw.rect(surf, (100, 100, 150) if back_rect.collidepoint(pygame.mouse.get_pos()) else (50, 50, 70),
                             back_rect)
            pygame.draw.rect(surf, WHITE, back_rect, 2)
            surf.blit(font_mid.render("НАЗАД", True, WHITE), (back_rect.centerx - 40, back_rect.centery - 15))

            if pygame.mouse.get_pressed()[0]:
                for i, r in enumerate(diff_rects):
                    if r.collidepoint(pygame.mouse.get_pos()): DIFFICULTY_INDEX = i; save_settings()
                if blood_rect.collidepoint(pygame.mouse.get_pos()): BLOOD_ENABLED = not BLOOD_ENABLED; save_settings()
                if back_rect.collidepoint(pygame.mouse.get_pos()): state = "main"
        elif state == "pause":
            surf = screen
            overlay = pygame.Surface((WIDTH, HEIGHT));
            overlay.set_alpha(200);
            overlay.fill(BLACK)
            surf.blit(overlay, (0, 0))
            surf.blit(font_big.render("ПАУЗА", True, STAR_COLOR), (WIDTH // 2 - 100, 50))
            pause_rects = [
                (pygame.Rect(WIDTH // 2 - 150, 200, 300, 50), "ПРОДОЛЖИТЬ"),
                (pygame.Rect(WIDTH // 2 - 150, 270, 300, 50), "СОХРАНИТЬ"),
                (pygame.Rect(WIDTH // 2 - 150, 340, 300, 50), "ЗАГРУЗИТЬ"),
                (pygame.Rect(WIDTH // 2 - 150, 410, 300, 50), "В ГЛАВНОЕ МЕНЮ"),
            ]
            for r, text in pause_rects:
                color = (100, 100, 150) if r.collidepoint(pygame.mouse.get_pos()) else (50, 50, 70)
                pygame.draw.rect(surf, color, r);
                pygame.draw.rect(surf, WHITE, r, 2)
                t = font_mid.render(text, True, WHITE)
                surf.blit(t, (r.centerx - t.get_width() // 2, r.centery - t.get_height() // 2))
        elif state == "save_input":
            screen.fill((20, 20, 30))
            screen.blit(font_big.render("СОХРАНЕНИЕ", True, STAR_COLOR), (WIDTH // 2 - 200, 100))
            pygame.draw.rect(screen, (40, 40, 40), input_rect)
            pygame.draw.rect(screen, WHITE, input_rect, 2)
            screen.blit(font_mid.render(input_text, True, WHITE), (input_rect.x + 10, input_rect.y + 10))
            pygame.draw.rect(screen, (50, 70, 50), save_btn_rect)
            pygame.draw.rect(screen, WHITE, save_btn_rect, 2)
            screen.blit(font_mid.render("СОХРАНИТЬ", True, WHITE),
                        (save_btn_rect.centerx - 70, save_btn_rect.centery - 15))

        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()
