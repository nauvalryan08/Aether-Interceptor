"""Pengujian unit komprehensif Modul 3 (Biseksi) dan Modul 7 (RK4 2D).

Memverifikasi kesesuaian solver numerik terhadap hitung manual Proposal,
solusi analitik eksak, kasus batas (edge cases), invarian algoritme,
serta orde konvergensi empiris O(2^-n) dan O(h^4).
"""

from __future__ import annotations

import math

import pytest

from config import DIRECT_HIT_RADIUS
from solvers.numerik import (
    PhysicsParams,
    fungsi_ketinggian,
    rk4_step,
    rk4_step_detail,
    simulasi_lintasan_rk4,
    simulasi_sampai_waktu,
    solusi_analitik,
    uji_konvergensi_biseksi,
    uji_konvergensi_rk4,
    waktu_puncak,
    waktu_tumbukan,
)

# Kasus acuan resmi Proposal (Misi 01 · Sektor Angin Timur)
PARAMS_M1 = PhysicsParams(g=10.0, gamma=0.2, wx=10.0)
STATE0_M1 = (0.0, 0.0, 30.0, 40.0)


def test_modul3_biseksi_konfigurasi_a_cocok_manual() -> None:
    """Verifikasi M3 Konfig A (eps=0,5 s): 2 pembelahan & cocok hitung manual."""
    t_peak = waktu_puncak(40.0, PARAMS_M1)
    assert t_peak == pytest.approx(5.0 * math.log(1.8), abs=1e-12)
    assert t_peak == pytest.approx(2.938933325, abs=1e-8)

    pred_a = waktu_tumbukan(*STATE0_M1, 0.0, PARAMS_M1, tol=0.5)
    assert pred_a.bracket[0] == pytest.approx(t_peak, abs=1e-12)
    assert pred_a.bracket[1] == pytest.approx(t_peak + 4.0, abs=1e-12)
    assert pred_a.iterations == 2
    assert pred_a.half_width == pytest.approx(0.5, abs=1e-12)
    assert pred_a.time == pytest.approx(6.438933325, abs=1e-8)
    assert pred_a.x_impact == pytest.approx(136.801261, abs=1e-5)

    ref = waktu_tumbukan(*STATE0_M1, 0.0, PARAMS_M1, tol=1e-14, max_iter=200)
    # Pada Konfig A, galat reticle > 1,5 m (keluar dari zona Direct Hit)
    assert abs(pred_a.x_impact - ref.x_impact) > DIRECT_HIT_RADIUS


def test_modul3_biseksi_konfigurasi_b_memenuhi_ambang() -> None:
    """Verifikasi M3 Konfig B (eps=1e-5 s): 18 pembelahan & galat < 1e-4 m."""
    ref = waktu_tumbukan(*STATE0_M1, 0.0, PARAMS_M1, tol=1e-14, max_iter=200)
    assert ref.time == pytest.approx(6.591869700, abs=1e-8)
    assert ref.x_impact == pytest.approx(139.161694, abs=1e-5)

    pred_b = waktu_tumbukan(*STATE0_M1, 0.0, PARAMS_M1, tol=1e-5)
    assert pred_b.iterations == 18
    assert pred_b.half_width <= 1e-5
    assert abs(pred_b.time - ref.time) < 1e-5
    assert abs(pred_b.x_impact - ref.x_impact) < 1e-3


def test_modul3_trace_invariants_dan_monotonisitas() -> None:
    """Verifikasi invarian jejak Biseksi: lebar interval terbelah tepat 1/2 tiap iterasi."""
    pred = waktu_tumbukan(*STATE0_M1, 0.0, PARAMS_M1, tol=1e-5)
    assert len(pred.trace) == pred.iterations + 1

    for idx, step in enumerate(pred.trace):
        assert step.iteration == idx
        assert step.a < step.mid < step.b
        assert step.mid == pytest.approx(0.5 * (step.a + step.b), abs=1e-12)
        assert step.half_width == pytest.approx(0.5 * (step.b - step.a), abs=1e-12)
        fa = fungsi_ketinggian(step.a, 0.0, 40.0, 0.0, PARAMS_M1)
        fb = fungsi_ketinggian(step.b, 0.0, 40.0, 0.0, PARAMS_M1)
        assert fa >= 0.0
        assert fb <= 0.0
        if idx > 0:
            prev_hw = pred.trace[idx - 1].half_width
            assert step.half_width == pytest.approx(0.5 * prev_hw, abs=1e-12)


def test_modul3_target_menara_tinggi_dan_edge_cases() -> None:
    """Verifikasi Biseksi pada target elevated (y_target > 0) serta validasi error."""
    p_m3 = PhysicsParams(g=10.0, gamma=0.18, wx=4.0)
    rad = math.radians(54.0)
    vx0, vy0 = 52.0 * math.cos(rad), 52.0 * math.sin(rad)
    pred = waktu_tumbukan(0.0, 0.0, vx0, vy0, 18.0, p_m3, tol=1e-5)
    assert pred.time > waktu_puncak(vy0, p_m3)
    assert abs(fungsi_ketinggian(pred.time, 0.0, vy0, 18.0, p_m3)) < 1e-3

    # Target lebih tinggi dari puncak lintasan wajib mengangkat ValueError
    with pytest.raises(ValueError, match="puncak"):
        waktu_tumbukan(*STATE0_M1, 150.0, PARAMS_M1, tol=1e-5)
    with pytest.raises(ValueError):
        waktu_tumbukan(*STATE0_M1, 0.0, PARAMS_M1, tol=0.0)
    with pytest.raises(ValueError):
        waktu_tumbukan(*STATE0_M1, 0.0, PARAMS_M1, tol=1e-5, max_iter=0)


def test_solusi_analitik_batas_vakum_gamma_nol() -> None:
    """Saat gamma = 0 (vakum), solusi analitik & Biseksi harus tepat cocok rumus parabola."""
    vac = PhysicsParams(g=10.0, gamma=0.0, wx=99.0)  # wx tidak berpengaruh jika gamma=0
    assert waktu_puncak(40.0, vac) == pytest.approx(4.0, abs=1e-12)
    x, y, vx, vy = solusi_analitik(3.0, 0.0, 0.0, 30.0, 40.0, vac)
    assert (x, y, vx, vy) == pytest.approx((90.0, 75.0, 30.0, 10.0), abs=1e-12)

    pred = waktu_tumbukan(0.0, 0.0, 30.0, 40.0, 0.0, vac, tol=1e-8)
    assert pred.time == pytest.approx(8.0, abs=1e-7)
    assert pred.x_impact == pytest.approx(240.0, abs=1e-5)


def test_modul7_rk4_satu_langkah_cocok_manual() -> None:
    """Verifikasi 1 langkah manual RK4 (h=1,0 s) cocok hingga k1..k4 & u1 eksak."""
    detail = rk4_step_detail(STATE0_M1, 1.0, PARAMS_M1)
    assert detail.k1 == pytest.approx((30.0, 40.0, -4.0, -18.0), abs=1e-12)
    assert detail.k2 == pytest.approx((28.0, 31.0, -3.6, -16.2), abs=1e-12)
    assert detail.k3 == pytest.approx((28.2, 31.9, -3.64, -16.38), abs=1e-12)
    assert detail.k4 == pytest.approx((26.36, 23.62, -3.272, -14.724), abs=1e-12)

    u1 = rk4_step(STATE0_M1, 1.0, PARAMS_M1)
    assert u1 == pytest.approx(detail.state_next, abs=1e-12)
    assert u1[0] == pytest.approx(28.126666667, abs=1e-8)
    assert u1[1] == pytest.approx(31.57, abs=1e-12)
    assert u1[2] == pytest.approx(26.374666667, abs=1e-8)
    assert u1[3] == pytest.approx(23.686, abs=1e-12)
    assert detail.pos_error == pytest.approx(0.001189, abs=1e-5)


def test_modul7_rk4_konfigurasi_a_dan_b_pada_t4() -> None:
    """Verifikasi galat RK4 pada t = 4,0 s: Konfig A (h=2,0 s) vs B (h=0,05 s)."""
    s_a, _, n_a = simulasi_sampai_waktu(STATE0_M1, 4.0, 2.0, PARAMS_M1)
    s_b, _, n_b = simulasi_sampai_waktu(STATE0_M1, 4.0, 0.05, PARAMS_M1)
    ex = solusi_analitik(4.0, *STATE0_M1, PARAMS_M1)

    err_a = math.hypot(s_a[0] - ex[0], s_a[1] - ex[1])
    err_b = math.hypot(s_b[0] - ex[0], s_b[1] - ex[1])
    assert n_a == 2
    assert n_b == 80
    assert err_a == pytest.approx(0.049414860, abs=1e-6)
    assert err_b < 1e-7
    assert err_a > err_b * 1_000_000


def test_modul7_rk4_simulasi_penuh_tumbukan() -> None:
    """Verifikasi simulasi penuh hingga y = 0: Konfig A (4 step) vs B (132 step)."""
    ref = waktu_tumbukan(*STATE0_M1, 0.0, PARAMS_M1, tol=1e-14, max_iter=200)
    traj_a = simulasi_lintasan_rk4(STATE0_M1, 0.0, 2.0, PARAMS_M1)
    traj_b = simulasi_lintasan_rk4(STATE0_M1, 0.0, 0.05, PARAMS_M1)

    assert traj_a.steps == 4
    assert traj_b.steps == 132
    assert traj_a.impact_x == pytest.approx(137.669840, abs=1e-4)
    assert traj_a.max_error == pytest.approx(1.863892, abs=1e-4)
    assert traj_b.impact_x == pytest.approx(139.161022, abs=1e-4)
    assert abs(traj_b.impact_x - ref.x_impact) < 0.001
    assert traj_b.max_error < 0.001


def test_modul7_dan_parameter_fisika_validasi() -> None:
    """Verifikasi penanganan input tidak valid pada parameter fisika dan RK4."""
    with pytest.raises(ValueError):
        solusi_analitik(-0.1, *STATE0_M1, PARAMS_M1)
    with pytest.raises(ValueError):
        solusi_analitik(1.0, *STATE0_M1, PhysicsParams(g=0.0, gamma=0.2, wx=0.0))
    with pytest.raises(ValueError):
        solusi_analitik(1.0, *STATE0_M1, PhysicsParams(g=10.0, gamma=-0.1, wx=0.0))
    with pytest.raises(ValueError):
        simulasi_sampai_waktu(STATE0_M1, 4.0, 0.0, PARAMS_M1)
    with pytest.raises(ValueError):
        simulasi_lintasan_rk4(STATE0_M1, 0.0, -0.05, PARAMS_M1)


def test_uji_konvergensi_biseksi_dan_orde_empiris_rk4() -> None:
    """Verifikasi tabel konvergensi Biseksi O(2^-n) & orde empiris RK4 p ≈ 4,0 (O(h^4))."""
    b_rows = uji_konvergensi_biseksi(*STATE0_M1, 0.0, PARAMS_M1)
    assert len(b_rows) == 5
    # Jumlah iterasi naik & galat batas setengah lebar mengecil monoton
    for i in range(1, len(b_rows)):
        assert b_rows[i].iterations > b_rows[i - 1].iterations
        assert b_rows[i].half_width < b_rows[i - 1].half_width
        assert b_rows[i].error_t <= b_rows[i].half_width

    r_rows = uji_konvergensi_rk4(STATE0_M1, 0.0, PARAMS_M1, eval_time=4.0)
    assert len(r_rows) == 5
    assert r_rows[0].empirical_order is None
    # Setiap penurunan h memperkecil galat E(4s) & orde empiris menuju 4.0
    for i in range(1, len(r_rows)):
        assert r_rows[i].error_at_eval < r_rows[i - 1].error_at_eval
        assert r_rows[i].empirical_order is not None
        assert 3.95 <= r_rows[i].empirical_order <= 4.30
    # Orde asimtotik pada pasangan h terkecil (0.25 -> 0.05) sangat dekat dengan 4.00
    assert r_rows[-1].empirical_order == pytest.approx(4.02, abs=0.05)
