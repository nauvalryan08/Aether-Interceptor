"""HUD Telemetri Interaktif (Header + Panel Kanan) dengan dukungan Mouse & Keyboard."""

from __future__ import annotations

from dataclasses import dataclass
import math

import pygame as pg

from config import (
    AMBER,
    BORDER_BRIGHT,
    BORDER_DIM,
    CORAL,
    CYAN,
    GOLD,
    HEADER_RECT,
    HUD_RECT,
    M3_TOL_A,
    M3_TOL_B,
    M7_H_A,
    M7_H_B,
    MINT,
    PANEL_BG,
    PANEL_CARD,
    PANEL_DARK,
    TEAL,
    TEXT_DIM,
    TEXT_MUTED,
    TEXT_PRIMARY,
    fmt_dec,
    fmt_sci,
)
from game.simulation import MissionController
from solvers.numerik import fungsi_ketinggian, solusi_analitik


@dataclass
class ClickButton:
    rect: pg.Rect
    action: str
    label: str
    active: bool = False
    accent: tuple[int, int, int] = MINT
    font_size: int = 12


class HUDRenderer:
    """Merender header bar dan panel telemetri kanan beserta area klik mouse."""

    def __init__(self) -> None:
        self.header = pg.Rect(HEADER_RECT)
        self.rect = pg.Rect(HUD_RECT)
        self.buttons: list[ClickButton] = []
        self.fonts = {
            (size, bold): pg.font.SysFont("Segoe UI", size, bold=bold)
            for size in (10, 11, 12, 13, 14, 15, 16, 18, 20)
            for bold in (False, True)
        }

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

    def _box(
        self,
        surf: pg.Surface,
        rect: pg.Rect | tuple[int, int, int, int],
        fill: tuple[int, int, int] = PANEL_DARK,
        border: tuple[int, int, int] = BORDER_DIM,
        radius: int = 8,
        width: int = 1,
    ) -> None:
        pg.draw.rect(surf, fill, rect, border_radius=radius)
        pg.draw.rect(surf, border, rect, width=width, border_radius=radius)

    def _add_btn(
        self,
        surf: pg.Surface,
        mouse_pos: tuple[int, int],
        rect: pg.Rect,
        action: str,
        label: str,
        *,
        active: bool = False,
        accent: tuple[int, int, int] = MINT,
        font_size: int = 11,
    ) -> None:
        self.buttons.append(ClickButton(rect, action, label, active, accent, font_size))
        hovered = rect.collidepoint(mouse_pos)
        if active:
            fill = tuple(min(255, int(c * 0.24) + 12) for c in accent)
            border = accent
            text_col = accent
        elif hovered:
            fill = PANEL_CARD
            border = BORDER_BRIGHT
            text_col = TEXT_PRIMARY
        else:
            fill = PANEL_DARK
            border = BORDER_DIM
            text_col = TEXT_MUTED

        pg.draw.rect(surf, fill, rect, border_radius=6)
        pg.draw.rect(surf, border, rect, width=2 if active or hovered else 1, border_radius=6)
        im = self.fonts[font_size, True].render(label, True, text_col)
        surf.blit(im, im.get_rect(center=rect.center))

    def hit_test(self, pos: tuple[int, int]) -> str | None:
        for btn in self.buttons:
            if btn.rect.collidepoint(pos):
                return btn.action
        return None

    def draw(
        self,
        surf: pg.Surface,
        ctrl: MissionController,
        mouse_pos: tuple[int, int],
        audio_enabled: bool,
    ) -> None:
        self.buttons.clear()
        self._draw_header(surf, ctrl, mouse_pos, audio_enabled)
        self._draw_right_panel(surf, ctrl, mouse_pos)

    def _draw_header(
        self,
        surf: pg.Surface,
        ctrl: MissionController,
        mouse_pos: tuple[int, int],
        audio_enabled: bool,
    ) -> None:
        self._box(surf, self.header, fill=PANEL_BG, border=BORDER_DIM, radius=10, width=2)
        self._txt(surf, "AETHER INTERCEPTOR", self.header.left + 16, self.header.top + 8, 20, MINT, True)
        self._txt(
            surf,
            "MODUL 3 (BISEKSI)  ·  MODUL 7 (RK4 2D)  |  25TI3101 KOMPUTASI NUMERIK",
            self.header.left + 16,
            self.header.top + 34,
            11,
            TEXT_MUTED,
            True,
        )

        # Tombol interaktif header (dari kanan ke kiri)
        by = self.header.top + 11
        bh = 36
        rx = self.header.right - 14

        b_audio = pg.Rect(rx - 78, by, 78, bh)
        self._add_btn(surf, mouse_pos, b_audio, "toggle_audio", f"SFX: {'ON' if audio_enabled else 'OFF'}", active=audio_enabled, accent=CYAN, font_size=11)
        rx = b_audio.left - 8

        b_help = pg.Rect(rx - 54, by, 54, bh)
        self._add_btn(surf, mouse_pos, b_help, "open_help", "[H] ?", accent=TEXT_PRIMARY, font_size=11)
        rx = b_help.left - 8

        mode_col = AMBER if (ctrl.is_config_a_m3 or ctrl.is_config_a_m7) else MINT
        b_mode = pg.Rect(rx - 184, by, 184, bh)
        self._add_btn(surf, mouse_pos, b_mode, "toggle_package", f"[Tab] {ctrl.mode_summary}", active=True, accent=mode_col, font_size=11)
        rx = b_mode.left - 8

        b_acad = pg.Rect(rx - 114, by, 114, bh)
        self._add_btn(surf, mouse_pos, b_acad, "open_academic", "[F1] Akademik", accent=CYAN, font_size=11)
        rx = b_acad.left - 8

        b_lab = pg.Rect(rx - 100, by, 100, bh)
        self._add_btn(surf, mouse_pos, b_lab, "open_lab", "[L] Lab A/B", accent=GOLD, font_size=11)
        rx = b_lab.left - 8

        b_map = pg.Rect(rx - 86, by, 86, bh)
        self._add_btn(surf, mouse_pos, b_map, "open_map", "[M] Peta", accent=MINT, font_size=11)

    def _draw_right_panel(
        self,
        surf: pg.Surface,
        ctrl: MissionController,
        mouse_pos: tuple[int, int],
    ) -> None:
        self._box(surf, self.rect, fill=PANEL_BG, border=BORDER_DIM, radius=10, width=2)
        x = self.rect.left + 14
        w = self.rect.w - 28
        y = self.rect.top + 12

        # === BAGIAN 1: PARAMETER PELUNCURAN ===
        self._txt(surf, "PARAMETER PELUNCURAN", x, y, 12, MINT, True)
        preset_lbl = "[P] Preset Proposal" if ctrl.mission.is_proposal_ref else "[P] Preset Solusi"
        self._add_btn(surf, mouse_pos, pg.Rect(x + w - 192, y - 3, 128, 22), "apply_preset_sol", preset_lbl, accent=GOLD, font_size=10)
        self._add_btn(surf, mouse_pos, pg.Rect(x + w - 58, y - 3, 58, 22), "reset_mission", "[R] Ulang", accent=CORAL, font_size=10)

        y += 24
        card1 = pg.Rect(x, y, w, 92)
        self._box(surf, card1, fill=PANEL_DARK, border=(36, 62, 86), radius=8)

        # Baris Sudut + tombol -/+
        self._txt(surf, "Sudut Elevasi (θ)", card1.left + 10, card1.top + 8, 12, TEXT_MUTED)
        self._txt(surf, f"{fmt_dec(ctrl.angle_deg, 2)}°", card1.left + 168, card1.top + 7, 13, TEXT_PRIMARY, True)
        self._add_btn(surf, mouse_pos, pg.Rect(card1.right - 74, card1.top + 5, 30, 22), "angle_dec", "−", accent=CYAN, font_size=13)
        self._add_btn(surf, mouse_pos, pg.Rect(card1.right - 38, card1.top + 5, 30, 22), "angle_inc", "+", accent=CYAN, font_size=13)

        # Baris Laju + tombol -/+
        self._txt(surf, "Laju Awal (v₀)", card1.left + 10, card1.top + 36, 12, TEXT_MUTED)
        self._txt(surf, f"{fmt_dec(ctrl.speed, 1)} m/s", card1.left + 168, card1.top + 35, 13, TEXT_PRIMARY, True)
        self._add_btn(surf, mouse_pos, pg.Rect(card1.right - 74, card1.top + 33, 30, 22), "speed_dec", "−", accent=CYAN, font_size=13)
        self._add_btn(surf, mouse_pos, pg.Rect(card1.right - 38, card1.top + 33, 30, 22), "speed_inc", "+", accent=CYAN, font_size=13)

        # Komponen vx0, vy0 & atmosfer
        s0 = ctrl.state0
        p = ctrl.mission.params
        self._txt(
            surf,
            f"v₀=({fmt_dec(s0[2], 1)}; {fmt_dec(s0[3], 1)}) m/s  |  g={fmt_dec(p.g, 1)}  γ={fmt_dec(p.gamma, 2)}  wx={p.wx:+.0f}",
            card1.left + 10,
            card1.top + 66,
            11,
            CYAN,
        )

        # === BAGIAN 2: MODUL 3 (BISEKSI) ===
        y = card1.bottom + 12
        self._txt(surf, "MODUL 3 · BISEKSI f(t)=0", x, y, 12, MINT, True)
        self._add_btn(surf, mouse_pos, pg.Rect(x + w - 154, y - 3, 74, 22), "m3_set_a", "[1] A:0,5s", active=ctrl.is_config_a_m3, accent=CORAL, font_size=10)
        self._add_btn(surf, mouse_pos, pg.Rect(x + w - 76, y - 3, 76, 22), "m3_set_b", "[2] B:1e-5", active=ctrl.is_config_b_m3, accent=MINT, font_size=10)

        y += 23
        plot_rect = pg.Rect(x, y, w, 130)
        self._draw_bisection_plot(surf, plot_rect, ctrl)

        y = plot_rect.bottom + 6
        m3_info = pg.Rect(x, y, w, 66)
        self._box(surf, m3_info, fill=PANEL_DARK, border=(36, 62, 86), radius=8)
        if ctrl.live_prediction is not None:
            pr = ctrl.live_prediction
            col_m3 = CORAL if ctrl.is_config_a_m3 else MINT
            self._txt(surf, f"Akar t* = {fmt_dec(pr.time, 5)} s   |   Prediksi x = {fmt_dec(pr.x_impact, 2)} m", m3_info.left + 10, m3_info.top + 7, 11, col_m3, True)
            self._txt(surf, f"Iterasi = {pr.iterations} kali   |   ½ lebar = {fmt_sci(pr.half_width)} s", m3_info.left + 10, m3_info.top + 26, 11, TEXT_PRIMARY)
            if ctrl.live_prediction_ref is not None:
                err_x = abs(pr.x_impact - ctrl.live_prediction_ref.x_impact)
                err_t = abs(pr.time - ctrl.live_prediction_ref.time)
                self._txt(surf, f"Galat vs eksak: Δt = {fmt_sci(err_t)} s  |  Δx = {fmt_sci(err_x)} m", m3_info.left + 10, m3_info.top + 45, 10, TEXT_MUTED)
        else:
            self._txt(surf, "Target di atas puncak lintasan!", m3_info.left + 10, m3_info.top + 14, 12, CORAL, True)
            self._txt(surf, f"y_peak = {fmt_dec(ctrl.live_peak_y, 1)} m < y_target = {fmt_dec(ctrl.mission.target_y, 1)} m", m3_info.left + 10, m3_info.top + 38, 11, TEXT_MUTED)

        # === BAGIAN 3: MODUL 7 (RK4 2D) ===
        y = m3_info.bottom + 12
        self._txt(surf, "MODUL 7 · PDB RK4 2D", x, y, 12, MINT, True)
        self._add_btn(surf, mouse_pos, pg.Rect(x + w - 154, y - 3, 74, 22), "m7_set_a", "[3] A:2,0s", active=ctrl.is_config_a_m7, accent=AMBER, font_size=10)
        self._add_btn(surf, mouse_pos, pg.Rect(x + w - 76, y - 3, 76, 22), "m7_set_b", "[4] B:0,05s", active=ctrl.is_config_b_m7, accent=CYAN, font_size=10)

        y += 23
        m7_info = pg.Rect(x, y, w, 122)
        self._box(surf, m7_info, fill=PANEL_DARK, border=(36, 62, 86), radius=8)

        if ctrl.active_shot is not None:
            shot = ctrl.active_shot
            t_c, px_c, py_c, _, _, _ = ctrl.current_projectile_state()
            ex_x, ex_y, _, _ = solusi_analitik(t_c, *shot.state0, ctrl.mission.params)
            live_err = math.hypot(px_c - ex_x, py_c - ex_y)
            c_m7 = AMBER if shot.step_h_m7 >= 0.9 else CYAN
            self._txt(surf, f"Langkah h = {fmt_dec(shot.step_h_m7, 2)} s   |   Total = {shot.trajectory.steps} langkah", m7_info.left + 10, m7_info.top + 8, 11, c_m7, True)
            self._txt(surf, f"t = {fmt_dec(t_c, 2)} s   |   Pos = ({fmt_dec(px_c, 2)}; {fmt_dec(py_c, 2)}) m", m7_info.left + 10, m7_info.top + 27, 11, TEXT_PRIMARY)
            self._txt(surf, f"Galat posisi saat ini = {fmt_dec(live_err, 5)} m", m7_info.left + 10, m7_info.top + 46, 11, TEXT_MUTED)
            self._txt(surf, f"Galat maks lintasan  = {fmt_dec(shot.trajectory.max_error, 5)} m", m7_info.left + 10, m7_info.top + 65, 11, MINT if shot.trajectory.max_error < 0.01 else AMBER, True)
        else:
            c_m7 = AMBER if ctrl.is_config_a_m7 else CYAN
            self._txt(surf, f"Langkah aktif h = {fmt_dec(ctrl.step_h_m7, 2)} s  (Siap diluncurkan)", m7_info.left + 10, m7_info.top + 12, 12, c_m7, True)
            self._txt(surf, "Tekan Spasi atau klik tombol Luncurkan di bawah.", m7_info.left + 10, m7_info.top + 36, 11, TEXT_MUTED)
            self._txt(surf, "Gunakan [L] Lab A/B untuk 1-klik komparasi A vs B.", m7_info.left + 10, m7_info.top + 58, 11, GOLD)

        # Toggle Ghost & Compare di bagian bawah kartu M7
        self._add_btn(surf, mouse_pos, pg.Rect(m7_info.left + 10, m7_info.bottom - 29, 108, 22), "toggle_ghost", f"[G] Ghost: {'ON' if ctrl.show_ghost else 'OFF'}", active=ctrl.show_ghost, accent=CYAN, font_size=10)
        self._add_btn(surf, mouse_pos, pg.Rect(m7_info.left + 124, m7_info.bottom - 29, 126, 22), "toggle_compare", f"[C] Compare: {'ON' if ctrl.compare_overlay else 'OFF'}", active=ctrl.compare_overlay, accent=AMBER, font_size=10)
        self._add_btn(surf, mouse_pos, pg.Rect(m7_info.right - 98, m7_info.bottom - 29, 88, 22), "screenshot", "[F12] Foto", accent=MINT, font_size=10)

        # === TOMBOL AKSI UTAMA (BAWAH HUD) ===
        y = m7_info.bottom + 12
        btn_h = max(36, self.rect.bottom - y - 12)
        if ctrl.in_flight:
            self._add_btn(surf, mouse_pos, pg.Rect(x, y, w, btn_h), "noop", "KAPSUL SEDANG TERBANG...", active=True, accent=AMBER, font_size=13)
        elif ctrl.ammo_left <= 0 and not ctrl.mission_won:
            self._add_btn(surf, mouse_pos, pg.Rect(x, y, w, btn_h), "reset_mission", "AMUNISI HABIS · ULANGI MISI [R]", active=True, accent=CORAL, font_size=13)
        else:
            if ctrl.mission_won and ctrl.mission.mission_id < 5:
                # Split tombol: Tembak lagi | Misi Berikutnya
                w_half = (w - 8) // 2
                self._add_btn(surf, mouse_pos, pg.Rect(x, y, w_half, btn_h), "fire", "LUNCURKAN [Spasi]", active=True, accent=CYAN, font_size=12)
                self._add_btn(surf, mouse_pos, pg.Rect(x + w_half + 8, y, w - w_half - 8, btn_h), "next_mission", "MISI BERIKUT [E] →", active=True, accent=MINT, font_size=12)
            else:
                self._add_btn(surf, mouse_pos, pg.Rect(x, y, w, btn_h), "fire", "LUNCURKAN KAPSUL  [Spasi]", active=True, accent=MINT, font_size=14)

    def _draw_bisection_plot(self, surf: pg.Surface, rect: pg.Rect, ctrl: MissionController) -> None:
        self._box(surf, rect, fill=PANEL_DARK, border=(36, 62, 86), radius=8)
        px0, py0 = rect.left + 36, rect.top + 12
        pw, ph = rect.w - 48, rect.h - 32

        s0 = ctrl.state0
        params = ctrl.mission.params
        y_tgt = ctrl.mission.target_y

        t_max = 9.0
        if ctrl.live_prediction is not None:
            t_max = max(8.0, ctrl.live_prediction.bracket[1] + 1.2)
        y_top = max(55.0, ctrl.live_peak_y - y_tgt + 10.0)
        y_bot = -28.0

        def p2s(t: float, fv: float) -> tuple[int, int]:
            sx = px0 + int(round((t / t_max) * pw))
            sy = py0 + int(round(((y_top - fv) / (y_top - y_bot)) * ph))
            return sx, sy

        # Shade bracket [a, b]
        if ctrl.live_prediction is not None:
            ba, bb = ctrl.live_prediction.bracket
            sx1, _ = p2s(ba, 0.0)
            sx2, _ = p2s(min(bb, t_max), 0.0)
            if sx2 > sx1:
                sh = pg.Surface((sx2 - sx1, ph), pg.SRCALPHA)
                sh.fill((*TEAL, 38))
                surf.blit(sh, (sx1, py0))

        # Axes
        _, y_zero = p2s(0.0, 0.0)
        pg.draw.line(surf, (66, 98, 122), (px0, y_zero), (px0 + pw, y_zero), 1)
        pg.draw.line(surf, (66, 98, 122), (px0, py0), (px0, py0 + ph), 1)
        self._txt(surf, "0", px0 - 10, y_zero - 6, 10, TEXT_DIM, align="right")
        self._txt(surf, f"{int(y_top - 10)}", px0 - 6, py0 - 2, 10, TEXT_DIM, align="right")
        step_t = 2 if t_max <= 10 else 3
        for tt in range(0, int(t_max) + 1, step_t):
            sx, _ = p2s(float(tt), 0.0)
            self._txt(surf, f"{tt}s", sx, py0 + ph + 3, 10, TEXT_DIM, align="center")

        # Curve f(t) = y(t) - y_target
        pts = []
        for i in range(90):
            tt = t_max * i / 89.0
            fv = fungsi_ketinggian(tt, s0[1], s0[3], y_tgt, params)
            if y_bot <= fv <= y_top:
                pts.append(p2s(tt, fv))
        if len(pts) >= 2:
            pg.draw.lines(surf, CYAN, False, pts, 2)

        # Peak marker
        fp = fungsi_ketinggian(ctrl.live_peak_time, s0[1], s0[3], y_tgt, params)
        if y_bot <= fp <= y_top:
            pg.draw.circle(surf, TEXT_MUTED, p2s(ctrl.live_peak_time, fp), 3)

        # Root marker
        if ctrl.live_prediction is not None:
            rx, ry = p2s(ctrl.live_prediction.time, 0.0)
            col = CORAL if ctrl.is_config_a_m3 else MINT
            pg.draw.circle(surf, col, (rx, ry), 5)
            lbl = f"t*={fmt_dec(ctrl.live_prediction.time, 3)}s"
            align_lbl = "right" if rx > px0 + pw - 68 else "left"
            lx = rx - 8 if align_lbl == "right" else rx + 8
            self._txt(surf, lbl, lx, max(py0 + 2, ry - 20), 10, col, True, align=align_lbl)
