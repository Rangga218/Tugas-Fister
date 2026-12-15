set terminal pngcairo size 1200,820 enhanced font "Arial,12"
set output "latex/figures/fig1_verifikasi_transien.png"

set multiplot layout 2,1 title "Verifikasi Solver RK4 Orde-2 vs Solusi Analitik Orde-1 (V_a = 12 V, T_L = 0)" font "Arial,13"

set grid lw 1 lc rgb "#dddddd"
set key bottom right box opaque
set xlabel "Waktu t (s)"
set ylabel "Kecepatan Sudut {/Symbol w} (rad/s)"
set xrange [0:0.6]
plot "data/verifikasi_transien.dat" using 1:2 with lines lw 2.5 lc rgb "#1f4e79" title "RK4 Orde-2 (L_a = 0.238 mH)", \
     "data/verifikasi_transien.dat" using 1:3 with lines dt 2 lw 2.2 lc rgb "#d95f02" title "Analitik Orde-1 (L_a = 0)"

set key top right box opaque
set xlabel "Waktu t (s)"
set ylabel "Arus Jangkar I_a (A)"
set xrange [0:0.15]
plot "data/verifikasi_transien.dat" using 1:4 with lines lw 2.5 lc rgb "#1b9e77" title "Arus RK4 Orde-2", \
     "data/verifikasi_transien.dat" using 1:5 with lines dt 2 lw 2.2 lc rgb "#e7298a" title "Arus Analitik Orde-1"

unset multiplot
