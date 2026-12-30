"""Renderer Arena Balistik 2D Stylized Sci-Fi HD (836x616 dalam 1280x720)."""

from __future__ import annotations

import math

import pygame as pg

from config import (
    AMBER,
    ARENA_RECT,
    BORDER_DIM,
    CORAL,
    CYAN,
    DIRECT_HIT_RADIUS,
    GHOST_LINE,
    GOLD,
    MINT,
    NEAR_HIT_RADIUS,
    PANEL_DARK,
    TEXT_DIM,
    TEXT_MUTED,
    TEXT_PRIMARY,
    fmt_dec,
)
from game.effects import VFXManager
from game.missions import MissionSpec
from game.simulation import MissionController, ShotRecord
from solvers.numerik import solusi_analitik


class ArenaRenderer:
    """Merender seluruh arena 2D, parallax, meriam, target, lintasan RK4, dan reticle Biseksi."""

    def __init__(self) -> None:
        self.rect = pg.Rect(ARENA_RECT)
        self.ground_y_px = self.rect.bottom - 108
        self.left_x_px = self.rect.left + 68
        self._bg_cache: dict[int, pg.Surface] = {}
        self.fonts = {
            (size, bold): pg.font.SysFont("Segoe UI", size, bold=bold)
            for size in (10, 11, 12, 13, 14, 16, 18, 20)
            for bold in (False, True)
        }
        self._stars = [
            (0.08, 0.14, 2), (0.16, 0.22, 1), (0.23, 0.11, 2), (0.31, 0.27, 1),
            (0.39, 0.16, 2), (0.47, 0.10, 1), (0.55, 0.24, 2), (0.64, 0.13, 1),
            (0.71, 0.28, 2), (0.83, 0.15, 2), (0.91, 0.21, 1), (0.12, 0.34, 1),
            (0.43, 0.32, 1), (0.67, 0.35, 1), (0.88, 0.33, 2), (0.28, 0.18, 1),
            (0.58, 0.17, 1), (0.79, 0.30, 1), (0.94, 0.12, 2), (0.05, 0.26, 1),
        ]

    def _txt(
        self,
        surf: pg.Surface,
        label: str,
        x: int,
        y: int,
        size: int = 12,
        color: tuple[int, int, int] = TEXT_PRIMARY,
        bold: bool = False,
        align: str = "left",
    ) -> None:
        im = self.fonts[size, bold].render(label, True, color)
        r = im.get_rect()
        if align == "center":
            r.midtop = (x, y)
        elif align == "right":
            r.topright = (x, y)
        else:
            r.topleft = (x, y)
        surf.blit(im, r)

    def world_to_screen(self, mission: MissionSpec, wx: float, wy: float, shake: tuple[int, int] = (0, 0)) -> tuple[int, int]:
        usable_w = self.rect.w - 115
        usable_h = (self.ground_y_px - self.rect.top) - 52
        sx = self.left_x_px + (wx / mission.world_x_max) * usable_w + shake[0]
        sy = self.ground_y_px - (wy / mission.world_y_max) * usable_h + shake[1]
        return int(round(sx)), int(round(sy))

    def _get_sky_backdrop(self, mission: MissionSpec) -> pg.Surface:
        if mission.mission_id in self._bg_cache:
            return self._bg_cache[mission.mission_id]

        s = pg.Surface((self.rect.w, self.rect.h))
        th = mission.theme
        gy = self.ground_y_px - self.rect.top

        # Sky gradient
        for y in range(0, gy + 2, 2):
            f = y / max(1, gy)
            col = tuple(int(th.sky_top[i] + (th.sky_bottom[i] - th.sky_top[i]) * f) for i in range(3))
            pg.draw.line(s, col, (0, y), (self.rect.w, y), 2)

        # Subtle aurora ribbon on Mission 3 & 5
        if mission.mission_id in (3, 5):
            ribbon = pg.Surface((self.rect.w, gy), pg.SRCALPHA)
            pts = []
            for x in range(0, self.rect.w + 16, 16):
                yy = int(gy * 0.28 + math.sin(x * 0.012 + mission.mission_id) * 26)
                pts.append((x, yy))
            for width, alpha in ((34, 14), (18, 22), (8, 30)):
                pg.draw.lines(ribbon, (*th.accent, alpha), False, pts, width)
            s.blit(ribbon, (0, 0))

        # Moon / Planet with soft glow
        mx = int(self.rect.w * th.moon_pos[0])
        my = int(gy * th.moon_pos[1])
        glow = pg.Surface((140, 140), pg.SRCALPHA)
        for rad, alpha in ((62, 12), (46, 20), (32, 34)):
            pg.draw.circle(glow, (*th.accent, alpha), (70, 70), rad)
        s.blit(glow, (mx - 70, my - 70))
        pg.draw.circle(s, (236, 242, 232), (mx, my), 20)
        pg.draw.circle(s, tuple(max(0, c - 18) for c in (236, 242, 232)), (mx - 6, my - 4), 5)

        # Parallax far mountain silhouette
        far_pts = [
            (0, gy), (85, gy - 92), (195, gy - 48), (325, gy - 122),
            (460, gy - 68), (595, gy - 110), (725, gy - 60), (self.rect.w, gy - 84), (self.rect.w, gy)
        ]
        pg.draw.polygon(s, th.ridge_far, far_pts)

        # Parallax mid ridge
        mid_pts = [
            (0, gy), (130, gy - 54), (275, gy - 26), (415, gy - 72),
            (545, gy - 34), (690, gy - 64), (self.rect.w, gy - 32), (self.rect.w, gy)
        ]
        pg.draw.polygon(s, th.ridge_mid, mid_pts)

        # Ground strip
        pg.draw.rect(s, th.ground_fill, (0, gy, self.rect.w, self.rect.h - gy))
        # Subtle soil texture ticks
        for gx in range(18, self.rect.w - 18, 26):
            pg.draw.line(s, tuple(min(255, c + 12) for c in th.ground_fill), (gx, gy + 14), (gx + 10, gy + 14), 2)
            pg.draw.line(s, tuple(max(0, c - 8) for c in th.ground_fill), (gx + 12, gy + 32), (gx + 22, gy + 32), 2)

        self._bg_cache[mission.mission_id] = s
        return s

    def _draw_shot_curve(
        self,
        surf: pg.Surface,
        mission: MissionSpec,
        shot: ShotRecord,
        shake: tuple[int, int],
        *,
        limit_t: float | None = None,
        is_previous: bool = False,
    ) -> None:
        pts_world = shot.display_points
        if len(pts_world) < 2:
            return

        screen_pts: list[tuple[int, int]] = []
        node_labels: list[tuple[int, int, float]] = []
        for i, p in enumerate(pts_world):
            t, x, y = p[0], p[1], p[2]
            if limit_t is not None and t > limit_t:
                prev = pts_world[i - 1]
                span = t - prev[0]
                u = (limit_t - prev[0]) / span if span > 1e-12 else 1.0
                ix = prev[1] + u * (x - prev[1])
                iy = prev[2] + u * (y - prev[2])
                screen_pts.append(self.world_to_screen(mission, ix, iy, shake))
                break
            sp = self.world_to_screen(mission, x, y, shake)
            screen_pts.append(sp)
            if shot.step_h_m7 >= 0.9 and i > 0 and i < len(pts_world) - 1:
                node_labels.append((sp[0], sp[1], t))

        if len(screen_pts) < 2:
            return

        is_coarse = shot.step_h_m7 >= 0.9
        if is_previous:
            col = (220, 140, 72) if is_coarse else (64, 152, 180)
            pg.draw.lines(surf, col, False, screen_pts, 2)
            if is_coarse:
                for sx, sy, _ in node_labels:
                    pg.draw.circle(surf, col, (sx, sy), 4, 2)
            return

        if is_coarse:
            pg.draw.lines(surf, (130, 82, 24), False, screen_pts, 5)
            pg.draw.lines(surf, AMBER, False, screen_pts, 3)
            for sx, sy, tt in node_labels:
                pg.draw.circle(surf, AMBER, (sx, sy), 6)
                pg.draw.circle(surf, PANEL_DARK, (sx, sy), 2)
                self._txt(surf, f"t={tt:.0f}s", sx, sy - 20, 10, AMBER, True, align="center")
        else:
            pg.draw.lines(surf, (26, 98, 134), False, screen_pts, 6)
            pg.draw.lines(surf, CYAN, False, screen_pts, 3)

    def draw(
        self,
        surf: pg.Surface,
        ctrl: MissionController,
        vfx: VFXManager,
        now_s: float,
        aim_cursor: tuple[int, int] | None = None,
    ) -> None:
        mission = ctrl.mission
        th = mission.theme
        shake = vfx.get_shake_offset()

        # Clip ke area arena
        prev_clip = surf.get_clip()
        surf.set_clip(self.rect)

        # 1. Backdrop langit + parallax
        surf.blit(self._get_sky_backdrop(mission), self.rect.topleft)

        # Twinkling stars
        gy_h = self.ground_y_px - self.rect.top
        for idx, (fx, fy, rad) in enumerate(self._stars):
            pulse = 0.55 + 0.45 * math.sin(now_s * 2.2 + idx * 1.3)
            bright = int(145 + 100 * pulse)
            pg.draw.circle(
                surf,
                (bright, bright, min(255, bright + 18)),
                (self.rect.left + int(fx * self.rect.w), self.rect.top + int(fy * gy_h)),
                rad,
            )

        # Wind streaks animasi
        vfx.draw_wind(surf, th.accent)

        # 2. Grid metrik halus
        step_x = 20 if mission.world_x_max <= 150 else 25
        for gx in range(0, int(mission.world_x_max) + 1, step_x):
            px, _ = self.world_to_screen(mission, float(gx), 0.0)
            if self.rect.left + 12 < px < self.rect.right - 12:
                pg.draw.line(surf, (30, 52, 74), (px, self.rect.top + 42), (px, self.ground_y_px), 1)
                self._txt(surf, f"{gx} m", px, self.ground_y_px + 8, 10, TEXT_DIM, align="center")
        for gy in range(20, int(mission.world_y_max), 20):
            _, py = self.world_to_screen(mission, 0.0, float(gy))
            if self.rect.top + 42 < py < self.ground_y_px - 10:
                pg.draw.line(surf, (30, 52, 74), (self.rect.left + 16, py), (self.rect.right - 16, py), 1)
                self._txt(surf, f"{gy}m", self.rect.left + 18, py - 7, 10, TEXT_DIM)

        # Garis permukaan tanah bercahaya
        pg.draw.line(surf, th.ground_edge, (self.rect.left, self.ground_y_px + shake[1]), (self.rect.right, self.ground_y_px + shake[1]), 2)

        # 3. Rintangan poligon
        for obs_name, poly in mission.obstacles:
            spts = [self.world_to_screen(mission, px, py, shake) for px, py in poly]
            pg.draw.polygon(surf, th.obstacle_fill, spts)
            pg.draw.polygon(surf, th.obstacle_edge, spts, 2)
            cx = sum(p[0] for p in spts) // len(spts)
            cy = sum(p[1] for p in spts) // len(spts)
            self._txt(surf, obs_name, cx, cy, 11, TEXT_MUTED, True, align="center")

        # 4. Target Suar (di darat atau di atas menara tinggi jika target_y > 0)
        tx, ty = self.world_to_screen(mission, mission.target_x, mission.target_y, shake)
        if mission.target_y > 0.0:
            # Struktur menara platform tinggi
            _, ground_ty = self.world_to_screen(mission, mission.target_x, 0.0, shake)
            plat_l = self.world_to_screen(mission, mission.target_x - NEAR_HIT_RADIUS, mission.target_y, shake)[0]
            plat_r = self.world_to_screen(mission, mission.target_x + NEAR_HIT_RADIUS, mission.target_y, shake)[0]
            pillar_w = max(14, (plat_r - plat_l) // 3)
            pg.draw.rect(surf, (34, 56, 80), (tx - pillar_w // 2, ty + 4, pillar_w, ground_ty - ty - 4))
            pg.draw.rect(surf, th.obstacle_edge, (tx - pillar_w // 2, ty + 4, pillar_w, ground_ty - ty - 4), 1)
            # Cross bracing lines
            pg.draw.line(surf, th.obstacle_edge, (tx - pillar_w // 2, ty + 8), (tx + pillar_w // 2, ground_ty - 4), 1)
            pg.draw.line(surf, th.obstacle_edge, (tx + pillar_w // 2, ty + 8), (tx - pillar_w // 2, ground_ty - 4), 1)
            pg.draw.rect(surf, (44, 74, 98), (plat_l - 4, ty, (plat_r - plat_l) + 8, 8), border_radius=3)

        # Zona Near Hit (amber) & Direct Hit (mint)
        nh_l = self.world_to_screen(mission, mission.target_x - NEAR_HIT_RADIUS, mission.target_y, shake)[0]
        nh_r = self.world_to_screen(mission, mission.target_x + NEAR_HIT_RADIUS, mission.target_y, shake)[0]
        dh_l = self.world_to_screen(mission, mission.target_x - DIRECT_HIT_RADIUS, mission.target_y, shake)[0]
        dh_r = self.world_to_screen(mission, mission.target_x + DIRECT_HIT_RADIUS, mission.target_y, shake)[0]
        pg.draw.rect(surf, (176, 126, 44), (nh_l, ty - 4, max(16, nh_r - nh_l), 8), border_radius=2)
        pg.draw.rect(surf, MINT, (dh_l, ty - 5, max(10, dh_r - dh_l), 10), border_radius=2)

        # Beacon beam berdenyut vertikal
        beam_alpha = int(26 + 16 * math.sin(now_s * 4.0))
        beam_h = max(40, ty - self.rect.top - 50)
        beam = pg.Surface((18, beam_h), pg.SRCALPHA)
        pg.draw.rect(beam, (*MINT, beam_alpha), (5, 0, 8, beam_h))
        pg.draw.rect(beam, (*MINT, beam_alpha + 18), (8, 0, 2, beam_h))
        surf.blit(beam, (tx - 9, ty - beam_h - 24))

        # Beacon mast & pulsing orb
        pg.draw.rect(surf, (218, 236, 240), (tx - 3, ty - 24, 6, 22))
        pulse_r = 6 + int(2 * math.sin(now_s * 5.0))
        pg.draw.circle(surf, MINT, (tx, ty - 27), pulse_r)
        pg.draw.circle(surf, (255, 255, 255), (tx, ty - 27), 3)
        lbl_y = max(self.rect.top + 48, ty - 58)
        lbl_txt = f"TARGET {fmt_dec(mission.target_x, 1)} m" + (f" (y={mission.target_y:.0f}m)" if mission.target_y > 0 else "")
        lbl_w = self.fonts[11, True].size(lbl_txt)[0] + 16
        lbl_x = min(self.rect.right - lbl_w - 10, max(self.rect.left + 10, tx - lbl_w // 2))
        pg.draw.rect(surf, (12, 26, 40), (lbl_x, lbl_y, lbl_w, 20), border_radius=5)
        pg.draw.rect(surf, MINT, (lbl_x, lbl_y, lbl_w, 20), 1, border_radius=5)
        self._txt(surf, lbl_txt, lbl_x + lbl_w // 2, lbl_y + 2, 11, MINT, True, align="center")

        # 5. Ghost Analytic Curve (live preview sebelum tembak ATAU kurva tembakan aktif)
        if ctrl.show_ghost:
            if ctrl.active_shot is not None and (ctrl.in_flight or ctrl.active_shot.angle_deg == ctrl.angle_deg and ctrl.active_shot.speed == ctrl.speed):
                g_pts = [self.world_to_screen(mission, ax, ay, shake) for ax, ay in ctrl.active_shot.analytic_curve]
            else:
                t_end = ctrl.live_prediction_ref.time if ctrl.live_prediction_ref else 6.0
                s0 = ctrl.state0
                g_pts = []
                for i in range(110):
                    tt = t_end * i / 109.0
                    ax, ay, _, _ = solusi_analitik(tt, *s0, mission.params)
                    if ay >= -2.0:
                        g_pts.append(self.world_to_screen(mission, ax, ay, shake))
            for i in range(0, len(g_pts) - 1, 2):
                pg.draw.line(surf, GHOST_LINE, g_pts[i], g_pts[i + 1], 2)

        # 6. Compare Overlay (jejak tembakan sebelumnya)
        if ctrl.compare_overlay and ctrl.previous_shot is not None:
            self._draw_shot_curve(surf, mission, ctrl.previous_shot, shake, is_previous=True)

        # 7. Lintasan RK4 Aktif
        if ctrl.active_shot is not None:
            lim = ctrl.flight_elapsed if ctrl.in_flight else None
            self._draw_shot_curve(surf, mission, ctrl.active_shot, shake, limit_t=lim, is_previous=False)

            # Proyektil saat terbang
            if ctrl.in_flight:
                _, px_w, py_w, _, _, _ = ctrl.current_projectile_state()
                px_s, py_s = self.world_to_screen(mission, px_w, py_w, shake)
                pcol = AMBER if ctrl.active_shot.step_h_m7 >= 0.9 else CYAN
                pg.draw.circle(surf, pcol, (px_s, py_s), 11, 2)
                pg.draw.circle(surf, MINT if not ctrl.active_shot.step_h_m7 >= 0.9 else GOLD, (px_s, py_s), 5)
                pg.draw.circle(surf, (255, 255, 255), (px_s, py_s), 2)

        # 8. Impact Reticle Biseksi (Modul 3) — live!
        if ctrl.live_prediction is not None:
            rx, ry = self.world_to_screen(mission, ctrl.live_prediction.x_impact, mission.target_y, shake)
            locked = ctrl.is_reticle_locked
            r_col = MINT if locked else (CORAL if ctrl.is_config_a_m3 else GOLD)
            rad_ring = 11 + int(2 * math.sin(now_s * 6.0))
            pg.draw.circle(surf, r_col, (rx, ry), rad_ring, 2)
            pg.draw.line(surf, r_col, (rx - rad_ring - 4, ry), (rx + rad_ring + 4, ry), 1)
            pg.draw.line(surf, r_col, (rx, ry - rad_ring - 4), (rx, ry + rad_ring + 4), 1)
            tag_r = f"Reticle ({'A' if ctrl.is_config_a_m3 else 'B'}): {fmt_dec(ctrl.live_prediction.x_impact, 2)} m"
            if locked:
                tag_r += " [LOCK]"
            rx_clamped = max(self.rect.left + 95, min(self.rect.right - 95, rx))
            self._txt(surf, tag_r, rx_clamped, ry + 26, 11, r_col, True, align="center")
        elif ctrl.live_error_msg:
            self._txt(surf, f"! {ctrl.live_error_msg}", self.rect.centerx, self.rect.top + 52, 13, CORAL, True, align="center")

        # 9. Aether Cannon di (0, 0) dengan laras berputar + recoil + charge indicator
        cx, cy = self.world_to_screen(mission, 0.0, 0.0, shake)
        ang_rad = math.radians(ctrl.angle_deg)
        recoil_px = vfx.recoil * 9.0
        barrel_len = 34.0 - recoil_px
        bx = cx + int(barrel_len * math.cos(ang_rad))
        by = cy - 9 - int(barrel_len * math.sin(ang_rad))
        # Base chassis
        pg.draw.rect(surf, (46, 76, 98), (cx - 20, cy - 12, 40, 14), border_radius=4)
        pg.draw.rect(surf, th.accent, (cx - 20, cy - 12, 40, 14), 1, border_radius=4)
        # Barrel
        pg.draw.line(surf, (198, 228, 238), (cx, cy - 9), (bx, by), 8)
        pg.draw.line(surf, th.accent, (cx, cy - 9), (bx, by), 2)
        pg.draw.circle(surf, th.accent, (cx, cy - 9), 7)
        pg.draw.circle(surf, PANEL_DARK, (cx, cy - 9), 3)
        # Charge bar di bawah meriam (proporsional v0)
        frac_v = (ctrl.speed - 20.0) / 55.0
        pg.draw.rect(surf, PANEL_DARK, (cx - 20, cy + 8, 40, 6), border_radius=2)
        pg.draw.rect(surf, CYAN if frac_v < 0.8 else GOLD, (cx - 20, cy + 8, max(4, int(40 * frac_v)), 6), border_radius=2)
        self._txt(surf, "Aether Cannon", cx + 4, cy + 18, 11, TEXT_MUTED, True, align="center")

        # 9b. Panduan vektor bidikan mouse saat drag di arena
        if aim_cursor is not None and not ctrl.in_flight:
            px0, py0 = cx, cy - 9
            mx, my = aim_cursor
            dist = math.hypot(mx - px0, my - py0)
            steps = max(4, int(dist / 12))
            for i in range(0, steps, 2):
                u1 = i / steps
                u2 = min(1.0, (i + 1) / steps)
                p1 = (int(px0 + (mx - px0) * u1), int(py0 + (my - py0) * u1))
                p2 = (int(px0 + (mx - px0) * u2), int(py0 + (my - py0) * u2))
                pg.draw.line(surf, CYAN, p1, p2, 2)
            pg.draw.circle(surf, CYAN, (mx, my), 7, 2)
            pg.draw.circle(surf, MINT, (mx, my), 2)
            tag_a = f"θ={fmt_dec(ctrl.angle_deg, 1)}°  v₀={fmt_dec(ctrl.speed, 1)} m/s"
            tw = self.fonts[11, True].size(tag_a)[0] + 14
            tx_b = min(self.rect.right - tw - 10, max(self.rect.left + 10, mx + 12))
            ty_b = max(self.rect.top + 46, my - 26)
            pg.draw.rect(surf, (10, 22, 36), (tx_b, ty_b, tw, 22), border_radius=5)
            pg.draw.rect(surf, CYAN, (tx_b, ty_b, tw, 22), 1, border_radius=5)
            self._txt(surf, tag_a, tx_b + tw // 2, ty_b + 3, 11, CYAN, True, align="center")

        # 10. Foreground VFX (shockwave, particles, floating text)
        vfx.draw_foreground(surf, self.fonts[18, True], self.fonts[12, True])

        # 11. Header strip arena (judul misi & indikator angin)
        self._txt(surf, f"{mission.code} · {mission.name.upper()}", self.rect.left + 16, self.rect.top + 10, 14, TEXT_PRIMARY, True)
        wind_dir = ">>>" if mission.params.wx > 0 else ("<<<" if mission.params.wx < 0 else "---")
        wind_sign = "+" if mission.params.wx > 0 else ""
        w_badge = pg.Rect(self.rect.right - 224, self.rect.top + 8, 208, 28)
        pg.draw.rect(surf, (16, 36, 54), w_badge, border_radius=6)
        pg.draw.rect(surf, CYAN if mission.params.wx >= 0 else AMBER, w_badge, 1, border_radius=6)
        self._txt(
            surf,
            f"Angin wx = {wind_sign}{fmt_dec(mission.params.wx, 1)} m/s  {wind_dir}",
            w_badge.centerx,
            w_badge.top + 5,
            12,
            CYAN if mission.params.wx >= 0 else AMBER,
            True,
            align="center",
        )

        # 12. Kartu hasil tembakan (kompak di kiri atas arena bila tidak sedang terbang)
        if ctrl.active_shot is not None and not ctrl.in_flight:
            self._draw_shot_banner(surf, ctrl.active_shot, ctrl.previous_shot if ctrl.compare_overlay else None)
        elif not ctrl.in_flight:
            self._txt(
                surf,
                "Tip: Klik/tarik di arena atau gunakan panah untuk membidik  ·  Tekan [H] untuk Bantuan",
                self.rect.left + 16,
                self.rect.top + 32,
                11,
                TEXT_MUTED,
            )

        # 13. Legend bar di dasar arena
        leg = pg.Rect(self.rect.left + 14, self.rect.bottom - 34, self.rect.w - 28, 24)
        pg.draw.rect(surf, (10, 20, 34), leg, border_radius=6)
        pg.draw.rect(surf, (38, 66, 90), leg, 1, border_radius=6)
        ly = leg.centery
        pg.draw.line(surf, CYAN, (leg.left + 12, ly), (leg.left + 34, ly), 3)
        self._txt(surf, "RK4 Halus (B)", leg.left + 40, leg.top + 4, 11, CYAN, True)
        pg.draw.line(surf, AMBER, (leg.left + 148, ly), (leg.left + 170, ly), 3)
        self._txt(surf, "RK4 Kasar (A)", leg.left + 176, leg.top + 4, 11, AMBER, True)
        pg.draw.line(surf, GHOST_LINE, (leg.left + 286, ly), (leg.left + 308, ly), 2)
        self._txt(surf, "Analitik (G)", leg.left + 314, leg.top + 4, 11, GHOST_LINE)
        pg.draw.circle(surf, MINT, (leg.left + 412, ly), 5, 2)
        self._txt(surf, "Reticle Biseksi", leg.left + 422, leg.top + 4, 11, MINT, True)
        self._txt(surf, f"Amunisi: {ctrl.ammo_left}/{mission.ammo}   |   Skor Terbaik: {ctrl.best_score}", leg.right - 12, leg.top + 4, 11, GOLD, True, align="right")

        surf.set_clip(prev_clip)
        pg.draw.rect(surf, BORDER_DIM, self.rect, 2, border_radius=10)

    def _draw_shot_banner(self, surf: pg.Surface, shot: ShotRecord, prev: ShotRecord | None) -> None:
        h_box = 92 if prev is not None else 74
        box = pg.Rect(self.rect.left + 16, self.rect.top + 44, 340, h_box)
        overlay = pg.Surface((box.w, box.h), pg.SRCALPHA)
        overlay.fill((11, 22, 36, 220))
        surf.blit(overlay, box.topleft)
        col = MINT if shot.outcome == "DIRECT HIT" else (AMBER if shot.outcome == "NEAR HIT" else CORAL)
        pg.draw.rect(surf, col, box, 2, border_radius=8)

        self._txt(surf, f"{shot.outcome}  ({shot.preset_label})", box.left + 12, box.top + 8, 13, col, True)
        self._txt(
            surf,
            f"x_hit = {fmt_dec(shot.impact_x, 3)} m  |  Selisih = {fmt_dec(shot.target_offset, 3)} m",
            box.left + 12,
            box.top + 30,
            11,
            TEXT_PRIMARY,
        )
        self._txt(
            surf,
            f"RK4: {shot.trajectory.steps} langkah (h={fmt_dec(shot.step_h_m7, 2)} s) | Galat maks {fmt_dec(shot.trajectory.max_error, 5)} m",
            box.left + 12,
            box.top + 49,
            11,
            TEXT_MUTED,
        )
        if prev is not None:
            self._txt(
                surf,
                f"Pembanding ({prev.preset_label}): x_hit={fmt_dec(prev.impact_x, 2)} m | Galat={fmt_dec(prev.trajectory.max_error, 4)} m",
                box.left + 12,
                box.top + 69,
                10,
                AMBER,
                True,
            )
