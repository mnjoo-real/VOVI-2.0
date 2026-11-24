// All five swappable LCD arms next to each other (preview only) - glasses_3m.scad, DISPLAY "lcd_side_arm".
use <glasses_3m.scad>
for (i = [0 : 4]) let(d = [30, 50, 70, 90, 120][i]) translate([0, i * 85, 0]) color([0.95, 0.62, 0.30]) sarm_only(d);
