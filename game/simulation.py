"""Controller simulasi sesi misi Aether Interceptor.

Menghubungkan solvers/numerik.py (Modul 3 & Modul 7) dengan deteksi tabrakan,
animasi terbang real-time, histori komparasi Konfigurasi A vs B, dan penilaian.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

from config import (
    DIRECT_HIT_RADIUS,
    M3_TOL_A,
    M3_TOL_B,
    M7_H_A,
    M7_H_B,
    MAX_ANGLE_DEG,
    MAX_SPEED,
    MIN_ANGLE_DEG,
    MIN_SPEED,
    NEAR_HIT_RADIUS,
)
from game.collision import check_segment_obstacles
from game.missions import MissionSpec
from solvers.numerik import (
    EXPERIMENT_PRESETS,
    ImpactPrediction,
    RK4StageDetail,
    TrajectoryResult,
    rk4_step_detail,
    simulasi_lintasan_rk4,
    solusi_analitik,
    waktu_puncak,
    waktu_tumbukan,
)


@dataclass(frozen=True)
class ShotRecord:
    """Catatan lengkap satu tembakan untuk visualisasi, Compare Overlay, & Mode Akademik."""

    angle_deg: float
    speed: float
    state0: tuple[float, float, float, float]
    tol_m3: float
    step_h_m7: float
    prediction: ImpactPrediction | None
    prediction_ref: ImpactPrediction | None
    trajectory: TrajectoryResult
    display_points: tuple[tuple[float, float, float, float, float], ...]
    analytic_curve: tuple[tuple[float, float], ...]
    first_step_detail: RK4StageDetail
    outcome: str                # "DIRECT HIT", "NEAR HIT", "MISS", "TERHALANG"
    obstacle_hit: str | None
    impact_x: float
    impact_y: float
    impact_time: float
    target_offset: float        # |impact_x - target_x| (m)
    stars: int
    score: int
    preset_label: str


class MissionController:
    """Mengelola status satu sesi misi yang sedang berjalan."""

    def __init__(self, mission: MissionSpec, preset_id: str = "paket_b") -> None:
        self.mission = mission
        self.angle_deg: float = mission.start_angle_deg
        self.speed: float = mission.start_speed

        preset = EXPERIMENT_PRESETS.get(preset_id, EXPERIMENT_PRESETS["paket_b"])
        self.active_preset_id: str = preset.preset_id
        self.tol_m3: float = preset.tol_m3
        self.step_h_m7: float = preset.step_h_m7

        self.show_ghost: bool = True
        self.compare_overlay: bool = True

        self.ammo_left: int = mission.ammo
        self.best_stars: int = 0
        self.best_score: int = 0
        self.mission_won: bool = False
        self.mission_failed: bool = False

        # Tembakan aktif & histori untuk Compare A vs B
        self.active_shot: ShotRecord | None = None
        self.previous_shot: ShotRecord | None = None
        self.in_flight: bool = False
        self.flight_elapsed: float = 0.0
        self.flight_speed_mult: float = 1.65  # Animasi sigap dan mulus

        # Cache prediksi Biseksi real-time (Modul 3)
        self.live_prediction: ImpactPrediction | None = None
        self.live_prediction_ref: ImpactPrediction | None = None
        self.live_error_msg: str | None = None
        self.live_peak_time: float = 0.0
        self.live_peak_y: float = 0.0
        self.recompute_prediction()

    @property
    def state0(self) -> tuple[float, float, float, float]:
        rad = math.radians(self.angle_deg)
        return (0.0, 0.0, self.speed * math.cos(rad), self.speed * math.sin(rad))

    @property
    def is_config_a_m3(self) -> bool:
        return self.tol_m3 >= 0.1

    @property
    def is_config_b_m3(self) -> bool:
        return self.tol_m3 <= 1e-4

    @property
    def is_config_a_m7(self) -> bool:
        return self.step_h_m7 >= 1.5

    @property
    def is_config_b_m7(self) -> bool:
        return self.step_h_m7 <= 0.1

    @property
    def mode_summary(self) -> str:
        m3_tag = "A" if self.is_config_a_m3 else ("B" if self.is_config_b_m3 else "M")
        m7_tag = "A" if self.is_config_a_m7 else ("B" if self.is_config_b_m7 else "M")
        if m3_tag == "A" and m7_tag == "A":
            return "PAKET A (Kasar)"
        if m3_tag == "B" and m7_tag == "B":
            return "PAKET B (Presisi)"
        return f"M3:{m3_tag} · M7:{m7_tag}"

    @property
    def is_reticle_locked(self) -> bool:
        if self.live_prediction is None:
            return False
        return abs(self.live_prediction.x_impact - self.mission.target_x) <= DIRECT_HIT_RADIUS

    def adjust_angle(self, delta_deg: float) -> None:
        if self.in_flight:
            return
        self.angle_deg = max(MIN_ANGLE_DEG, min(MAX_ANGLE_DEG, self.angle_deg + delta_deg))
        self.recompute_prediction()

    def adjust_speed(self, delta_v: float) -> None:
        if self.in_flight:
            return
        self.speed = max(MIN_SPEED, min(MAX_SPEED, self.speed + delta_v))
        self.recompute_prediction()

    def set_aim(self, angle_deg: float, speed: float) -> None:
        """Set sudut dan laju secara bersamaan (mis. dari bidikan mouse di arena)."""
        if self.in_flight:
            return
        self.angle_deg = max(MIN_ANGLE_DEG, min(MAX_ANGLE_DEG, angle_deg))
        self.speed = max(MIN_SPEED, min(MAX_SPEED, speed))
        self.recompute_prediction()

    def apply_proposal_preset(self) -> None:
        if self.in_flight:
            return
        self.angle_deg = self.mission.solution_angle_deg
        self.speed = self.mission.solution_speed
        self.recompute_prediction()

    def apply_preset(self, preset_id: str) -> None:
        preset = EXPERIMENT_PRESETS.get(preset_id)
        if preset is None:
            return
        self.active_preset_id = preset.preset_id
        self.tol_m3 = preset.tol_m3
        self.step_h_m7 = preset.step_h_m7
        self.recompute_prediction()

    def toggle_package(self) -> None:
        if self.is_config_a_m3 or self.is_config_a_m7:
            self.active_preset_id = "paket_b"
            self.tol_m3 = M3_TOL_B
            self.step_h_m7 = M7_H_B
        else:
            self.active_preset_id = "paket_a"
            self.tol_m3 = M3_TOL_A
            self.step_h_m7 = M7_H_A
        self.recompute_prediction()

    def set_m3_tol(self, tol: float) -> None:
        self.tol_m3 = tol
        if self.is_config_a_m3 and self.is_config_a_m7:
            self.active_preset_id = "paket_a"
        elif self.is_config_a_m3:
            self.active_preset_id = "m3_a"
        elif self.is_config_a_m7:
            self.active_preset_id = "m7_a"
        else:
            self.active_preset_id = "m3_b"
        self.recompute_prediction()

    def set_m7_step(self, h: float) -> None:
        self.step_h_m7 = h
        if self.is_config_a_m3 and self.is_config_a_m7:
            self.active_preset_id = "paket_a"
        elif self.is_config_a_m7:
            self.active_preset_id = "m7_a"
        elif self.is_config_a_m3:
            self.active_preset_id = "m3_a"
        else:
            self.active_preset_id = "m7_b"

    def reset_mission(self) -> None:
        self.ammo_left = self.mission.ammo
        self.best_stars = 0
        self.best_score = 0
        self.mission_won = False
        self.mission_failed = False
        self.active_shot = None
        self.previous_shot = None
        self.in_flight = False
        self.flight_elapsed = 0.0
        self.angle_deg = self.mission.start_angle_deg
        self.speed = self.mission.start_speed
        self.recompute_prediction()

    def recompute_prediction(self) -> None:
        s0 = self.state0
        params = self.mission.params
        self.live_peak_time = waktu_puncak(s0[3], params)
        _, self.live_peak_y, _, _ = solusi_analitik(self.live_peak_time, *s0, params)
        try:
            self.live_prediction = waktu_tumbukan(
                *s0, self.mission.target_y, params, tol=self.tol_m3
            )
            self.live_prediction_ref = waktu_tumbukan(
                *s0, self.mission.target_y, params, tol=1e-13
            )
            self.live_error_msg = None
        except ValueError as exc:
            self.live_prediction = None
            self.live_prediction_ref = None
            self.live_error_msg = str(exc)

    def _build_shot(self, tol_m3: float, step_h_m7: float, label: str) -> ShotRecord:
        s0 = self.state0
        params = self.mission.params
        y_tgt = self.mission.target_y

        try:
            pred = waktu_tumbukan(*s0, y_tgt, params, tol=tol_m3)
            pred_ref = waktu_tumbukan(*s0, y_tgt, params, tol=1e-13)
        except ValueError:
            pred = None
            pred_ref = None

        traj = simulasi_lintasan_rk4(s0, y_tgt, step_h_m7, params)
        first_detail = rk4_step_detail(s0, step_h_m7, params)

        # Cek tabrakan segmen terhadap poligon rintangan
        display_pts: list[tuple[float, float, float, float, float]] = [traj.points[0]]
        obstacle_hit: str | None = None
        impact_t = traj.impact_time
        impact_x = traj.impact_x
        impact_y = traj.points[-1][2]

        for i in range(len(traj.points) - 1):
            p1 = traj.points[i]
            p2 = traj.points[i + 1]
            hit = check_segment_obstacles((p1[1], p1[2]), (p2[1], p2[2]), self.mission.obstacles)
            if hit is not None:
                obstacle_hit = hit.obstacle_name
                impact_t = p1[0] + hit.ratio * (p2[0] - p1[0])
                impact_x, impact_y = hit.point
                vx = p1[3] + hit.ratio * (p2[3] - p1[3])
                vy = p1[4] + hit.ratio * (p2[4] - p1[4])
                display_pts.append((impact_t, impact_x, impact_y, vx, vy))
                break
            display_pts.append(p2)

        # Kurva bayangan analitik (ghost curve)
        t_curve_end = pred_ref.time if pred_ref is not None else impact_t
        analytic_pts: list[tuple[float, float]] = []
        samples = 140
        for i in range(samples):
            tt = t_curve_end * i / (samples - 1)
            ax, ay, _, _ = solusi_analitik(tt, *s0, params)
            analytic_pts.append((ax, ay))

        # Penilaian status & skor
        target_offset = abs(impact_x - self.mission.target_x)
        reached_target_alt = abs(impact_y - y_tgt) <= 0.25

        if obstacle_hit is not None:
            outcome, stars, score = "TERHALANG", 0, 0
        elif reached_target_alt and target_offset <= DIRECT_HIT_RADIUS:
            outcome, stars, score = "DIRECT HIT", 3, 300
        elif reached_target_alt and target_offset <= NEAR_HIT_RADIUS:
            outcome, stars, score = "NEAR HIT", 2, 150
        else:
            outcome, stars, score = "MISS", 0, 0

        return ShotRecord(
            angle_deg=self.angle_deg,
            speed=self.speed,
            state0=s0,
            tol_m3=tol_m3,
            step_h_m7=step_h_m7,
            prediction=pred,
            prediction_ref=pred_ref,
            trajectory=traj,
            display_points=tuple(display_pts),
            analytic_curve=tuple(analytic_pts),
            first_step_detail=first_detail,
            outcome=outcome,
            obstacle_hit=obstacle_hit,
            impact_x=impact_x,
            impact_y=impact_y,
            impact_time=impact_t,
            target_offset=target_offset,
            stars=stars,
            score=score,
            preset_label=label,
        )

    def fire(self) -> ShotRecord | None:
        """Luncurkan proyektil dengan konfigurasi numerik aktif."""
        if self.in_flight or self.ammo_left <= 0:
            return None
        if self.active_shot is not None:
            self.previous_shot = self.active_shot
        shot = self._build_shot(self.tol_m3, self.step_h_m7, self.mode_summary)
        self.active_shot = shot
        self.ammo_left -= 1
        self.in_flight = True
        self.flight_elapsed = 0.0
        return shot

    def run_instant_compare_ab(self) -> tuple[ShotRecord, ShotRecord]:
        """Fitur 1-klik Lab: tampilkan Konfig A sebagai overlay & luncurkan Konfig B."""
        shot_a = self._build_shot(M3_TOL_A, M7_H_A, "PAKET A (Kasar)")
        self.active_preset_id = "paket_b"
        self.tol_m3 = M3_TOL_B
        self.step_h_m7 = M7_H_B
        self.recompute_prediction()
        shot_b = self._build_shot(M3_TOL_B, M7_H_B, "PAKET B (Presisi)")
        self.previous_shot = shot_a
        self.active_shot = shot_b
        self.compare_overlay = True
        self.in_flight = True
        self.flight_elapsed = 0.0
        return shot_a, shot_b

    def update(self, dt: float) -> ShotRecord | None:
        """Majukan animasi terbang; kembalikan ShotRecord tepat pada frame tumbukan."""
        if not self.in_flight or self.active_shot is None:
            return None
        self.flight_elapsed += dt * self.flight_speed_mult
        if self.flight_elapsed >= self.active_shot.impact_time:
            self.flight_elapsed = self.active_shot.impact_time
            self.in_flight = False
            shot = self.active_shot
            if shot.stars > self.best_stars:
                self.best_stars = shot.stars
            if shot.score > self.best_score:
                self.best_score = shot.score
            if shot.stars >= 2:
                self.mission_won = True
            elif self.ammo_left <= 0 and not self.mission_won:
                self.mission_failed = True
            return shot
        return None

    def current_projectile_state(self) -> tuple[float, float, float, float, float, int]:
        """Kembalikan (t, x, y, vx, vy, seg_idx) proyektil sepanjang display_points."""
        shot = self.active_shot
        if shot is None:
            s0 = self.state0
            return 0.0, s0[0], s0[1], s0[2], s0[3], 0
        pts = shot.display_points
        t_cur = min(self.flight_elapsed, shot.impact_time)
        for i in range(len(pts) - 1):
            p1, p2 = pts[i], pts[i + 1]
            if p1[0] <= t_cur <= p2[0]:
                span = p2[0] - p1[0]
                u = (t_cur - p1[0]) / span if span > 1e-12 else 1.0
                return (
                    t_cur,
                    p1[1] + u * (p2[1] - p1[1]),
                    p1[2] + u * (p2[2] - p1[2]),
                    p1[3] + u * (p2[3] - p1[3]),
                    p1[4] + u * (p2[4] - p1[4]),
                    i,
                )
        last = pts[-1]
        return last[0], last[1], last[2], last[3], last[4], len(pts) - 1
