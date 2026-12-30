"""Konstanta layar, palet warna, tata letak, dan parameter permainan Aether Interceptor."""

from __future__ import annotations

import math
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
SAVES_DIR = ROOT_DIR / "saves"
SCREENSHOT_DIR = ROOT_DIR / "bukti"

SCREEN_W = 1280
SCREEN_H = 720
FPS = 60
APP_TITLE = "Aether Interceptor · Komputasi Numerik (Modul 3 & Modul 7)"

# Tata letak panel utama (konsisten dengan Gambar 1 Proposal)
HEADER_RECT = (20, 14, 1240, 58)
ARENA_RECT = (20, 84, 836, 616)
HUD_RECT = (870, 84, 390, 616)

# Zona akurasi tumbukan (sesuai Proposal Bagian 2.1 & 3.1)
DIRECT_HIT_RADIUS = 1.5   # meter -> 3 bintang, +300 skor
NEAR_HIT_RADIUS = 5.0     # meter -> 2 bintang, +150 skor
DEFAULT_AMMO = 5

# Rentang kontrol pemain
MIN_ANGLE_DEG = 10.0
MAX_ANGLE_DEG = 82.0
MIN_SPEED = 20.0
MAX_SPEED = 75.0

# Preset kasus uji Proposal Misi 01: v0 = 50 m/s, (vx0, vy0) = (30, 40) m/s
PROPOSAL_SPEED = 50.0
PROPOSAL_ANGLE_DEG = math.degrees(math.atan2(40.0, 30.0))  # 53.13010235415598 deg

# Pilihan parameter numerik (Konfigurasi A vs Konfigurasi B)
M3_TOL_A = 0.5
M3_TOL_B = 1e-5
M7_H_A = 2.0
M7_H_B = 0.05
M7_H_OPTIONS = (2.0, 1.0, 0.25, 0.05)

# Palet warna antarmuka sci-fi modern
BG_MAIN = (10, 18, 31)
PANEL_BG = (17, 31, 49)
PANEL_DARK = (12, 23, 38)
PANEL_CARD = (22, 40, 62)
BORDER_DIM = (42, 74, 102)
BORDER_BRIGHT = (78, 142, 174)

TEXT_PRIMARY = (238, 246, 239)
TEXT_MUTED = (154, 180, 200)
TEXT_DIM = (105, 132, 154)

TEAL = (24, 152, 144)
MINT = (106, 244, 188)
CYAN = (82, 214, 255)
AMBER = (255, 192, 92)
CORAL = (255, 106, 106)
VIOLET = (176, 138, 255)
GOLD = (255, 218, 102)
GHOST_LINE = (182, 202, 218)


def fmt_dec(value: float, places: int = 3) -> str:
    """Format bilangan desimal menggunakan koma (konvensi Indonesia)."""
    return f"{value:.{places}f}".replace(".", ",")


def fmt_sci(value: float) -> str:
    """Format nilai sangat kecil dengan notasi ilmiah atau desimal ringkas."""
    if value == 0.0:
        return "0"
    if abs(value) < 1e-4:
        return f"{value:.2e}".replace(".", ",")
    return f"{value:.6f}".rstrip("0").rstrip(".").replace(".", ",")
