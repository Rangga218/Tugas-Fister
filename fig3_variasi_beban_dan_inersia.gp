set terminal pngcairo size 1200,820 enhanced font "Arial,12"
set output "latex/figures/fig3_variasi_beban_dan_inersia.png"

set multiplot layout 1,2 title "Pengaruh Torsi Beban dan Momen Inersia Cakram terhadap Respons Motor DC (V_a = 12 V)" font "Arial,13"

set grid lw 1 lc rgb "#dddddd"
set key bottom right box opaque
set xlabel "Waktu t (s)"
set ylabel "Kecepatan Sudut {/Symbol w} (rad/s)"
set xrange [0:0.6]
set yrange [0:540]
plot "data/sweep_beban_transien.dat" using 1:2 with lines lw 2.2 lc rgb "#1f4e79" title "T_L = 0 mN.m", \
     "data/sweep_beban_transien.dat" using 1:3 with lines lw 2.2 lc rgb "#2ca02c" title "T_L = 5 mN.m", \
     "data/sweep_beban_transien.dat" using 1:4 with lines lw 2.2 lc rgb "#ff7f0e" title "T_L = 10 mN.m", \
     "data/sweep_beban_transien.dat" using 1:5 with lines lw 2.2 lc rgb "#d62728" title "T_L = 15 mN.m"

set key bottom right box opaque
set xlabel "Waktu t (s)"
set ylabel "Kecepatan Sudut {/Symbol w} (rad/s)"
set xrange [0:1.0]
set yrange [0:520]
plot "data/sweep_inersia_transien.dat" using 1:2 with lines lw 2.2 lc rgb "#1f4e79" title "m = 0 g (rotor saja)", \
     "data/sweep_inersia_transien.dat" using 1:3 with lines lw 2.2 lc rgb "#2ca02c" title "m = 30 g (r = 3 cm)", \
     "data/sweep_inersia_transien.dat" using 1:4 with lines lw 2.2 lc rgb "#ff7f0e" title "m = 60 g (r = 3 cm)", \
     "data/sweep_inersia_transien.dat" using 1:5 with lines lw 2.2 lc rgb "#d62728" title "m = 120 g (r = 3 cm)"

unset multiplot
