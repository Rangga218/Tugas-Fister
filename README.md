# Proyek FISTER: Analisis Hubungan Kecepatan Sudut dan Tegangan Keluaran pada Motor DC

Proyek studi kasus Fisika Terapan (Dinamika Rotasi) yang memadukan:
1. **Python**: simulasi dinamika rotasi motor DC (metode RK4), perbandingan teori vs simulasi, dan skrip olah data CSV Arduino.
2. **Gnuplot & PGFPlots**: skrip grafik Gnuplot (`plots/*.gp`) dan grafik vektor langsung di dalam LaTeX (`latex/data/*.dat`).
3. **Arduino**: sketsa akuisisi data rotary encoder (`D2`), PWM (`D9`), tegangan (`A0`), dan sensor arus ACS712 (`A1`).
4. **LaTeX (`IEEEtran`)**: laporan lengkap dengan 6 jurnal referensi pendukung dan 4 grafik simulasi tertanam langsung di dokumen.

## Cara Menjalankan di VS Code
1. Extract file ZIP, lalu buka folder `motor-dc-fister` di VS Code (`File -> Open Folder...`).
2. **Jalankan Simulasi Python:**
   ```powershell
   python3.15 src/run_simulation.py
   ```
   (Mengekspor data ke `data/`, `latex/data/`, dan `results/ringkasan_simulasi.json`).
3. **Compile Laporan LaTeX:**
   - Buka `latex/main.tex` lalu tekan `Ctrl + Alt + B` (ekstensi **LaTeX Workshop**), atau tekan `Ctrl + Shift + B` untuk menjalankan task.
   - Semua skema dan 4 grafik simulasi sudah otomatis tergambar oleh `TikZ` dan `PGFPlots` di dalam PDF tanpa perlu file PNG eksternal.
4. *(Opsional)* **Generate PNG via Gnuplot:**
   ```powershell
   gnuplot plots/plot_all.gp
   ```
   (Jika `gnuplot` sudah terpasang di sistem Anda).
