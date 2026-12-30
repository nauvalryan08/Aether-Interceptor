"""Definisi 5 misi progresif Aether Interceptor (Misi 01 = Acuan Eksak Proposal)."""

from __future__ import annotations

from dataclasses import dataclass

from config import PROPOSAL_ANGLE_DEG, PROPOSAL_SPEED
from solvers.numerik import PhysicsParams, solusi_analitik, waktu_tumbukan
import math

Point2D = tuple[float, float]


@dataclass(frozen=True)
class SkyTheme:
    """Palet warna langit, pegunungan parallax, dan aksen visual per sektor."""

    name: str
    sky_top: tuple[int, int, int]
    sky_bottom: tuple[int, int, int]
    ridge_far: tuple[int, int, int]
    ridge_mid: tuple[int, int, int]
    ground_fill: tuple[int, int, int]
    ground_edge: tuple[int, int, int]
    obstacle_fill: tuple[int, int, int]
    obstacle_edge: tuple[int, int, int]
    accent: tuple[int, int, int]
    moon_pos: tuple[float, float]  # fraksi arena (0..1, 0..1)


@dataclass(frozen=True)
class MissionSpec:
    """Spesifikasi lengkap satu misi balistik."""

    mission_id: int
    code: str
    name: str
    tagline: str
    params: PhysicsParams
    target_x: float
    target_y: float
    world_x_max: float
    world_y_max: float
    start_angle_deg: float
    start_speed: float
    solution_angle_deg: float
    solution_speed: float
    ammo: int
    obstacles: tuple[tuple[str, tuple[Point2D, ...]], ...]
    theme: SkyTheme
    map_pos: tuple[float, float]  # Posisi node pada Peta Sektor (0..1, 0..1)
    is_proposal_ref: bool = False


def _exact_landing_x(angle_deg: float, speed: float, y_target: float, params: PhysicsParams) -> float:
    rad = math.radians(angle_deg)
    vx0 = speed * math.cos(rad)
    vy0 = speed * math.sin(rad)
    pred = waktu_tumbukan(0.0, 0.0, vx0, vy0, y_target, params, tol=1e-12)
    return round(pred.x_impact, 2)


# 5 Tema Langit Unik
THEME_TEAL = SkyTheme(
    name="Deep Teal Night",
    sky_top=(11, 22, 42),
    sky_bottom=(28, 60, 82),
    ridge_far=(18, 37, 56),
    ridge_mid=(23, 47, 67),
    ground_fill=(19, 49, 54),
    ground_edge=(106, 244, 188),
    obstacle_fill=(31, 56, 74),
    obstacle_edge=(96, 152, 178),
    accent=(106, 244, 188),
    moon_pos=(0.76, 0.22),
)

THEME_STORM = SkyTheme(
    name="Dusk Crimson Storm",
    sky_top=(26, 16, 36),
    sky_bottom=(74, 38, 56),
    ridge_far=(38, 22, 44),
    ridge_mid=(52, 30, 52),
    ground_fill=(44, 29, 42),
    ground_edge=(255, 146, 118),
    obstacle_fill=(62, 38, 56),
    obstacle_edge=(225, 126, 118),
    accent=(255, 164, 112),
    moon_pos=(0.24, 0.20),
)

THEME_AURORA = SkyTheme(
    name="Aurora Indigo",
    sky_top=(12, 18, 48),
    sky_bottom=(28, 54, 96),
    ridge_far=(20, 32, 66),
    ridge_mid=(28, 46, 82),
    ground_fill=(22, 44, 70),
    ground_edge=(116, 224, 255),
    obstacle_fill=(34, 56, 92),
    obstacle_edge=(126, 200, 248),
    accent=(116, 224, 255),
    moon_pos=(0.62, 0.18),
)

THEME_AMBER = SkyTheme(
    name="Amber Dense Fog",
    sky_top=(32, 24, 20),
    sky_bottom=(84, 62, 42),
    ridge_far=(48, 36, 28),
    ridge_mid=(62, 47, 34),
    ground_fill=(48, 40, 30),
    ground_edge=(255, 202, 102),
    obstacle_fill=(72, 54, 38),
    obstacle_edge=(234, 178, 98),
    accent=(255, 202, 102),
    moon_pos=(0.82, 0.24),
)

THEME_NEBULA = SkyTheme(
    name="Violet Nebula",
    sky_top=(22, 12, 44),
    sky_bottom=(66, 34, 92),
    ridge_far=(34, 22, 62),
    ridge_mid=(48, 30, 78),
    ground_fill=(34, 26, 58),
    ground_edge=(192, 144, 255),
    obstacle_fill=(56, 38, 86),
    obstacle_edge=(182, 138, 242),
    accent=(192, 144, 255),
    moon_pos=(0.35, 0.19),
)


# Hitung koordinat target eksak berdasarkan parameter fisika & solusi Direct Hit
_P1 = PhysicsParams(g=10.0, gamma=0.20, wx=10.0)
_P2 = PhysicsParams(g=9.8, gamma=0.25, wx=-12.0)
_P3 = PhysicsParams(g=10.0, gamma=0.18, wx=4.0)
_P4 = PhysicsParams(g=11.0, gamma=0.40, wx=-4.0)
_P5 = PhysicsParams(g=10.5, gamma=0.30, wx=14.0)

MISSIONS: tuple[MissionSpec, ...] = (
    MissionSpec(
        mission_id=1,
        code="MISI 01",
        name="Sektor Angin Timur",
        tagline="Acuan Resmi Proposal · Angin buritan +10 m/s dengan bukit pelindung di tengah.",
        params=_P1,
        target_x=_exact_landing_x(PROPOSAL_ANGLE_DEG, PROPOSAL_SPEED, 0.0, _P1),  # 139.16 m
        target_y=0.0,
        world_x_max=165.0,
        world_y_max=72.0,
        start_angle_deg=PROPOSAL_ANGLE_DEG,
        start_speed=PROPOSAL_SPEED,
        solution_angle_deg=PROPOSAL_ANGLE_DEG,
        solution_speed=PROPOSAL_SPEED,
        ammo=5,
        obstacles=(
            ("Bukit Tengah", ((56.0, 0.0), (68.0, 22.0), (78.0, 26.0), (90.0, 18.0), (100.0, 0.0))),
        ),
        theme=THEME_TEAL,
        map_pos=(0.14, 0.62),
        is_proposal_ref=True,
    ),
    MissionSpec(
        mission_id=2,
        code="MISI 02",
        name="Lembah Angin Sakal",
        tagline="Angin sakal kencang −12 m/s melawan proyektil melintasi menara tebing.",
        params=_P2,
        target_x=_exact_landing_x(52.0, 62.0, 0.0, _P2),
        target_y=0.0,
        world_x_max=145.0,
        world_y_max=82.0,
        start_angle_deg=44.0,
        start_speed=54.0,
        solution_angle_deg=52.0,
        solution_speed=62.0,
        ammo=5,
        obstacles=(
            ("Menara Tebing", ((42.0, 0.0), (45.0, 32.0), (54.0, 32.0), (58.0, 0.0))),
        ),
        theme=THEME_STORM,
        map_pos=(0.32, 0.36),
    ),
    MissionSpec(
        mission_id=3,
        code="MISI 03",
        name="Menara Suar Tinggi",
        tagline="Target di platform elevasi y = 18 m — menguji Biseksi & RK4 pada y_target > 0.",
        params=_P3,
        target_x=_exact_landing_x(54.0, 52.0, 18.0, _P3),
        target_y=18.0,
        world_x_max=155.0,
        world_y_max=76.0,
        start_angle_deg=46.0,
        start_speed=46.0,
        solution_angle_deg=54.0,
        solution_speed=52.0,
        ammo=5,
        obstacles=(
            ("Puncak Aurora", ((46.0, 0.0), (56.0, 26.0), (66.0, 30.0), (76.0, 19.0), (84.0, 0.0))),
        ),
        theme=THEME_AURORA,
        map_pos=(0.51, 0.58),
    ),
    MissionSpec(
        mission_id=4,
        code="MISI 04",
        name="Atmosfer Pekat Aether",
        tagline="Hambatan udara ekstrem γ = 0,40 s⁻¹ — lintasan menukik tajam & sangat sensitif pada h.",
        params=_P4,
        target_x=_exact_landing_x(52.0, 72.0, 0.0, _P4),
        target_y=0.0,
        world_x_max=115.0,
        world_y_max=72.0,
        start_angle_deg=44.0,
        start_speed=64.0,
        solution_angle_deg=52.0,
        solution_speed=72.0,
        ammo=5,
        obstacles=(
            ("Bukit Kabut A", ((22.0, 0.0), (29.0, 22.0), (36.0, 0.0))),
            ("Bukit Kabut B", ((44.0, 0.0), (52.0, 28.0), (60.0, 0.0))),
        ),
        theme=THEME_AMBER,
        map_pos=(0.69, 0.34),
    ),
    MissionSpec(
        mission_id=5,
        code="MISI 05",
        name="Koridor Badai Arunika",
        tagline="Sektor final · Angin +14 m/s, target menara y = 12 m, dan dua puncak rintangan.",
        params=_P5,
        target_x=_exact_landing_x(58.0, 58.0, 12.0, _P5),
        target_y=12.0,
        world_x_max=160.0,
        world_y_max=76.0,
        start_angle_deg=50.0,
        start_speed=52.0,
        solution_angle_deg=58.0,
        solution_speed=58.0,
        ammo=5,
        obstacles=(
            ("Pilar Barat", ((34.0, 0.0), (40.0, 28.0), (48.0, 26.0), (53.0, 0.0))),
            ("Pilar Timur", ((76.0, 0.0), (83.0, 25.0), (92.0, 21.0), (98.0, 0.0))),
        ),
        theme=THEME_NEBULA,
        map_pos=(0.86, 0.56),
    ),
)


def get_mission(mission_id: int) -> MissionSpec:
    for m in MISSIONS:
        if m.mission_id == mission_id:
            return m
    return MISSIONS[0]
