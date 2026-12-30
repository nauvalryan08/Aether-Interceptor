"""Entry point utama game Aether Interceptor (Python 3.13 + Pygame 2.6.1).

Mendukung kontrol hibrida Mouse + Keyboard, 5 sektor misi, Lab Parameter [L],
Mode Akademik [F1], Peta Sektor [M], Quick Screenshot [F12], dan argumen CLI
untuk reproduksi percobaan Konfigurasi A vs B.
"""

from __future__ import annotations

import argparse
from datetime import datetime
import math
import sys

import pygame as pg

from config import (
    APP_TITLE,
    ARENA_RECT,
    BG_MAIN,
    FPS,
    M3_TOL_A,
    M3_TOL_B,
    M7_H_A,
    M7_H_B,
    MINT,
    PANEL_DARK,
    SCREEN_H,
    SCREEN_W,
    SCREENSHOT_DIR,
    TEXT_PRIMARY,
)
from game.audio import SoundFX
from game.effects import VFXManager
from game.hud import HUDRenderer
from game.missions import MISSIONS, get_mission
from game.overlays import AcademicOverlay, HelpOverlay, LabOverlay, SectorMapScreen, TitleScreen
from game.progress import ProgressStore
from game.renderer import ArenaRenderer
from game.simulation import MissionController
from solvers.numerik import EXPERIMENT_PRESETS


class AetherApp:
    """Aplikasi utama Aether Interceptor dengan state machine bersih."""

    def __init__(
        self,
        *,
        start_mission: int | None = None,
        preset_id: str = "paket_b",
        auto_compare: bool = False,
        headless: bool = False,
    ) -> None:
        self.headless = headless
        self.canvas = pg.Surface((SCREEN_W, SCREEN_H))
        self.progress = ProgressStore()
        self.sfx = SoundFX()
        self.arena = ArenaRenderer()
        self.hud = HUDRenderer()
        self.vfx = VFXManager(pg.Rect(ARENA_RECT))

        self.title_screen = TitleScreen()
        self.map_screen = SectorMapScreen()
        self.lab_overlay = LabOverlay()
        self.academic_overlay = AcademicOverlay()
        self.help_overlay = HelpOverlay()

        self.preset_id = preset_id
        self.ctrl = MissionController(get_mission(start_mission or 1), preset_id=preset_id)
        self.screen_mode: str = "PLAYING" if start_mission is not None else "TITLE"
        self.overlay: str | None = None  # None | "LAB" | "ACADEMIC" | "HELP"
        self.mouse_aiming: bool = False
        self.aim_cursor: tuple[int, int] | None = None
        self.was_locked: bool = self.ctrl.is_reticle_locked
        self.toast_text: str = ""
        self.toast_timer: float = 0.0
        self.running: bool = True
        self.now_s: float = 0.0
        self._toast_font = pg.font.SysFont("Segoe UI", 13, bold=True)

        if auto_compare and start_mission is not None:
            self.ctrl.apply_proposal_preset()
            self.ctrl.run_instant_compare_ab()
            self.ctrl.flight_elapsed = self.ctrl.active_shot.impact_time  # type: ignore[union-attr]
            self.ctrl.in_flight = False

    def show_toast(self, text: str, duration: float = 2.4) -> None:
        self.toast_text = text
        self.toast_timer = duration

    def load_mission(self, mission_id: int, preset_id: str | None = None) -> None:
        pid = preset_id or self.preset_id
        self.ctrl = MissionController(get_mission(mission_id), preset_id=pid)
        self.map_screen.selected_id = mission_id
        self.vfx.clear_combat_fx()
        self.vfx.trigger_fade(180.0)
        self.was_locked = self.ctrl.is_reticle_locked
        self.screen_mode = "PLAYING"
        self.overlay = None
        self.mouse_aiming = False
        self.aim_cursor = None

    def aim_from_arena_point(self, pos: tuple[int, int]) -> None:
        """Hitung sudut & laju peluncuran dari posisi klik/drag mouse di arena."""
        if self.ctrl.in_flight:
            return
        cx, cy = self.arena.world_to_screen(self.ctrl.mission, 0.0, 0.0)
        dx = max(6.0, float(pos[0] - cx))
        dy = max(2.0, float((cy - 9) - pos[1]))
        angle_deg = math.degrees(math.atan2(dy, dx))
        dist = math.hypot(dx, dy)
        speed = 20.0 + dist * 0.145
        self.ctrl.set_aim(angle_deg, speed)

    def save_screenshot(self, custom_name: str | None = None) -> str:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        if custom_name:
            fname = custom_name
        else:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            tag = f"misi0{self.ctrl.mission.mission_id}_{self.ctrl.mode_summary}".replace(" ", "_").replace(":", "").replace("·", "").replace("(", "").replace(")", "")
            fname = f"{tag}_{ts}.png"
        out = SCREENSHOT_DIR / fname
        pg.image.save(self.canvas, str(out))
        self.show_toast(f"Tangkapan layar disimpan: bukti/{fname}")
        return str(out)

    def _fire_projectile(self) -> None:
        self.mouse_aiming = False
        self.aim_cursor = None
        shot = self.ctrl.fire()
        if shot is None:
            return
        self.sfx.play("launch")
        cx, cy = self.arena.world_to_screen(self.ctrl.mission, 0.0, 0.0)
        ang = math.radians(self.ctrl.angle_deg)
        mx = cx + 34.0 * math.cos(ang)
        my = cy - 9.0 - 34.0 * math.sin(ang)
        self.vfx.spawn_launch(mx, my, ang)

    def dispatch_action(self, action: str) -> None:
        if not action or action == "noop":
            return

        if action == "quit":
            self.running = False
            return
        if action == "close_overlay":
            self.sfx.play("click")
            self.overlay = None
            return
        if action == "start_m1":
            self.sfx.play("click")
            self.load_mission(1)
            return
        if action == "open_map":
            self.sfx.play("click")
            self.overlay = None
            self.map_screen.selected_id = self.ctrl.mission.mission_id
            self.screen_mode = "MAP"
            self.vfx.trigger_fade(150.0)
            return
        if action == "back_title":
            self.sfx.play("click")
            self.overlay = None
            self.screen_mode = "TITLE"
            self.vfx.trigger_fade(150.0)
            return
        if action == "open_lab_from_title":
            self.sfx.play("click")
            self.load_mission(1)
            self.overlay = "LAB"
            return
        if action == "open_lab":
            self.sfx.play("click")
            self.overlay = None if self.overlay == "LAB" else "LAB"
            return
        if action == "open_academic":
            self.sfx.play("click")
            self.mouse_aiming = False
            self.aim_cursor = None
            self.overlay = None if self.overlay == "ACADEMIC" else "ACADEMIC"
            return
        if action == "open_help":
            self.sfx.play("click")
            self.mouse_aiming = False
            self.aim_cursor = None
            self.overlay = None if self.overlay == "HELP" else "HELP"
            return
        if action == "acad_tab_0":
            self.sfx.play("click")
            self.academic_overlay.switch_tab(0)
            return
        if action == "acad_tab_1":
            self.sfx.play("click")
            self.academic_overlay.switch_tab(1)
            return
        if action == "acad_tab_2":
            self.sfx.play("click")
            self.academic_overlay.switch_tab(2)
            return
        if action.startswith("select_mission_"):
            self.sfx.play("click")
            mid = int(action.split("_")[-1])
            if self.map_screen.selected_id == mid:
                self.load_mission(mid)
            else:
                self.map_screen.selected_id = mid
            return
        if action == "play_selected":
            self.sfx.play("click")
            self.load_mission(self.map_screen.selected_id)
            return
        if action == "reset_progress":
            self.sfx.play("click")
            self.progress.reset_all()
            self.show_toast("Semua progres bintang telah direset.")
            return
        if action == "toggle_audio":
            self.sfx.toggle()
            self.sfx.play("click")
            return
        if action == "toggle_package":
            self.sfx.play("click")
            self.ctrl.toggle_package()
            self.show_toast(f"Mode aktif: {self.ctrl.mode_summary}")
            return
        if action == "m3_set_a":
            self.sfx.play("click")
            self.ctrl.set_m3_tol(M3_TOL_A)
            self.show_toast("Modul 3 · Konfigurasi A (ε = 0,5 s)")
            return
        if action == "m3_set_b":
            self.sfx.play("click")
            self.ctrl.set_m3_tol(M3_TOL_B)
            self.show_toast("Modul 3 · Konfigurasi B (ε = 10⁻⁵ s)")
            return
        if action == "m7_set_a":
            self.sfx.play("click")
            self.ctrl.set_m7_step(M7_H_A)
            self.show_toast("Modul 7 · Konfigurasi A (h = 2,0 s)")
            return
        if action == "m7_set_b":
            self.sfx.play("click")
            self.ctrl.set_m7_step(M7_H_B)
            self.show_toast("Modul 7 · Konfigurasi B (h = 0,05 s)")
            return
        if action.startswith("preset_"):
            pid = action[len("preset_") :]
            self.sfx.play("click")
            self.preset_id = pid
            self.ctrl.apply_preset(pid)
            self.overlay = None
            pr = EXPERIMENT_PRESETS[pid]
            self.show_toast(f"Preset diterapkan: {pr.title}")
            return
        if action == "run_compare_ab":
            self.sfx.play("launch")
            self.overlay = None
            self.ctrl.apply_proposal_preset()
            self.ctrl.run_instant_compare_ab()
            cx, cy = self.arena.world_to_screen(self.ctrl.mission, 0.0, 0.0)
            ang = math.radians(self.ctrl.angle_deg)
            self.vfx.spawn_launch(cx + 34.0 * math.cos(ang), cy - 9.0 - 34.0 * math.sin(ang), ang)
            self.show_toast("Komparasi A (oranye) vs B (sian) aktif di arena!")
            return
        if action == "apply_preset_sol":
            self.sfx.play("click")
            self.ctrl.apply_proposal_preset()
            self.show_toast("Preset sudut & laju acuan diterapkan.")
            return
        if action == "reset_mission":
            self.sfx.play("click")
            self.ctrl.reset_mission()
            self.vfx.clear_combat_fx()
            self.show_toast("Misi diulang.")
            return
        if action == "next_mission":
            self.sfx.play("click")
            nxt = min(len(MISSIONS), self.ctrl.mission.mission_id + 1)
            self.load_mission(nxt)
            return
        if action == "toggle_ghost":
            self.sfx.play("click")
            self.ctrl.show_ghost = not self.ctrl.show_ghost
            return
        if action == "toggle_compare":
            self.sfx.play("click")
            self.ctrl.compare_overlay = not self.ctrl.compare_overlay
            return
        if action == "angle_dec":
            self.ctrl.adjust_angle(-0.5)
            return
        if action == "angle_inc":
            self.ctrl.adjust_angle(0.5)
            return
        if action == "speed_dec":
            self.ctrl.adjust_speed(-1.0)
            return
        if action == "speed_inc":
            self.ctrl.adjust_speed(1.0)
            return
        if action == "fire":
            self._fire_projectile()
            return
        if action == "screenshot":
            self.sfx.play("click")
            self.save_screenshot()
            return

    def handle_event(self, event: pg.event.Event, mouse_canvas: tuple[int, int]) -> None:
        if event.type == pg.QUIT:
            self.running = False
            return

        if event.type == pg.MOUSEWHEEL and self.overlay == "ACADEMIC":
            self.academic_overlay.scroll_by(-event.y * 2)
            return

        if event.type == pg.MOUSEBUTTONUP and event.button == 1:
            self.mouse_aiming = False
            self.aim_cursor = None
            return

        if event.type == pg.MOUSEMOTION:
            if self.mouse_aiming and self.screen_mode == "PLAYING" and self.overlay is None and not self.ctrl.in_flight:
                self.aim_cursor = mouse_canvas
                self.aim_from_arena_point(mouse_canvas)
            return

        if event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            if self.overlay == "LAB":
                act = self.lab_overlay.hit_test(mouse_canvas)
                if act:
                    self.dispatch_action(act)
                return
            if self.overlay == "ACADEMIC":
                act = self.academic_overlay.hit_test(mouse_canvas)
                if act:
                    self.dispatch_action(act)
                return
            if self.overlay == "HELP":
                act = self.help_overlay.hit_test(mouse_canvas)
                if act:
                    self.dispatch_action(act)
                return
            if self.screen_mode == "TITLE":
                act = self.title_screen.hit_test(mouse_canvas)
                if act:
                    self.dispatch_action(act)
                return
            if self.screen_mode == "MAP":
                act = self.map_screen.hit_test(mouse_canvas)
                if act:
                    self.dispatch_action(act)
                return
            if self.screen_mode == "PLAYING":
                act = self.hud.hit_test(mouse_canvas)
                if act:
                    self.dispatch_action(act)
                elif pg.Rect(ARENA_RECT).collidepoint(mouse_canvas) and not self.ctrl.in_flight:
                    self.mouse_aiming = True
                    self.aim_cursor = mouse_canvas
                    self.aim_from_arena_point(mouse_canvas)
                return

        if event.type != pg.KEYDOWN:
            return
        key = event.key

        if key == pg.K_F12:
            self.dispatch_action("screenshot")
            return

        # Modal shortcuts
        if self.overlay is not None:
            if (
                key == pg.K_ESCAPE
                or (key == pg.K_l and self.overlay == "LAB")
                or (key == pg.K_F1 and self.overlay == "ACADEMIC")
                or (key == pg.K_h and self.overlay == "HELP")
            ):
                self.dispatch_action("close_overlay")
            elif self.overlay == "ACADEMIC":
                if key == pg.K_LEFT:
                    self.academic_overlay.switch_tab(self.academic_overlay.tab - 1)
                elif key == pg.K_RIGHT:
                    self.academic_overlay.switch_tab(self.academic_overlay.tab + 1)
                elif key == pg.K_1:
                    self.academic_overlay.switch_tab(0)
                elif key == pg.K_2:
                    self.academic_overlay.switch_tab(1)
                elif key == pg.K_3:
                    self.academic_overlay.switch_tab(2)
                elif key == pg.K_UP:
                    self.academic_overlay.scroll_by(-2)
                elif key == pg.K_DOWN:
                    self.academic_overlay.scroll_by(2)
            return

        if self.screen_mode == "TITLE":
            if key in (pg.K_RETURN, pg.K_SPACE):
                self.dispatch_action("start_m1")
            elif key == pg.K_m:
                self.dispatch_action("open_map")
            elif key == pg.K_l:
                self.dispatch_action("open_lab_from_title")
            elif key == pg.K_ESCAPE:
                self.running = False
            return

        if self.screen_mode == "MAP":
            if key == pg.K_ESCAPE:
                self.dispatch_action("back_title")
            elif key in (pg.K_LEFT, pg.K_a, pg.K_q):
                self.map_screen.selected_id = max(1, self.map_screen.selected_id - 1)
                self.sfx.play("click")
            elif key in (pg.K_RIGHT, pg.K_d, pg.K_e):
                self.map_screen.selected_id = min(len(MISSIONS), self.map_screen.selected_id + 1)
                self.sfx.play("click")
            elif key in (pg.K_RETURN, pg.K_SPACE):
                self.dispatch_action("play_selected")
            return

        # PLAYING shortcuts
        if key == pg.K_ESCAPE:
            self.dispatch_action("back_title")
        elif key == pg.K_SPACE or key == pg.K_RETURN:
            self.dispatch_action("fire")
        elif key == pg.K_TAB:
            self.dispatch_action("toggle_package")
        elif key == pg.K_1:
            self.dispatch_action("m3_set_a")
        elif key == pg.K_2:
            self.dispatch_action("m3_set_b")
        elif key == pg.K_3:
            self.dispatch_action("m7_set_a")
        elif key == pg.K_4:
            self.dispatch_action("m7_set_b")
        elif key == pg.K_p:
            self.dispatch_action("apply_preset_sol")
        elif key == pg.K_g:
            self.dispatch_action("toggle_ghost")
        elif key == pg.K_c:
            self.dispatch_action("toggle_compare")
        elif key == pg.K_r:
            self.dispatch_action("reset_mission")
        elif key == pg.K_l:
            self.dispatch_action("open_lab")
        elif key == pg.K_F1:
            self.dispatch_action("open_academic")
        elif key == pg.K_h:
            self.dispatch_action("open_help")
        elif key == pg.K_m:
            self.dispatch_action("open_map")
        elif key == pg.K_u:
            self.dispatch_action("toggle_audio")
        elif key == pg.K_q:
            prev_id = max(1, self.ctrl.mission.mission_id - 1)
            self.load_mission(prev_id)
        elif key == pg.K_e:
            next_id = min(len(MISSIONS), self.ctrl.mission.mission_id + 1)
            self.load_mission(next_id)

    def update(self, dt: float) -> None:
        self.now_s += dt
        if self.toast_timer > 0:
            self.toast_timer = max(0.0, self.toast_timer - dt)

        # Continuous hold controls in PLAYING
        if self.screen_mode == "PLAYING" and self.overlay is None and not self.ctrl.in_flight and not self.headless:
            keys = pg.key.get_pressed()
            fine = keys[pg.K_LSHIFT] or keys[pg.K_RSHIFT]
            ang_rate = 4.0 if fine else 22.0
            spd_rate = 3.0 if fine else 18.0
            if keys[pg.K_LEFT] or keys[pg.K_a]:
                self.ctrl.adjust_angle(-ang_rate * dt)
            if keys[pg.K_RIGHT] or keys[pg.K_d]:
                self.ctrl.adjust_angle(ang_rate * dt)
            if keys[pg.K_UP] or keys[pg.K_w]:
                self.ctrl.adjust_speed(spd_rate * dt)
            if keys[pg.K_DOWN] or keys[pg.K_s]:
                self.ctrl.adjust_speed(-spd_rate * dt)

        # Lock-on sound edge detection
        locked_now = self.ctrl.is_reticle_locked
        if locked_now and not self.was_locked and self.screen_mode == "PLAYING":
            self.sfx.play("lock")
        self.was_locked = locked_now

        # Update VFX & projectile flight
        in_hitstop = self.vfx.update(dt, self.ctrl.mission.params.wx)
        if not in_hitstop and self.screen_mode == "PLAYING" and self.overlay is None:
            if self.ctrl.in_flight and self.ctrl.active_shot is not None:
                _, px_w, py_w, _, _, _ = self.ctrl.current_projectile_state()
                sx, sy = self.arena.world_to_screen(self.ctrl.mission, px_w, py_w)
                col = (255, 192, 92) if self.ctrl.active_shot.step_h_m7 >= 0.9 else (82, 214, 255)
                self.vfx.spawn_trail_spark(sx, sy, col)

            landed = self.ctrl.update(dt)
            if landed is not None:
                ix, iy = self.arena.world_to_screen(self.ctrl.mission, landed.impact_x, landed.impact_y)
                self.vfx.spawn_impact(ix, iy, landed.outcome, landed.score, landed.target_offset)
                if landed.outcome == "DIRECT HIT":
                    self.sfx.play("direct_hit")
                elif landed.outcome == "NEAR HIT":
                    self.sfx.play("near_hit")
                elif landed.outcome == "TERHALANG":
                    self.sfx.play("obstacle")
                else:
                    self.sfx.play("miss")
                if landed.stars > 0:
                    self.progress.record_result(
                        self.ctrl.mission.mission_id, landed.stars, landed.score, landed.target_offset
                    )

    def render(self, mouse_canvas: tuple[int, int]) -> pg.Surface:
        if self.screen_mode == "TITLE":
            self.title_screen.draw(self.canvas, mouse_canvas, self.now_s, self.progress)
        elif self.screen_mode == "MAP":
            self.map_screen.draw(self.canvas, mouse_canvas, self.now_s, self.progress)
        else:
            self.canvas.fill(BG_MAIN)
            self.arena.draw(self.canvas, self.ctrl, self.vfx, self.now_s, aim_cursor=self.aim_cursor)
            self.hud.draw(self.canvas, self.ctrl, mouse_canvas, self.sfx.enabled)
            if self.overlay == "LAB":
                self.lab_overlay.draw(self.canvas, self.ctrl, mouse_canvas)
            elif self.overlay == "ACADEMIC":
                self.academic_overlay.draw(self.canvas, self.ctrl, mouse_canvas)
            elif self.overlay == "HELP":
                self.help_overlay.draw(self.canvas, mouse_canvas)

        # Toast bar
        if self.toast_timer > 0 and self.toast_text:
            im = self._toast_font.render(self.toast_text, True, TEXT_PRIMARY)
            tw = im.get_width() + 28
            tr = pg.Rect((SCREEN_W - tw) // 2, SCREEN_H - 44, tw, 30)
            pg.draw.rect(self.canvas, PANEL_DARK, tr, border_radius=8)
            pg.draw.rect(self.canvas, MINT, tr, 1, border_radius=8)
            self.canvas.blit(im, im.get_rect(center=tr.center))

        self.vfx.draw_fade(self.canvas)
        return self.canvas


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Aether Interceptor — Game Balistik 2D Berbasis Metode Numerik")
    parser.add_argument("--mission", type=int, choices=[1, 2, 3, 4, 5], default=None, help="Langsung buka misi 1..5.")
    parser.add_argument(
        "--preset",
        type=str,
        choices=sorted(EXPERIMENT_PRESETS.keys()),
        default="paket_b",
        help="Preset konfigurasi awal (Konfigurasi A vs B).",
    )
    parser.add_argument("--auto-compare", action="store_true", help="Langsung jalankan overlay komparasi A vs B.")
    parser.add_argument("--fullscreen", action="store_true", help="Buka dalam mode layar penuh.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    pg.init()
    try:
        flags = pg.FULLSCREEN if args.fullscreen else pg.RESIZABLE
        window = pg.display.set_mode((SCREEN_W, SCREEN_H), flags)
        pg.display.set_caption(APP_TITLE)
        clock = pg.time.Clock()
        app = AetherApp(
            start_mission=args.mission,
            preset_id=args.preset,
            auto_compare=args.auto_compare,
        )

        while app.running:
            dt = min(0.05, clock.tick(FPS) / 1000.0)
            ww, wh = window.get_size()
            scale = min(ww / SCREEN_W, wh / SCREEN_H)
            vw, vh = max(1, round(SCREEN_W * scale)), max(1, round(SCREEN_H * scale))
            ox, oy = (ww - vw) // 2, (wh - vh) // 2

            mx, my = pg.mouse.get_pos()
            mcx = int((mx - ox) / scale)
            mcy = int((my - oy) / scale)
            mouse_canvas = (mcx, mcy)

            for event in pg.event.get():
                app.handle_event(event, mouse_canvas)

            app.update(dt)
            frame = app.render(mouse_canvas)

            window.fill(BG_MAIN)
            if vw == SCREEN_W and vh == SCREEN_H:
                window.blit(frame, (ox, oy))
            else:
                scaled = pg.transform.smoothscale(frame, (vw, vh))
                window.blit(scaled, (ox, oy))
            pg.display.flip()
    finally:
        pg.quit()


if __name__ == "__main__":
    main(sys.argv[1:])
