"""Sistem partikel VFX, wind streaks, shockwave, screen-shake, dan game feel."""

from __future__ import annotations

from dataclasses import dataclass
import math
import random

import pygame as pg

from config import AMBER, CORAL, CYAN, GOLD, MINT, TEXT_PRIMARY


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    radius: float
    color: tuple[int, int, int]
    gravity: float = 0.0


@dataclass
class Shockwave:
    x: float
    y: float
    radius: float
    max_radius: float
    life: float
    max_life: float
    color: tuple[int, int, int]
    width: int = 3


@dataclass
class FloatingText:
    text: str
    subtext: str
    x: float
    y: float
    vy: float
    life: float
    max_life: float
    color: tuple[int, int, int]


@dataclass
class WindStreak:
    x: float
    y: float
    length: float
    speed_scale: float
    alpha: int


class VFXManager:
    """Mengelola seluruh efek visual dinamis di arena & transisi layar."""

    def __init__(self, arena_rect: pg.Rect) -> None:
        self.arena = arena_rect
        self.rng = random.Random(2026)
        self.particles: list[Particle] = []
        self.shockwaves: list[Shockwave] = []
        self.popups: list[FloatingText] = []
        self.wind_streaks: list[WindStreak] = []
        self.shake_time: float = 0.0
        self.shake_intensity: float = 0.0
        self.hitstop_time: float = 0.0
        self.recoil: float = 0.0
        self.fade_alpha: float = 0.0
        self._init_wind()

    def _init_wind(self) -> None:
        self.wind_streaks.clear()
        for _ in range(28):
            self.wind_streaks.append(
                WindStreak(
                    x=self.rng.uniform(self.arena.left + 12, self.arena.right - 12),
                    y=self.rng.uniform(self.arena.top + 46, self.arena.bottom - 120),
                    length=self.rng.uniform(22, 62),
                    speed_scale=self.rng.uniform(0.7, 1.35),
                    alpha=self.rng.randint(24, 64),
                )
            )

    def clear_combat_fx(self) -> None:
        self.particles.clear()
        self.shockwaves.clear()
        self.popups.clear()
        self.shake_time = 0.0
        self.hitstop_time = 0.0
        self.recoil = 0.0

    def trigger_fade(self, alpha: float = 210.0) -> None:
        self.fade_alpha = alpha

    def trigger_shake(self, intensity: float = 6.0, duration: float = 0.25) -> None:
        self.shake_intensity = max(self.shake_intensity, intensity)
        self.shake_time = max(self.shake_time, duration)

    def trigger_hitstop(self, duration: float = 0.045) -> None:
        self.hitstop_time = max(self.hitstop_time, duration)

    def spawn_launch(self, sx: float, sy: float, angle_rad: float) -> None:
        self.recoil = 1.0
        self.trigger_shake(3.0, 0.14)
        self.shockwaves.append(Shockwave(sx, sy, 6.0, 38.0, 0.28, 0.28, MINT, 2))
        for _ in range(18):
            spread = angle_rad + self.rng.uniform(-0.48, 0.48)
            spd = self.rng.uniform(65.0, 210.0)
            col = self.rng.choice((MINT, CYAN, (255, 255, 255)))
            self.particles.append(
                Particle(
                    sx, sy,
                    math.cos(spread) * spd, -math.sin(spread) * spd,
                    life=self.rng.uniform(0.18, 0.42),
                    max_life=0.42,
                    radius=self.rng.uniform(2.0, 4.2),
                    color=col,
                    gravity=90.0,
                )
            )

    def spawn_trail_spark(self, sx: float, sy: float, color: tuple[int, int, int]) -> None:
        for _ in range(2):
            self.particles.append(
                Particle(
                    sx + self.rng.uniform(-2, 2),
                    sy + self.rng.uniform(-2, 2),
                    self.rng.uniform(-18, 18),
                    self.rng.uniform(-18, 18),
                    life=self.rng.uniform(0.16, 0.34),
                    max_life=0.34,
                    radius=self.rng.uniform(1.6, 3.2),
                    color=color,
                )
            )

    def spawn_impact(self, sx: float, sy: float, outcome: str, score: int, offset_m: float) -> None:
        if outcome == "DIRECT HIT":
            self.trigger_hitstop(0.05)
            self.trigger_shake(6.5, 0.30)
            self.shockwaves.append(Shockwave(sx, sy, 8.0, 74.0, 0.55, 0.55, MINT, 3))
            self.shockwaves.append(Shockwave(sx, sy, 4.0, 44.0, 0.38, 0.38, GOLD, 2))
            for _ in range(42):
                ang = self.rng.uniform(0, math.tau)
                spd = self.rng.uniform(55.0, 240.0)
                col = self.rng.choice((MINT, GOLD, CYAN, (255, 255, 255)))
                self.particles.append(
                    Particle(sx, sy, math.cos(ang) * spd, math.sin(ang) * spd - 45, 0.85, 0.85, self.rng.uniform(2.2, 4.5), col, gravity=220.0)
                )
            self.popups.append(
                FloatingText(f"DIRECT HIT! +{score}", f"Selisih {offset_m:.3f} m".replace(".", ","), sx, sy - 96, -24.0, 1.85, 1.85, MINT)
            )
        elif outcome == "NEAR HIT":
            self.trigger_hitstop(0.035)
            self.trigger_shake(4.5, 0.22)
            self.shockwaves.append(Shockwave(sx, sy, 6.0, 52.0, 0.42, 0.42, AMBER, 3))
            for _ in range(26):
                ang = self.rng.uniform(-math.pi, 0)
                spd = self.rng.uniform(45.0, 175.0)
                col = self.rng.choice((AMBER, GOLD, TEXT_PRIMARY))
                self.particles.append(
                    Particle(sx, sy, math.cos(ang) * spd, math.sin(ang) * spd, 0.65, 0.65, self.rng.uniform(2.0, 3.8), col, gravity=200.0)
                )
            self.popups.append(
                FloatingText(f"NEAR HIT +{score}", f"Selisih {offset_m:.2f} m".replace(".", ","), sx, sy - 94, -22.0, 1.65, 1.65, AMBER)
            )
        elif outcome == "TERHALANG":
            self.trigger_hitstop(0.045)
            self.trigger_shake(7.5, 0.30)
            self.shockwaves.append(Shockwave(sx, sy, 6.0, 48.0, 0.36, 0.36, CORAL, 3))
            for _ in range(30):
                ang = self.rng.uniform(0, math.tau)
                spd = self.rng.uniform(50.0, 195.0)
                col = self.rng.choice((CORAL, AMBER, (220, 220, 220)))
                self.particles.append(
                    Particle(sx, sy, math.cos(ang) * spd, math.sin(ang) * spd, 0.6, 0.6, self.rng.uniform(2.0, 4.0), col, gravity=250.0)
                )
            self.popups.append(
                FloatingText("TERHALANG RINTANGAN!", "Naikkan sudut elevasi", sx, sy - 54, -22.0, 1.65, 1.65, CORAL)
            )
        else:
            self.trigger_shake(3.5, 0.18)
            self.shockwaves.append(Shockwave(sx, sy, 5.0, 36.0, 0.32, 0.32, CORAL, 2))
            for _ in range(18):
                ang = self.rng.uniform(-math.pi, 0)
                spd = self.rng.uniform(35.0, 130.0)
                self.particles.append(
                    Particle(sx, sy, math.cos(ang) * spd, math.sin(ang) * spd, 0.5, 0.5, self.rng.uniform(1.8, 3.2), CORAL, gravity=220.0)
                )
            self.popups.append(
                FloatingText("MELESET", f"Selisih {offset_m:.2f} m".replace(".", ","), sx, sy - 54, -22.0, 1.5, 1.5, CORAL)
            )

    def get_shake_offset(self) -> tuple[int, int]:
        if self.shake_time <= 0.0:
            return 0, 0
        mag = self.shake_intensity * min(1.0, self.shake_time / 0.25)
        return int(self.rng.uniform(-mag, mag)), int(self.rng.uniform(-mag, mag))

    def update(self, dt: float, wind_wx: float) -> bool:
        """Update semua efek; kembalikan True jika sedang dalam micro hit-stop."""
        if self.fade_alpha > 0:
            self.fade_alpha = max(0.0, self.fade_alpha - dt * 520.0)
        if self.recoil > 0:
            self.recoil = max(0.0, self.recoil - dt * 5.2)
        if self.shake_time > 0:
            self.shake_time = max(0.0, self.shake_time - dt)
            if self.shake_time == 0:
                self.shake_intensity = 0.0

        # Update wind streaks proporsional dengan wx
        wind_px_vel = wind_wx * 14.0
        if abs(wind_px_vel) < 12.0:
            wind_px_vel = 12.0 if wind_wx >= 0 else -12.0
        for st in self.wind_streaks:
            st.x += wind_px_vel * st.speed_scale * dt
            if wind_px_vel > 0 and st.x - st.length > self.arena.right - 8:
                st.x = self.arena.left + 8 - st.length
                st.y = self.rng.uniform(self.arena.top + 48, self.arena.bottom - 125)
            elif wind_px_vel < 0 and st.x + st.length < self.arena.left + 8:
                st.x = self.arena.right - 8 + st.length
                st.y = self.rng.uniform(self.arena.top + 48, self.arena.bottom - 125)

        if self.hitstop_time > 0:
            self.hitstop_time = max(0.0, self.hitstop_time - dt)
            return True

        # Update particles
        alive_p: list[Particle] = []
        for p in self.particles:
            p.life -= dt
            if p.life > 0:
                p.vy += p.gravity * dt
                p.x += p.vx * dt
                p.y += p.vy * dt
                alive_p.append(p)
        self.particles = alive_p

        # Update shockwaves
        alive_s: list[Shockwave] = []
        for sw in self.shockwaves:
            sw.life -= dt
            if sw.life > 0:
                frac = 1.0 - (sw.life / sw.max_life)
                sw.radius = 6.0 + (sw.max_radius - 6.0) * (1.0 - (1.0 - frac) ** 2)
                alive_s.append(sw)
        self.shockwaves = alive_s

        # Update popups
        alive_t: list[FloatingText] = []
        for pop in self.popups:
            pop.life -= dt
            if pop.life > 0:
                pop.y += pop.vy * dt
                pop.vy *= 0.96
                alive_t.append(pop)
        self.popups = alive_t
        return False

    def draw_wind(self, surf: pg.Surface, color: tuple[int, int, int]) -> None:
        overlay = pg.Surface((self.arena.w, self.arena.h), pg.SRCALPHA)
        for st in self.wind_streaks:
            lx = int(st.x - self.arena.left)
            ly = int(st.y - self.arena.top)
            pg.draw.line(overlay, (*color, st.alpha), (lx, ly), (lx + int(st.length), ly), 1)
        surf.blit(overlay, self.arena.topleft)

    def draw_foreground(self, surf: pg.Surface, font_main: pg.font.Font, font_sub: pg.font.Font) -> None:
        # Shockwaves
        for sw in self.shockwaves:
            alpha = int(220 * (sw.life / sw.max_life))
            r = max(2, int(sw.radius))
            ring = pg.Surface((r * 2 + 6, r * 2 + 6), pg.SRCALPHA)
            pg.draw.circle(ring, (*sw.color, alpha), (r + 3, r + 3), r, sw.width)
            surf.blit(ring, (int(sw.x - r - 3), int(sw.y - r - 3)))

        # Particles
        for p in self.particles:
            ratio = max(0.0, p.life / p.max_life)
            rad = max(1, int(p.radius * ratio))
            pg.draw.circle(surf, p.color, (int(p.x), int(p.y)), rad)

        # Floating score popups
        for pop in self.popups:
            alpha = int(255 * min(1.0, pop.life / (pop.max_life * 0.45)))
            cx = max(self.arena.left + 110, min(self.arena.right - 110, int(pop.x)))
            cy = max(self.arena.top + 60, int(pop.y))
            img = font_main.render(pop.text, True, pop.color)
            img.set_alpha(alpha)
            rect = img.get_rect(center=(cx, cy))
            shadow = font_main.render(pop.text, True, (8, 14, 24))
            shadow.set_alpha(alpha)
            surf.blit(shadow, rect.move(2, 2))
            surf.blit(img, rect)
            if pop.subtext:
                sub = font_sub.render(pop.subtext, True, TEXT_PRIMARY)
                sub.set_alpha(alpha)
                surf.blit(sub, sub.get_rect(center=(cx, cy + 20)))

    def draw_fade(self, surf: pg.Surface) -> None:
        if self.fade_alpha > 1.0:
            fade = pg.Surface(surf.get_size(), pg.SRCALPHA)
            fade.fill((8, 14, 24, int(self.fade_alpha)))
            surf.blit(fade, (0, 0))
