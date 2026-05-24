"""
PRISON BREAK - Game sinh tồn 2D (Menu + Đồ họa nâng cao + ÂM THANH)
==========================================================
- Người chơi: BFS tự động né lính
- Lính canh: DFS / BFS / A* (tốc độ tăng dần, không súng)
- Menu: Bắt đầu, Hướng dẫn, Cài đặt, Thoát
- Phím: WASD di chuyển, SPACE tự động, P hiện đường, R chơi lại,
  N màn tiếp,
  M menu, ESC thoát
- Âm thanh: bước chân, cảnh báo, thoát, bị bắt (tự tạo không cần file)
Yêu cầu: pip install pygame
"""

import pygame
import sys
import math
import random
from collections import deque
from heapq import heappush, heappop
import struct
import io
import wave

# ─── CẤU HÌNH ───────────────────────────────────────────────────────────────
TILE = 32
FPS = 60
SIDEBAR_W = 240
HUD_H = 56

COLORS = {
    "bg": (2, 4, 12),
    "wall_base": (15, 25, 50),
    "wall_top": (30, 50, 90),
    "wall_line": (10, 18, 40),
    "floor_dark": (6, 10, 22),
    "floor_light": (10, 16, 34),
    "grid_line": (14, 24, 44),
    "exit_bg": (4, 20, 8),
    "exit_arrow": (60, 255, 100),
    "hud_bg": (4, 8, 20),
    "hud_border": (16, 32, 64),
    "sidebar_bg": (3, 6, 16),
    "sidebar_brd": (14, 30, 55),
    "text_main": (160, 220, 255),
    "text_dim": (60, 100, 150),
    "text_warn": (255, 90, 40),
    "text_good": (70, 230, 100),
    "text_info": (80, 180, 255),
    "player": (30, 150, 60),
    "player_glow": (0, 200, 100),
    "guard": (170, 25, 0),
    "guard_alert": (255, 60, 20),
    "path_player": (255, 210, 60),
    "path_guard": (0, 180, 90),
    "overlay_dead": (80, 0, 0),
    "overlay_win": (0, 70, 20),
    "menu_bg": (2, 4, 12),
    "btn_normal": (12, 22, 48),
    "btn_hover": (18, 44, 90),
    "btn_border": (20, 50, 110),
}

# ─── TẠO ÂM THANH WAV CHUẨN (KHÔNG CẦN FILE) ─────────────────────────────
def make_wav_buffer(samples_16bit_mono, sample_rate=44100):
    """Nhận danh sách mẫu 16-bit mono, trả về BytesIO chứa file WAV."""
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wf:
        wf.setnchannels(1)           # mono
        wf.setsampwidth(2)           # 16-bit = 2 bytes
        wf.setframerate(sample_rate)
        wf.writeframes(struct.pack('<' + 'h' * len(samples_16bit_mono), *samples_16bit_mono))
    buf.seek(0)
    return buf

def create_sine_wave(frequency, duration, volume=0.3, sample_rate=44100):
    """Tạo âm sin, trả về pygame.mixer.Sound."""
    num_samples = int(sample_rate * duration)
    samples = []
    for i in range(num_samples):
        t = float(i) / sample_rate
        sample = int(volume * 32767 * math.sin(2 * math.pi * frequency * t))
        samples.append(sample)
    return pygame.mixer.Sound(make_wav_buffer(samples, sample_rate))

def create_step_sound():
    """Âm thanh bước chân: tick ngắn 800Hz."""
    return create_sine_wave(800, 0.05, 0.15)

def create_alert_sound():
    """Âm thanh cảnh báo: bíp cao 1200Hz."""
    return create_sine_wave(1200, 0.15, 0.4)

def create_escape_sound():
    """Âm thanh thoát: tần số tăng dần từ 400Hz lên 1200Hz."""
    duration = 0.3
    sample_rate = 44100
    num_samples = int(sample_rate * duration)
    samples = []
    for i in range(num_samples):
        t = float(i) / sample_rate
        freq = 400 + 800 * (i / num_samples)
        sample = int(0.4 * 32767 * math.sin(2 * math.pi * freq * t))
        samples.append(sample)
    return pygame.mixer.Sound(make_wav_buffer(samples, sample_rate))

def create_caught_sound():
    """Âm thanh bị bắt: tần số giảm dần, âm lượng giảm dần."""
    duration = 0.5
    sample_rate = 44100
    num_samples = int(sample_rate * duration)
    samples = []
    for i in range(num_samples):
        t = float(i) / sample_rate
        freq = 600 - 400 * (i / num_samples)
        vol = 0.5 * (1 - i / num_samples)
        sample = int(vol * 32767 * math.sin(2 * math.pi * freq * t))
        samples.append(sample)
    return pygame.mixer.Sound(make_wav_buffer(samples, sample_rate))

# ─── DỮ LIỆU 5 MÀN CHƠI ────────────────────────────────────────────────────
LEVELS = [
    {"name": "CÁNH ĐƠN ĐỘC", "cols": 18, "rows": 14,
     "map": [[1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
             [1,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,1],
             [1,0,1,1,0,0,1,0,1,1,1,0,1,1,0,1,0,1],
             [1,0,1,0,0,0,0,0,0,0,1,0,0,1,0,1,0,1],
             [1,0,1,0,1,1,1,1,1,0,1,0,0,0,0,1,0,1],
             [1,0,0,0,1,0,0,0,0,0,0,0,1,0,0,0,0,1],
             [1,0,1,0,1,0,1,1,1,0,1,0,1,1,1,1,0,1],
             [1,0,1,0,0,0,0,0,0,0,1,0,0,0,0,0,0,1],
             [1,0,1,1,1,1,1,0,1,0,1,1,1,1,0,1,0,1],
             [1,0,0,0,0,0,0,0,1,0,0,0,0,0,0,1,0,1],
             [1,0,1,1,1,0,1,0,1,1,1,1,1,0,1,1,0,1],
             [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
             [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,2,1],
             [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1]],
     "player": (1, 1),
     "guards": [
         {"pos": (8, 5), "patrol": [(8,5),(12,5),(12,9),(8,9)], "speed": 0.9},
         {"pos": (3, 9), "patrol": [(3,9),(3,11),(6,11),(6,9)], "speed": 0.7},
         {"pos": (14,3), "patrol": [(14,3),(16,3),(16,5),(14,5)], "speed": 0.8},
         {"pos": (5,11), "patrol": [(5,11),(7,11),(7,12),(5,12)], "speed": 0.7}]
     },
    {"name": "KHU XÀ LIM B", "cols": 20, "rows": 16,
     "map": [[1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
             [1,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
             [1,0,1,1,0,1,0,1,1,1,1,0,1,1,1,0,1,1,0,1],
             [1,0,1,0,0,0,0,0,0,0,1,0,0,0,1,0,0,1,0,1],
             [1,0,1,0,1,1,1,1,1,0,1,1,0,0,1,1,0,1,0,1],
             [1,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
             [1,0,1,1,1,0,1,1,1,0,1,0,1,1,1,1,1,0,1,1],
             [1,0,0,0,0,0,1,0,0,0,1,0,0,0,0,0,1,0,0,1],
             [1,1,1,0,1,0,1,0,1,1,1,1,0,1,0,0,1,0,1,1],
             [1,0,0,0,1,0,0,0,0,0,0,0,0,1,0,0,0,0,0,1],
             [1,0,1,1,1,1,1,0,1,1,1,0,1,1,1,1,1,1,0,1],
             [1,0,0,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,1],
             [1,1,0,1,1,1,1,0,1,0,1,0,1,1,1,0,1,1,0,1],
             [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
             [1,0,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,2,1],
             [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1]],
     "player": (1, 1),
     "guards": [
         {"pos": (9, 3),  "patrol": [(9,3),(15,3),(15,7),(9,7)],   "speed": 1.4},
         {"pos": (3, 7),  "patrol": [(3,7),(3,11),(7,11),(7,7)],   "speed": 1.3},
         {"pos": (12,11), "patrol": [(12,11),(17,11),(17,13),(12,13)], "speed": 1.5},
         {"pos": (6, 5),  "patrol": [(6,5),(7,5),(7,6),(6,6)],     "speed": 1.2},
         {"pos": (17,9),  "patrol": [(17,9),(18,9),(18,12),(17,12)], "speed": 1.4}]
     },
    {"name": "AN NINH NGHIÊM NGẶT", "cols": 22, "rows": 17,
     "map": [[1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
             [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
             [1,0,1,1,1,1,0,1,1,1,1,1,0,1,1,1,1,0,1,1,0,1],
             [1,0,1,0,0,1,0,1,0,0,0,1,0,1,0,0,1,0,0,1,0,1],
             [1,0,1,0,1,1,0,0,0,1,0,0,0,0,0,1,1,1,0,1,0,1],
             [1,0,0,0,1,0,0,1,0,1,0,1,0,1,0,1,0,0,0,0,0,1],
             [1,0,1,1,1,0,1,1,1,0,0,1,0,1,1,1,0,1,1,1,0,1],
             [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
             [1,1,1,0,1,1,1,0,1,1,0,1,1,0,1,1,1,0,1,1,1,1],
             [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
             [1,0,1,1,1,0,1,1,1,0,1,1,1,0,1,1,1,0,1,1,0,1],
             [1,0,1,0,0,0,0,0,1,0,0,0,1,0,0,0,0,0,0,1,0,1],
             [1,0,1,0,1,1,1,0,1,1,0,0,1,1,0,1,1,1,0,1,0,1],
             [1,0,0,0,1,0,0,0,0,0,0,0,0,0,0,1,0,0,0,0,0,1],
             [1,0,1,1,1,0,1,1,1,1,0,1,1,1,0,1,0,1,1,1,0,1],
             [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,2,1],
             [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1]],
     "player": (1, 1),
     "guards": [
         {"pos": (10,3),  "patrol": [(10,3),(16,3),(16,6),(10,6)],   "speed": 1.9},
         {"pos": (3, 8),  "patrol": [(3,8),(3,13),(8,13),(8,8)],     "speed": 1.7},
         {"pos": (14,10), "patrol": [(14,10),(19,10),(19,14),(14,14)],"speed": 2.0},
         {"pos": (6, 5),  "patrol": [(6,5),(6,7),(10,7),(10,5)],     "speed": 1.6},
         {"pos": (18,3),  "patrol": [(18,3),(20,3),(20,7),(18,7)],   "speed": 1.8},
         {"pos": (16,12), "patrol": [(16,12),(17,12),(17,14),(16,14)], "speed": 1.9}]
     },
    {"name": "HÀNH LANG CHẾT CHÓC", "cols": 24, "rows": 15,
     "map": [[1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
             [1,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,0,0,0,1],
             [1,0,1,0,0,0,1,1,1,1,1,1,1,1,1,1,1,1,0,0,0,1,0,1],
             [1,0,1,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,0,1,0,1],
             [1,0,0,0,1,0,1,1,1,0,1,1,1,0,1,1,1,0,1,0,0,0,0,1],
             [1,0,1,0,1,0,1,0,0,0,0,0,1,0,0,0,1,0,1,0,1,0,1,1],
             [1,0,1,0,0,0,1,0,1,1,1,0,1,0,1,0,1,0,0,0,1,0,0,1],
             [1,0,1,1,1,0,1,0,1,0,0,0,0,0,1,0,1,0,1,0,1,1,0,1],
             [1,0,0,0,0,0,0,0,1,0,1,1,1,0,1,0,1,0,1,0,0,0,0,1],
             [1,0,1,1,1,0,1,0,1,0,0,0,1,0,0,0,1,0,1,0,1,1,0,1],
             [1,0,0,0,0,0,1,0,1,1,1,0,1,1,1,1,1,0,0,0,1,0,0,1],
             [1,0,1,1,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
             [1,0,1,0,0,0,1,0,1,1,1,1,1,1,1,1,1,0,1,0,1,1,0,1],
             [1,0,0,0,1,0,0,0,1,0,0,0,0,0,0,0,0,0,1,0,0,0,2,1],
             [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1]],
     "player": (1, 1),
     "guards": [
         {"pos": (5, 2),  "patrol": [(5,2),(12,2),(12,7),(5,7)],   "speed": 2.2},
         {"pos": (18,4),  "patrol": [(18,4),(22,4),(22,12),(18,12)], "speed": 2.3},
         {"pos": (12,8),  "patrol": [(12,8),(17,8),(17,11),(12,11)], "speed": 2.5},
         {"pos": (2,10),  "patrol": [(2,10),(4,10),(4,12),(2,12)],  "speed": 2.0},
         {"pos": (9,3),   "patrol": [(9,3),(9,4),(10,4),(10,3)],    "speed": 2.1}]
     },
    {"name": "ĐƯỜNG CÙNG TỐC ĐỘ", "cols": 20, "rows": 18,
     "map": [[1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
             [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
             [1,0,1,1,1,0,1,1,1,1,1,1,1,1,0,1,1,1,0,1],
             [1,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,0,1],
             [1,0,1,0,1,1,1,0,1,1,1,1,1,0,1,1,0,1,0,1],
             [1,0,0,0,1,0,0,0,0,0,0,0,0,0,1,0,0,0,0,1],
             [1,0,1,1,1,0,1,1,1,0,1,1,1,0,1,1,1,1,0,1],
             [1,0,0,0,0,0,1,0,0,0,0,0,1,0,0,0,0,0,0,1],
             [1,0,1,0,1,0,1,0,1,1,1,0,1,0,1,0,1,0,1,1],
             [1,0,1,0,1,0,0,0,0,0,0,0,0,0,1,0,1,0,0,1],
             [1,0,1,1,1,1,1,0,1,1,1,1,1,0,1,1,1,1,0,1],
             [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
             [1,0,1,1,0,1,1,1,0,1,1,0,1,1,1,0,1,1,0,1],
             [1,0,0,1,0,0,0,1,0,0,1,0,1,0,0,0,1,0,0,1],
             [1,0,0,1,0,1,0,1,1,0,1,1,1,0,1,0,1,0,0,1],
             [1,0,0,0,0,1,0,0,0,0,0,0,0,0,1,0,0,0,0,1],
             [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,2,1],
             [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1]],
     "player": (1, 1),
     "guards": [
         {"pos": (5, 3),  "patrol": [(5,3),(9,3),(9,7),(5,7)],   "speed": 2.6},
         {"pos": (15,5),  "patrol": [(15,5),(18,5),(18,10),(15,10)], "speed": 2.5},
         {"pos": (10,10), "patrol": [(10,10),(14,10),(14,14),(10,14)], "speed": 2.8},
         {"pos": (3, 12), "patrol": [(3,12),(7,12),(7,15),(3,15)],   "speed": 2.4},
         {"pos": (7,2),   "patrol": [(7,2),(7,3),(8,3),(8,2)],     "speed": 2.7},
         {"pos": (18,8),  "patrol": [(18,8),(18,11),(19,11),(19,8)], "speed": 2.6},
         {"pos": (12,5),  "patrol": [(12,5),(13,5),(13,8),(12,8)],   "speed": 2.9},
         {"pos": (2,6),   "patrol": [(2,6),(2,8),(4,8),(4,6)],     "speed": 2.5}]
     }
]

# ─── THUẬT TOÁN ─────────────────────────────────────────────────────────────
def is_walkable(grid, rows, cols, x, y):
    return 0 <= x < cols and 0 <= y < rows and grid[y][x] != 1

def neighbors(grid, rows, cols, x, y):
    res = []
    for dx, dy in [(0,-1),(0,1),(-1,0),(1,0)]:
        nx, ny = x+dx, y+dy
        if is_walkable(grid, rows, cols, nx, ny):
            res.append((nx, ny))
    return res

def dfs_path(grid, rows, cols, sx, sy, ex, ey):
    stack = [(sx, sy, [(sx, sy)])]
    visited = set()
    nodes = 0
    while stack:
        cx, cy, path = stack.pop()
        if (cx, cy) in visited: continue
        visited.add((cx, cy)); nodes += 1
        if cx == ex and cy == ey: return path, nodes
        for nxt in neighbors(grid, rows, cols, cx, cy):
            if nxt not in visited:
                stack.append((*nxt, path + [nxt]))
    return [], nodes

def bfs_path(grid, rows, cols, sx, sy, ex, ey):
    q = deque([(sx, sy, [(sx, sy)])])
    visited = {(sx, sy)}
    nodes = 0
    while q:
        cx, cy, path = q.popleft(); nodes += 1
        if cx == ex and cy == ey: return path, nodes
        for nxt in neighbors(grid, rows, cols, cx, cy):
            if nxt not in visited:
                visited.add(nxt)
                q.append((*nxt, path + [nxt]))
    return [], nodes

def astar_path(grid, rows, cols, sx, sy, ex, ey):
    def h(x,y): return abs(x-ex)+abs(y-ey)
    heap = [(h(sx,sy), 0, sx, sy, [(sx,sy)])]
    cost = {(sx,sy):0}
    nodes = 0
    while heap:
        f, g, cx, cy, path = heappop(heap); nodes += 1
        if cx == ex and cy == ey: return path, nodes
        if g > cost.get((cx,cy), 999): continue
        for nx, ny in neighbors(grid, rows, cols, cx, cy):
            ng = g + 1
            if ng < cost.get((nx,ny), 999):
                cost[(nx,ny)] = ng
                heappush(heap, (ng + h(nx,ny), ng, nx, ny, path + [(nx,ny)]))
    return [], nodes

# ─── PARTICLE ──────────────────────────────────────────────────────────────
class Particle:
    def __init__(self, x, y, vx, vy, life, color, size=2):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.life, self.max_life = life, life
        self.color, self.size = color, size
    def update(self, dt):
        self.x += self.vx*dt; self.y += self.vy*dt
        self.life -= dt; return self.life > 0
    def draw(self, surf, ox=0, oy=0):
        a = int(255 * (self.life/self.max_life))
        s = pygame.Surface((self.size*2, self.size*2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*self.color, a), (self.size, self.size), self.size)
        surf.blit(s, (int(self.x-self.size+ox), int(self.y-self.size+oy)))

class ParticleSystem:
    def __init__(self): self.particles = []
    def emit(self, x, y, count, color, life=(0.2,0.6), speed=50, size=2):
        for _ in range(count):
            a = random.uniform(0, math.pi*2); sp = random.uniform(speed*0.5, speed)
            self.particles.append(Particle(x,y, math.cos(a)*sp, math.sin(a)*sp,
                                          random.uniform(*life), color, size))
    def update(self, dt):
        self.particles = [p for p in self.particles if p.update(dt)]
    def draw(self, surf, ox=0, oy=0):
        for p in self.particles: p.draw(surf, ox, oy)

# ─── BACKGROUND ────────────────────────────────────────────────────────────
class Background:
    def __init__(self, w, h):
        self.w, self.h = w, h; self.tick = 0
        self.grid1 = self._make_grid(40, (10,18,35))
        self.grid2 = self._make_grid(80, (14,24,44))
        self.dots = [{'x':random.randint(0,w),'y':random.randint(0,h),
                      'speed':random.uniform(10,30),'size':random.randint(2,4),
                      'phase':random.uniform(0,math.pi*2)} for _ in range(30)]
    def _make_grid(self, step, col):
        surf = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        for x in range(0, self.w, step):
            pygame.draw.line(surf, (*col,20), (x,0),(x,self.h))
        for y in range(0, self.h, step):
            pygame.draw.line(surf, (*col,20), (0,y),(self.w,y))
        return surf
    def update(self, dt): self.tick += dt*10
    def draw(self, screen):
        screen.fill((2,4,12))
        o1 = int(self.tick*5)%40; o2 = int(self.tick*10)%80
        screen.blit(self.grid1, (o1,o1)); screen.blit(self.grid2, (o2,o2))
        for d in self.dots:
            x = (d['x'] + math.sin(self.tick*0.5+d['phase'])*20) % self.w
            y = (d['y'] + math.cos(self.tick*0.3+d['phase'])*20) % self.h
            a = int(30+20*math.sin(self.tick+d['phase']))
            s = pygame.Surface((d['size']*4, d['size']*4), pygame.SRCALPHA)
            pygame.draw.circle(s, (100,180,255,a), (d['size']*2,d['size']*2), d['size'])
            screen.blit(s, (int(x-d['size']*2), int(y-d['size']*2)))

# ─── GUARD ────────────────────────────────────────────────────────────────
class Guard:
    VISION_RADIUS = 4.5
    def __init__(self, d):
        self.fx, self.fy = float(d["pos"][0]), float(d["pos"][1])
        self.patrol, self.idx = d["patrol"], 0
        self.speed = d["speed"]
        self.path, self.step = [], 0
        self.alerted, self.pulse, self.nodes = False, 0.0, 0
    def set_path(self, grid, rows, cols, algo, tx, ty):
        sx, sy = round(self.fx), round(self.fy)
        if algo == 'dfs': p,n = dfs_path(grid, rows, cols, sx, sy, tx, ty)
        elif algo == 'bfs': p,n = bfs_path(grid, rows, cols, sx, sy, tx, ty)
        else: p,n = astar_path(grid, rows, cols, sx, sy, tx, ty)
        self.path, self.nodes, self.step = p, n, 0
    def update(self, dt, grid, rows, cols, algo, px, py):
        dist = math.hypot(self.fx - px, self.fy - py)
        was = self.alerted
        self.alerted = dist < self.VISION_RADIUS
        self.pulse = self.pulse + dt*4 if self.alerted else self.pulse*0.9
        if self.alerted != was:
            tgt = (px, py) if self.alerted else self.patrol[(self.idx+1)%len(self.patrol)]
            self.set_path(grid, rows, cols, algo, *tgt)
        move = self.speed * (2.4 if self.alerted else 1.0) * dt
        if self.path and self.step < len(self.path)-1:
            tx, ty = self.path[self.step+1]
            dx, dy = tx - self.fx, ty - self.fy
            d = math.hypot(dx, dy)
            if d < move*0.5 + 0.01:
                self.fx, self.fy = float(tx), float(ty); self.step += 1
            else:
                self.fx += (dx/d)*move*0.6; self.fy += (dy/d)*move*0.6
        else:
            if not self.alerted:
                self.idx = (self.idx+1)%len(self.patrol)
                self.set_path(grid, rows, cols, algo, *self.patrol[self.idx])
            else:
                self.set_path(grid, rows, cols, algo, px, py)
        return self.alerted != was
    def touches(self, px, py): return math.hypot(self.fx-px, self.fy-py) < 0.8

# ─── CLASS GAME ────────────────────────────────────────────────────────────
class PrisonBreak:
    def __init__(self):
        pygame.init()
        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
        pygame.display.set_caption("VƯỢT NGỤC - Siêu Đồ Họa + Âm Thanh")
        self.clock = pygame.time.Clock()
        self.guard_algo = 'astar'
        self.algo_names = {'dfs':'DFS','bfs':'BFS','astar':'A*'}

        # Fonts
        self.font_big = pygame.font.SysFont("consolas",22,True)
        self.font_med = pygame.font.SysFont("consolas",15,True)
        self.font_small = pygame.font.SysFont("consolas",12)
        self.font_title = pygame.font.SysFont("consolas",30,True)
        self.font_logo = pygame.font.SysFont("consolas",48,True)

        # State
        self.state = 'menu'; self.level_idx = 0; self.total_score = 0
        self.win_w, self.win_h = 800, 600
        self.screen = pygame.display.set_mode((self.win_w, self.win_h))
        self.bg = Background(self.win_w, self.win_h)
        self.ps = ParticleSystem()
        self.log = []; self.flash = 0.0; self.tick = 0
        self.auto_player = True; self.show_paths = False
        self.player_path = []; self.player_nodes = 0; self.move_timer = 0.0

        # ========== ÂM THANH ==========
        try:
            self.sfx_step = create_step_sound()
            self.sfx_alert = create_alert_sound()
            self.sfx_escape = create_escape_sound()
            self.sfx_caught = create_caught_sound()
            self.sound_enabled = True
        except Exception as e:
            print("Không thể tạo âm thanh:", e)
            self.sfx_step = None
            self.sfx_alert = None
            self.sfx_escape = None
            self.sfx_caught = None
            self.sound_enabled = False

    def play_sound(self, sound):
        if self.sound_enabled and sound is not None:
            sound.play()

    # Các phương thức còn lại giữ nguyên như bản trước, chỉ thêm play_sound tại try_move và update
    def load_level(self, idx):
        lv = LEVELS[idx]; self.level_idx = idx
        self.map = [r[:] for r in lv["map"]]
        self.rows, self.cols = lv["rows"], lv["cols"]
        self.px, self.py = lv["player"]
        self.hp, self.score, self.steps = 100.0, 0, 0
        self.alive, self.escaped = True, False
        self.state = "playing"; self.flash = 0.0; self.tick = 0
        self.auto_player = True; self.show_paths = False
        self.player_path = []; self.player_nodes = 0; self.move_timer = 0.0
        self.ps = ParticleSystem()
        self.guards = [Guard(g) for g in lv["guards"]]
        gw, gh = self.cols*TILE, self.rows*TILE
        self.win_w, self.win_h = gw+SIDEBAR_W, gh+HUD_H
        self.screen = pygame.display.set_mode((self.win_w, self.win_h))
        self.game_surf = pygame.Surface((gw, gh))
        self.bg = Background(self.win_w, self.win_h)
        self._build_assets()
        self.full_recalc()
        self.add_log(f"Màn {idx+1}: {lv['name']}","good")
        self.add_log(f"Lính canh dùng: {self.algo_names[self.guard_algo]}","info")

    def _build_assets(self):
        T = TILE
        self.floor = pygame.Surface((T,T))
        self.floor.fill((8,14,28)); pygame.draw.rect(self.floor,(14,22,44),(0,0,T,T),1)
        pygame.draw.line(self.floor,(10,18,36),(T//2,0),(T//2,T))
        pygame.draw.line(self.floor,(10,18,36),(0,T//2),(T,T//2))
        shade = pygame.Surface((T,T),pygame.SRCALPHA)
        for i in range(4): shade.fill((0,0,0,10),(i,i,2,2))
        self.floor.blit(shade,(0,0))
        self.wall = pygame.Surface((T,T))
        self.wall.fill((12,20,45))
        for i in range(0,T,4): pygame.draw.line(self.wall,(8,14,30),(i,0),(i,T))
        for j in range(0,T,4): pygame.draw.line(self.wall,(8,14,30),(0,j),(T,j))
        hl = pygame.Surface((T,4),pygame.SRCALPHA); hl.fill((60,100,180,50)); self.wall.blit(hl,(0,0))
        shadow = pygame.Surface((T,4),pygame.SRCALPHA); shadow.fill((0,0,0,60)); self.wall.blit(shadow,(0,T-4))

    def find_exit(self):
        for y in range(self.rows):
            for x in range(self.cols):
                if self.map[y][x] == 2: return x,y
        return None

    def safe_grid(self):
        g = [r[:] for r in self.map]
        for gd in self.guards:
            for dx,dy in [(-1,-1),(-1,0),(-1,1),(0,-1),(0,0),(0,1),(1,-1),(1,0),(1,1)]:
                nx,ny = round(gd.fx)+dx, round(gd.fy)+dy
                if 0<=nx<self.cols and 0<=ny<self.rows: g[ny][nx] = 1
        return g

    def recalc_player_path(self):
        ex = self.find_exit()
        if not ex: self.player_path, self.player_nodes = [], 0; return
        safe = self.safe_grid()
        p,n = bfs_path(safe, self.rows, self.cols, self.px, self.py, *ex)
        if not p: p,n = bfs_path(self.map, self.rows, self.cols, self.px, self.py, *ex)
        self.player_path = p[1:] if len(p)>1 else []
        self.player_nodes = n

    def full_recalc(self):
        for g in self.guards:
            tgt = (self.px, self.py) if g.alerted else g.patrol[(g.idx+1)%len(g.patrol)]
            g.set_path(self.map, self.rows, self.cols, self.guard_algo, *tgt)
        self.recalc_player_path()

    def add_log(self, msg, kind=""):
        self.log.insert(0, (msg, kind))
        if len(self.log) > 18: self.log.pop()

    def is_tile_safe(self, nx, ny):
        return all(math.hypot(g.fx-(nx+0.5), g.fy-(ny+0.5)) >= 0.9 for g in self.guards)

    def try_move(self, dx, dy, force=False):
        if not self.alive or self.escaped: return
        nx, ny = self.px+dx, self.py+dy
        if not is_walkable(self.map, self.rows, self.cols, nx, ny): return
        if not force and not self.is_tile_safe(nx, ny): return
        self.px, self.py = nx, ny; self.steps += 1; self.score += 10
        self.ps.emit((nx+0.5)*TILE, (ny+0.5)*TILE, 4, (200,200,255), (0.1,0.3), 40, 3)
        self.full_recalc()
        self.play_sound(self.sfx_step)
        if self.map[ny][nx] == 2:
            self.escaped = True; bonus = 1000 + int(self.hp)*5
            self.score += bonus; self.total_score += self.score
            self.play_sound(self.sfx_escape)
            if self.level_idx < len(LEVELS)-1:
                self.state = "levelup"; self.add_log(f"Đã thoát! +{bonus}","good")
            else: self.state = "win"; self.add_log("HOÀN THÀNH TẤT CẢ!","good")

    def auto_step(self):
        if self.auto_player and self.player_path:
            dx, dy = self.player_path[0][0]-self.px, self.player_path[0][1]-self.py
            self.try_move(dx, dy, False)

    def update(self, dt):
        if self.state != "playing": return
        self.tick += 1; self.flash = max(0, self.flash-dt)
        self.ps.update(dt)
        for g in self.guards:
            changed = g.update(dt, self.map, self.rows, self.cols, self.guard_algo, self.px, self.py)
            if changed:
                if g.alerted:
                    self.add_log("Lính canh phát hiện bạn!", "warn")
                    self.play_sound(self.sfx_alert)
                else:
                    self.add_log("Lính canh mất dấu.", "info")
            if g.touches(self.px, self.py):
                self.hp = max(0, self.hp - 60*dt); self.flash = 0.15
                if self.hp <= 0:
                    self.hp = 0; self.alive = False; self.state = "dead"
                    self.play_sound(self.sfx_caught)
                    self.add_log("Bị bắt! Chơi lại đi.","warn")
        self.move_timer += dt
        if self.auto_player and self.move_timer >= 0.22:
            self.move_timer = 0.0; self.auto_step()
            if not self.player_path: self.recalc_player_path()
        if self.tick % 20 == 0: self.recalc_player_path()

    # ─── DRAWING ─────────────────────────────────────────────────────────
    def draw_tile(self, surf, x, y):
        px, py = x*TILE, y*TILE
        if self.map[y][x] == 1: surf.blit(self.wall, (px, py))
        elif self.map[y][x] == 2:
            pulse = (math.sin(self.tick*0.15)+1)/2
            r = pygame.Rect(px+2,py+2,TILE-4,TILE-4)
            pygame.draw.rect(surf, COLORS["exit_bg"], r)
            for i in range(3):
                off = int((pulse*8 + i*3)%8); col = (*COLORS["exit_arrow"], int(100+80*pulse))
                s = pygame.Surface((TILE,TILE),pygame.SRCALPHA)
                pygame.draw.polygon(s, col, [(TILE//2, off+2),(TILE//2-5, off+10),(TILE//2+5, off+10)])
                surf.blit(s, (px,py))
            pygame.draw.rect(surf, (40,200,80,100), r, 1)
        else: surf.blit(self.floor, (px, py))

    def draw_guard(self, surf, g):
        T = TILE; gx, gy = int(g.fx*T+T//2), int(g.fy*T+T//2); r = int(T*0.35)
        shadow = pygame.Surface((r*2,r),pygame.SRCALPHA)
        pygame.draw.ellipse(shadow,(0,0,0,80),(0,0,r*2,r))
        surf.blit(shadow,(gx-r, gy+r//2))
        body = COLORS["guard_alert"] if g.alerted else COLORS["guard"]
        pygame.draw.circle(surf, body, (gx,gy), r)
        pygame.draw.circle(surf, (0,0,0,40), (gx,gy), r, 2)
        pygame.draw.ellipse(surf, (80,10,0), (gx-int(r*0.8), gy-int(r*1.2), int(r*1.6), int(r*0.9)))
        vcol = (255,180,0) if g.alerted else (100,200,255)
        pygame.draw.ellipse(surf, vcol, (gx-int(r*0.5), gy-int(r*0.3), int(r*1.0), int(r*0.6)))

    def draw_player(self, surf):
        T = TILE
        cx = int(self.px * T + T // 2)
        cy = int(self.py * T + T // 2)
        shadow = pygame.Surface((T, T//2), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 80), (T//2 - 8, 0, 16, 6))
        surf.blit(shadow, (cx - T//2, cy + T//2 - 6))
        glow = pygame.Surface((T, T), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*COLORS["player_glow"], 40), (T//2, T//2), int(T * 0.35) + 5)
        surf.blit(glow, (cx - T//2, cy - T//2))
        base_y = cy + T//2 - 4
        body_color = (255, 140, 0)
        skin_color = (255, 200, 150)
        leg_top = base_y - 7
        pygame.draw.line(surf, (30, 30, 30), (cx - 5, base_y), (cx - 5, leg_top), 3)
        pygame.draw.line(surf, (30, 30, 30), (cx + 5, base_y), (cx + 5, leg_top), 3)
        body_rect = pygame.Rect(cx - 6, leg_top - 10, 12, 10)
        pygame.draw.rect(surf, body_color, body_rect, border_radius=3)
        tag_rect = pygame.Rect(cx - 4, leg_top - 9, 8, 5)
        pygame.draw.rect(surf, (255, 255, 255), tag_rect, border_radius=1)
        pygame.draw.line(surf, (0, 0, 0), (cx - 1, leg_top - 8), (cx - 1, leg_top - 5), 1)
        pygame.draw.line(surf, (0, 0, 0), (cx + 1, leg_top - 8), (cx + 1, leg_top - 5), 1)
        arm_y = leg_top - 8
        pygame.draw.line(surf, body_color, (cx - 7, arm_y), (cx - 11, arm_y + 4), 3)
        pygame.draw.circle(surf, skin_color, (cx - 11, arm_y + 4), 2)
        pygame.draw.line(surf, body_color, (cx + 7, arm_y), (cx + 11, arm_y + 4), 3)
        pygame.draw.circle(surf, skin_color, (cx + 11, arm_y + 4), 2)
        head_y = leg_top - 16
        head_r = 6
        pygame.draw.circle(surf, skin_color, (cx, head_y), head_r)
        hair_rect = pygame.Rect(cx - head_r, head_y - head_r, head_r * 2, head_r + 1)
        pygame.draw.ellipse(surf, (20, 20, 20), hair_rect)
        eye_y = head_y - 1
        pygame.draw.circle(surf, (0, 0, 0), (cx - 2, eye_y), 1)
        pygame.draw.circle(surf, (0, 0, 0), (cx + 2, eye_y), 1)

    def draw_game(self):
        gs = self.game_surf; gs.fill(COLORS["bg"])
        for y in range(self.rows):
            for x in range(self.cols): self.draw_tile(gs, x, y)
        for g in self.guards:
            cx, cy = int(g.fx*TILE+TILE//2), int(g.fy*TILE+TILE//2)
            rad = int(Guard.VISION_RADIUS*TILE)
            aura = pygame.Surface((rad*2, rad*2), pygame.SRCALPHA)
            col = (255,80,0,15) if g.alerted else (60,100,200,8)
            pygame.draw.circle(aura, col, (rad,rad), rad)
            gs.blit(aura, (cx-rad, cy-rad))
        if self.show_paths:
            for x,y in self.player_path:
                c = x*TILE+TILE//2, y*TILE+TILE//2
                s = pygame.Surface((6,6),pygame.SRCALPHA)
                s.fill((*COLORS["path_player"],120)); gs.blit(s,(c[0]-3,c[1]-3))
            for g in self.guards:
                for x,y in g.path:
                    c = x*TILE+TILE//2, y*TILE+TILE//2
                    s = pygame.Surface((5,5),pygame.SRCALPHA)
                    s.fill((*COLORS["path_guard"],80)); gs.blit(s,(c[0]-2,c[1]-2))
        self.ps.draw(gs)
        for g in self.guards: self.draw_guard(gs, g)
        self.draw_player(gs)
        if self.flash > 0:
            ov = pygame.Surface(gs.get_size(),pygame.SRCALPHA)
            ov.fill((255,0,0,min(int(self.flash*5*80),120))); gs.blit(ov,(0,0))
        if self.state == "dead":
            ov = pygame.Surface(gs.get_size(),pygame.SRCALPHA)
            ov.fill((*COLORS["overlay_dead"],150)); gs.blit(ov,(0,0))
            t = self.font_title.render("BỊ BẮT",True,(255,80,80))
            gs.blit(t,(gs.get_width()//2-t.get_width()//2, gs.get_height()//2-t.get_height()//2))
        elif self.state in ("levelup","win","escaped"):
            ov = pygame.Surface(gs.get_size(),pygame.SRCALPHA)
            ov.fill((*COLORS["overlay_win"],140)); gs.blit(ov,(0,0))
            msg = "TỰ DO!" if self.state=="win" else "THOÁT!"
            t = self.font_title.render(msg,True,(100,255,100))
            gs.blit(t,(gs.get_width()//2-t.get_width()//2, gs.get_height()//2-t.get_height()//2))
        self.screen.blit(gs, (0, HUD_H))

    # Các hàm draw hud, sidebar, menu... giữ nguyên hoàn toàn
    def draw_hud(self):
        sw = self.win_w - SIDEBAR_W
        pygame.draw.rect(self.screen, COLORS["hud_bg"], (0,0,sw,HUD_H))
        pygame.draw.line(self.screen, COLORS["hud_border"], (0,HUD_H-1),(sw,HUD_H-1))
        lv = LEVELS[self.level_idx]
        t = self.font_med.render(f"VƯỢT NGỤC | MÀN {self.level_idx+1}: {lv['name']}", True, COLORS["text_main"])
        self.screen.blit(t, (12,6))
        pygame.draw.rect(self.screen, (20,30,50), (12,30,100,12), border_radius=3)
        r = self.hp/100.0
        col = (40,200,80) if r>0.6 else (200,160,40) if r>0.3 else (200,40,40)
        if r>0: pygame.draw.rect(self.screen, col, (12,30,int(100*r),12), border_radius=3)
        pygame.draw.rect(self.screen, COLORS["hud_border"], (12,30,100,12),1,border_radius=3)
        self.screen.blit(self.font_small.render(f"HP:{int(self.hp)}",True,COLORS["text_main"]), (117,29))
        self.screen.blit(self.font_small.render(f"ĐIỂM: {self.score}",True,COLORS["text_main"]), (230,8))
        self.screen.blit(self.font_small.render(f"BƯỚC: {self.steps}",True,COLORS["text_dim"]), (230,28))
        for i,(k,name) in enumerate([('dfs','DFS'),('bfs','BFS'),('astar','A*')]):
            bx = 350 + i*52; active = (self.guard_algo == k)
            bg = (20,50,90) if active else (15,25,45)
            bdr = (60,130,220) if active else (30,50,80)
            pygame.draw.rect(self.screen, bg, (bx,24,46,20), border_radius=3)
            pygame.draw.rect(self.screen, bdr, (bx,24,46,20),1,border_radius=3)
            txt = self.font_small.render(name, True, COLORS["text_main"] if active else COLORS["text_dim"])
            self.screen.blit(txt, (bx+23-txt.get_width()//2,27))
        for label,var,pos in [("TỰ ĐỘNG",self.auto_player,530),("ĐƯỜNG ĐI",self.show_paths,595)]:
            bg = (20,50,90) if var else (15,25,45)
            bdr = (60,130,220) if var else (30,50,80)
            pygame.draw.rect(self.screen, bg, (pos,24,56,20), border_radius=3)
            pygame.draw.rect(self.screen, bdr, (pos,24,56,20),1,border_radius=3)
            t = self.font_small.render(label, True, COLORS["text_main"] if var else COLORS["text_dim"])
            self.screen.blit(t, (pos+28-t.get_width()//2,27))

    def draw_sidebar(self):
        x0 = self.win_w - SIDEBAR_W
        pygame.draw.rect(self.screen, COLORS["sidebar_bg"], (x0,0,SIDEBAR_W,self.win_h))
        pygame.draw.line(self.screen, COLORS["sidebar_brd"], (x0,0),(x0,self.win_h),2)
        y=8
        def sec(txt):
            nonlocal y; s = self.font_small.render(txt,True,(40,80,130))
            self.screen.blit(s, (x0+10,y))
            pygame.draw.line(self.screen, (20,40,70), (x0+10,y+14),(x0+SIDEBAR_W-10,y+14)); y+=18
        def row(l,r,c=None):
            nonlocal y
            self.screen.blit(self.font_small.render(l,True,COLORS["text_dim"]), (x0+10,y))
            rr = self.font_small.render(str(r),True,c or COLORS["text_main"])
            self.screen.blit(rr, (x0+SIDEBAR_W-rr.get_width()-10,y)); y+=14
        sec("THỐNG KÊ"); row("Người chơi:", "BFS (tự né)")
        row("Lính canh:", self.algo_names[self.guard_algo], COLORS["text_info"])
        row("Số lính:", len(self.guards)); row("Đỉnh đã duyệt:", self.player_nodes)
        row("Đỉnh lính:", sum(g.nodes for g in self.guards)); row("Đường đi:", len(self.player_path))
        avg = sum(len(g.path) for g in self.guards)/max(len(self.guards),1)
        row("Đường lính TB:", f"{avg:.1f}"); y+=6
        sec("ĐIỀU KHIỂN")
        for k,d in [("WASD/Mũi tên","Di chuyển"),("1/2/3","AI lính"),("SPACE","Tự động"),("P","Đường đi"),
                    ("R","Chơi lại"),("N","Màn tiếp"),("M","Menu"),("ESC","Thoát")]:
            self.screen.blit(self.font_small.render(k,True,COLORS["text_info"]),(x0+10,y))
            self.screen.blit(self.font_small.render(d,True,COLORS["text_dim"]),(x0+80,y)); y+=14
        y+=6; sec("NHẬT KÝ")
        clip = pygame.Rect(x0+8,y,SIDEBAR_W-16,self.win_h-y-10)
        self.screen.set_clip(clip)
        for i,(msg,kind) in enumerate(self.log):
            if y+i*13 > self.win_h-15: break
            col = {"warn":COLORS["text_warn"],"good":COLORS["text_good"],"info":COLORS["text_info"]}.get(kind, COLORS["text_dim"])
            self.screen.blit(self.font_small.render("> "+msg,True,col), (x0+10,y+i*13))
        self.screen.set_clip(None)

    def draw_button(self, x, y, w, h, text, hover=False):
        color = COLORS["btn_hover"] if hover else COLORS["btn_normal"]
        pygame.draw.rect(self.screen, color, (x,y,w,h), border_radius=5)
        pygame.draw.rect(self.screen, COLORS["btn_border"], (x,y,w,h), 2, border_radius=5)
        txt = self.font_med.render(text, True, COLORS["text_main"] if hover else COLORS["text_dim"])
        self.screen.blit(txt, (x+w//2-txt.get_width()//2, y+h//2-txt.get_height()//2))

    def draw_menu(self):
        self.bg.update(0.016); self.bg.draw(self.screen)
        logo = self.font_logo.render("VƯỢT  NGỤC", True, COLORS["text_main"])
        self.screen.blit(logo, (self.win_w//2-logo.get_width()//2, 80))
        sub = self.font_med.render("PRISON BREAK", True, COLORS["text_dim"])
        self.screen.blit(sub, (self.win_w//2-sub.get_width()//2, 140))
        bw, bh = 240, 45; start_x = self.win_w//2 - bw//2; y_base = 220; gap = 55
        mx, my = pygame.mouse.get_pos()
        labels = ["BẮT ĐẦU CHƠI", "HƯỚNG DẪN", "CÀI ĐẶT", "THOÁT"]
        for i, lbl in enumerate(labels):
            hover = (start_x <= mx <= start_x+bw and y_base+i*gap <= my <= y_base+i*gap+bh)
            self.draw_button(start_x, y_base+i*gap, bw, bh, lbl, hover)

    def draw_howto(self):
        self.screen.fill(COLORS["menu_bg"])
        title = self.font_title.render("HƯỚNG DẪN", True, COLORS["text_main"])
        self.screen.blit(title, (self.win_w//2-title.get_width()//2,40))
        lines = ["- Mục tiêu: Đến cổng thoát (ô xanh) không để lính bắt.",
                 "- WASD / Mũi tên: Di chuyển thủ công.",
                 "- SPACE: Bật/tắt chế độ tự động (BFS né lính).",
                 "- P: Hiện/ẩn đường đi của bạn và lính.",
                 "- 1/2/3: Chọn thuật toán cho lính (DFS/BFS/A*).",
                 "- R: Chơi lại màn hiện tại.","- N: Màn tiếp theo khi đã thoát.",
                 "- M: Về menu chính.","","Lính canh đuổi khi bạn vào bán kính của chúng."]
        y = 120
        for line in lines:
            self.screen.blit(self.font_small.render(line,True,COLORS["text_dim"]),(80,y)); y+=22
        bw,bh = 140,40; back_x = self.win_w//2-bw//2; back_y = self.win_h-80
        mx,my = pygame.mouse.get_pos()
        hover = (back_x <= mx <= back_x+bw and back_y <= my <= back_y+bh)
        self.draw_button(back_x, back_y, bw, bh, "QUAY LẠI", hover)

    def draw_settings(self):
        self.screen.fill(COLORS["menu_bg"])
        t = self.font_title.render("CÀI ĐẶT", True, COLORS["text_main"])
        self.screen.blit(t, (self.win_w//2-t.get_width()//2,40))
        self.screen.blit(self.font_med.render("Thuật toán AI cho lính:", True, COLORS["text_dim"]),
                         (self.win_w//2-150,130))
        names = ['DFS','BFS','A*']; keys = ['dfs','bfs','astar']
        bw,bh = 80,35; start_x = self.win_w//2 - (bw*3+20)//2; y_btn = 180
        mx,my = pygame.mouse.get_pos()
        for i,name in enumerate(names):
            x = start_x + i*(bw+10); active = (self.guard_algo == keys[i])
            hover = (x <= mx <= x+bw and y_btn <= my <= y_btn+bh)
            col = COLORS["btn_hover"] if (hover or active) else COLORS["btn_normal"]
            bdr = COLORS["btn_border"] if active else (50,50,80)
            pygame.draw.rect(self.screen, col, (x,y_btn,bw,bh), border_radius=3)
            pygame.draw.rect(self.screen, bdr, (x,y_btn,bw,bh),2,border_radius=3)
            txt = self.font_small.render(name, True, COLORS["text_main"] if active else COLORS["text_dim"])
            self.screen.blit(txt, (x+bw//2-txt.get_width()//2, y_btn+bh//2-txt.get_height()//2))
        back_w,back_h = 140,40; back_x = self.win_w//2-back_w//2; back_y = self.win_h-80
        hover_back = (back_x <= mx <= back_x+back_w and back_y <= my <= back_y+back_h)
        self.draw_button(back_x, back_y, back_w, back_h, "QUAY LẠI", hover_back)

    def draw_end_message(self, title, lines, prompts):
        ov = pygame.Surface((self.win_w, self.win_h), pygame.SRCALPHA)
        ov.fill((0,0,0,180)); self.screen.blit(ov, (0,0))
        bw,bh = 400, 220; bx = (self.win_w-SIDEBAR_W)//2 - bw//2; by = self.win_h//2 - bh//2
        pygame.draw.rect(self.screen, (7,14,30), (bx,by,bw,bh), border_radius=6)
        pygame.draw.rect(self.screen, (30,60,120), (bx,by,bw,bh),2,border_radius=6)
        t = self.font_title.render(title, True, (100,200,255))
        self.screen.blit(t, (bx+bw//2-t.get_width()//2, by+20))
        for i,ln in enumerate(lines):
            l = self.font_med.render(ln, True, COLORS["text_dim"])
            self.screen.blit(l, (bx+bw//2-l.get_width()//2, by+70+i*24))
        prompt = " | ".join([p for p in prompts if p])
        btn = pygame.Rect(bx+bw//2-120, by+bh-50, 240, 30)
        pygame.draw.rect(self.screen, (10,30,60), btn, border_radius=3)
        pygame.draw.rect(self.screen, (40,100,200), btn,1,border_radius=3)
        pt = self.font_small.render(prompt, True, (120,200,255))
        self.screen.blit(pt, (btn.centerx-pt.get_width()//2, btn.centery-pt.get_height()//2))

    def run(self):
        while True:
            dt = self.clock.tick(FPS)/1000.0
            mx, my = pygame.mouse.get_pos()
            for e in pygame.event.get():
                if e.type == pygame.QUIT: pygame.quit(); sys.exit()
                if e.type == pygame.KEYDOWN:
                    k = e.key
                    if k == pygame.K_ESCAPE:
                        if self.state in ('menu','howto','settings'): pygame.quit(); sys.exit()
                        else: self.state = 'menu'
                    if self.state == 'playing':
                        if k == pygame.K_r: self.load_level(self.level_idx)
                        elif k == pygame.K_m: self.state = 'menu'
                        elif k == pygame.K_SPACE: self.auto_player = not self.auto_player
                        elif k == pygame.K_p: self.show_paths = not self.show_paths
                        elif k == pygame.K_n and self.level_idx < len(LEVELS)-1:
                            self.load_level(self.level_idx+1)
                        elif k == pygame.K_1: self.guard_algo='dfs'; self.full_recalc()
                        elif k == pygame.K_2: self.guard_algo='bfs'; self.full_recalc()
                        elif k == pygame.K_3: self.guard_algo='astar'; self.full_recalc()
                        elif k in (pygame.K_UP, pygame.K_w): self.try_move(0,-1,True); self.auto_player=False
                        elif k in (pygame.K_DOWN, pygame.K_s): self.try_move(0,1,True); self.auto_player=False
                        elif k in (pygame.K_LEFT, pygame.K_a): self.try_move(-1,0,True); self.auto_player=False
                        elif k in (pygame.K_RIGHT, pygame.K_d): self.try_move(1,0,True); self.auto_player=False
                    elif self.state == 'levelup':
                        if k in (pygame.K_RETURN, pygame.K_n) and self.level_idx < len(LEVELS)-1:
                            self.load_level(self.level_idx+1)
                        elif k == pygame.K_m: self.state = 'menu'
                    elif self.state == 'win':
                        if k == pygame.K_r: self.total_score=0; self.load_level(0)
                        elif k == pygame.K_m: self.state = 'menu'
                    elif self.state == 'dead':
                        if k == pygame.K_r: self.load_level(self.level_idx)
                        elif k == pygame.K_n and self.level_idx < len(LEVELS)-1:
                            self.load_level(self.level_idx+1)
                        elif k == pygame.K_m: self.state = 'menu'
                if e.type == pygame.MOUSEBUTTONDOWN:
                    mx, my = e.pos
                    if self.state == 'menu':
                        bw,bh=240,45; start_x=self.win_w//2-bw//2; y_base=220; gap=55
                        if start_x <= mx <= start_x+bw:
                            if y_base <= my <= y_base+bh: self.load_level(0)
                            elif y_base+gap <= my <= y_base+gap+bh: self.state='howto'
                            elif y_base+2*gap <= my <= y_base+2*gap+bh: self.state='settings'
                            elif y_base+3*gap <= my <= y_base+3*gap+bh: pygame.quit();sys.exit()
                    elif self.state == 'howto':
                        bw,bh=140,40; bx=self.win_w//2-bw//2; by=self.win_h-80
                        if bx<=mx<=bx+bw and by<=my<=by+bh: self.state='menu'
                    elif self.state == 'settings':
                        bw,bh=80,35; start_x=self.win_w//2-(bw*3+20)//2; y_btn=180
                        for i in range(3):
                            x=start_x+i*(bw+10)
                            if x<=mx<=x+bw and y_btn<=my<=y_btn+bh:
                                self.guard_algo=['dfs','bfs','astar'][i]
                        back_w,back_h=140,40; bx=self.win_w//2-back_w//2; by=self.win_h-80
                        if bx<=mx<=bx+back_w and by<=my<=by+back_h: self.state='menu'
                    elif self.state == 'playing':
                        for i in range(3):
                            bx=350+i*52
                            if bx<=mx<=bx+46 and 24<=my<=44: self.guard_algo=['dfs','bfs','astar'][i]; self.full_recalc()
                        if 530<=mx<=586 and 24<=my<=44: self.auto_player = not self.auto_player
                        if 595<=mx<=651 and 24<=my<=44: self.show_paths = not self.show_paths
            if self.state == 'playing': self.update(dt)
            if self.state == 'playing':
                self.screen.fill((0,0,0)); self.draw_game(); self.draw_hud(); self.draw_sidebar()
            elif self.state == 'menu': self.draw_menu()
            elif self.state == 'howto': self.draw_howto()
            elif self.state == 'settings': self.draw_settings()
            elif self.state == 'dead':
                self.screen.fill((0,0,0)); self.draw_game(); self.draw_hud(); self.draw_sidebar()
                prompts = ["[R] Thử lại"]
                if self.level_idx < len(LEVELS)-1: prompts.append("[N] Màn sau")
                prompts.append("[M] Menu")
                self.draw_end_message("BỊ BẮT", [f"Điểm: {self.score}"], prompts)
            elif self.state == 'levelup':
                self.screen.fill((0,0,0)); self.draw_game(); self.draw_hud(); self.draw_sidebar()
                nxt = LEVELS[self.level_idx+1]["name"] if self.level_idx < len(LEVELS)-1 else ""
                self.draw_end_message("THOÁT!", [f"Điểm: {self.score}", f"Tiếp: {nxt}"],
                                      ["[Enter/N] Tiếp","[M] Menu"])
            elif self.state == 'win':
                self.screen.fill((0,0,0)); self.draw_game(); self.draw_hud(); self.draw_sidebar()
                self.draw_end_message("TỰ DO!", ["Hoàn thành 5 màn!", f"Tổng: {self.total_score}"],
                                      ["[R] Chơi lại","[M] Menu"])
            pygame.display.flip()

if __name__ == "__main__":
    PrisonBreak().run()