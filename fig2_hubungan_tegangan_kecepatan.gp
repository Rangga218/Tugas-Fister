set terminal pngcairo size 1200,820 enhanced font "Arial,12"
set output "latex/figures/fig2_hubungan_tegangan_kecepatan.png"

set multiplot layout 1,2 title "Hubungan Kecepatan Sudut terhadap Tegangan Terminal dan Back-EMF" font "Arial,13"

set grid lw 1 lc rgb "#dddddd"
set key top left box opaque
set xlabel "Kecepatan Sudut Tunak {/Symbol w}_{ss} (rad/s)"
set ylabel "Tegangan (V)"
set xrange [0:550]
set yrange [0:13]
plot "data/karakteristik_va_eb_omega.dat" using 2:1 with linespoints pt 7 ps 1.3 lw 2.2 lc rgb "#1f4e79" title "V_a (tanpa beban)", \
     "data/karakteristik_va_eb_omega.dat" using 2:4 with linespoints pt 5 ps 1.2 lw 2.2 dt 2 lc rgb "#2ca02c" title "E_b (tanpa beban)", \
     "data/karakteristik_va_eb_omega.dat" using 7:1 with linespoints pt 9 ps 1.3 lw 2.2 lc rgb "#d62728" title "V_a (T_L = 10 mN.m)", \
     "data/karakteristik_va_eb_omega.dat" using 7:9 with linespoints pt 11 ps 1.2 lw 2.2 dt 3 lc rgb "#ff7f0e" title "E_b (T_L = 10 mN.m)"

set key top left box opaque
set xlabel "Waktu t (s)"
set ylabel "Kecepatan Sudut {/Symbol w} (rad/s)"
set xrange [0:0.6]
set yrange [0:550]
plot "data/sweep_tegangan_transien.dat" using 1:2 with lines lw 2.2 lc rgb "#7f7f7f" title "V_a = 3 V", \
     "data/sweep_tegangan_transien.dat" using 1:3 with lines lw 2.2 lc rgb "#2ca02c" title "V_a = 6 V", \
     "data/sweep_tegangan_transien.dat" using 1:4 with lines lw 2.2 lc rgb "#ff7f0e" title "V_a = 9 V", \
     "data/sweep_tegangan_transien.dat" using 1:5 with lines lw 2.2 lc rgb "#1f4e79" title "V_a = 12 V"

unset multiplot
