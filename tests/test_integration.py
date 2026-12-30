"""Pengujian integrasi permainan Aether Interceptor.

Memverifikasi integrasi antara solver numerik, 5 sektor misi, deteksi tabrakan
poligon, eksperimen terkendali A vs B, penyimpanan progres, serta alur UI
headless (termasuk CLI, bidikan mouse arena, dan semua overlay).
"""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame as pg
import pytest

from config import DIRECT_HIT_RADIUS, M3_TOL_A, M3_TOL_B, M7_H_A, M7_H_B
from game.missions import MISSIONS, get_mission
from game.progress import ProgressStore
from game.simulation import MissionController
from main import AetherApp, parse_args


@pytest.mark.parametrize("mission_id", [1, 2, 3, 4, 5])
def test_semua_5_misi_solusi_presisi_direct_hit(mission_id: int) -> None:
    """Setiap misi pada Paket B dengan preset solusi wajib lolos DIRECT HIT bersih."""
    ctrl = MissionController(get_mission(mission_id), preset_id="paket_b")
    ctrl.apply_proposal_preset()

    assert ctrl.live_prediction is not None
    assert ctrl.is_reticle_locked

    shot = ctrl.fire()
    assert shot is not None
    assert shot.obstacle_hit is None
    assert shot.outcome == "DIRECT HIT"
    assert shot.stars == 3
    assert shot.score == 300
    assert shot.target_offset < 0.05


def test_deteksi_tabrakan_rintangan_bukit_tengah() -> None:
    """Tembakan sudut rendah pada Misi 01 wajib terdeteksi menabrak Bukit Tengah."""
    ctrl = MissionController(get_mission(1), preset_id="paket_b")
    ctrl.set_aim(20.0, 50.0)
    shot = ctrl.fire()
    assert shot is not None
    assert shot.outcome == "TERHALANG"
    assert shot.obstacle_hit == "Bukit Tengah"
    assert shot.stars == 0
    assert shot.score == 0


def test_percobaan_terkendali_misi1_a_vs_b() -> None:
    """Verifikasi eksperimen satu-parameter-berubah (M3 A vs B dan M7 A vs B)."""
    # 1. Modul 3: ubah toleransi eps saja (h tetap 0,05 s)
    ctrl_m3a = MissionController(get_mission(1), preset_id="m3_a")
    ctrl_m3a.apply_proposal_preset()
    ctrl_m3b = MissionController(get_mission(1), preset_id="m3_b")
    ctrl_m3b.apply_proposal_preset()

    assert ctrl_m3a.step_h_m7 == M7_H_B
    assert ctrl_m3b.step_h_m7 == M7_H_B
    assert ctrl_m3a.tol_m3 == M3_TOL_A
    assert ctrl_m3b.tol_m3 == M3_TOL_B
    assert ctrl_m3a.live_prediction is not None and ctrl_m3b.live_prediction is not None
    assert not ctrl_m3a.is_reticle_locked
    assert ctrl_m3b.is_reticle_locked
    assert abs(ctrl_m3a.live_prediction.x_impact - ctrl_m3a.mission.target_x) > DIRECT_HIT_RADIUS
    assert abs(ctrl_m3b.live_prediction.x_impact - ctrl_m3b.mission.target_x) < 0.01

    # 2. Modul 7: ubah langkah h saja (eps tetap 1e-5 s)
    ctrl_m7a = MissionController(get_mission(1), preset_id="m7_a")
    ctrl_m7a.apply_proposal_preset()
    shot_a = ctrl_m7a.fire()

    ctrl_m7b = MissionController(get_mission(1), preset_id="m7_b")
    ctrl_m7b.apply_proposal_preset()
    shot_b = ctrl_m7b.fire()

    assert shot_a is not None and shot_b is not None
    assert ctrl_m7a.tol_m3 == M3_TOL_B and ctrl_m7b.tol_m3 == M3_TOL_B
    assert shot_a.step_h_m7 == M7_H_A and shot_b.step_h_m7 == M7_H_B
    assert shot_a.trajectory.max_error > shot_b.trajectory.max_error * 1000
    assert shot_a.target_offset > shot_b.target_offset * 100

    # 3. 1-klik Compare A vs B mengisi previous_shot (A) & active_shot (B)
    ctrl_cmp = MissionController(get_mission(1), preset_id="paket_b")
    ctrl_cmp.apply_proposal_preset()
    sa, sb = ctrl_cmp.run_instant_compare_ab()
    assert ctrl_cmp.previous_shot == sa
    assert ctrl_cmp.active_shot == sb
    assert ctrl_cmp.compare_overlay is True


def test_progress_store_simpan_muat_reset(tmp_path: Path) -> None:
    """Verifikasi persistensi bintang/skor JSON di lokasi sementara."""
    save_file = tmp_path / "progress.json"
    store = ProgressStore(path=save_file)
    assert store.total_stars() == 0

    store.record_result(1, stars=2, score=150, offset_m=2.1)
    assert store.get(1).stars == 2
    assert store.get(1).best_score == 150

    # Rekor lebih tinggi memperbarui, rekor lebih rendah tidak menimpa bintang
    store.record_result(1, stars=3, score=300, offset_m=0.002)
    store.record_result(1, stars=1, score=50, offset_m=4.5)
    assert store.get(1).stars == 3
    assert store.get(1).best_score == 300
    assert store.get(1).best_offset_m == pytest.approx(0.002)

    # Muat ulang dari disk
    reloaded = ProgressStore(path=save_file)
    assert reloaded.total_stars() == 3
    assert reloaded.get(1).completed is True

    reloaded.reset_all()
    assert reloaded.total_stars() == 0


def test_headless_app_alur_lengkap_dan_mouse_aim(tmp_path: Path) -> None:
    """Uji integrasi headless: CLI, semua layar/overlay, bidikan mouse, & render."""
    args = parse_args(["--mission", "1", "--preset", "m7_1s", "--auto-compare"])
    assert args.mission == 1
    assert args.preset == "m7_1s"
    assert args.auto_compare is True

    pg.init()
    try:
        app = AetherApp(headless=True)
        app.progress = ProgressStore(path=tmp_path / "prog.json")

        # 1. Title -> Map -> Playing
        assert app.screen_mode == "TITLE"
        app.render((640, 360))

        app.dispatch_action("open_map")
        assert app.screen_mode == "MAP"
        app.render((640, 360))

        app.dispatch_action("play_selected")
        assert app.screen_mode == "PLAYING"

        # 2. Direct mouse aim di arena
        old_angle = app.ctrl.angle_deg
        app.aim_from_arena_point((280, 370))
        assert app.ctrl.angle_deg != old_angle
        assert app.ctrl.live_prediction is not None
        app.aim_cursor = (280, 370)
        app.render((280, 370))
        app.aim_cursor = None

        # 3. Compare A vs B & seluruh overlay (LAB, ACADEMIC Tab 0/1/2, HELP)
        app.dispatch_action("run_compare_ab")
        for _ in range(300):
            app.update(1.0 / 60.0)
            if not app.ctrl.in_flight:
                break
        assert not app.ctrl.in_flight
        assert app.ctrl.mission_won is True

        for action, expected in (("open_lab", "LAB"), ("open_academic", "ACADEMIC"), ("open_help", "HELP")):
            app.overlay = None
            app.dispatch_action(action)
            assert app.overlay == expected
            if expected == "ACADEMIC":
                for tab in (0, 1, 2):
                    app.academic_overlay.switch_tab(tab)
                    app.render((640, 360))
            else:
                app.render((640, 360))
    finally:
        pg.quit()
