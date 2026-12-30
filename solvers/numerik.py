"""Modul komputasi numerik murni Python untuk game Aether Interceptor.

Menerapkan dua topik dari modul dan CPMK berbeda (tanpa import Pygame):
- Modul 3 (CPMK3): Persamaan nirlanjar dengan metode Biseksi (`waktu_tumbukan`).
- Modul 7 (CPMK5): Solusi PDB 2D dengan metode Runge-Kutta orde 4
  (`rk4_step`, `rk4_step_detail`, `simulasi_sampai_waktu`, `simulasi_lintasan_rk4`).
"""

from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class PhysicsParams:
    """Parameter fisika atmosfer untuk lintasan proyektil 2D (satuan SI)."""

    g: float = 10.0       # Percepatan gravitasi (m/s^2)
    gamma: float = 0.2    # Koefisien hambatan linear per massa, c/m (1/s)
    wx: float = 10.0      # Kecepatan angin horizontal (m/s), positif ke kanan


@dataclass(frozen=True)
class BisectionStep:
    """Satu baris jejak iterasi metode Biseksi (untuk Mode Akademik & log)."""

    iteration: int        # Indeks evaluasi (0 = interval awal sebelum pembelahan)
    a: float              # Batas bawah interval (s)
    b: float              # Batas atas interval (s)
    mid: float            # Titik tengah (a + b) / 2 (s)
    half_width: float     # Setengah lebar (b - a) / 2 (s)
    f_mid: float          # Nilai f(mid) = y(mid) - y_target (m)


@dataclass(frozen=True)
class ImpactPrediction:
    """Hasil pencarian akar waktu tumbukan (Modul 3 - Biseksi)."""

    time: float                           # Estimasi waktu tumbukan t* (s)
    x_impact: float                       # Prediksi posisi horizontal x(t*) (m)
    iterations: int                       # Jumlah pembelahan interval yang dilakukan
    half_width: float                     # Setengah lebar interval akhir (s)
    bracket: tuple[float, float]          # Interval apit awal [a, b] (s)
    trace: tuple[BisectionStep, ...] = () # Jejak langkah pembelahan untuk Mode Akademik


@dataclass(frozen=True)
class RK4StageDetail:
    """Rincian empat tahap kemiringan RK4 untuk satu langkah (verifikasi manual)."""

    h: float
    state0: tuple[float, float, float, float]
    k1: tuple[float, float, float, float]
    k2: tuple[float, float, float, float]
    k3: tuple[float, float, float, float]
    k4: tuple[float, float, float, float]
    state_next: tuple[float, float, float, float]
    exact_next: tuple[float, float, float, float]
    pos_error: float


@dataclass(frozen=True)
class TrajectoryResult:
    """Hasil simulasi lintasan proyektil 2D (Modul 7 - RK4)."""

    points: tuple[tuple[float, float, float, float, float], ...]  # (t, x, y, vx, vy)
    impact_time: float    # Waktu tumbukan hasil interpolasi kontak (s)
    impact_x: float       # Posisi horizontal tumbukan x_hit (m)
    max_error: float      # Galat posisi Euclidean maksimum terhadap acuan analitik (m)
    steps: int            # Jumlah langkah RK4 yang dieksekusi


@dataclass(frozen=True)
class ExperimentPreset:
    """Preset konfigurasi percobaan terkendali (Konfigurasi A, Tambahan, & B)."""

    preset_id: str
    title: str
    subtitle: str
    tol_m3: float
    step_h_m7: float
    focus_module: str  # "M3", "M7", atau "BOTH"
    badge: str         # "A", "M", atau "B"


@dataclass(frozen=True)
class BisectionConvergenceRow:
    """Satu baris hasil uji konvergensi Biseksi pada toleransi tertentu."""

    tol: float
    iterations: int
    root_t: float
    x_impact: float
    error_t: float
    error_x: float
    half_width: float


@dataclass(frozen=True)
class RK4ConvergenceRow:
    """Satu baris hasil uji konvergensi RK4 beserta orde empiris p."""

    h: float
    steps_to_eval: int
    eval_time: float
    error_at_eval: float
    empirical_order: float | None
    full_steps: int
    impact_x: float
    impact_error_x: float
    max_error: float


EXPERIMENT_PRESETS: dict[str, ExperimentPreset] = {
    "paket_b": ExperimentPreset(
        preset_id="paket_b",
        title="Paket B · Presisi (Bawaan)",
        subtitle="M3 ε = 10⁻⁵ s  |  M7 h = 0,05 s",
        tol_m3=1e-5,
        step_h_m7=0.05,
        focus_module="BOTH",
        badge="B",
    ),
    "paket_a": ExperimentPreset(
        preset_id="paket_a",
        title="Paket A · Kasar (Pembanding)",
        subtitle="M3 ε = 0,5 s  |  M7 h = 2,0 s",
        tol_m3=0.5,
        step_h_m7=2.0,
        focus_module="BOTH",
        badge="A",
    ),
    "m3_a": ExperimentPreset(
        preset_id="m3_a",
        title="Modul 3 · Konfig A (Toleransi Kasar)",
        subtitle="Ubah ε = 0,5 s  (h tetap 0,05 s)",
        tol_m3=0.5,
        step_h_m7=0.05,
        focus_module="M3",
        badge="A",
    ),
    "m3_b": ExperimentPreset(
        preset_id="m3_b",
        title="Modul 3 · Konfig B (Toleransi Presisi)",
        subtitle="Ubah ε = 10⁻⁵ s  (h tetap 0,05 s)",
        tol_m3=1e-5,
        step_h_m7=0.05,
        focus_module="M3",
        badge="B",
    ),
    "m7_a": ExperimentPreset(
        preset_id="m7_a",
        title="Modul 7 · Konfig A (Langkah Besar)",
        subtitle="Ubah h = 2,0 s  (ε tetap 10⁻⁵ s)",
        tol_m3=1e-5,
        step_h_m7=2.0,
        focus_module="M7",
        badge="A",
    ),
    "m7_b": ExperimentPreset(
        preset_id="m7_b",
        title="Modul 7 · Konfig B (Langkah Halus)",
        subtitle="Ubah h = 0,05 s  (ε tetap 10⁻⁵ s)",
        tol_m3=1e-5,
        step_h_m7=0.05,
        focus_module="M7",
        badge="B",
    ),
    "m3_mid": ExperimentPreset(
        preset_id="m3_mid",
        title="M3 Tambahan · ε = 10⁻² s",
        subtitle="Sedang: ε = 0,01 s  (h tetap 0,05 s)",
        tol_m3=1e-2,
        step_h_m7=0.05,
        focus_module="M3",
        badge="M",
    ),
    "m7_1s": ExperimentPreset(
        preset_id="m7_1s",
        title="M7 Manual · h = 1,0 s",
        subtitle="Langkah hitung manual (ε tetap 10⁻⁵ s)",
        tol_m3=1e-5,
        step_h_m7=1.0,
        focus_module="M7",
        badge="M",
    ),
    "m7_mid": ExperimentPreset(
        preset_id="m7_mid",
        title="M7 Tambahan · h = 0,25 s",
        subtitle="Sedang: h = 0,25 s  (ε tetap 10⁻⁵ s)",
        tol_m3=1e-5,
        step_h_m7=0.25,
        focus_module="M7",
        badge="M",
    ),
}


def solusi_analitik(
    t: float,
    x0: float,
    y0: float,
    vx0: float,
    vy0: float,
    params: PhysicsParams,
) -> tuple[float, float, float, float]:
    """Hitung keadaan analitik eksak (x, y, vx, vy) pada waktu t >= 0."""
    if t < 0:
        raise ValueError("Waktu t tidak boleh negatif.")
    if params.g <= 0:
        raise ValueError("Percepatan gravitasi g harus positif.")
    if params.gamma < 0:
        raise ValueError("Koefisien hambatan gamma tidak boleh negatif.")
    if params.gamma == 0:
        x = x0 + vx0 * t
        y = y0 + vy0 * t - 0.5 * params.g * t * t
        vx = vx0
        vy = vy0 - params.g * t
        return x, y, vx, vy

    e = math.exp(-params.gamma * t)
    one_minus_e = -math.expm1(-params.gamma * t)
    v_inf = -params.g / params.gamma

    vx = params.wx + (vx0 - params.wx) * e
    x = x0 + params.wx * t + ((vx0 - params.wx) / params.gamma) * one_minus_e
    vy = v_inf + (vy0 - v_inf) * e
    y = y0 + v_inf * t + ((vy0 - v_inf) / params.gamma) * one_minus_e
    return x, y, vx, vy


def waktu_puncak(vy0: float, params: PhysicsParams) -> float:
    """Hitung waktu eksak saat proyektil mencapai ketinggian maksimum (vy = 0)."""
    if params.g <= 0:
        raise ValueError("Percepatan gravitasi g harus positif.")
    if params.gamma < 0:
        raise ValueError("Koefisien hambatan gamma tidak boleh negatif.")
    if vy0 <= 0:
        return 0.0
    if params.gamma == 0:
        return vy0 / params.g
    return math.log(1.0 + params.gamma * vy0 / params.g) / params.gamma


def fungsi_ketinggian(
    t: float,
    y0: float,
    vy0: float,
    y_target: float,
    params: PhysicsParams,
) -> float:
    """Evaluasi persamaan nirlanjar f(t) = y(t) - y_target."""
    _, y, _, _ = solusi_analitik(t, 0.0, y0, 0.0, vy0, params)
    return y - y_target


def waktu_tumbukan(
    x0: float,
    y0: float,
    vx0: float,
    vy0: float,
    y_target: float,
    params: PhysicsParams,
    tol: float = 1e-5,
    max_iter: int = 100,
) -> ImpactPrediction:
    """Modul 3: Cari waktu tumbukan t* (fase turun) dengan metode Biseksi.

    Interval awal [a, b] dimulai dari a = waktu_puncak(vy0, params), lalu b
    dicari dengan menggandakan rentang span = 1, 2, 4, ... sampai f(b) <= 0.
    Berhenti saat setengah lebar interval (b - a)/2 <= tol atau f(mid) == 0.
    """
    if tol <= 0:
        raise ValueError("Toleransi harus bernilai positif.")
    if max_iter <= 0:
        raise ValueError("Batas iterasi harus positif.")

    a = waktu_puncak(vy0, params)
    fa = fungsi_ketinggian(a, y0, vy0, y_target, params)
    if fa < 0:
        raise ValueError("Target berada di atas ketinggian puncak lintasan.")

    span = 1.0
    b = a + span
    while fungsi_ketinggian(b, y0, vy0, y_target, params) > 0:
        span *= 2.0
        b = a + span
        if span > 1e6:
            raise ValueError("Gagal mengapit akar waktu tumbukan.")

    initial_bracket = (a, b)
    trace: list[BisectionStep] = []
    iterations = 0

    for _ in range(max_iter):
        mid = 0.5 * (a + b)
        half_width = 0.5 * (b - a)
        fmid = fungsi_ketinggian(mid, y0, vy0, y_target, params)
        trace.append(BisectionStep(iterations, a, b, mid, half_width, fmid))
        if half_width <= tol or fmid == 0.0:
            x_impact, _, _, _ = solusi_analitik(mid, x0, y0, vx0, vy0, params)
            return ImpactPrediction(
                mid, x_impact, iterations, half_width, initial_bracket, tuple(trace)
            )
        if fa * fmid > 0:
            a, fa = mid, fmid
        else:
            b = mid
        iterations += 1

    mid = 0.5 * (a + b)
    half_width = 0.5 * (b - a)
    fmid = fungsi_ketinggian(mid, y0, vy0, y_target, params)
    trace.append(BisectionStep(iterations, a, b, mid, half_width, fmid))
    x_impact, _, _, _ = solusi_analitik(mid, x0, y0, vx0, vy0, params)
    return ImpactPrediction(
        mid, x_impact, iterations, half_width, initial_bracket, tuple(trace)
    )


def turunan_keadaan(
    state: tuple[float, float, float, float],
    params: PhysicsParams,
) -> tuple[float, float, float, float]:
    """Hitung turunan vektor keadaan (dx/dt, dy/dt, dvx/dt, dvy/dt)."""
    _, _, vx, vy = state
    ax = -params.gamma * (vx - params.wx)
    ay = -params.g - params.gamma * vy
    return vx, vy, ax, ay


def rk4_step(
    state: tuple[float, float, float, float],
    h: float,
    params: PhysicsParams,
) -> tuple[float, float, float, float]:
    """Modul 7: Hitung satu langkah Runge-Kutta orde 4 untuk vektor (x, y, vx, vy)."""
    k1 = turunan_keadaan(state, params)
    s2 = tuple(u + 0.5 * h * k for u, k in zip(state, k1))
    k2 = turunan_keadaan(s2, params)
    s3 = tuple(u + 0.5 * h * k for u, k in zip(state, k2))
    k3 = turunan_keadaan(s3, params)
    s4 = tuple(u + h * k for u, k in zip(state, k3))
    k4 = turunan_keadaan(s4, params)

    return tuple(
        u + (h / 6.0) * (a + 2.0 * b + 2.0 * c + d)
        for u, a, b, c, d in zip(state, k1, k2, k3, k4)
    )


def rk4_step_detail(
    state: tuple[float, float, float, float],
    h: float,
    params: PhysicsParams,
) -> RK4StageDetail:
    """Hitung satu langkah RK4 sekaligus mengembalikan k1..k4 dan galat posisi."""
    k1 = turunan_keadaan(state, params)
    s2 = tuple(u + 0.5 * h * k for u, k in zip(state, k1))
    k2 = turunan_keadaan(s2, params)
    s3 = tuple(u + 0.5 * h * k for u, k in zip(state, k2))
    k3 = turunan_keadaan(s3, params)
    s4 = tuple(u + h * k for u, k in zip(state, k3))
    k4 = turunan_keadaan(s4, params)
    nxt = tuple(
        u + (h / 6.0) * (a + 2.0 * b + 2.0 * c + d)
        for u, a, b, c, d in zip(state, k1, k2, k3, k4)
    )
    ex = solusi_analitik(h, *state, params)
    err = math.hypot(nxt[0] - ex[0], nxt[1] - ex[1])
    return RK4StageDetail(h, state, k1, k2, k3, k4, nxt, ex, err)


def simulasi_sampai_waktu(
    state0: tuple[float, float, float, float],
    t_end: float,
    h: float,
    params: PhysicsParams,
) -> tuple[tuple[float, float, float, float], float, int]:
    """Integrasikan PDB 2D dengan RK4 dari t = 0 sampai t_end dengan langkah h."""
    if h <= 0 or t_end < 0:
        raise ValueError("Ukuran langkah h harus positif dan t_end tidak negatif.")
    n_steps = round(t_end / h)
    state = state0
    t = 0.0
    max_err = 0.0
    for _ in range(n_steps):
        state = rk4_step(state, h, params)
        t += h
        ex = solusi_analitik(t, *state0, params)
        max_err = max(max_err, math.hypot(state[0] - ex[0], state[1] - ex[1]))
    return state, max_err, n_steps


def simulasi_lintasan_rk4(
    state0: tuple[float, float, float, float],
    y_target: float,
    h: float,
    params: PhysicsParams,
    t_max: float = 30.0,
) -> TrajectoryResult:
    """Modul 7: Simulasikan lintasan penuh proyektil 2D hingga menyentuh y_target."""
    if h <= 0:
        raise ValueError("Ukuran langkah h harus bernilai positif.")

    state = state0
    t = 0.0
    points: list[tuple[float, float, float, float, float]] = [(t, *state)]
    max_error = 0.0
    steps = 0

    while t < t_max:
        nxt = rk4_step(state, h, params)
        steps += 1
        t_next = t + h
        # Deteksi kontak saat proyektil bergerak turun melintasi y_target
        crossing_down = state[1] > y_target and nxt[1] <= y_target
        started_below_ground = y_target == 0.0 and nxt[1] <= 0.0 and steps > 1
        if crossing_down or started_below_ground:
            denom = state[1] - nxt[1]
            theta = (state[1] - y_target) / denom if denom != 0 else 1.0
            theta = max(0.0, min(1.0, theta))
            t_hit = t + theta * h
            x_hit = state[0] + theta * (nxt[0] - state[0])
            vx_hit = state[2] + theta * (nxt[2] - state[2])
            vy_hit = state[3] + theta * (nxt[3] - state[3])
            ex_hit = solusi_analitik(t_hit, *state0, params)
            max_error = max(max_error, math.hypot(x_hit - ex_hit[0], y_target - ex_hit[1]))
            points.append((t_hit, x_hit, y_target, vx_hit, vy_hit))
            return TrajectoryResult(tuple(points), t_hit, x_hit, max_error, steps)

        # Jika target tinggi (y_target > 0) dan proyektil jatuh ke tanah y <= 0 tanpa menyentuh y_target
        if y_target > 0.0 and nxt[1] <= 0.0 and steps > 1:
            denom = state[1] - nxt[1]
            theta = state[1] / denom if denom != 0 else 1.0
            theta = max(0.0, min(1.0, theta))
            t_hit = t + theta * h
            x_hit = state[0] + theta * (nxt[0] - state[0])
            vx_hit = state[2] + theta * (nxt[2] - state[2])
            vy_hit = state[3] + theta * (nxt[3] - state[3])
            ex_hit = solusi_analitik(t_hit, *state0, params)
            max_error = max(max_error, math.hypot(x_hit - ex_hit[0], 0.0 - ex_hit[1]))
            points.append((t_hit, x_hit, 0.0, vx_hit, vy_hit))
            return TrajectoryResult(tuple(points), t_hit, x_hit, max_error, steps)

        state = nxt
        t = t_next
        ex = solusi_analitik(t, *state0, params)
        max_error = max(max_error, math.hypot(state[0] - ex[0], state[1] - ex[1]))
        points.append((t, *state))

    return TrajectoryResult(tuple(points), t, state[0], max_error, steps)


def uji_konvergensi_biseksi(
    x0: float,
    y0: float,
    vx0: float,
    vy0: float,
    y_target: float,
    params: PhysicsParams,
    tolerances: tuple[float, ...] = (0.5, 1e-2, 1e-4, 1e-5, 1e-8),
) -> tuple[BisectionConvergenceRow, ...]:
    """Uji konvergensi Modul 3 (Biseksi) pada serangkaian toleransi epsilon."""
    ref = waktu_tumbukan(x0, y0, vx0, vy0, y_target, params, tol=1e-14, max_iter=200)
    rows: list[BisectionConvergenceRow] = []
    for tol in tolerances:
        pred = waktu_tumbukan(x0, y0, vx0, vy0, y_target, params, tol=tol, max_iter=200)
        rows.append(
            BisectionConvergenceRow(
                tol=tol,
                iterations=pred.iterations,
                root_t=pred.time,
                x_impact=pred.x_impact,
                error_t=abs(pred.time - ref.time),
                error_x=abs(pred.x_impact - ref.x_impact),
                half_width=pred.half_width,
            )
        )
    return tuple(rows)


def uji_konvergensi_rk4(
    state0: tuple[float, float, float, float],
    y_target: float,
    params: PhysicsParams,
    step_sizes: tuple[float, ...] = (2.0, 1.0, 0.5, 0.25, 0.05),
    eval_time: float = 4.0,
) -> tuple[RK4ConvergenceRow, ...]:
    """Uji konvergensi Modul 7 (RK4) beserta perhitungan orde empiris O(h^p)."""
    try:
        ref = waktu_tumbukan(*state0, y_target, params, tol=1e-14, max_iter=200)
        ref_x = ref.x_impact
    except ValueError:
        ref_x = simulasi_lintasan_rk4(state0, y_target, 0.005, params).impact_x

    rows: list[RK4ConvergenceRow] = []
    prev_h: float | None = None
    prev_err: float | None = None

    for h in step_sizes:
        st_eval, _, n_eval = simulasi_sampai_waktu(state0, eval_time, h, params)
        t_actual = n_eval * h
        ex_eval = solusi_analitik(t_actual, *state0, params)
        err_eval = math.hypot(st_eval[0] - ex_eval[0], st_eval[1] - ex_eval[1])

        order: float | None = None
        if prev_h is not None and prev_err is not None and prev_err > 0.0 and err_eval > 0.0 and prev_h != h:
            order = math.log(prev_err / err_eval) / math.log(prev_h / h)

        traj = simulasi_lintasan_rk4(state0, y_target, h, params)
        rows.append(
            RK4ConvergenceRow(
                h=h,
                steps_to_eval=n_eval,
                eval_time=t_actual,
                error_at_eval=err_eval,
                empirical_order=order,
                full_steps=traj.steps,
                impact_x=traj.impact_x,
                impact_error_x=abs(traj.impact_x - ref_x),
                max_error=traj.max_error,
            )
        )
        prev_h = h
        prev_err = err_eval

    return tuple(rows)
