# Analisis Hubungan Kecepatan Sudut dan Tegangan Keluaran pada Motor DC

Proyek studi kasus mata kuliah **Fisika Terapan (Dinamika Rotasi)** — Departemen Teknik Instrumentasi, Fakultas Vokasi ITS.  
Studi kasus ini memodelkan hubungan antara kecepatan sudut (omega), tegangan terminal (Va), *back-EMF* (Eb), dan tegangan sensor pada motor DC 12 V yang memutar cakram beban, lengkap dengan simulasi Python, visualisasi Gnuplot, rancangan akuisisi Arduino, dan laporan LaTeX.

---

## Anggota Kelompok
- **Topik:** Analisis Hubungan Kecepatan Sudut dan Tegangan Keluaran pada Motor DC
- **Anggota 1: Rangga Januar Aditya — NRP: 2042261092
- **Anggota 2: Alviesha Mishbahreta Putri Amiko — NRP: 2042261105

---

## Struktur Folder

    .
    ├── arduino/
    │   └── dc_motor_daq/
    │       └── dc_motor_daq.ino       # Sketsa Arduino (rotary encoder D2, PWM D9, Va A0, Ia A1)
    ├── config/
    │   └── params.json                # Parameter motor (acuan Maxon RE 25 No. 118743) & variasi uji
    ├── data/                          # Data hasil simulasi (.dat) dan contoh CSV Arduino
    ├── latex/
    │   ├── data/                      # Data ringkas untuk grafik PGFPlots di LaTeX
    │   ├── figures/                   # Grafik PNG hasil Gnuplot
    │   ├── main.tex                   # Dokumen utama laporan LaTeX (format IEEEtran)
    │   └── referensi.bib              # Daftar 6 jurnal referensi pendukung + modul & datasheet
    ├── plots/
    │   ├── fig1_verifikasi_transien.gp
    │   ├── fig2_hubungan_tegangan_kecepatan.gp
    │   ├── fig3_variasi_beban_dan_inersia.gp
    │   ├── fig4_ketidakpastian_sensor.gp
    │   └── plot_all.gp                # Menjalankan seluruh skrip grafik Gnuplot
    ├── results/
    │   └── ringkasan_simulasi.json    # Ringkasan angka hasil simulasi terbaru
    └── src/
        ├── motor_model.py             # Persamaan dinamika rotasi & solver numerik RK4
        ├── run_simulation.py          # Skrip utama simulasi & ekspor data
        └── analyze_experiment.py      # Pengolah data CSV pengukuran Arduino

---

## Prasyarat Perangkat Lunak
- **Python 3** (hanya memakai pustaka standar Python, tanpa paket tambahan)
- **Gnuplot** (untuk membuat gambar grafik `.png`)
- **MiKTeX / TeX Live** atau **Overleaf** (untuk kompilasi `latex/main.tex` menjadi PDF)
- **Arduino IDE** (jika mengunggah kode ke board Arduino Uno/Nano)

---

## Cara Menjalankan Ulang Simulasi & Laporan

### 1. Jalankan Simulasi Python
Dari folder utama proyek, jalankan:

    python src/run_simulation.py

*(Jika di Windows memakai Python 3.15 dari `uv`, gunakan `python3.15 src/run_simulation.py`).*

Keluaran yang dihasilkan:
- Data lengkap untuk Gnuplot di folder `data/`
- Data ringkas untuk LaTeX di folder `latex/data/`
- Ringkasan numerik di `results/ringkasan_simulasi.json`

### 2. Bangkitkan Grafik PNG dengan Gnuplot

    gnuplot plots/plot_all.gp

Keempat grafik (`fig1_verifikasi_transien.png` sampai `fig4_ketidakpastian_sensor.png`) akan tersimpan otomatis di folder `latex/figures/`.

### 3. Kompilasi Laporan LaTeX ke PDF

    cd latex
    pdflatex -interaction=nonstopmode main.tex
    bibtex main
    pdflatex -interaction=nonstopmode main.tex
    pdflatex -interaction=nonstopmode main.tex

*(Atau di VS Code dengan ekstensi **LaTeX Workshop**, buka `latex/main.tex` lalu tekan `Ctrl + Alt + B`).*

### 4. Mengolah Data Pengukuran Arduino (CSV)
Setelah mengambil data Serial CSV dari `arduino/dc_motor_daq/dc_motor_daq.ino` (format kolom `duty_pct,va_volt,ia_amp,rpm`), jalankan:

    python src/analyze_experiment.py --csv data/contoh_data_arduino.csv

*(Ganti path `--csv` dengan file hasil pengukuran laboratorium Anda).*

---

## Mengubah Parameter Simulasi
Untuk menguji variasi parameter motor, massa cakram, tegangan uji, atau spesifikasi encoder tanpa mengubah kode inti, sunting file `config/params.json`, lalu jalankan ulang langkah 1 dan 2.

---

## Ringkasan Hasil Utama Simulasi
- **Verifikasi model:** Pada `Va = 12 V` tanpa beban, kecepatan simulasi mencapai `507,42 rad/s` pada `t = 0,6 s` (mendekati nilai stabil teori `508,20 rad/s`).
- **Tegangan terminal vs back-EMF:** `Eb` berbanding lurus dengan kecepatan sudut, sedangkan `Va` lebih tinggi sebesar jatuh tegangan `Ia * Ra` (pada beban `15 mN.m`, `Ia * Ra = 1,442 V`).
- **Pengaruh beban vs inersia:** Penambahan torsi beban menurunkan kecepatan akhir motor, sedangkan penambahan massa cakram hanya memperlama waktu menuju kecepatan stabil (dari `16,5 ms` menjadi `846,5 ms`) tanpa mengubah kecepatan akhirnya.
   (Jika `gnuplot` sudah terpasang di sistem Anda).
