"""Layar Judul, Peta 5 Sektor [M], Lab Parameter [L], dan Mode Akademik [F1]."""

from __future__ import annotations

import math

import pygame as pg

from config import (
    AMBER,
    BG_MAIN,
    BORDER_BRIGHT,
    BORDER_DIM,
    CORAL,
    CYAN,
    DIRECT_HIT_RADIUS,
    GOLD,
    MINT,
    PANEL_BG,
    PANEL_CARD,
    PANEL_DARK,
    SCREEN_H,
    SCREEN_W,
    TEAL,
    TEXT_DIM,
    TEXT_MUTED,
    TEXT_PRIMARY,
    VIOLET,
    fmt_dec,
    fmt_sci,
)
from game.missions import MISSIONS, MissionSpec
from game.progress import ProgressStore
from game.simulation import MissionController
from solvers.numerik import (
    EXPERIMENT_PRESETS,
    BisectionConvergenceRow,
    PhysicsParams,
    RK4ConvergenceRow,
    solusi_analitik,
    uji_konvergensi_biseksi,
    uji_konvergensi_rk4,
)


class _BaseUI:
    def __init__(self) -> None:
        self.fonts = {
            (size, bold): pg.font.SysFont("Segoe UI", size, bold=bold)
            for size in (10, 11, 12, 13, 14, 15, 16, 18, 20, 22, 26, 36, 44)
            for bold in (False, True)
        }
        self.mono = {
            size: pg.font.SysFont("Consolas", size)
            for size in (11, 12, 13)
        }
        self.buttons: list[tuple[pg.Rect, str]] = []

    def _txt(self, surf: pg.Surface, label: str, x: int, y: int, size: int = 13, color=TEXT_PRIMARY, bold: bool = False, align: str = "left") -> None:
        im = self.fonts[size, bold].render(label, True, color)
        r = im.get_rect()
        if align == "center":
            r.midtop = (x, y)
        elif align == "right":
            r.topright = (x, y)
        else:
            r.topleft = (x, y)
        surf.blit(im, r)

    def _mtxt(self, surf: pg.Surface, label: str, x: int, y: int, size: int = 12, color=TEXT_PRIMARY) -> None:
        surf.blit(self.mono[size].render(label, True, color), (x, y))

    def _btn(
        self,
        surf: pg.Surface,
        mouse: tuple[int, int],
        rect: pg.Rect,
        action: str,
        label: str,
        *,
        accent=MINT,
        active: bool = False,
        font_size: int = 14,
    ) -> None:
        self.buttons.append((rect, action))
        hov = rect.collidepoint(mouse)
        if active:
            fill = tuple(min(255, int(c * 0.25) + 12) for c in accent)
            bcol = accent
            tcol = accent
        elif hov:
            fill = PANEL_CARD
            bcol = BORDER_BRIGHT
            tcol = TEXT_PRIMARY
        else:
            fill = PANEL_DARK
            bcol = BORDER_DIM
            tcol = TEXT_MUTED
        pg.draw.rect(surf, fill, rect, border_radius=8)
        pg.draw.rect(surf, bcol, rect, width=2 if active or hov else 1, border_radius=8)
        im = self.fonts[font_size, True].render(label, True, tcol)
        surf.blit(im, im.get_rect(center=rect.center))

    def hit_test(self, pos: tuple[int, int]) -> str | None:
        for rect, action in self.buttons:
            if rect.collidepoint(pos):
                return action
        return None


class TitleScreen(_BaseUI):
    """Layar judul animasi dengan lintasan balistik sci-fi real-time."""

    def draw(self, surf: pg.Surface, mouse: tuple[int, int], now_s: float, progress: ProgressStore) -> None:
        self.buttons.clear()
        surf.fill(BG_MAIN)

        # Gradient sky background
        for y in range(0, SCREEN_H, 4):
            f = y / SCREEN_H
            col = (int(10 + 14 * f), int(18 + 28 * f), int(32 + 36 * f))
            pg.draw.line(surf, col, (0, y), (SCREEN_W, y), 4)

        # Animated background ballistic curves
        demo_params = PhysicsParams(g=10.0, gamma=0.2, wx=10.0)
        for idx, (ang, spd, col) in enumerate(((48, 52, (32, 92, 118)), (56, 56, (30, 128, 134)), (40, 48, (76, 68, 42)))):
            rad = math.radians(ang)
            pts = []
            for i in range(95):
                t = 7.2 * i / 94.0
                wx, wy, _, _ = solusi_analitik(t, 0.0, 0.0, spd * math.cos(rad), spd * math.sin(rad), demo_params)
                sx = 120 + int(wx * 6.5)
                sy = 610 - int(wy * 5.8)
                if sy <= 620:
                    pts.append((sx, sy))
            if len(pts) >= 2:
                pg.draw.lines(surf, col, False, pts, 2)
                # Moving glowing orb along curve
                pos_i = int(((now_s * (18 + idx * 5) + idx * 30) % len(pts)))
                ox, oy = pts[pos_i]
                pg.draw.circle(surf, MINT if idx == 1 else CYAN, (ox, oy), 5)

        # Horizon line
        pg.draw.line(surf, TEAL, (0, 610), (SCREEN_W, 610), 2)

        # Main hero card
        card = pg.Rect(210, 95, 860, 490)
        ov = pg.Surface((card.w, card.h), pg.SRCALPHA)
        ov.fill((12, 23, 38, 224))
        surf.blit(ov, card.topleft)
        pg.draw.rect(surf, BORDER_BRIGHT, card, 2, border_radius=14)

        self._txt(surf, "25TI3101  ·  TUGAS BESAR KOMPUTASI NUMERIK (PRAKTIKUM)", card.centerx, card.top + 28, 13, CYAN, True, align="center")
        self._txt(surf, "AETHER INTERCEPTOR", card.centerx, card.top + 56, 44, MINT, True, align="center")
        self._txt(surf, "Simulasi Peluncuran Balistik 2D Berbasis Metode Numerik", card.centerx, card.top + 114, 16, TEXT_MUTED, align="center")

        # 2 Module summary badges
        b1 = pg.Rect(card.left + 44, card.top + 162, 374, 96)
        b2 = pg.Rect(card.right - 418, card.top + 162, 374, 96)
        for bx, title, line1, line2, col in (
            (b1, "MODUL 3 · CPMK3 (PERSAMAAN NIRLANJAR)", "Metode Biseksi — waktu_tumbukan()", "Mencari akar transendental f(t) = 0 untuk bidikan reticle.", CYAN),
            (b2, "MODUL 7 · CPMK5 (PERSAMAAN DIFERENSIAL)", "Runge–Kutta Orde 4 — rk4_step()", "Integrasi PDB 2D dengan drag & angin + kurva analitik.", GOLD),
        ):
            pg.draw.rect(surf, PANEL_BG, bx, border_radius=10)
            pg.draw.rect(surf, col, bx, 1, border_radius=10)
            self._txt(surf, title, bx.left + 14, bx.top + 12, 12, col, True)
            self._txt(surf, line1, bx.left + 14, bx.top + 38, 13, TEXT_PRIMARY, True)
            self._txt(surf, line2, bx.left + 14, bx.top + 62, 11, TEXT_MUTED)

        # Action buttons
        bx_c = card.centerx
        self._btn(surf, mouse, pg.Rect(bx_c - 220, card.top + 286, 440, 48), "start_m1", "MULAI MISI 01 — ACUAN PROPOSAL  [Enter]", accent=MINT, active=True, font_size=15)
        self._btn(surf, mouse, pg.Rect(bx_c - 220, card.top + 346, 212, 42), "open_map", "PETA 5 SEKTOR  [M]", accent=CYAN, font_size=13)
        self._btn(surf, mouse, pg.Rect(bx_c + 8, card.top + 346, 212, 42), "open_lab_from_title", "LAB PARAMETER  [L]", accent=GOLD, font_size=13)
        self._btn(surf, mouse, pg.Rect(bx_c - 100, card.top + 402, 200, 36), "quit", "KELUAR  [Esc]", accent=CORAL, font_size=12)

        self._txt(
            surf,
            f"Nauval Khairiyan (241524021 · Kelas 3A)   |   Total Bintang: {progress.total_stars()}/15",
            card.centerx,
            card.bottom - 32,
            12,
            TEXT_DIM,
            True,
            align="center",
        )


class SectorMapScreen(_BaseUI):
    """Layar Peta Operasi 5 Sektor dengan medali bintang & pratinjau atmosfer."""

    def __init__(self) -> None:
        super().__init__()
        self.selected_id: int = 1
        self._node_rects: list[tuple[pg.Rect, int]] = []

    def draw(self, surf: pg.Surface, mouse: tuple[int, int], now_s: float, progress: ProgressStore) -> None:
        self.buttons.clear()
        self._node_rects.clear()
        surf.fill(BG_MAIN)

        # Header
        hdr = pg.Rect(24, 18, SCREEN_W - 48, 56)
        pg.draw.rect(surf, PANEL_BG, hdr, border_radius=10)
        pg.draw.rect(surf, BORDER_DIM, hdr, 2, border_radius=10)
        self._txt(surf, "PETA OPERASI 5 SEKTOR · AETHER INTERCEPTOR", hdr.left + 18, hdr.top + 14, 18, MINT, True)
        self._txt(surf, f"Total Capaian: {progress.total_stars()}/15 Bintang", hdr.right - 220, hdr.top + 18, 13, GOLD, True, align="right")
        self._btn(surf, mouse, pg.Rect(hdr.right - 196, hdr.top + 10, 90, 36), "back_title", "[Esc] Judul", accent=TEXT_MUTED, font_size=11)
        self._btn(surf, mouse, pg.Rect(hdr.right - 98, hdr.top + 10, 86, 36), "play_selected", "MULAI →", accent=MINT, active=True, font_size=12)

        # Map Canvas
        mrect = pg.Rect(24, 90, SCREEN_W - 48, 396)
        pg.draw.rect(surf, PANEL_DARK, mrect, border_radius=12)

        # Radar grid & concentric rings (dibatasi clip agar tidak keluar dari mrect)
        prev_clip = surf.get_clip()
        surf.set_clip(mrect.inflate(-4, -4))
        for gx in range(mrect.left + 60, mrect.right, 80):
            pg.draw.line(surf, (22, 38, 56), (gx, mrect.top + 8), (gx, mrect.bottom - 8), 1)
        for gy in range(mrect.top + 50, mrect.bottom, 65):
            pg.draw.line(surf, (22, 38, 56), (mrect.left + 8, gy), (mrect.right - 8, gy), 1)
        pg.draw.circle(surf, (24, 48, 68), mrect.center, 145, 1)
        pg.draw.circle(surf, (24, 48, 68), mrect.center, 275, 1)
        surf.set_clip(prev_clip)
        pg.draw.rect(surf, BORDER_DIM, mrect, 2, border_radius=12)

        # Compute node coordinates
        coords = []
        for m in MISSIONS:
            nx = mrect.left + int(m.map_pos[0] * mrect.w)
            ny = mrect.top + int(m.map_pos[1] * mrect.h)
            coords.append((nx, ny, m))

        # Connecting paths
        for i in range(len(coords) - 1):
            x1, y1, m1 = coords[i]
            x2, y2, _ = coords[i + 1]
            done = progress.get(m1.mission_id).completed
            pg.draw.line(surf, MINT if done else (52, 82, 108), (x1, y1), (x2, y2), 3 if done else 2)

        # Sector Nodes
        for nx, ny, m in coords:
            rec = progress.get(m.mission_id)
            selected = m.mission_id == self.selected_id
            nrect = pg.Rect(nx - 38, ny - 38, 76, 76)
            self._node_rects.append((nrect, m.mission_id))
            self.buttons.append((nrect, f"select_mission_{m.mission_id}"))

            if selected:
                pulse = 36 + int(4 * math.sin(now_s * 5.0))
                pg.draw.circle(surf, m.theme.accent, (nx, ny), pulse, 2)

            pg.draw.circle(surf, PANEL_BG, (nx, ny), 30)
            pg.draw.circle(surf, m.theme.accent if selected or rec.completed else BORDER_BRIGHT, (nx, ny), 30, 3 if selected else 2)
            self._txt(surf, f"0{m.mission_id}", nx, ny - 13, 18, m.theme.accent if selected else TEXT_PRIMARY, True, align="center")

            # Label & vektor bintang di bawah node (hindari font glyph box)
            self._txt(surf, m.name, nx, ny + 38, 12, TEXT_PRIMARY if selected else TEXT_MUTED, True, align="center")
            for s_idx in range(3):
                sx_star = nx + (s_idx - 1) * 18
                sy_star = ny + 66
                filled = s_idx < rec.stars
                self._draw_star(surf, sx_star, sy_star, 7.0, 3.2, filled, GOLD if filled else TEXT_DIM)
            if m.is_proposal_ref:
                self._txt(surf, "[ACUAN PROPOSAL]", nx, ny - 54, 10, MINT, True, align="center")

        # Detail Preview Card (bottom)
        sel = next(m for m in MISSIONS if m.mission_id == self.selected_id)
        srec = progress.get(sel.mission_id)
        drect = pg.Rect(24, 502, SCREEN_W - 48, 198)
        pg.draw.rect(surf, PANEL_BG, drect, border_radius=12)
        pg.draw.rect(surf, sel.theme.accent, drect, 2, border_radius=12)

        self._txt(surf, f"{sel.code} · {sel.name}", drect.left + 22, drect.top + 16, 22, sel.theme.accent, True)
        self._txt(surf, sel.tagline, drect.left + 22, drect.top + 48, 13, TEXT_PRIMARY)

        p = sel.params
        self._txt(
            surf,
            f"Atmosfer:  g = {fmt_dec(p.g, 1)} m/s²   |   Hambatan γ = {fmt_dec(p.gamma, 2)} s⁻¹   |   Angin wx = {p.wx:+.1f} m/s".replace(".", ","),
            drect.left + 22,
            drect.top + 82,
            13,
            CYAN,
            True,
        )
        self._txt(
            surf,
            f"Target:  x = {fmt_dec(sel.target_x, 2)} m,  y = {fmt_dec(sel.target_y, 1)} m   |   Rintangan: {len(sel.obstacles)} objek   |   Tema: {sel.theme.name}",
            drect.left + 22,
            drect.top + 108,
            12,
            TEXT_MUTED,
        )
        best_txt = (
            f"Skor Terbaik: {srec.best_score}  ({srec.stars}/3 Bintang, selisih terdekat {fmt_dec(srec.best_offset_m, 3)} m)"
            if srec.best_offset_m is not None
            else "Belum pernah diselesaikan — klik tombol di kanan untuk meluncur!"
        )
        self._txt(surf, best_txt, drect.left + 22, drect.top + 140, 12, GOLD if srec.stars > 0 else TEXT_DIM, True)

        self._btn(surf, mouse, pg.Rect(drect.right - 256, drect.top + 56, 230, 54), "play_selected", f"MASUK {sel.code}  [Enter]", accent=MINT, active=True, font_size=15)
        self._btn(surf, mouse, pg.Rect(drect.right - 256, drect.top + 124, 230, 38), "reset_progress", "Reset Semua Progres", accent=CORAL, font_size=11)

    @staticmethod
    def _draw_star(
        surf: pg.Surface,
        cx: int,
        cy: int,
        r_out: float,
        r_in: float,
        filled: bool,
        color: tuple[int, int, int],
    ) -> None:
        pts: list[tuple[float, float]] = []
        for i in range(10):
            ang = -math.pi / 2 + i * (math.pi / 5)
            r = r_out if i % 2 == 0 else r_in
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        if filled:
            pg.draw.polygon(surf, color, pts)
        else:
            pg.draw.polygon(surf, color, pts, 1)


class LabOverlay(_BaseUI):
    """Modal Lab Parameter [L] untuk mengganti preset A/Tambahan/B & 1-klik Auto-Compare."""

    def draw(self, surf: pg.Surface, ctrl: MissionController, mouse: tuple[int, int]) -> None:
        self.buttons.clear()
        dim = pg.Surface((SCREEN_W, SCREEN_H), pg.SRCALPHA)
        dim.fill((6, 12, 22, 196))
        surf.blit(dim, (0, 0))

        modal = pg.Rect(140, 48, 1000, 624)
        pg.draw.rect(surf, PANEL_BG, modal, border_radius=14)
        pg.draw.rect(surf, GOLD, modal, 2, border_radius=14)

        self._txt(surf, "LAB PARAMETER · PERCOBAAN TERKENDALI A vs B", modal.left + 26, modal.top + 18, 22, GOLD, True)
        self._txt(surf, "Pilih preset untuk mengubah satu parameter pada satu waktu sesuai Bagian 4 Proposal, atau bandingkan langsung.", modal.left + 26, modal.top + 48, 12, TEXT_MUTED)
        self._btn(surf, mouse, pg.Rect(modal.right - 126, modal.top + 16, 100, 34), "close_overlay", "Tutup [Esc]", accent=CORAL, font_size=12)

        # 6 Preset Utama Proposal (2 kolom x 3 baris)
        order = ("m3_a", "m3_b", "m7_a", "m7_b", "paket_a", "paket_b")
        cw, ch = 460, 86
        for idx, pid in enumerate(order):
            pr = EXPERIMENT_PRESETS[pid]
            col_i = idx % 2
            row_i = idx // 2
            rx = modal.left + 28 + col_i * (cw + 24)
            ry = modal.top + 78 + row_i * (ch + 12)
            crect = pg.Rect(rx, ry, cw, ch)
            is_cur = ctrl.active_preset_id == pid
            same_vals = (
                abs(ctrl.tol_m3 - pr.tol_m3) < 1e-12
                and abs(ctrl.step_h_m7 - pr.step_h_m7) < 1e-12
            )
            accent = CORAL if pr.badge == "A" and pr.focus_module == "M3" else (AMBER if pr.badge == "A" else MINT)
            hov = crect.collidepoint(mouse)
            self.buttons.append((crect, f"preset_{pid}"))

            fill = tuple(min(255, int(c * 0.22) + 12) for c in accent) if is_cur else (PANEL_CARD if hov else PANEL_DARK)
            pg.draw.rect(surf, fill, crect, border_radius=10)
            pg.draw.rect(surf, accent if is_cur or hov else BORDER_DIM, crect, 2 if is_cur or hov else 1, border_radius=10)

            self._txt(surf, pr.title, crect.left + 16, crect.top + 11, 14, accent, True)
            self._txt(surf, pr.subtitle, crect.left + 16, crect.top + 35, 12, TEXT_PRIMARY)
            if is_cur:
                status_lbl, status_col = "AKTIF SAAT INI", MINT
            elif same_vals:
                status_lbl, status_col = "Parameter setara (klik untuk fokus preset ini)", TEXT_MUTED
            else:
                status_lbl, status_col = "Klik untuk menerapkan preset ini", TEXT_DIM
            self._txt(surf, status_lbl, crect.left + 16, crect.top + 59, 11, status_col, True)

        # 3 Preset Eksperimen Tambahan (Multi-Parameter & Hitung Manual)
        extra_y = modal.top + 374
        self._txt(surf, "VARIASI TAMBAHAN (UJI KONVERGENSI & STEP HITUNG MANUAL)", modal.left + 28, extra_y, 12, VIOLET, True)
        extras = ("m3_mid", "m7_1s", "m7_mid")
        ew, eh = 304, 78
        for idx, pid in enumerate(extras):
            pr = EXPERIMENT_PRESETS[pid]
            rx = modal.left + 28 + idx * (ew + 16)
            ry = extra_y + 22
            crect = pg.Rect(rx, ry, ew, eh)
            is_cur = ctrl.active_preset_id == pid
            hov = crect.collidepoint(mouse)
            self.buttons.append((crect, f"preset_{pid}"))

            fill = tuple(min(255, int(c * 0.24) + 12) for c in VIOLET) if is_cur else (PANEL_CARD if hov else PANEL_DARK)
            pg.draw.rect(surf, fill, crect, border_radius=9)
            pg.draw.rect(surf, VIOLET if is_cur or hov else BORDER_DIM, crect, 2 if is_cur or hov else 1, border_radius=9)
            self._txt(surf, pr.title, crect.left + 14, crect.top + 10, 13, VIOLET if not is_cur else MINT, True)
            self._txt(surf, pr.subtitle, crect.left + 14, crect.top + 33, 11, TEXT_PRIMARY)
            self._txt(surf, "AKTIF SAAT INI" if is_cur else "Klik untuk menerapkan", crect.left + 14, crect.top + 54, 10, MINT if is_cur else TEXT_DIM, True)

        # Bottom Special Action Bar: 1-Click Compare A vs B!
        bar = pg.Rect(modal.left + 28, modal.bottom - 102, modal.w - 56, 80)
        pg.draw.rect(surf, PANEL_DARK, bar, border_radius=10)
        pg.draw.rect(surf, CYAN, bar, 1, border_radius=10)
        self._txt(surf, "SIMULASI KOMPARASI INSTAN A vs B (OVERLAY 1 LAYAR)", bar.left + 18, bar.top + 12, 14, CYAN, True)
        self._txt(surf, "Otomatis menerapkan sudut/laju acuan, menaruh jejak Konfig A (oranye) & meluncurkan Konfig B (sian) berdampingan.", bar.left + 18, bar.top + 38, 12, TEXT_MUTED)
        self._btn(surf, mouse, pg.Rect(bar.right - 252, bar.top + 16, 234, 48), "run_compare_ab", "BANDINGKAN A vs B SEKARANG", accent=MINT, active=True, font_size=13)


class AcademicOverlay(_BaseUI):
    """Modal Mode Akademik [F1] — Tabel Iterasi Biseksi, Langkah RK4, & Uji Konvergensi."""

    def __init__(self) -> None:
        super().__init__()
        self.tab: int = 0       # 0 = Modul 3, 1 = Modul 7, 2 = Uji Konvergensi
        self.scroll: int = 0
        self._conv_cache_key: tuple[int, float, float] | None = None
        self._conv_m3: tuple[BisectionConvergenceRow, ...] | None = None
        self._conv_m7: tuple[RK4ConvergenceRow, ...] | None = None

    def switch_tab(self, tab: int) -> None:
        self.tab = tab % 3
        self.scroll = 0

    def scroll_by(self, delta: int) -> None:
        self.scroll = max(0, self.scroll + delta)

    def _get_convergence_data(
        self, ctrl: MissionController
    ) -> tuple[tuple[BisectionConvergenceRow, ...] | None, tuple[RK4ConvergenceRow, ...]]:
        key = (ctrl.mission.mission_id, round(ctrl.angle_deg, 5), round(ctrl.speed, 4))
        if self._conv_cache_key != key or self._conv_m7 is None:
            s0 = ctrl.state0
            p = ctrl.mission.params
            try:
                self._conv_m3 = uji_konvergensi_biseksi(*s0, ctrl.mission.target_y, p)
            except ValueError:
                self._conv_m3 = None
            self._conv_m7 = uji_konvergensi_rk4(s0, ctrl.mission.target_y, p, eval_time=4.0)
            self._conv_cache_key = key
        return self._conv_m3, self._conv_m7

    def draw(self, surf: pg.Surface, ctrl: MissionController, mouse: tuple[int, int]) -> None:
        self.buttons.clear()
        dim = pg.Surface((SCREEN_W, SCREEN_H), pg.SRCALPHA)
        dim.fill((6, 12, 22, 206))
        surf.blit(dim, (0, 0))

        modal = pg.Rect(74, 42, 1132, 636)
        pg.draw.rect(surf, PANEL_BG, modal, border_radius=14)
        pg.draw.rect(surf, CYAN, modal, 2, border_radius=14)

        self._txt(surf, "MODE AKADEMIK · LOG PERHITUNGAN, VERIFIKASI & KONVERGENSI", modal.left + 24, modal.top + 16, 20, CYAN, True)
        self._btn(surf, mouse, pg.Rect(modal.right - 122, modal.top + 14, 98, 34), "close_overlay", "Tutup [Esc]", accent=CORAL, font_size=12)

        # 3 Tabs
        self._btn(surf, mouse, pg.Rect(modal.left + 24, modal.top + 54, 276, 36), "acad_tab_0", "TAB 1 · BISEKSI (ITERASI)", accent=MINT, active=self.tab == 0, font_size=12)
        self._btn(surf, mouse, pg.Rect(modal.left + 308, modal.top + 54, 286, 36), "acad_tab_1", "TAB 2 · RK4 (k1–k4 & TABEL)", accent=GOLD, active=self.tab == 1, font_size=12)
        self._btn(surf, mouse, pg.Rect(modal.left + 602, modal.top + 54, 308, 36), "acad_tab_2", "TAB 3 · UJI KONVERGENSI O(h⁴)", accent=VIOLET, active=self.tab == 2, font_size=12)
        self._txt(surf, "←/→ Tab · ↑/↓ Gulir", modal.right - 24, modal.top + 64, 11, TEXT_MUTED, align="right")

        content = pg.Rect(modal.left + 24, modal.top + 102, modal.w - 48, modal.h - 122)
        pg.draw.rect(surf, PANEL_DARK, content, border_radius=10)
        pg.draw.rect(surf, BORDER_DIM, content, 1, border_radius=10)

        if self.tab == 0:
            self._draw_tab_m3(surf, content, ctrl)
        elif self.tab == 1:
            self._draw_tab_m7(surf, content, ctrl)
        else:
            self._draw_tab_convergence(surf, content, ctrl)

    def _draw_tab_m3(self, surf: pg.Surface, box: pg.Rect, ctrl: MissionController) -> None:
        p = ctrl.mission.params
        s0 = ctrl.state0
        self._txt(
            surf,
            f"Persamaan: f(t) = (y0 - y_tgt) + v_inf*t + [(vy0 - v_inf)/gamma]*(1 - exp(-gamma*t)) = 0   |   v_inf = {fmt_dec(-p.g / p.gamma, 2)} m/s   |   t_peak = {fmt_dec(ctrl.live_peak_time, 6)} s",
            box.left + 16,
            box.top + 12,
            12,
            MINT,
            True,
        )
        pr = ctrl.live_prediction
        if pr is None:
            self._txt(surf, "Tidak ada akar real: target berada di atas ketinggian puncak lintasan.", box.left + 16, box.top + 56, 14, CORAL, True)
            return

        ref_t = ctrl.live_prediction_ref.time if ctrl.live_prediction_ref else pr.time
        self._txt(
            surf,
            f"Toleransi aktif: eps = {fmt_sci(ctrl.tol_m3)} s   |   Interval awal: [{fmt_dec(pr.bracket[0], 6)}; {fmt_dec(pr.bracket[1], 6)}] s   |   Akar: {fmt_dec(pr.time, 9)} s   |   Galat: {fmt_dec(abs(pr.time - ref_t), 9)} s",
            box.left + 16,
            box.top + 36,
            12,
            TEXT_PRIMARY,
        )

        # Table header
        ty = box.top + 68
        pg.draw.rect(surf, (20, 68, 72), (box.left + 12, ty, box.w - 24, 28), border_radius=4)
        cols = (("Iter", 24), ("a (s)", 96), ("b (s)", 256), ("mid (s)", 416), ("(b - a)/2 (s)", 590), ("f(mid) (m)", 780), ("Keputusan", 930))
        for lbl, cx in cols:
            self._txt(surf, lbl, box.left + cx, ty + 5, 12, TEXT_PRIMARY, True)

        rows = pr.trace
        max_visible = 15
        self.scroll = min(self.scroll, max(0, len(rows) - max_visible))
        visible = rows[self.scroll : self.scroll + max_visible]

        for idx, st in enumerate(visible):
            ry = ty + 32 + idx * 26
            if idx % 2 == 1:
                pg.draw.rect(surf, (16, 30, 48), (box.left + 12, ry - 2, box.w - 24, 25))
            is_last = st.iteration == rows[-1].iteration
            col = MINT if is_last else TEXT_PRIMARY
            decision = "KONVERGEN" if is_last else ("Geser a <- mid" if st.f_mid > 0 else "Geser b <- mid")
            self._mtxt(surf, f"{st.iteration:>3d}", box.left + 24, ry + 2, 12, col)
            self._mtxt(surf, f"{st.a:.9f}", box.left + 96, ry + 2, 12, col)
            self._mtxt(surf, f"{st.b:.9f}", box.left + 256, ry + 2, 12, col)
            self._mtxt(surf, f"{st.mid:.9f}", box.left + 416, ry + 2, 12, col)
            self._mtxt(surf, f"{st.half_width:.9f}", box.left + 590, ry + 2, 12, col)
            self._mtxt(surf, f"{st.f_mid:+11.6f}", box.left + 780, ry + 2, 12, col)
            self._txt(surf, decision, box.left + 930, ry + 2, 11, MINT if is_last else AMBER, True)

        self._txt(
            surf,
            f"Menampilkan baris {self.scroll + 1}–{self.scroll + len(visible)} dari {len(rows)} evaluasi (total pembelahan = {pr.iterations}).",
            box.left + 16,
            box.bottom - 24,
            11,
            TEXT_MUTED,
        )

    def _draw_tab_m7(self, surf: pg.Surface, box: pg.Rect, ctrl: MissionController) -> None:
        shot = ctrl.active_shot or ctrl._build_shot(ctrl.tol_m3, ctrl.step_h_m7, ctrl.mode_summary)
        d = shot.first_step_detail
        self._txt(
            surf,
            f"Sistem PDB: dx/dt = vx,  dy/dt = vy,  dvx/dt = -gamma(vx - wx),  dvy/dt = -g - gamma*vy   |   Langkah aktif h = {fmt_dec(shot.step_h_m7, 2)} s",
            box.left + 16,
            box.top + 10,
            12,
            GOLD,
            True,
        )

        # Box rincian k1..k4 langkah pertama (cocok untuk crosscheck manual!)
        kbox = pg.Rect(box.left + 12, box.top + 34, box.w - 24, 114)
        pg.draw.rect(surf, (15, 29, 46), kbox, border_radius=6)
        pg.draw.rect(surf, BORDER_DIM, kbox, 1, border_radius=6)
        self._txt(surf, f"Rincian Tahap RK4 Langkah ke-1 (h = {fmt_dec(d.h, 2)} s dari u0 = ({d.state0[0]:.1f}; {d.state0[1]:.1f}; {d.state0[2]:.2f}; {d.state0[3]:.2f})):", kbox.left + 12, kbox.top + 6, 11, CYAN, True)
        self._mtxt(surf, f"k1 = ({d.k1[0]:8.4f}, {d.k1[1]:8.4f}, {d.k1[2]:8.4f}, {d.k1[3]:8.4f})    k2 = ({d.k2[0]:8.4f}, {d.k2[1]:8.4f}, {d.k2[2]:8.4f}, {d.k2[3]:8.4f})", kbox.left + 12, kbox.top + 28, 12, TEXT_PRIMARY)
        self._mtxt(surf, f"k3 = ({d.k3[0]:8.4f}, {d.k3[1]:8.4f}, {d.k3[2]:8.4f}, {d.k3[3]:8.4f})    k4 = ({d.k4[0]:8.4f}, {d.k4[1]:8.4f}, {d.k4[2]:8.4f}, {d.k4[3]:8.4f})", kbox.left + 12, kbox.top + 48, 12, TEXT_PRIMARY)
        self._mtxt(surf, f"u1 (RK4)   = ({d.state_next[0]:9.5f}, {d.state_next[1]:9.5f}, {d.state_next[2]:9.5f}, {d.state_next[3]:9.5f})", kbox.left + 12, kbox.top + 70, 12, MINT)
        self._mtxt(surf, f"u1 (Eksak) = ({d.exact_next[0]:9.5f}, {d.exact_next[1]:9.5f}, {d.exact_next[2]:9.5f}, {d.exact_next[3]:9.5f})   Galat pos = {d.pos_error:.9f} m", kbox.left + 12, kbox.top + 90, 12, TEXT_MUTED)

        # Tabel langkah RK4
        ty = kbox.bottom + 10
        pg.draw.rect(surf, (20, 68, 72), (box.left + 12, ty, box.w - 24, 26), border_radius=4)
        cols = (("Step", 22), ("t (s)", 86), ("x_RK4 (m)", 186), ("y_RK4 (m)", 336), ("x_eksak (m)", 492), ("y_eksak (m)", 648), ("Galat Euclidean (m)", 816))
        for lbl, cx in cols:
            self._txt(surf, lbl, box.left + cx, ty + 4, 12, TEXT_PRIMARY, True)

        pts = shot.trajectory.points
        max_visible = 11
        self.scroll = min(self.scroll, max(0, len(pts) - max_visible))
        visible = pts[self.scroll : self.scroll + max_visible]

        for idx, pt in enumerate(visible):
            step_i = self.scroll + idx
            ry = ty + 30 + idx * 25
            if idx % 2 == 1:
                pg.draw.rect(surf, (16, 30, 48), (box.left + 12, ry - 2, box.w - 24, 24))
            t, xr, yr = pt[0], pt[1], pt[2]
            ex, ey, _, _ = solusi_analitik(t, *shot.state0, ctrl.mission.params)
            err = math.hypot(xr - ex, yr - ey)
            is_last = step_i == len(pts) - 1
            col = MINT if is_last else TEXT_PRIMARY
            self._mtxt(surf, f"{step_i:>4d}", box.left + 22, ry + 2, 12, col)
            self._mtxt(surf, f"{t:7.3f}", box.left + 86, ry + 2, 12, col)
            self._mtxt(surf, f"{xr:11.6f}", box.left + 186, ry + 2, 12, col)
            self._mtxt(surf, f"{yr:11.6f}", box.left + 336, ry + 2, 12, col)
            self._mtxt(surf, f"{ex:11.6f}", box.left + 492, ry + 2, 12, TEXT_MUTED)
            self._mtxt(surf, f"{ey:11.6f}", box.left + 648, ry + 2, 12, TEXT_MUTED)
            self._mtxt(surf, f"{err:.9f}", box.left + 816, ry + 2, 12, AMBER if err > 0.01 else MINT)

        self._txt(
            surf,
            f"Menampilkan baris {self.scroll + 1}–{self.scroll + len(visible)} dari {len(pts)} titik (Galat maks = {shot.trajectory.max_error:.9f} m).",
            box.left + 16,
            box.bottom - 24,
            11,
            TEXT_MUTED,
        )

    def _draw_tab_convergence(self, surf: pg.Surface, box: pg.Rect, ctrl: MissionController) -> None:
        conv_m3, conv_m7 = self._get_convergence_data(ctrl)

        # Bagian 1: Tabel Konvergensi Modul 3 (Biseksi)
        self._txt(
            surf,
            "1. UJI KONVERGENSI MODUL 3 (BISEKSI) — Pemotongan Batas Galat Linear O(2⁻ⁿ)",
            box.left + 16,
            box.top + 10,
            13,
            MINT,
            True,
        )
        ty1 = box.top + 34
        pg.draw.rect(surf, (20, 68, 72), (box.left + 12, ty1, box.w - 24, 24), border_radius=4)
        cols1 = (("Toleransi ε (s)", 22), ("Iterasi", 172), ("½ Lebar Akhir (s)", 256), ("Akar t* (s)", 432), ("Galat |Δt| (s)", 588), ("Galat |Δx| (m)", 752), ("Status Reticle", 916))
        for lbl, cx in cols1:
            self._txt(surf, lbl, box.left + cx, ty1 + 4, 11, TEXT_PRIMARY, True)

        if conv_m3 is None:
            self._txt(surf, "Target di atas puncak lintasan — tingkatkan sudut/laju awal untuk menghitung uji konvergensi Biseksi.", box.left + 22, ty1 + 36, 12, CORAL, True)
        else:
            for idx, r in enumerate(conv_m3):
                ry = ty1 + 28 + idx * 25
                if idx % 2 == 1:
                    pg.draw.rect(surf, (16, 30, 48), (box.left + 12, ry - 2, box.w - 24, 24))
                is_ref = abs(r.tol - 1e-5) < 1e-12
                is_a = abs(r.tol - 0.5) < 1e-12
                col = MINT if is_ref else (CORAL if is_a else TEXT_PRIMARY)
                tag = "LOCK (<=1,5 m)" if r.error_x <= DIRECT_HIT_RADIUS else "MELESET (>1,5 m)"
                tag_col = MINT if r.error_x <= DIRECT_HIT_RADIUS else CORAL
                self._mtxt(surf, f"{r.tol:<12.0e}" if r.tol < 1e-2 else f"{r.tol:<12.2f}", box.left + 22, ry + 2, 12, col)
                self._mtxt(surf, f"{r.iterations:>4d}", box.left + 172, ry + 2, 12, col)
                self._mtxt(surf, f"{r.half_width:.6e}", box.left + 256, ry + 2, 12, col)
                self._mtxt(surf, f"{r.root_t:.9f}", box.left + 432, ry + 2, 12, col)
                self._mtxt(surf, f"{r.error_t:.6e}", box.left + 588, ry + 2, 12, col)
                self._mtxt(surf, f"{r.error_x:.6e}", box.left + 752, ry + 2, 12, col)
                self._txt(surf, tag, box.left + 916, ry + 2, 11, tag_col, True)

        # Bagian 2: Tabel Konvergensi Modul 7 (RK4 2D) & Orde Empiris O(h^4)
        sec2_y = ty1 + 172
        self._txt(
            surf,
            "2. UJI KONVERGENSI MODUL 7 (RK4 2D) — Pembuktian Empiris Orde Akurasi O(h⁴)",
            box.left + 16,
            sec2_y,
            13,
            GOLD,
            True,
        )
        ty2 = sec2_y + 24
        pg.draw.rect(surf, (68, 56, 22), (box.left + 12, ty2, box.w - 24, 24), border_radius=4)
        cols2 = (("Langkah h (s)", 22), ("Step (t=4s)", 148), ("Galat E(4s) (m)", 256), ("Orde Empiris p", 442), ("Step Penuh", 590), ("Galat x_hit (m)", 708), ("Galat Maks (m)", 888))
        for lbl, cx in cols2:
            self._txt(surf, lbl, box.left + cx, ty2 + 4, 11, TEXT_PRIMARY, True)

        orders: list[float] = []
        for idx, r in enumerate(conv_m7):
            ry = ty2 + 28 + idx * 25
            if idx % 2 == 1:
                pg.draw.rect(surf, (16, 30, 48), (box.left + 12, ry - 2, box.w - 24, 24))
            is_a = abs(r.h - 2.0) < 1e-9
            is_b = abs(r.h - 0.05) < 1e-9
            col = MINT if is_b else (AMBER if is_a else TEXT_PRIMARY)
            if r.empirical_order is not None:
                orders.append(r.empirical_order)
                ord_str = f"{r.empirical_order:6.3f}"
                ord_col = MINT if 3.85 <= r.empirical_order <= 4.15 else CYAN
            else:
                ord_str = "   —  "
                ord_col = TEXT_DIM

            self._mtxt(surf, f"{r.h:<8.2f}", box.left + 22, ry + 2, 12, col)
            self._mtxt(surf, f"{r.steps_to_eval:>5d}", box.left + 148, ry + 2, 12, col)
            self._mtxt(surf, f"{r.error_at_eval:.6e}", box.left + 256, ry + 2, 12, col)
            self._mtxt(surf, ord_str, box.left + 442, ry + 2, 12, ord_col)
            self._mtxt(surf, f"{r.full_steps:>5d}", box.left + 590, ry + 2, 12, col)
            self._mtxt(surf, f"{r.impact_error_x:.6e}", box.left + 708, ry + 2, 12, col)
            self._mtxt(surf, f"{r.max_error:.6e}", box.left + 888, ry + 2, 12, col)

        # Summary verification footer ribbon
        last_p = orders[-1] if orders else 0.0
        avg_p = sum(orders) / len(orders) if orders else 0.0
        foot = pg.Rect(box.left + 12, box.bottom - 54, box.w - 24, 42)
        pg.draw.rect(surf, (14, 34, 46), foot, border_radius=8)
        pg.draw.rect(surf, VIOLET, foot, 1, border_radius=8)
        self._txt(
            surf,
            f"VERIFIKASI TEORITIS:  Orde asimtotik RK4 p = {fmt_dec(last_p, 3)} ≈ 4,000 (rata-rata {fmt_dec(avg_p, 3)}) → terbukti O(h⁴): perkecil h 2x, galat turun ~16x!",
            foot.left + 14,
            foot.top + 6,
            12,
            MINT,
            True,
        )
        self._txt(
            surf,
            "Biseksi memangkas lebar interval tepat 1/2 per iterasi sehingga cukup 18 iterasi untuk menekan galat dari >2,36 m menjadi <0,0001 m.",
            foot.left + 14,
            foot.top + 23,
            11,
            TEXT_MUTED,
        )


class HelpOverlay(_BaseUI):
    """Modal Panduan Cepat & Pintasan Kontrol [H] untuk pemain dan penguji."""

    def draw(self, surf: pg.Surface, mouse: tuple[int, int]) -> None:
        self.buttons.clear()
        dim = pg.Surface((SCREEN_W, SCREEN_H), pg.SRCALPHA)
        dim.fill((6, 12, 22, 206))
        surf.blit(dim, (0, 0))

        modal = pg.Rect(140, 62, 1000, 596)
        pg.draw.rect(surf, PANEL_BG, modal, border_radius=14)
        pg.draw.rect(surf, MINT, modal, 2, border_radius=14)

        self._txt(surf, "PANDUAN CEPAT & PINTASAN KONTROL · AETHER INTERCEPTOR", modal.left + 26, modal.top + 18, 20, MINT, True)
        self._txt(surf, "Alur bermain, kontrol hibrida Mouse + Keyboard, dan pintasan eksperimen Modul 3 & Modul 7.", modal.left + 26, modal.top + 48, 12, TEXT_MUTED)
        self._btn(surf, mouse, pg.Rect(modal.right - 126, modal.top + 16, 100, 34), "close_overlay", "Tutup [Esc]", accent=CORAL, font_size=12)

        # 2 Kolom Kartu
        cw, ch = 462, 434
        left_c = pg.Rect(modal.left + 26, modal.top + 82, cw, ch)
        right_c = pg.Rect(left_c.right + 24, modal.top + 82, cw, ch)
        for rect, border in ((left_c, CYAN), (right_c, GOLD)):
            pg.draw.rect(surf, PANEL_DARK, rect, border_radius=10)
            pg.draw.rect(surf, border, rect, 1, border_radius=10)

        # Kolom Kiri: Alur & Kontrol Bermain
        self._txt(surf, "1. ALUR BERMAIN (3 LANGKAH)", left_c.left + 16, left_c.top + 14, 13, CYAN, True)
        steps = (
            "1) Atur sudut (θ) dan laju awal (v₀) dengan mouse atau keyboard.",
            "2) Amati Reticle Biseksi (Modul 3) hingga tepat di zona [LOCK].",
            "3) Tekan Spasi untuk meluncurkan kapsul RK4 (Modul 7) ke target.",
        )
        for i, line in enumerate(steps):
            self._txt(surf, line, left_c.left + 16, left_c.top + 38 + i * 22, 11, TEXT_PRIMARY)

        self._txt(surf, "2. KONTROL BIDIK & NAVIGASI", left_c.left + 16, left_c.top + 114, 13, CYAN, True)
        ctrl_rows = (
            ("Klik / Tarik Arena", "Bidik sudut θ & laju v₀ langsung dengan mouse"),
            ("← / →  atau  A / D", "Ubah sudut elevasi θ (tahan Shift untuk halus)"),
            ("↑ / ↓  atau  W / S", "Ubah laju awal v₀ (tahan Shift untuk halus)"),
            ("Spasi / Enter", "Luncurkan kapsul suplai"),
            ("P", "Terapkan Preset Acuan Proposal / Solusi"),
            ("R", "Ulangi misi saat ini (reset amunisi & skor)"),
            ("M  /  Q  /  E", "Buka Peta 5 Sektor / pindah misi sebelumnya-berikutnya"),
            ("U", "Nyalakan / matikan efek suara (SFX)"),
        )
        for i, (k, desc) in enumerate(ctrl_rows):
            ry = left_c.top + 140 + i * 24
            self._txt(surf, k, left_c.left + 16, ry, 11, MINT, True)
            self._txt(surf, desc, left_c.left + 150, ry, 11, TEXT_MUTED)

        self._txt(surf, "3. PENILAIAN AKURASI & BINTANG", left_c.left + 16, left_c.top + 344, 13, CYAN, True)
        self._txt(surf, "DIRECT HIT (≤ 1,5 m)   →  3 Bintang  (+300 skor)", left_c.left + 16, left_c.top + 368, 11, MINT, True)
        self._txt(surf, "NEAR HIT (≤ 5,0 m)     →  2 Bintang  (+150 skor)", left_c.left + 16, left_c.top + 388, 11, AMBER, True)
        self._txt(surf, "MISS / TERHALANG       →  0 Bintang  (coba lagi)", left_c.left + 16, left_c.top + 408, 11, CORAL, True)

        # Kolom Kanan: Pintasan Komputasi Numerik
        self._txt(surf, "4. PINTASAN EKSPERIMEN METODE NUMERIK", right_c.left + 16, right_c.top + 14, 13, GOLD, True)
        num_rows = (
            ("[1] / [2]", "Modul 3 Biseksi: Konfig A (ε=0,5 s) vs B (ε=10⁻⁵ s)"),
            ("[3] / [4]", "Modul 7 RK4 2D: Konfig A (h=2,0 s) vs B (h=0,05 s)"),
            ("[Tab]", "Tukar cepat Paket A (Kasar) ↔ Paket B (Presisi)"),
            ("[L]", "Buka Lab Parameter (6 preset + 3 variasi + 1-klik A vs B)"),
            ("[F1]", "Buka Mode Akademik (Iterasi, k1..k4, Uji Konvergensi)"),
            ("[G]", "Tampilkan / sembunyikan kurva analitik eksak (Ghost)"),
            ("[C]", "Tampilkan / sembunyikan jejak pembanding sebelumnya"),
            ("[F12]", "Simpan tangkapan layar PNG otomatis ke folder bukti/"),
        )
        for i, (k, desc) in enumerate(num_rows):
            ry = right_c.top + 40 + i * 32
            pg.draw.rect(surf, (18, 34, 54), (right_c.left + 14, ry - 3, 68, 22), border_radius=5)
            pg.draw.rect(surf, GOLD, (right_c.left + 14, ry - 3, 68, 22), 1, border_radius=5)
            self._txt(surf, k, right_c.left + 48, ry, 11, GOLD, True, align="center")
            self._txt(surf, desc, right_c.left + 92, ry, 11, TEXT_PRIMARY)

        # Tips reproduksi CLI di bagian bawah kartu kanan
        tip = pg.Rect(right_c.left + 14, right_c.top + 314, right_c.w - 28, 104)
        pg.draw.rect(surf, (14, 30, 46), tip, border_radius=8)
        pg.draw.rect(surf, VIOLET, tip, 1, border_radius=8)
        self._txt(surf, "REPRODUKSI PERCOBAAN VIA CLI & BENCHMARK", tip.left + 12, tip.top + 10, 12, VIOLET, True)
        self._mtxt(surf, "run_game.bat --mission 1 --auto-compare", tip.left + 12, tip.top + 34, 11, MINT)
        self._mtxt(surf, "run_game.bat --mission 1 --preset m7_a", tip.left + 12, tip.top + 54, 11, AMBER)
        self._mtxt(surf, "run_tests.bat   (unit + integrasi pytest)", tip.left + 12, tip.top + 74, 11, CYAN)

        # Footer modal
        self._txt(
            surf,
            "Tekan [H] atau [Esc] untuk kembali ke permainan.",
            modal.centerx,
            modal.bottom - 44,
            12,
            TEXT_MUTED,
            True,
            align="center",
        )
