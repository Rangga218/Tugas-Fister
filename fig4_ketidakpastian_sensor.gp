set terminal pngcairo size 1200,820 enhanced font "Arial,12"
set output "latex/figures/fig4_ketidakpastian_sensor.png"

set multiplot layout 1,2 title "Kaitan Instrumentasi: Kuantisasi Rotary Encoder dan Perbandingan Sensor Tegangan" font "Arial,13"

set grid lw 1 lc rgb "#dddddd"
set key bottom right box opaque
set xlabel "Waktu t (s)"
set ylabel "Kecepatan Sudut {/Symbol w} (rad/s)"
set xrange [0:0.6]
set yrange [0:540]
plot "data/verifikasi_transien.dat" using 1:2 with lines lw 2.2 lc rgb "#1f4e79" title "{/Symbol w} Aktual (Model)", \
     "data/simulasi_encoder_kuantisasi.dat" using 1:3 with steps lw 2.0 lc rgb "#d95f02" title "Pembacaan Encoder (400 CPR, T_s = 50 ms)"

set key top left box opaque
set xlabel "Kecepatan Sudut {/Symbol w} (rad/s)"
set ylabel "Tegangan (V)"
set xrange [0:550]
set yrange [0:13]
plot "data/perbandingan_eb_tacho.dat" using 1:2 with linespoints pt 7 ps 1.1 lw 2.2 lc rgb "#1f4e79" title "Back-EMF Motor E_b (K_e = 0.0235 V.s/rad)", \
     "data/perbandingan_eb_tacho.dat" using 1:3 with linespoints pt 5 ps 1.1 lw 2.2 lc rgb "#1b9e77" title "Tachogenerator V_{tacho} (K_g = 0.012 V.s/rad)"

unset multiplot
