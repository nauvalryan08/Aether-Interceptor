# Aether Interceptor

Game simulasi peluncuran balistik 2D untuk Tugas Besar Mata Kuliah **Komputasi Numerik (Praktikum — 25TI3101)**.  
**Penyusun:** Nauval Khairiyan (`241524021` · Kelas `3A`, D-4 Teknik Informatika POLBAN).

## Topik Komputasi Numerik (Individu — 2 Modul, 2 CPMK)

- **Modul 3 (`CPMK3`) — Persamaan Nirlanjar (Metode Biseksi)** di `solvers/numerik.py::waktu_tumbukan`: mencari akar positif persamaan transendental ketinggian $f(t) = y(t) - y_{\text{target}} = 0$ untuk menempatkan penanda bidikan (*impact reticle*) dan grafik live $f(t)$ sebelum peluncuran.
- **Modul 7 (`CPMK5`) — Persamaan Diferensial Biasa 2D (Metode Runge–Kutta Orde 4)** di `solvers/numerik.py::rk4_step` & `simulasi_lintasan_rk4`: mengintegrasikan sistem 4 PDB orde satu $(x, y, v_x, v_y)$ dengan gravitasi, hambatan udara linear, dan angin horizontal, sekaligus membandingkan galat posisi Euclidean terhadap solusi analitik tertutup.

## Instalasi & Cara Menjalankan

Gunakan Python 3.10–3.13 (direkomendasikan Python 3.13):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

Atau jalankan langsung via launcher Windows `run_game.bat`.

### Opsi CLI (Reproduksi Cepat Eksperimen Proposal)

```powershell
# Langsung buka Misi 01 (Acuan Proposal) dengan Preset Modul 7 Konfig A (h = 2,0 s)
python main.py --mission 1 --preset m7_a

# Langsung buka Misi 01 dengan overlay komparasi A vs B di 1 layar
python main.py --mission 1 --auto-compare

# Jalankan uji unit & integrasi otomatis
python -m pytest -v
```

## Kontrol Utama (Keyboard & Mouse)

Semua tombol pada Header & HUD dapat **diklik langsung dengan mouse** maupun melalui pintasan keyboard:

| Tombol | Fungsi |
| --- | --- |
| `←` / `→` (`A` / `D`) | Ubah sudut elevasi $\theta$ (tahan `Shift` untuk presisi halus) |
| `↑` / `↓` (`W` / `S`) | Ubah laju awal $v_0$ (tahan `Shift` untuk presisi halus) |
| `Spasi` / `Enter` | Luncurkan kapsul |
| `P` | Terapkan preset sudut & laju acuan (di Misi 01: $\theta \approx 53{,}13^\circ$, $v_0 = 50\text{ m/s}$) |
| `1` / `2` | Ubah parameter **Modul 3** saja: Konfig A ($\varepsilon = 0{,}5\text{ s}$) vs Konfig B ($\varepsilon = 10^{-5}\text{ s}$) |
| `3` / `4` | Ubah parameter **Modul 7** saja: Konfig A ($h = 2{,}0\text{ s}$) vs Konfig B ($h = 0{,}05\text{ s}$) |
| `Tab` | Toggle cepat Paket A (kasar) $\leftrightarrow$ Paket B (presisi) |
| `L` | Buka **Lab Parameter A vs B** & tombol 1-klik Komparasi Overlay |
| `F1` | Buka **Mode Akademik** (Tabel Iterasi Biseksi, rincian $\mathbf{k}_1\text{–}\mathbf{k}_4$, & Tabel Langkah RK4) |
| `M` | Buka **Peta Operasi 5 Sektor** |
| `G` / `C` | Toggle Kurva Bayangan Analitik (*Ghost*) / Overlay Komparasi Jejak |
| `Q` / `E` | Ganti Misi 01–05 |
| `R` / `U` / `F12` | Ulangi misi / Mute SFX / Simpan tangkapan layar ke folder `bukti/` |
