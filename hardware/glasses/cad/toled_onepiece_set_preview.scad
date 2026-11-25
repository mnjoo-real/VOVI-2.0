// All five one-piece TRANSPARENT OLED holders (3 / 5 / 7 / 9 / 12 cm) next to each other - preview only.
use <glasses_3m.scad>
for (i = [0 : 4]) let(d = [30, 50, 70, 90, 120][i]) translate([0, i * 90, 0]) { color([0.85, 0.45, 0.12]) tfixed_only(d); toled_ghost_at(d); }
