"""Uji unit awal modul numerik Aether Interceptor (Modul 3 & Modul 7)."""

import math
import pytest

from solvers.numerik import (
    PhysicsParams,
    rk4_step,
    simulasi_lintasan_rk4,
    simulasi_sampai_waktu,
    solusi_analitik,
    waktu_puncak,
    waktu_tumbukan,
)

PARAMS = PhysicsParams(g=10.0, gamma=0.2, wx=10.0)
STATE0 = (0.0, 0.0, 30.0, 40.0)


def test_modul3_biseksi_konfigurasi_a_cocok_manual():
    pred_a = waktu_tumbukan(*STATE0, y_target=0.0, params=PARAMS, tol=0.5)
    t_peak = waktu_puncak(STATE0[3], PARAMS)
    # Interval awal [t_peak, t_peak + 4], 2 pembelahan -> mid = t_peak + 3.5
    assert pred_a.iterations == 2
    assert pred_a.half_width == pytest.approx(0.5, abs=1e-12)
    assert pred_a.time == pytest.approx(t_peak + 3.5, abs=1e-12)


def test_modul3_biseksi_konfigurasi_b_memenuhi_ambang():
    ref = waktu_tumbukan(*STATE0, y_target=0.0, params=PARAMS, tol=1e-14)
    pred_b = waktu_tumbukan(*STATE0, y_target=0.0, params=PARAMS, tol=1e-5)
    assert abs(pred_b.time - ref.time) <= 1e-5
    assert abs(pred_b.x_impact - ref.x_impact) <= 1e-3
    assert pred_b.iterations == 18


def test_modul7_rk4_satu_langkah_cocok_manual():
    s1 = rk4_step(STATE0, h=1.0, params=PARAMS)
    assert s1[0] == pytest.approx(168.76 / 6.0, abs=1e-12)
    assert s1[1] == pytest.approx(31.57, abs=1e-12)
    assert s1[2] == pytest.approx(26.374666666666666, abs=1e-12)
    assert s1[3] == pytest.approx(23.686, abs=1e-12)


def test_modul7_rk4_konfigurasi_a_dan_b_pada_t4():
    ex4 = solusi_analitik(4.0, *STATE0, PARAMS)
    s_a, _, steps_a = simulasi_sampai_waktu(STATE0, t_end=4.0, h=2.0, params=PARAMS)
    s_b, _, steps_b = simulasi_sampai_waktu(STATE0, t_end=4.0, h=0.05, params=PARAMS)

    err_a = math.hypot(s_a[0] - ex4[0], s_a[1] - ex4[1])
    err_b = math.hypot(s_b[0] - ex4[0], s_b[1] - ex4[1])

    assert steps_a == 2 and steps_b == 80
    assert err_a == pytest.approx(0.049414860, abs=1e-6)
    assert err_b <= 1e-6
    assert err_b < err_a / 1_000_000


def test_modul7_rk4_simulasi_penuh_tumbukan():
    ref = waktu_tumbukan(*STATE0, y_target=0.0, params=PARAMS, tol=1e-14)
    res_a = simulasi_lintasan_rk4(STATE0, y_target=0.0, h=2.0, params=PARAMS)
    res_b = simulasi_lintasan_rk4(STATE0, y_target=0.0, h=0.05, params=PARAMS)

    assert abs(res_a.impact_x - ref.x_impact) > 1.0
    assert abs(res_b.impact_x - ref.x_impact) < 0.001
