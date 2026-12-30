# Aether Interceptor

**Simulasi Peluncuran Balistik 2D Berbasis Metode Numerik**  
Tugas Besar Mata Kuliah **25TI3101 — Komputasi Numerik (Praktikum)**  
Program Studi D-4 Teknik Informatika, Politeknik Negeri Bandung (POLBAN)

* **Mahasiswa**: Nauval Khairiyan (NIM `241524021` · Kelas `3A`)
* **Skema**: Proyek Individu (2 topik dari 2 modul & CPMK berbeda)

---

## 1. Pemetaan Metode Numerik

| Modul & CPMK | Topik & Metode | Berkas & Fungsi Utama | Dampak pada Permainan |
| :--- | :--- | :--- | :--- |
| **Modul 3 (`CPMK3`)** | Persamaan Nirlanjar — **Metode Biseksi** | `solvers/numerik.py` (`waktu_tumbukan`, `fungsi_ketinggian`, `uji_konvergensi_biseksi`) | Menghitung akar waktu tumbukan $t^*$ dari $f(t)=y(t)-y_{\text{target}}=0$ secara real-time untuk menempatkan *impact reticle* bidikan & grafik $f(t)$ di HUD. |
| **Modul 7 (`CPMK5`)** | Solusi PDB 2D — **Runge–Kutta Orde 4 (RK4)** | `solvers/numerik.py` (`turunan_keadaan`, `rk4_step`, `rk4_step_detail`, `simulasi_lintasan_rk4`, `uji_konvergensi_rk4`) | Mengintegrasikan 4 PDB bergandengan $(x,y,v_x,v_y)$ dengan gravitasi $g$, hambatan linear $\gamma$, dan angin $w_x$ untuk menggerakkan proyektil & membandingkan galat terhadap solusi analitik eksak. |

---

## 2. Kebutuhan Lingkungan & Cara Menjalankan

* **Bahasa**: Python 3.13 (`pygame==2.6.1`, `pytest==8.4.2`)
* **Instalasi dependensi (bila membuat environment baru)**:
  ```powershell
  py -3.13 -m venv .venv
  .\.venv\Scripts\Activate.ps1
  pip install -r requirements.txt
  ```

### Menjalankan Game
* **Cara cepat (Windows)**: klik dua kali `run_game.bat`, atau jalankan lewat PowerShell:
  ```powershell
  .\run_game.bat
  ```
* **Reproduksi Percobaan via Argumen CLI**:
  ```powershell
  # Misi 01 langsung dengan overlay komparasi Paket A vs Paket B
  .\run_game.bat --mission 1 --auto-compare

  # Misi 01 fokus Modul 3 Konfigurasi A (tol = 0,5 s, h tetap 0,05 s)
  .\run_game.bat --mission 1 --preset m3_a

  # Misi 01 fokus Modul 7 Konfigurasi A (h = 2,0 s, tol tetap 1e-5 s)
  .\run_game.bat --mission 1 --preset m7_a

  # Misi 01 langkah hitung manual RK4 (h = 1,0 s)
  .\run_game.bat --mission 1 --preset m7_1s
  ```

### Menjalankan Pengujian Otomatis & Benchmark Numerik
```powershell
# Unit test & integration test lengkap (pytest)
.\run_tests.bat

# Menghasilkan ulang log verifikasi numerik deterministik (Hasil_Uji.txt)
& "C:\Users\user\AppData\Local\Programs\Python\Python313\python.exe" tools\run_benchmarks.py
```

---

## 3. Kontrol & Fitur Utama

| Kontrol | Fungsi |
| :--- | :--- |
| **Klik / Tarik di Arena** | Bidik sudut elevasi $\theta$ dan laju awal $v_0$ langsung dengan mouse |
| `← / →` (`A / D`) & `↑ / ↓` (`W / S`) | Ubah sudut elevasi $\theta$ & laju awal $v_0$ (tahan `Shift` untuk presisi halus) |
| `Spasi` / `Enter` | Luncurkan kapsul suplai |
| `P` | Terapkan **Preset Acuan Proposal** ($\theta \approx 53{,}13^\circ,\ v_0 = 50{,}0\text{ m/s}$ pada Misi 01) / solusi misi |
| `1` / `2` | Toggle **Modul 3 Biseksi**: Konfig A ($\varepsilon=0{,}5\text{ s}$) vs Konfig B ($\varepsilon=10^{-5}\text{ s}$) |
| `3` / `4` | Toggle **Modul 7 RK4 2D**: Konfig A ($h=2{,}0\text{ s}$) vs Konfig B ($h=0{,}05\text{ s}$) |
| `Tab` | Tukar cepat Paket A (Kasar) ↔ Paket B (Presisi) |
| `L` | Buka **Lab Parameter** (6 preset Proposal + 3 variasi tambahan + 1-klik **Bandingkan A vs B**) |
| `F1` | Buka **Mode Akademik** — Tab 1 Tabel Iterasi Biseksi, Tab 2 Rincian `k1..k4` & Tabel RK4, **Tab 3 Uji Konvergensi $O(2^{-n})$ & $O(h^4)$** |
| `H` | Buka modal **Panduan Cepat & Pintasan Kontrol** |
| `M` / `Q` / `E` | Peta 5 Sektor / pindah misi sebelumnya atau berikutnya |
| `G` / `C` / `F12` / `U` | Toggle Kurva Analitik Ghost / Compare Overlay / Simpan Screenshot ke `bukti/` / Mute SFX |

---

## 4. Struktur Direktori

```text
aether_interceptor/
├── config.py                # Tata letak 1280x720, warna, & konstanta permainan
├── main.py                  # Entry point aplikasi, loop utama, mouse aim, & CLI
├── solvers/
│   └── numerik.py           # Inti numerik murni Python (Biseksi, RK4, Analitik, Uji Konvergensi)
├── game/
│   ├── missions.py          # 5 sektor misi progresif & tema atmosfer
│   ├── collision.py         # Deteksi tabrakan segmen lintasan terhadap poligon
│   ├── simulation.py        # Controller tembakan, animasi terbang, & overlay A vs B
│   ├── renderer.py          # Renderer 2D HD sci-fi, paralaks, meriam, suar, & reticle
│   ├── effects.py           # VFX partikel, wind streaks, shockwave, hit-stop, screen-shake
│   ├── audio.py             # Generator SFX prosedural PCM 16-bit
│   ├── hud.py               # Header & HUD telemetri interaktif + grafik f(t)
│   ├── overlays.py          # Layar Judul, Peta 5 Sektor, Lab [L], Akademik [F1], Bantuan [H]
│   └── progress.py          # Penyimpanan lokal bintang & skor (saves/progress.json)
├── tests/
│   ├── test_numerik.py      # 10 unit test (manual, edge cases, vakum, orde konvergensi O(h^4))
│   └── test_integration.py  # 9 integration test (5 misi, tabrakan, A vs B, save, headless UI)
├── tools/
│   └── run_benchmarks.py    # Generator log verifikasi numerik deterministik
├── Hasil_Uji.txt            # Log keluaran resmi verifikasi manual, konvergensi, & 5 misi
├── run_game.bat             # Launcher Windows otomatis Python 3.13
├── run_tests.bat            # Runner pytest otomatis
└── requirements.txt         # Dependensi Python
```
