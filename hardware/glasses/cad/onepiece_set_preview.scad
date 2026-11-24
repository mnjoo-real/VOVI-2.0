// All five one-piece LCD holders (plate + bar + LCD case) next to each other - preview only.
use <glasses_3m.scad>
for (i = [0 : 4]) let(d = [30, 50, 70, 90, 120][i]) translate([0, i * 85, 0]) color([0.85, 0.45, 0.12]) sfixed_only(d);
