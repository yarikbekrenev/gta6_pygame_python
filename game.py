import pygame
import random
import math
import sys
import json
import os
import time

pygame.init()

WIDTH, HEIGHT = 1280, 720
FPS = 60
TILE = 40

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("GTA VI Python Prototype")
clock = pygame.time.Clock()

font_small = pygame.font.SysFont("consolas", 18)
font_mid = pygame.font.SysFont("consolas", 28, bold=True)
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

SHOP_COLOR = (50, 100, 200)
FUEL_COLOR = (200, 50, 50)
HOSPITAL_COLOR = (240, 240, 240)
HOSPITAL_CROSS = (220, 30, 30)

NPC_COLORS = [(200, 100, 100), (100, 200, 100), (200, 200, 100), (150, 100, 200), (100, 150, 200), (220, 150, 100)]
CAR_COLORS = [(200, 50, 50), (50, 200, 80), (230, 180, 40), (180, 60, 200), (240, 240, 240), (100, 100, 100)]

MAP_W, MAP_H = 60, 40
world = [[0 for _ in range(MAP_W)] for _ in range(MAP_H)]
traffic_lights = []

SAVE_FILE_BASE = "savegame"
SETTINGS_FILE = "settings.json"

DIFFICULTIES = ["Лёгкий", "Нормальный", "Сложный"]
DIFFICULTY_INDEX = 1

def load_settings():
    global DIFFICULTY_INDEX
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                DIFFICULTY_INDEX = data.get("difficulty", 1)
        except:
            DIFFICULTY_INDEX = 1

def save_settings():
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump({"difficulty": DIFFICULTY_INDEX}, f, ensure_ascii=False, indent=2)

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
            traffic_lights.append({
                "x": x, "y": y,
                "state": random.choice([0, 1]),
                "timer": random.randint(0, 180)
            })

def resolve_circle_rect(cx, cy, r, rx, ry, rw, rh):
    closest_x = max(rx, min(cx, rx + rw))
    closest_y = max(ry, min(cy, ry + rh))
    dx = cx - closest_x
    dy = cy - closest_y
    dist = math.hypot(dx, dy)
    if dist < r:
        if dist == 0:
            return cx - (rx + rw/2), cy - (ry + rh/2)
        overlap = r - dist
        nx = dx / dist
        ny = dy / dist
        return cx + nx * overlap, cy + ny * overlap
    return cx, cy

def resolve_car_rect(car, rx, ry, rw, rh):
    c, s = math.cos(car.angle), math.sin(car.angle)
    local_corners = [(-car.w/2, -car.h/2), (car.w/2, -car.h/2),
                     (car.w/2, car.h/2), (-car.w/2, car.h/2)]
    corners = []
    for dx, dy in local_corners:
        corners.append((car.x + dx*c - dy*s, car.y + dx*s + dy*c))

    push_x, push_y = 0, 0
    for px, py in corners:
        closest_x = max(rx, min(px, rx + rw))
        closest_y = max(ry, min(py, ry + rh))
        dx = px - closest_x
        dy = py - closest_y
        dist = math.hypot(dx, dy)
        if dist < 1.0:
            if dist == 0:
                dx = px - (rx + rw/2)
                dy = py - (ry + rh/2)
                dist = math.hypot(dx, dy) or 1
            overlap = 1.0 - dist
            push_x += (dx / dist) * overlap
            push_y += (dy / dist) * overlap

    if push_x != 0 or push_y != 0:
        car.x += push_x * 2.5
        car.y += push_y * 2.5
        car.speed *= 0.5
        return True
    return False

def collides_wall(x, y, r):
    min_tx = int((x - r) // TILE)
    max_tx = int((x + r) // TILE)
    min_ty = int((y - r) // TILE)
    max_ty = int((y + r) // TILE)
    for ty in range(min_ty, max_ty + 1):
        for tx in range(min_tx, max_tx + 1):
            if 0 <= tx < MAP_W and 0 <= ty < MAP_H:
                if world[ty][tx] in (2, 3, 4, 5):
                    rx, ry = tx * TILE, ty * TILE
                    nx, ny = resolve_circle_rect(x, y, r, rx, ry, TILE, TILE)
                    if nx != x or ny != y:
                        return nx, ny, True
    return x, y, False

def car_collides_wall(car):
    min_tx = int((car.x - car.w) // TILE)
    max_tx = int((car.x + car.w) // TILE)
    min_ty = int((car.y - car.h) // TILE)
    max_ty = int((car.y + car.h) // TILE)
    for ty in range(min_ty, max_ty + 1):
        for tx in range(min_tx, max_tx + 1):
            if 0 <= tx < MAP_W and 0 <= ty < MAP_H:
                if world[ty][tx] in (2, 3, 4, 5):
                    rx, ry = tx * TILE, ty * TILE
                    if resolve_car_rect(car, rx, ry, TILE, TILE):
                        return True
    return False

def get_road_dir(tx, ty):
    dirs = []
    if 0 <= tx < MAP_W and 0 <= ty < MAP_H and world[ty][tx] == 1:
        if ty > 0 and world[ty-1][tx] == 1: dirs.append((0, -1))
        if ty < MAP_H-1 and world[ty+1][tx] == 1: dirs.append((0, 1))
        if tx > 0 and world[ty][tx-1] == 1: dirs.append((-1, 0))
        if tx < MAP_W-1 and world[ty][tx+1] == 1: dirs.append((1, 0))
    return dirs

def find_free_spot():
    while True:
        x = random.randint(0, MAP_W - 1)
        y = random.randint(0, MAP_H - 1)
        if world[y][x] == 0 or world[y][x] == 1:
            return x * TILE + TILE//2, y * TILE + TILE//2

def update_traffic_lights():
    for tl in traffic_lights:
        tl["timer"] -= 1
        if tl["timer"] <= 0:
            tl["state"] = 1 - tl["state"]
            tl["timer"] = 180

class Camera:
    def __init__(self):
        self.x = 0
        self.y = 0

    def update(self, target_x, target_y):
        self.x += (target_x - WIDTH // 2 - self.x) * 0.1
        self.y += (target_y - HEIGHT // 2 - self.y) * 0.1
        self.x = max(0, min(self.x, MAP_W * TILE - WIDTH))
        self.y = max(0, min(self.y, MAP_H * TILE - HEIGHT))

camera = Camera()

class Player:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.speed = 4
        self.radius = 12
        self.angle = 0
        self.in_car = None
        self.health = 100
        self.max_health = 100
        self.money = 500
        self.wanted = 0
        self.cooldown = 0
        self.pistol_mag = 15
        self.pistol_mag_size = 15
        self.pistol_reserve = 0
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
        if self.in_car:
            return
        dx = dy = 0
        if keys[pygame.K_w] or keys[pygame.K_UP]: dy -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]: dy += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]: dx -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]: dx += 1
        if dx or dy:
            length = math.hypot(dx, dy)
            dx, dy = dx / length, dy / length
            nx = self.x + dx * self.speed * dt * 60
            ny = self.y + dy * self.speed * dt * 60
            nx, ny, _ = collides_wall(nx, ny, self.radius)
            self.x, self.y = nx, ny
            self.angle = math.atan2(dy, dx)

    def draw(self, surf, cam):
        sx = self.x - cam.x
        sy = self.y - cam.y
        pygame.draw.circle(surf, (0, 0, 0), (int(sx) + 2, int(sy) + 2), self.radius)
        pygame.draw.circle(surf, PLAYER_COLOR, (int(sx), int(sy)), self.radius)
        pygame.draw.circle(surf, WHITE, (int(sx), int(sy)), self.radius, 2)
        hx = sx + math.cos(self.angle) * self.radius
        hy = sy + math.sin(self.angle) * self.radius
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
        return ""

    def reload(self):
        if self.weapon == 'pistol':
            if self.pistol_reserve > 0 and self.pistol_mag < self.pistol_mag_size:
                need = self.pistol_mag_size - self.pistol_mag
                take = min(need, self.pistol_reserve)
                self.pistol_mag += take
                self.pistol_reserve -= take
                self.reloading = True
                self.reload_timer = 30
        elif self.weapon == 'rifle':
            if self.rifle_reserve > 0 and self.rifle_mag < self.rifle_mag_size:
                need = self.rifle_mag_size - self.rifle_mag
                take = min(need, self.rifle_reserve)
                self.rifle_mag += take
                self.rifle_reserve -= take
                self.reloading = True
                self.reload_timer = 45

    def to_dict(self):
        return {
            "x": self.x, "y": self.y, "health": self.health,
            "money": self.money, "wanted": self.wanted,
            "pistol_mag": self.pistol_mag, "pistol_reserve": self.pistol_reserve,
            "rifle_mag": self.rifle_mag, "rifle_reserve": self.rifle_reserve,
            "rockets": self.rockets, "grenades": self.grenades,
            "medkits": self.medkits, "weapon": self.weapon,
            "has_rifle": self.has_rifle
        }

    def from_dict(self, data):
        self.x = data["x"]; self.y = data["y"]
        self.health = data["health"]; self.money = data["money"]
        self.wanted = data["wanted"]
        self.pistol_mag = data["pistol_mag"]; self.pistol_reserve = data["pistol_reserve"]
        self.rifle_mag = data["rifle_mag"]; self.rifle_reserve = data["rifle_reserve"]
        self.rockets = data["rockets"]; self.grenades = data["grenades"]
        self.medkits = data["medkits"]; self.weapon = data["weapon"]
        self.has_rifle = data["has_rifle"]

class NPC:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.speed = 1.5
        self.radius = 10
        self.color = random.choice(NPC_COLORS)
        self.dir = random.uniform(0, math.tau)
        self.timer = random.randint(60, 180)

    def update(self, dt, player):
        self.timer -= 1
        if self.timer <= 0:
            self.dir = random.uniform(0, math.tau)
            self.timer = random.randint(60, 180)
        
        if player.wanted >= 2:
            dx = self.x - player.x
            dy = self.y - player.y
            d = math.hypot(dx, dy)
            if d < 400:
                self.dir = math.atan2(dy, dx)
                self.speed = 4.0
            else:
                self.speed = 1.5
        else:
            self.speed = 1.5

        nx = self.x + math.cos(self.dir) * self.speed * dt * 60
        ny = self.y + math.sin(self.dir) * self.speed * dt * 60
        nx, ny, hit = collides_wall(nx, ny, self.radius)
        if hit:
            self.dir += math.pi + random.uniform(-1, 1)
        self.x, self.y = nx, ny

    def draw(self, surf, cam):
        sx = self.x - cam.x
        sy = self.y - cam.y
        pygame.draw.circle(surf, (0, 0, 0), (int(sx)+1, int(sy)+1), self.radius)
        pygame.draw.circle(surf, self.color, (int(sx), int(sy)), self.radius)
        pygame.draw.circle(surf, BLACK, (int(sx), int(sy)), self.radius, 1)

class Car:
    def __init__(self, x, y, is_traffic=False):
        self.x = x
        self.y = y
        self.angle = random.uniform(0, math.tau)
        self.speed = 0
        self.max_speed = 6
        self.color = random.choice(CAR_COLORS)
        self.w = 46
        self.h = 24
        self.driver = None
        self.is_traffic = is_traffic
        self.target_angle = self.angle
        self.wander_timer = 0

    def update(self, dt):
        if self.driver is not None:
            keys = pygame.key.get_pressed()
            accel = 0
            if keys[pygame.K_w] or keys[pygame.K_UP]: accel = 0.15
            if keys[pygame.K_s] or keys[pygame.K_DOWN]: accel = -0.15
            self.speed += accel
            self.speed *= 0.95
            self.speed = max(-self.max_speed * 0.5, min(self.max_speed, self.speed))
            turn = 0
            if keys[pygame.K_a] or keys[pygame.K_LEFT]: turn = -0.06
            if keys[pygame.K_d] or keys[pygame.K_RIGHT]: turn = 0.06
            if abs(self.speed) > 0.01:
                self.angle += turn * min(1.0, abs(self.speed) / 2 + 0.3)
        elif self.is_traffic:
            tx = int(self.x // TILE)
            ty = int(self.y // TILE)
            if self.wander_timer <= 0:
                dirs = get_road_dir(tx, ty)
                if dirs:
                    d = random.choice(dirs)
                    self.target_angle = math.atan2(d[1], d[0])
                self.wander_timer = 60
            self.wander_timer -= 1
            
            diff = (self.target_angle - self.angle + math.pi) % math.tau - math.pi
            if abs(diff) > 0.1:
                self.angle += math.copysign(0.05, diff)
                self.speed = max(0.5, self.speed - 0.1)
            else:
                self.speed = min(3.5, self.speed + 0.05)
            
            nx = self.x + math.cos(self.angle) * self.speed * dt * 60
            ny = self.y + math.sin(self.angle) * self.speed * dt * 60
            
            if not car_collides_wall(self):
                self.x = nx
                self.y = ny
            else:
                self.angle += math.pi
                self.speed = 0

        nx = self.x + math.cos(self.angle) * self.speed
        ny = self.y + math.sin(self.angle) * self.speed
        self.x = nx
        self.y = ny
        car_collides_wall(self)

    def draw(self, surf, cam):
        sx = self.x - cam.x
        sy = self.y - cam.y
        pts = []
        c, s = math.cos(self.angle), math.sin(self.angle)
        for dx, dy in [(-self.w/2, -self.h/2), (self.w/2, -self.h/2),
                       (self.w/2, self.h/2), (-self.w/2, self.h/2)]:
            pts.append((sx + dx*c - dy*s, sy + dx*s + dy*c))
        pygame.draw.polygon(surf, (0, 0, 0), [(p[0]+2, p[1]+2) for p in pts])
        pygame.draw.polygon(surf, self.color, pts)
        pygame.draw.polygon(surf, BLACK, pts, 2)
        fx = sx + math.cos(self.angle) * self.w/2 * 0.6
        fy = sy + math.sin(self.angle) * self.w/2 * 0.6
        pygame.draw.circle(surf, (200, 230, 255), (int(fx), int(fy)), 4)

class Cop:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.speed = 3.5
        self.radius = 12
        self.angle = 0
        self.health = 100
        self.max_health = 100

    def update(self, player, dt, bullets):
        dx = player.x - self.x
        dy = player.y - self.y
        d = math.hypot(dx, dy)
        if d > 25:
            dx, dy = dx / d, dy / d
            nx = self.x + dx * self.speed * dt * 60
            ny = self.y + dy * self.speed * dt * 60
            nx, ny, _ = collides_wall(nx, ny, self.radius)
            self.x, self.y = nx, ny
            self.angle = math.atan2(dy, dx)
        else:
            if player.health > 0:
                player.health -= 1.0

    def draw(self, surf, cam):
        sx = self.x - cam.x
        sy = self.y - cam.y
        pygame.draw.circle(surf, (0, 0, 0), (int(sx)+2, int(sy)+2), self.radius)
        pygame.draw.circle(surf, COP_COLOR, (int(sx), int(sy)), self.radius)
        pygame.draw.circle(surf, WHITE, (int(sx), int(sy)), self.radius, 2)
        
        bar_w = 30
        bar_h = 4
        hp_w = int(bar_w * self.health / self.max_health)
        pygame.draw.rect(surf, (100, 0, 0), (sx - bar_w//2, sy - self.radius - 10, bar_w, bar_h))
        pygame.draw.rect(surf, (255, 0, 0), (sx - bar_w//2, sy - self.radius - 10, hp_w, bar_h))

class Military:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.speed = 3.0
        self.radius = 13
        self.angle = 0
        self.health = 80
        self.max_health = 80
        self.shoot_timer = 0

    def update(self, player, dt, bullets):
        dx = player.x - self.x
        dy = player.y - self.y
        d = math.hypot(dx, dy)
        if d > 150:
            dx, dy = dx / d, dy / d
            nx = self.x + dx * self.speed * dt * 60
            ny = self.y + dy * self.speed * dt * 60
            nx, ny, _ = collides_wall(nx, ny, self.radius)
            self.x, self.y = nx, ny
            self.angle = math.atan2(dy, dx)
        else:
            self.angle = math.atan2(dy, dx)
        
        self.shoot_timer -= 1
        if self.shoot_timer <= 0 and d < 450 and player.health > 0:
            bullets.append(Bullet(self.x, self.y, self.angle, is_enemy=True, is_rifle=True))
            self.shoot_timer = 45

    def draw(self, surf, cam):
        sx = self.x - cam.x
        sy = self.y - cam.y
        pygame.draw.circle(surf, (0, 0, 0), (int(sx)+2, int(sy)+2), self.radius)
        pygame.draw.circle(surf, MILITARY_COLOR, (int(sx), int(sy)), self.radius)
        pygame.draw.circle(surf, WHITE, (int(sx), int(sy)), self.radius, 2)
        
        bar_w = 30
        bar_h = 4
        hp_w = int(bar_w * self.health / self.max_health)
        pygame.draw.rect(surf, (100, 0, 0), (sx - bar_w//2, sy - self.radius - 10, bar_w, bar_h))
        pygame.draw.rect(surf, (255, 0, 0), (sx - bar_w//2, sy - self.radius - 10, hp_w, bar_h))

class Helicopter:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.speed = 2.5
        self.angle = 0
        self.radius = 20
        self.health = 150
        self.max_health = 150
        self.shoot_timer = 0
        self.rotor_angle = 0

    def update(self, player, dt, bullets):
        dx = player.x - self.x
        dy = player.y - self.y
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
        sx = self.x - cam.x
        sy = self.y - cam.y
        pygame.draw.circle(surf, (0, 0, 0), (int(sx)+4, int(sy)+4), self.radius)
        pygame.draw.circle(surf, HELI_COLOR, (int(sx), int(sy)), self.radius)
        pygame.draw.circle(surf, BLACK, (int(sx), int(sy)), self.radius, 2)
        r = 35
        rx = sx + math.cos(self.rotor_angle) * r
        ry = sy + math.sin(self.rotor_angle) * r
        pygame.draw.line(surf, (30, 30, 30), (sx, sy), (rx, ry), 4)
        rx2 = sx + math.cos(self.rotor_angle + math.pi) * r
        ry2 = sy + math.sin(self.rotor_angle + math.pi) * r
        pygame.draw.line(surf, (30, 30, 30), (sx, sy), (rx2, ry2), 4)
        
        bar_w = 40
        bar_h = 5
        hp_w = int(bar_w * self.health / self.max_health)
        pygame.draw.rect(surf, (100, 0, 0), (sx - bar_w//2, sy - self.radius - 15, bar_w, bar_h))
        pygame.draw.rect(surf, (255, 0, 0), (sx - bar_w//2, sy - self.radius - 15, hp_w, bar_h))

class Tank:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.speed = 1.8
        self.angle = 0
        self.radius = 25
        self.health = 400
        self.max_health = 400
        self.shoot_timer = 0
        self.turret_angle = 0

    def update(self, player, dt, bullets):
        dx = player.x - self.x
        dy = player.y - self.y
        d = math.hypot(dx, dy)
        if d > 150:
            dx, dy = dx / d, dy / d
            nx = self.x + dx * self.speed * dt * 60
            ny = self.y + dy * self.speed * dt * 60
            nx, ny, _ = collides_wall(nx, ny, self.radius)
            self.x, self.y = nx, ny
            self.angle = math.atan2(dy, dx)
        self.turret_angle = math.atan2(dy, dx)
        self.shoot_timer -= 1
        if self.shoot_timer <= 0 and d < 800:
            bullets.append(Bullet(self.x, self.y, self.turret_angle, is_enemy=True, is_shell=True))
            self.shoot_timer = 120

    def draw(self, surf, cam):
        sx = self.x - cam.x
        sy = self.y - cam.y
        c, s = math.cos(self.angle), math.sin(self.angle)
        pts = []
        for dx, dy in [(-30, -25), (30, -25), (30, 25), (-30, 25)]:
            pts.append((sx + dx*c - dy*s, sy + dx*s + dy*c))
        pygame.draw.polygon(surf, (0,0,0), [(p[0]+3, p[1]+3) for p in pts])
        pygame.draw.polygon(surf, TANK_COLOR, pts)
        pygame.draw.polygon(surf, BLACK, pts, 2)
        tc, ts = math.cos(self.turret_angle), math.sin(self.turret_angle)
        tx = sx + tc * 35
        ty = sy + ts * 35
        pygame.draw.line(surf, BLACK, (sx, sy), (tx, ty), 8)
        pygame.draw.circle(surf, TANK_COLOR, (int(sx), int(sy)), 15)
        pygame.draw.circle(surf, BLACK, (int(sx), int(sy)), 15, 2)
        
        bar_w = 60
        bar_h = 6
        hp_w = int(bar_w * self.health / self.max_health)
        pygame.draw.rect(surf, (100, 0, 0), (sx - bar_w//2, sy - self.radius - 20, bar_w, bar_h))
        pygame.draw.rect(surf, (255, 0, 0), (sx - bar_w//2, sy - self.radius - 20, hp_w, bar_h))

class Bullet:
    def __init__(self, x, y, angle, is_enemy=False, is_shell=False, is_rocket=False, is_rifle=False):
        self.x = x
        self.y = y
        self.is_enemy = is_enemy
        self.is_shell = is_shell
        self.is_rocket = is_rocket
        self.is_rifle = is_rifle
        
        speed = 14
        if is_shell: speed = 10
        if is_rocket: speed = 12
        if is_rifle: speed = 18
        
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.life = 60 if not is_shell else 100
        self.radius = 3
        if is_shell: self.radius = 6
        if is_rocket: self.radius = 5
        if is_rifle: self.radius = 4
        
        if is_enemy: 
            self.color = (255, 50, 50)
        elif is_rocket: 
            self.color = RPG_COLOR
        elif is_rifle:
            self.color = RIFLE_BULLET_COLOR
        else: 
            self.color = BULLET_COLOR

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        if collides_wall(self.x, self.y, self.radius)[2]:
            self.life = 0

    def draw(self, surf, cam):
        pygame.draw.circle(surf, self.color,
                           (int(self.x - cam.x), int(self.y - cam.y)), self.radius)

class Grenade:
    def __init__(self, x, y, angle):
        self.x = x
        self.y = y
        self.vx = math.cos(angle) * 8
        self.vy = math.sin(angle) * 8
        self.timer = 90
        self.exploded = False
        self.radius = 5

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vx *= 0.95
        self.vy *= 0.95
        self.timer -= 1
        if collides_wall(self.x, self.y, 2)[2]:
            self.vx *= -0.5
            self.vy *= -0.5
        if self.timer <= 0:
            self.exploded = True

    def draw(self, surf, cam):
        sx = int(self.x - cam.x)
        sy = int(self.y - cam.y)
        pygame.draw.circle(surf, GRENADE_COLOR, (sx, sy), self.radius)
        if self.timer < 30 and self.timer % 10 < 5:
            pygame.draw.circle(surf, (255, 50, 50), (sx, sy), self.radius, 2)

class Pickup:
    def __init__(self, x, y, ptype):
        self.x = x
        self.y = y
        self.type = ptype
        self.radius = 10
        self.timer = 600

    def update(self):
        self.timer -= 1
        return self.timer > 0

    def draw(self, surf, cam):
        sx = self.x - cam.x
        sy = self.y - cam.y
        if self.type == 'health':
            color = HEALTH_COLOR
        elif self.type == 'pistol_ammo':
            color = AMMO_COLOR
        elif self.type == 'rifle_ammo':
            color = RIFLE_AMMO_COLOR
        elif self.type == 'grenade':
            color = GRENADE_COLOR
        elif self.type == 'rifle':
            color = (120, 80, 40)
        else:
            color = RPG_COLOR
            
        pygame.draw.circle(surf, color, (int(sx), int(sy)), self.radius)
        pygame.draw.circle(surf, BLACK, (int(sx), int(sy)), self.radius, 2)
        
        if self.type == 'health':
            pygame.draw.rect(surf, BLACK, (sx - 6, sy - 2, 12, 4))
            pygame.draw.rect(surf, BLACK, (sx - 2, sy - 6, 4, 12))
        elif self.type == 'pistol_ammo':
            pygame.draw.rect(surf, BLACK, (sx - 4, sy - 6, 8, 12))
        elif self.type == 'rifle_ammo':
            pygame.draw.rect(surf, BLACK, (sx - 6, sy - 4, 12, 8))
        elif self.type == 'grenade':
            pygame.draw.circle(surf, BLACK, (int(sx), int(sy)), 6, 2)
            pygame.draw.line(surf, BLACK, (sx-4, sy-4), (sx+4, sy+4), 2)
        elif self.type == 'rifle':
            pygame.draw.line(surf, BLACK, (sx-8, sy-4), (sx+8, sy+4), 3)
            pygame.draw.line(surf, BLACK, (sx-8, sy+4), (sx+8, sy-4), 3)
        else:
            pygame.draw.line(surf, BLACK, (sx-6, sy+6), (sx+6, sy-6), 4)
            pygame.draw.line(surf, BLACK, (sx+6, sy+6), (sx-6, sy-6), 4)

def draw_world(surf, cam):
    for y in range(MAP_H):
        for x in range(MAP_W):
            sx = x * TILE - cam.x
            sy = y * TILE - cam.y
            if sx < -TILE or sy < -TILE or sx > WIDTH or sy > HEIGHT:
                continue
            t = world[y][x]
            if t == 0:
                pygame.draw.rect(surf, GRASS, (sx, sy, TILE, TILE))
            elif t == 1:
                pygame.draw.rect(surf, ROAD, (sx, sy, TILE, TILE))
                pygame.draw.line(surf, ROAD_LINE, (sx, sy + TILE//2), (sx + TILE, sy + TILE//2), 2)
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

    for tl in traffic_lights:
        tx = tl["x"] * TILE - cam.x
        ty = tl["y"] * TILE - cam.y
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
    hp_w = int(bar_w * max(0, player.health) / player.max_health)
    pygame.draw.rect(surf, (220, 40, 40), (20, 20, hp_w, 22))
    pygame.draw.rect(surf, WHITE, (20, 20, bar_w, 22), 2)
    surf.blit(font_small.render(f"HP {int(player.health)}", True, WHITE), (25, 22))
    
    w_name = 'ПИСТОЛЕТ'
    w_color = AMMO_COLOR
    if player.weapon == 'grenade':
        w_name = 'ГРАНАТЫ'
        w_color = GRENADE_COLOR
    elif player.weapon == 'rpg':
        w_name = 'РПГ'
        w_color = RPG_COLOR
    elif player.weapon == 'rifle':
        w_name = 'ВИНТОВКА'
        w_color = RIFLE_AMMO_COLOR
    
    weapon_rect = pygame.Rect(20 + bar_w + 20, 20, 220, 22)
    pygame.draw.rect(surf, (40, 40, 40), weapon_rect)
    pygame.draw.rect(surf, w_color, weapon_rect, 2)
    surf.blit(font_small.render(f"{w_name}: {player.get_ammo_display()}", True, w_color), (weapon_rect.x + 8, weapon_rect.y + 2))
    
    surf.blit(font_mid.render(f"${player.money}", True, (80, 220, 80)), (20, 50))
    
    surf.blit(font_small.render(f"АПТЕЧКИ: {player.medkits} [H]", True, HEALTH_COLOR), (20, 90))
    surf.blit(font_small.render(f"ПИСТОЛЕТ ЗАПАС: {player.pistol_reserve}", True, AMMO_COLOR), (20, 115))
    if player.has_rifle:
        surf.blit(font_small.render(f"ВИНТОВКА ЗАПАС: {player.rifle_reserve}", True, RIFLE_AMMO_COLOR), (20, 140))
    surf.blit(font_small.render(f"РАКЕТЫ: {player.rockets}", True, RPG_COLOR), (20, 165))
    surf.blit(font_small.render(f"ГРАНАТЫ: {player.grenades}", True, GRENADE_COLOR), (20, 190))

    for i in range(player.wanted):
        x = WIDTH - 60 - i * 45
        y = 25
        pygame.draw.polygon(surf, STAR_COLOR, [
            (x, y - 15), (x + 5, y - 5), (x + 16, y - 5),
            (x + 8, y + 3), (x + 11, y + 15), (x, y + 8),
            (x - 11, y + 15), (x - 8, y + 3), (x - 16, y - 5),
            (x - 5, y - 5)
        ])
        
    hint = "WASD - движение | E - сесть/выйти | ЛКМ - стрелять | R - перезарядка | T - оружие | H - аптечка | G - граната | ESC - выход"
    surf.blit(font_small.render(hint, True, (220, 220, 220)), (20, HEIGHT - 30))

def try_enter_car(player, cars):
    for car in cars:
        d = math.hypot(car.x - player.x, car.y - player.y)
        if d < 50:
            if player.in_car is None:
                player.in_car = car
                car.driver = player
                car.is_traffic = False
                player.x = car.x
                player.y = car.y
            else:
                car = player.in_car
                car.driver = None
                player.x = car.x + math.cos(car.angle + math.pi/2) * 50
                player.y = car.y + math.sin(car.angle + math.pi/2) * 50
                player.in_car = None
            return

def spawn_cops(cops, player, count):
    for _ in range(count):
        ang = random.uniform(0, math.tau)
        dist = random.randint(400, 700)
        x = player.x + math.cos(ang) * dist
        y = player.y + math.sin(ang) * dist
        x = max(TILE, min(x, MAP_W * TILE - TILE))
        y = max(TILE, min(y, MAP_H * TILE - TILE))
        nx, ny, hit = collides_wall(x, y, 12)
        if not hit:
            cops.append(Cop(x, y))

def spawn_military(military, player, count):
    for _ in range(count):
        ang = random.uniform(0, math.tau)
        dist = random.randint(400, 700)
        x = player.x + math.cos(ang) * dist
        y = player.y + math.sin(ang) * dist
        x = max(TILE, min(x, MAP_W * TILE - TILE))
        y = max(TILE, min(y, MAP_H * TILE - TILE))
        nx, ny, hit = collides_wall(x, y, 13)
        if not hit:
            military.append(Military(x, y))

def get_save_files():
    files = []
    for i in range(1, 4):
        fname = f"{SAVE_FILE_BASE}{i}.json"
        if os.path.exists(fname):
            try:
                mtime = os.path.getmtime(fname)
                files.append((fname, mtime))
            except:
                pass
    files.sort(key=lambda x: x[1], reverse=True)
    return [f[0] for f in files]

def save_game_rotating(player, cars, npcs, pickups, world_state, traffic_lights_state, slot):
    data = {
        "player": player.to_dict(),
        "world": world_state,
        "traffic_lights": traffic_lights_state,
        "cars": [{"x": c.x, "y": c.y, "angle": c.angle, "color": c.color, "is_traffic": c.is_traffic} for c in cars],
        "npcs": [{"x": n.x, "y": n.y, "color": n.color} for n in npcs],
        "pickups": [{"x": p.x, "y": p.y, "type": p.type} for p in pickups]
    }
    fname = f"{SAVE_FILE_BASE}{slot}.json"
    with open(fname, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def load_latest_save():
    files = get_save_files()
    if not files:
        return None
    try:
        with open(files[0], "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return None

def draw_menu(surf, play_rect, load_rect, settings_rect, has_save):
    surf.fill((20, 20, 30))
    title = font_big.render("GTA VI PYTHON", True, STAR_COLOR)
    surf.blit(title, (WIDTH//2 - title.get_width()//2, 100))
    
    pygame.draw.rect(surf, (50, 50, 70), play_rect)
    pygame.draw.rect(surf, WHITE, play_rect, 3)
    txt = font_mid.render("ИГРАТЬ", True, WHITE)
    surf.blit(txt, (play_rect.centerx - txt.get_width()//2, play_rect.centery - txt.get_height()//2))
    
    if has_save:
        pygame.draw.rect(surf, (50, 70, 50), load_rect)
        pygame.draw.rect(surf, WHITE, load_rect, 3)
        txt = font_mid.render("ЗАГРУЗИТЬ", True, WHITE)
        surf.blit(txt, (load_rect.centerx - txt.get_width()//2, load_rect.centery - txt.get_height()//2))
    
    pygame.draw.rect(surf, (70, 50, 50), settings_rect)
    pygame.draw.rect(surf, WHITE, settings_rect, 3)
    txt = font_mid.render("НАСТРОЙКИ", True, WHITE)
    surf.blit(txt, (settings_rect.centerx - txt.get_width()//2, settings_rect.centery - txt.get_height()//2))
    
    hint = font_small.render("ESC - выход | В игре F5 - сохранить, автосейв каждые 15 сек", True, (150, 150, 150))
    surf.blit(hint, (WIDTH//2 - hint.get_width()//2, HEIGHT - 60))

def draw_settings(surf, diff_rects):
    surf.fill((20, 20, 30))
    title = font_big.render("НАСТРОЙКИ", True, STAR_COLOR)
    surf.blit(title, (WIDTH//2 - title.get_width()//2, 100))
    
    lbl = font_mid.render("Уровень сложности:", True, WHITE)
    surf.blit(lbl, (WIDTH//2 - lbl.get_width()//2, 220))
    
    for i, r in enumerate(diff_rects):
        active = (i == DIFFICULTY_INDEX)
        color = (100, 200, 100) if active else (50, 50, 70)
        pygame.draw.rect(surf, color, r)
        pygame.draw.rect(surf, WHITE, r, 3)
        txt = font_mid.render(DIFFICULTIES[i], True, WHITE)
        surf.blit(txt, (r.centerx - txt.get_width()//2, r.centery - txt.get_height()//2))
    
    hint = font_small.render("Нажми ESC чтобы вернуться в меню", True, (150, 150, 150))
    surf.blit(hint, (WIDTH//2 - hint.get_width()//2, HEIGHT - 60))

def main():
    load_settings()
    
    menu_state = "main"
    play_rect = pygame.Rect(WIDTH//2 - 150, 300, 300, 70)
    load_rect = pygame.Rect(WIDTH//2 - 150, 390, 300, 70)
    settings_rect = pygame.Rect(WIDTH//2 - 150, 480, 300, 70)
    
    diff_rects = [
        pygame.Rect(WIDTH//2 - 300, 280, 180, 60),
        pygame.Rect(WIDTH//2 - 90, 280, 180, 60),
        pygame.Rect(WIDTH//2 + 120, 280, 180, 60),
    ]
    
    while menu_state in ("main", "settings"):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if menu_state == "settings":
                        menu_state = "main"
                    else:
                        pygame.quit()
                        sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if menu_state == "main":
                    if play_rect.collidepoint(event.pos):
                        menu_state = "new_game"
                    elif load_rect.collidepoint(event.pos) and get_save_files():
                        menu_state = "load_game"
                    elif settings_rect.collidepoint(event.pos):
                        menu_state = "settings"
                elif menu_state == "settings":
                    for i, r in enumerate(diff_rects):
                        if r.collidepoint(event.pos):
                            global DIFFICULTY_INDEX
                            DIFFICULTY_INDEX = i
                            save_settings()
        
        if menu_state == "main":
            draw_menu(screen, play_rect, load_rect, settings_rect, bool(get_save_files()))
        else:
            draw_settings(screen, diff_rects)
        pygame.display.flip()
        clock.tick(FPS)

    save_data = None
    if menu_state == "load_game":
        save_data = load_latest_save()
    
    generate_city()
    
    if save_data and "world" in save_data:
        for y in range(MAP_H):
            for x in range(MAP_W):
                world[y][x] = save_data["world"][y][x]
        if "traffic_lights" in save_data:
            traffic_lights.clear()
            traffic_lights.extend(save_data["traffic_lights"])
        
        px, py = save_data["player"]["x"], save_data["player"]["y"]
        player = Player(px, py)
        player.from_dict(save_data["player"])
        
        cars = []
        for cd in save_data["cars"]:
            car = Car(cd["x"], cd["y"], is_traffic=cd["is_traffic"])
            car.angle = cd["angle"]
            car.color = tuple(cd["color"])
            cars.append(car)
        
        npcs = []
        for nd in save_data["npcs"]:
            npc = NPC(nd["x"], nd["y"])
            npc.color = tuple(nd["color"])
            npcs.append(npc)
        
        pickups = []
        for pd in save_data["pickups"]:
            pickups.append(Pickup(pd["x"], pd["y"], pd["type"]))
    else:
        px, py = find_free_spot()
        player = Player(px, py)
        
        cars = []
        for _ in range(20):
            cx, cy = find_free_spot()
            cars.append(Car(cx, cy, is_traffic=False))
            
        for _ in range(20):
            while True:
                tx = random.randint(0, MAP_W-1)
                ty = random.randint(0, MAP_H-1)
                if world[ty][tx] == 1:
                    cx, cy = tx*TILE+TILE//2, ty*TILE+TILE//2
                    if not car_collides_wall(Car(cx, cy)):
                        cars.append(Car(cx, cy, is_traffic=True))
                        break

        npcs = []
        for _ in range(40):
            cx, cy = find_free_spot()
            npcs.append(NPC(cx, cy))

        pickups = []
        for _ in range(15):
            cx, cy = find_free_spot()
            pickups.append(Pickup(cx, cy, random.choice(['health', 'pistol_ammo', 'grenade'])))

    cops = []
    military = []
    helis = []
    tanks = []
    bullets = []
    grenades = []
    
    running = True
    game_over = False
    
    rifle_spawned = False
    rpg_spawned = False
    
    spawn_timer = 0
    
    difficulty_mult = [0.5, 1.0, 1.5][DIFFICULTY_INDEX]
    save_notification_timer = 0
    
    auto_save_timer = 0
    save_slot = 1

    while running:
        dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                if event.key == pygame.K_F5:
                    save_game_rotating(player, cars, npcs, pickups, world, traffic_lights, save_slot)
                    save_slot = save_slot % 3 + 1
                    save_notification_timer = 120
                if event.key == pygame.K_e:
                    try_enter_car(player, cars)
                if event.key == pygame.K_h:
                    if player.medkits > 0 and player.health < player.max_health:
                        player.medkits -= 1
                        player.health = min(player.max_health, player.health + 50)
                if event.key == pygame.K_r:
                    player.reload()
                if event.key == pygame.K_t:
                    weapons = ['pistol']
                    if player.has_rifle: weapons.append('rifle')
                    weapons.append('grenade')
                    if player.rockets > 0: weapons.append('rpg')
                    idx = weapons.index(player.weapon)
                    player.weapon = weapons[(idx + 1) % len(weapons)]
                if event.key == pygame.K_g:
                    if player.weapon == 'grenade' and player.grenades > 0:
                        mx, my = pygame.mouse.get_pos()
                        wx = mx + camera.x
                        wy = my + camera.y
                        angle = math.atan2(wy - player.y, wx - player.x)
                        grenades.append(Grenade(player.x, player.y, angle))
                        player.grenades -= 1
                        player.wanted = min(5, player.wanted + 1)
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if player.cooldown <= 0 and not player.reloading:
                    mx, my = pygame.mouse.get_pos()
                    wx = mx + camera.x
                    wy = my + camera.y
                    angle = math.atan2(wy - player.y, wx - player.x)
                    if player.weapon == 'pistol' and player.pistol_mag > 0:
                        bullets.append(Bullet(player.x, player.y, angle))
                        player.cooldown = 10
                        player.pistol_mag -= 1
                        player.wanted = min(5, player.wanted + 1)
                    elif player.weapon == 'rifle' and player.rifle_mag > 0:
                        bullets.append(Bullet(player.x, player.y, angle, is_rifle=True))
                        player.cooldown = 5
                        player.rifle_mag -= 1
                        player.wanted = min(5, player.wanted + 1)
                    elif player.weapon == 'grenade' and player.grenades > 0:
                        grenades.append(Grenade(player.x, player.y, angle))
                        player.cooldown = 30
                        player.grenades -= 1
                        player.wanted = min(5, player.wanted + 1)
                    elif player.weapon == 'rpg' and player.rockets > 0:
                        bullets.append(Bullet(player.x, player.y, angle, is_rocket=True))
                        player.cooldown = 60
                        player.rockets -= 1
                        player.wanted = min(5, player.wanted + 1)

        if game_over:
            if pygame.key.get_pressed()[pygame.K_r]:
                return main()
            continue

        keys = pygame.key.get_pressed()
        if player.in_car:
            player.in_car.update(dt)
            player.x = player.in_car.x
            player.y = player.in_car.y
        else:
            player.move(keys, dt)
        
        if player.reloading:
            player.reload_timer -= 1
            if player.reload_timer <= 0:
                player.reloading = False

        auto_save_timer += 1
        if auto_save_timer >= 15 * FPS:
            auto_save_timer = 0
            save_game_rotating(player, cars, npcs, pickups, world, traffic_lights, save_slot)
            save_slot = save_slot % 3 + 1
            save_notification_timer = 120

        update_traffic_lights()

        spawn_timer += 1
        if spawn_timer > 120:
            spawn_timer = 0
            if len(npcs) < 60:
                cx, cy = find_free_spot()
                npcs.append(NPC(cx, cy))
            if len(cars) < 40:
                while True:
                    tx = random.randint(0, MAP_W-1)
                    ty = random.randint(0, MAP_H-1)
                    if world[ty][tx] == 1:
                        cx, cy = tx*TILE+TILE//2, ty*TILE+TILE//2
                        new_car = Car(cx, cy, is_traffic=True)
                        if not car_collides_wall(new_car):
                            cars.append(new_car)
                            break

        if player.wanted == 3 and not rifle_spawned:
            rifle_spawned = True
            for _ in range(3):
                cx, cy = find_free_spot()
                pickups.append(Pickup(cx, cy, 'rifle'))
                pickups.append(Pickup(cx + 30, cy, 'rifle_ammo'))
                pickups.append(Pickup(cx - 30, cy, 'rifle_ammo'))

        if player.wanted >= 4 and not rpg_spawned:
            rpg_spawned = True
            for _ in range(5):
                cx, cy = find_free_spot()
                pickups.append(Pickup(cx, cy, 'rpg'))

        for npc in npcs:
            npc.update(dt, player)
            
        for car in cars:
            if car is not player.in_car:
                car.update(dt)

        for cop in cops:
            cop.update(player, dt, bullets)

        for mil in military:
            mil.update(player, dt, bullets)

        for heli in helis[:]:
            heli.update(player, dt, bullets)
            if heli.health <= 0:
                helis.remove(heli)
                player.money += 500
                
        for tank in tanks[:]:
            tank.update(player, dt, bullets)
            if tank.health <= 0:
                tanks.remove(tank)
                player.money += 1000
                
        for g in grenades[:]:
            g.update()
            if g.exploded:
                grenades.remove(g)
                for cop in cops[:]:
                    if math.hypot(cop.x - g.x, cop.y - g.y) < 80:
                        cops.remove(cop)
                        player.money += 50
                for mil in military[:]:
                    if math.hypot(mil.x - g.x, mil.y - g.y) < 80:
                        military.remove(mil)
                        player.money += 100
                for heli in helis[:]:
                    if math.hypot(heli.x - g.x, heli.y - g.y) < 80:
                        heli.health -= 100
                for npc in npcs[:]:
                    if math.hypot(npc.x - g.x, npc.y - g.y) < 80:
                        npcs.remove(npc)
                if math.hypot(player.x - g.x, player.y - g.y) < 80:
                    player.health -= 50

        for b in bullets[:]:
            b.update()
            if b.life <= 0:
                bullets.remove(b)
                if b.is_shell:
                    if math.hypot(player.x - b.x, player.y - b.y) < 60:
                        player.health -= 30 * difficulty_mult
                continue
            
            if not b.is_enemy:
                for cop in cops[:]:
                    if math.hypot(cop.x - b.x, cop.y - b.y) < cop.radius + b.radius:
                        cop.health -= 50 if b.is_rocket else (40 if b.is_rifle else 25)
                        bullets.remove(b)
                        if cop.health <= 0:
                            cops.remove(cop)
                            player.money += 50
                        break
                for mil in military[:]:
                    if math.hypot(mil.x - b.x, mil.y - b.y) < mil.radius + b.radius:
                        mil.health -= 50 if b.is_rocket else (40 if b.is_rifle else 25)
                        bullets.remove(b)
                        if mil.health <= 0:
                            military.remove(mil)
                            player.money += 100
                        break
                for heli in helis[:]:
                    if math.hypot(heli.x - b.x, heli.y - b.y) < heli.radius + b.radius:
                        heli.health -= 100 if b.is_rocket else 25
                        bullets.remove(b)
                        break
                for tank in tanks[:]:
                    if math.hypot(tank.x - b.x, tank.y - b.y) < tank.radius + b.radius:
                        tank.health -= 150 if b.is_rocket else 10
                        bullets.remove(b)
                        break
                for npc in npcs[:]:
                    if math.hypot(npc.x - b.x, npc.y - b.y) < npc.radius + b.radius:
                        npcs.remove(npc)
                        bullets.remove(b)
                        player.money += 10
                        break
            else:
                if math.hypot(player.x - b.x, player.y - b.y) < player.radius + b.radius:
                    player.health -= 10 * difficulty_mult
                    bullets.remove(b)

        for p in pickups[:]:
            if not p.update():
                pickups.remove(p)
                cx, cy = find_free_spot()
                pickups.append(Pickup(cx, cy, random.choice(['health', 'pistol_ammo', 'grenade'])))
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
                    player.has_rifle = True
                    player.weapon = 'rifle'
                    player.rifle_mag = player.rifle_mag_size
                    player.rifle_reserve += 60
                elif p.type == 'rpg':
                    player.rockets = min(player.rockets + 3, player.rocket_mag_size)
                    player.weapon = 'rpg'
                pickups.remove(p)
                cx, cy = find_free_spot()
                pickups.append(Pickup(cx, cy, random.choice(['health', 'pistol_ammo', 'grenade'])))

        if player.cooldown > 0:
            player.cooldown -= 1
        if save_notification_timer > 0:
            save_notification_timer -= 1

        if player.wanted > 0 and len(cops) < player.wanted * 2:
            if random.random() < 0.01 * difficulty_mult:
                spawn_cops(cops, player, 1)
                
        if player.wanted >= 4 and len(military) < (player.wanted - 3) * 2:
            if random.random() < 0.01 * difficulty_mult:
                spawn_military(military, player, 1)
                
        if player.wanted >= 3 and len(helis) < player.wanted - 2:
            if random.random() < 0.01 * difficulty_mult:
                ang = random.uniform(0, math.tau)
                hx = player.x + math.cos(ang) * 600
                hy = player.y + math.sin(ang) * 600
                helis.append(Helicopter(hx, hy))
                
        if player.wanted >= 5 and len(tanks) < player.wanted // 2:
            if random.random() < 0.01 * difficulty_mult:
                ang = random.uniform(0, math.tau)
                tx = player.x + math.cos(ang) * 700
                ty = player.y + math.sin(ang) * 700
                nx, ny, hit = collides_wall(tx, ty, 25)
                if not hit:
                    tanks.append(Tank(tx, ty))

        if player.health <= 0:
            game_over = True

        camera.update(player.x, player.y)

        screen.fill(GRASS)
        draw_world(screen, camera)

        for p in pickups:
            p.draw(screen, camera)

        for car in cars:
            car.draw(screen, camera)

        for npc in npcs:
            npc.draw(screen, camera)

        if not player.in_car:
            player.draw(screen, camera)

        for cop in cops:
            cop.draw(screen, camera)

        for mil in military:
            mil.draw(screen, camera)

        for heli in helis:
            heli.draw(screen, camera)
            
        for tank in tanks:
            tank.draw(screen, camera)

        for b in bullets:
            b.draw(screen, camera)
            
        for g in grenades:
            g.draw(screen, camera)

        draw_hud(screen, player)
        
        if save_notification_timer > 0:
            alpha = min(255, save_notification_timer * 3)
            s = font_mid.render("ИГРА СОХРАНЕНА", True, (100, 255, 100))
            s.set_alpha(alpha)
            screen.blit(s, (WIDTH//2 - s.get_width()//2, 200))

        if game_over:
            overlay = pygame.Surface((WIDTH, HEIGHT))
            overlay.set_alpha(180)
            overlay.fill(BLACK)
            screen.blit(overlay, (0, 0))
            msg = font_big.render("WASTED", True, (220, 30, 30))
            screen.blit(msg, (WIDTH//2 - msg.get_width()//2, HEIGHT//2 - 60))
            sub = font_mid.render("Нажми R чтобы начать заново", True, WHITE)
            screen.blit(sub, (WIDTH//2 - sub.get_width()//2, HEIGHT//2 + 30))

        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
