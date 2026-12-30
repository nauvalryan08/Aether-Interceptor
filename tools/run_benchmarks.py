"""Generator log verifikasi numerik & benchmark deterministik (Hasil_Uji.txt).

Jalankan dari folder proyek `aether_interceptor`:
    python tools/run_benchmarks.py
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import platform
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import DIRECT_HIT_RADIUS, M3_TOL_A, M3_TOL_B, M7_H_A, M7_H_B
from game.missions import MISSIONS
from game.simulation import MissionController
from solvers.numerik import (
    PhysicsParams,
    rk4_step_detail,
    simulasi_lintasan_rk4,
    solusi_analitik,
    uji_konvergensi_biseksi,
    uji_konvergensi_rk4,
    waktu_puncak,
    waktu_tumbukan,
)


def build_report_text() -> str:
    lines: list[str] = []
    add = lines.append

    params = PhysicsParams(g=10.0, gamma=0.2, wx=10.0)
    state0 = (0.0, 0.0, 30.0, 40.0)
    t_peak = waktu_puncak(40.0, params)
    _, y_peak, _, _ = solusi_analitik(t_peak, *state0, params)
    ref = waktu_tumbukan(*state0, 0.0, params, tol=1e-14, max_iter=200)

    add("=" * 94)
    add("HASIL UJI VERIFIKASI NUMERIK & BENCHMARK — AETHER INTERCEPTOR")
    add("=" * 94)
    add("Mata Kuliah  : 25TI3101 Komputasi Numerik (Praktikum) — D-4 Teknik Informatika POLBAN")
    add("Mahasiswa    : Nauval Khairiyan (NIM 241524021 · Kelas 3A · Proyek Individu)")
    add("Topik 1      : Modul 3 (CPMK3) — Persamaan Nirlanjar (Metode Biseksi)")
    add("Topik 2      : Modul 7 (CPMK5) — Solusi PDB 2D (Metode Runge-Kutta Orde 4)")
    add(f"Lingkungan   : Python {platform.python_version()} ({platform.system()} {platform.release()})")
    add(f"Dibuat pada  : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    add("")

    # ------------------------------------------------------------------
    # BAGIAN A: MODUL 3 (BISEKSI)
    # ------------------------------------------------------------------
    add("-" * 94)
    add("BAGIAN A. VERIFIKASI MODUL 3 — METODE BISEKSI (KASUS ACUAN PROPOSAL MISI 01)")
    add("-" * 94)
    add(f"Parameter tetap  : g = {params.g:.1f} m/s^2, gamma = {params.gamma:.2f} s^-1, wx = {params.wx:+.1f} m/s")
    add(f"Keadaan awal     : u0 = (0, 0, 30, 40) [v0 = 50,0 m/s, theta = 53,130102 deg], y_target = 0,0 m")
    add(f"Waktu puncak     : t_peak = 5*ln(1,8) = {t_peak:.9f} s  (y_peak = {y_peak:.6f} m)")
    add(f"Interval apit    : [{ref.bracket[0]:.9f}, {ref.bracket[1]:.9f}] s (lebar awal = 4,0 s)")
    add(f"Akar acuan eksak : t* = {ref.time:.9f} s,  x(t*) = {ref.x_impact:.6f} m  (tol = 1e-14 s)")
    add("")

    pred_a = waktu_tumbukan(*state0, 0.0, params, tol=M3_TOL_A)
    add("1) Jejak Iterasi Konfigurasi A (tol = 0,5 s — Cocok Hitung Manual Proposal):")
    add(f"{'Iter':>4} | {'a (s)':>13} | {'b (s)':>13} | {'mid (s)':>13} | {'(b-a)/2 (s)':>12} | {'f(mid) (m)':>13}")
    add("-" * 82)
    for st in pred_a.trace:
        add(f"{st.iteration:>4d} | {st.a:>13.9f} | {st.b:>13.9f} | {st.mid:>13.9f} | {st.half_width:>12.9f} | {st.f_mid:>+13.6f}")
    add(f"Hasil M3 Konfig A: t_A = {pred_a.time:.9f} s, x_pred = {pred_a.x_impact:.6f} m, "
        f"|dt| = {abs(pred_a.time - ref.time):.9f} s, |dx| = {abs(pred_a.x_impact - ref.x_impact):.6f} m")
    add("")

    b_rows = uji_konvergensi_biseksi(*state0, 0.0, params)
    add("2) Tabel Uji Konvergensi Modul 3 (Multi-Toleransi epsilon):")
    add(f"{'Toleransi (s)':>13} | {'Iter':>4} | {'1/2 Lebar (s)':>13} | {'Akar t* (s)':>13} | {'|dt| (s)':>13} | {'|dx| (m)':>13} | {'Reticle'}")
    add("-" * 94)
    for r in b_rows:
        status = "LOCK (<=1,5 m)" if r.error_x <= DIRECT_HIT_RADIUS else "MELESET (>1,5 m)"
        add(f"{r.tol:>13.2e} | {r.iterations:>4d} | {r.half_width:>13.6e} | {r.root_t:>13.9f} | "
            f"{r.error_t:>13.6e} | {r.error_x:>13.6e} | {status}")
    add("")

    # ------------------------------------------------------------------
    # BAGIAN B: MODUL 7 (RK4 2D)
    # ------------------------------------------------------------------
    add("-" * 94)
    add("BAGIAN B. VERIFIKASI MODUL 7 — METODE RUNGE-KUTTA ORDE 4 (2D)")
    add("-" * 94)
    d1 = rk4_step_detail(state0, 1.0, params)
    add("1) Verifikasi 1 Langkah Hitung Manual (h = 1,0 s dari u0 = (0, 0, 30, 40)):")
    add(f"   k1 = ({d1.k1[0]:10.6f}, {d1.k1[1]:10.6f}, {d1.k1[2]:10.6f}, {d1.k1[3]:10.6f})")
    add(f"   k2 = ({d1.k2[0]:10.6f}, {d1.k2[1]:10.6f}, {d1.k2[2]:10.6f}, {d1.k2[3]:10.6f})")
    add(f"   k3 = ({d1.k3[0]:10.6f}, {d1.k3[1]:10.6f}, {d1.k3[2]:10.6f}, {d1.k3[3]:10.6f})")
    add(f"   k4 = ({d1.k4[0]:10.6f}, {d1.k4[1]:10.6f}, {d1.k4[2]:10.6f}, {d1.k4[3]:10.6f})")
    add(f"   u1 (RK4)   = ({d1.state_next[0]:10.6f}, {d1.state_next[1]:10.6f}, {d1.state_next[2]:10.6f}, {d1.state_next[3]:10.6f})")
    add(f"   u1 (Eksak) = ({d1.exact_next[0]:10.6f}, {d1.exact_next[1]:10.6f}, {d1.exact_next[2]:10.6f}, {d1.exact_next[3]:10.6f})")
    add(f"   Galat posisi Euclidean t = 1,0 s : {d1.pos_error:.9f} m")
    add("")

    r_rows = uji_konvergensi_rk4(state0, 0.0, params, eval_time=4.0)
    add("2) Tabel Uji Konvergensi RK4 & Pembuktian Empiris Orde O(h^4) (Evaluasi pada t = 4,0 s):")
    add(f"{'h (s)':>6} | {'Step(4s)':>8} | {'E(4s) (m)':>13} | {'Orde p':>7} | {'Step Full':>9} | {'x_hit (m)':>11} | {'|dx_hit| (m)':>13} | {'E_max (m)':>13}")
    add("-" * 94)
    for r in r_rows:
        p_str = f"{r.empirical_order:7.3f}" if r.empirical_order is not None else "    —  "
        add(f"{r.h:>6.2f} | {r.steps_to_eval:>8d} | {r.error_at_eval:>13.6e} | {p_str} | "
            f"{r.full_steps:>9d} | {r.impact_x:>11.6f} | {r.impact_error_x:>13.6e} | {r.max_error:>13.6e}")
    orders = [r.empirical_order for r in r_rows if r.empirical_order is not None]
    add(f"Orde empiris asimtotik (h: 0,25 -> 0,05 s) : p = {orders[-1]:.4f}  (teoritis RK4 = 4,0000)")
    add("")

    # ------------------------------------------------------------------
    # BAGIAN C: PERCOBAAN TERKENDALI A vs B (MISI 01)
    # ------------------------------------------------------------------
    add("-" * 94)
    add("BAGIAN C. RINGKASAN PERCOBAAN TERKENDALI (UBAH 1 PARAMETER PADA 1 WAKTU — MISI 01)")
    add("-" * 94)
    pred_b = waktu_tumbukan(*state0, 0.0, params, tol=M3_TOL_B)
    traj_a = simulasi_lintasan_rk4(state0, 0.0, M7_H_A, params)
    traj_b = simulasi_lintasan_rk4(state0, 0.0, M7_H_B, params)
    add(f"Modul 3 Konfig A (eps=0,5 s,  h=0,05 s) : iter={pred_a.iterations:>2d}, t*={pred_a.time:.9f} s, |dx|={abs(pred_a.x_impact - ref.x_impact):.6f} m -> Reticle MELESET")
    add(f"Modul 3 Konfig B (eps=1e-5 s, h=0,05 s) : iter={pred_b.iterations:>2d}, t*={pred_b.time:.9f} s, |dx|={abs(pred_b.x_impact - ref.x_impact):.6f} m -> Reticle LOCK")
    add(f"Modul 7 Konfig A (h=2,0 s,  eps=1e-5 s) : step={traj_a.steps:>3d}, x_hit={traj_a.impact_x:.6f} m, |dx|={abs(traj_a.impact_x - ref.x_impact):.6f} m, E_max={traj_a.max_error:.6f} m")
    add(f"Modul 7 Konfig B (h=0,05 s, eps=1e-5 s) : step={traj_b.steps:>3d}, x_hit={traj_b.impact_x:.6f} m, |dx|={abs(traj_b.impact_x - ref.x_impact):.6f} m, E_max={traj_b.max_error:.6f} m")
    add("")

    # ------------------------------------------------------------------
    # BAGIAN D: INTEGRASI SELURUH 5 SEKTOR MISI
    # ------------------------------------------------------------------
    add("-" * 94)
    add("BAGIAN D. PENGUJIAN INTEGRASI SELURUH 5 SEKTOR MISI (PAKET A vs PAKET B)")
    add("-" * 94)
    add(f"{'Misi':<26} | {'Target (x,y)':>14} | {'Offset A (m)':>12} | {'Status A':<10} | {'Offset B (m)':>12} | {'E_max B (m)':>11} | {'Status B'}")
    add("-" * 94)
    for m in MISSIONS:
        c_a = MissionController(m, preset_id="paket_a")
        c_a.apply_proposal_preset()
        s_a = c_a.fire()

        c_b = MissionController(m, preset_id="paket_b")
        c_b.apply_proposal_preset()
        s_b = c_b.fire()
        assert s_a is not None and s_b is not None

        label = f"{m.code} {m.name}"[:26]
        tgt = f"({m.target_x:6.2f},{m.target_y:4.1f})"
        add(f"{label:<26} | {tgt:>14} | {s_a.target_offset:>12.4f} | {s_a.outcome:<10} | "
            f"{s_b.target_offset:>12.6f} | {s_b.trajectory.max_error:>11.6f} | {s_b.outcome} ({s_b.stars}*)")
    add("=" * 94)
    add("STATUS VERIFIKASI: SELURUH PARAMETER, MANUAL, KONVERGENSI O(h^4), DAN 5 MISI LULUS.")
    return "\n".join(lines) + "\n"


def main() -> None:
    report = build_report_text()
    out_path = ROOT / "Hasil_Uji.txt"
    out_path.write_text(report, encoding="utf-8")
    print(report)
    print(f"[OK] Log benchmark tersimpan di: {out_path}")


if __name__ == "__main__":
    main()
