// VoVi printed glasses frame - carries one (monocular) or two (binocular) display modules.
//
// Brow-bar frame: nothing crosses the line of sight (the beam splitters sit 30 mm in front of the
// eyes). The bar runs above the eyebrows, nose pads hang from it, and the temples run over the top
// of the modules (cable-tied to the modules' bridges), then bend down behind the ears.
//
// Default face = typical adult woman (approximate values - replace with your own measurements):
//   ipd 61 mm, nose width at the pads 17 mm, ear 95 mm behind the pupils, head width 150 mm.
// Coordinates: midline y = 0, pupils at y = +-ipd/2 (right eye at -ipd/2), pupil plane x = 0
// (x forward), pupil height z = 0.
//
// PART: "assembly" | "front" | "temple_right" | "temple_left"
// Print: front upside down (bar flat on the bed), nose arms (x2) and temples flat on their side - no supports.
// Joint: each temple screws to the front with one M2x6 flat-head self-tapping screw (countersunk).

include <params.scad>
include <module_geom.scad>
use <vovi_glasses_module.scad>

PART = "assembly";
MODULES = 2;            // assembly preview: 0, 1 (right) or 2 modules

// ---------------------------------------------------------------- face (MEASURE)
ipd      = 61;          // pupil to pupil
nose_w   = 17;          // nose width where the pads sit
pad_x    = 10;          // pads: how far in front of the pupil plane the nose surface is
pad_z    = -4;          // pads: height of their centre (pupils = 0)
ear_x    = -95;         // top of the ear: distance behind the pupils
ear_z    = 3;           // top of the ear: height (pupils = 0)
head_w   = 150;         // head width just in front of the ears (only checked, see echo)
brow_x   = 20;          // brow bar in front of the pupil plane (clears the brow ridge / forehead)

// ---------------------------------------------------------------- frame design
bar_d    = 5;           // round bar diameter (brow bar, temples, nose arms)
hook     = [14, 22];    // ear hook: back, down
tab      = [10, 3, 8];  // screw tab: length (x), thickness (y), height (z)
$fn = 32;

// derived: the temple sits on the module's cable-tie bridges
yT  = -ipd / 2 + clip_y;                       // right temple (module coords + right pupil)
zT  = top_z + 4.5 + 3;                         // temple (6 mm tall) on top of the 4.5 mm bridges
xA  = min(clip_x) - 6;                          // rear end of the module section

module bar(a, b, d = bar_d) { hull() { translate(a) sphere(d = d); translate(b) sphere(d = d); } }
module chain(pts, d = bar_d) { for (i = [0 : len(pts) - 2]) bar(pts[i], pts[i + 1], d); }

// ---------------------------------------------------------------- front: brow bar + nose pads
// Front = flat brow bar (5 mm deep, 6 mm tall, all at one height) + nose arms + pads. Printed upside
// down, the bar lies flat on the bed and the arms rise at < 30 deg: no supports.
module vbar(pts, d, h) {                        // flat-topped bar through points (same z), height h
    for (i = [0 : len(pts) - 2])
        hull() for (p = [pts[i], pts[i + 1]]) translate([p[0], p[1], p[2] - h / 2]) cylinder(d = d, h = h);
}

module front() {
    c  = yT + tab[1];                          // right screw tab centre (inside the temple's tab)
    difference() {
        union() {
            vbar([[brow_x - tab[0] / 2, c, zT], [brow_x + 3, -ipd / 2 - 8, zT], [brow_x + 7, -ipd / 4, zT],
                  [brow_x + 8, 0, zT], [brow_x + 7, ipd / 4, zT], [brow_x + 3, ipd / 2 + 8, zT],
                  [brow_x - tab[0] / 2, -c, zT]], 5, 6);
            for (y = [c, -c])                                                              // screw tabs
                translate([brow_x - tab[0], y - tab[1] / 2, zT - tab[2] / 2]) cube(tab);
        }
        for (y = [c, -c])
            translate([brow_x - tab[0] / 2, y, zT]) rotate([90, 0, 0]) cylinder(d = 1.8, h = tab[1] + 2, center = true);
        for (s = [-1, 1])                                                                  // nose-arm sockets
            translate([arm_top[0], s * arm_top[1], zT - 3 - 0.01]) rotate([0, 0, s * arm_ang])
                translate([-peg[0] / 2 - 0.2, -peg[1] / 2 - 0.2, 0]) cube([peg[0] + 0.4, peg[1] + 0.4, peg[2] + 0.5]);
    }
}

// ---------------------------------------------------------------- nose arm + pad (x2, separate part)
// Each arm with its pad lies in one vertical plane, so it prints FLAT on its side (no tall posts).
// A square peg on top goes into the socket under the brow bar (glue with CA).
arm_top = [brow_x + 7, 7];                                 // arm top (x, |y|), just under the bar
pad_c   = [pad_x, nose_w / 2 + 1.5, pad_z];                // pad centre (x, |y|, z)
arm_ang = atan2(pad_c[1] - arm_top[1], pad_c[0] - arm_top[0]);    // plane direction (right side, y > 0)
arm_len = norm([pad_c[0] - arm_top[0], pad_c[1] - arm_top[1]]);
arm_t   = 3;                                               // thickness (the printed height when lying flat)
peg     = [2.4, 2.4, 4];
module nose_arm_local() {                                  // local: x along the plane, z up, thickness in y
    zt = zT - 3;
    rotate([90, 0, 0]) linear_extrude(arm_t, center = true) {
        hull() { translate([0, zt - 2.3]) circle(d = 4.6); translate([arm_len, pad_c[2] + 4]) circle(d = 4); }
        translate([arm_len, pad_c[2]]) scale([0.8, 1.2]) circle(d = 10);                  // pad
        translate([-peg[0] / 2, zt - 1]) square([peg[0], peg[2] + 1]);                   // peg into the bar
    }
}
module nose_arm(s) {                                       // s = +1 left side (y > 0), -1 right
    translate([arm_top[0], s * arm_top[1], 0]) rotate([0, 0, s * arm_ang]) nose_arm_local();
}

// ---------------------------------------------------------------- temple (right; left = mirror)
// flat bar: 3 mm thick (y) x 6 mm tall, so the temple prints lying on its side without supports
module flat(a, b) { hull() { for (p = [a, b]) translate(p) rotate([90, 0, 0]) cylinder(d = 6, h = tab[1], center = true); } }

module temple() {
    pts = [[brow_x - tab[0] / 2, yT, zT], [xA, yT, zT], [ear_x, yT, ear_z + 3], [ear_x - hook[0], yT, ear_z - hook[1]]];
    difference() {
        union() {
            for (i = [0 : len(pts) - 2]) flat(pts[i], pts[i + 1]);
            translate([brow_x - tab[0], yT - tab[1] / 2, zT - tab[2] / 2]) cube(tab);          // screw tab
        }
        translate([brow_x - tab[0] / 2, yT, zT]) rotate([90, 0, 0]) cylinder(d = 2.4, h = 20, center = true);
        // countersink for an M2 flat-head (head 4 mm) self-tapping screw, on the temple's outer face
        translate([brow_x - tab[0] / 2, yT - tab[1] / 2 - 0.01, zT]) rotate([-90, 0, 0]) cylinder(h = 1.3, d1 = 4.4, d2 = 2.2);
        // hole at the hook end for an elastic glasses strap (sports band / cord) behind the head
        translate(pts[3] + [2, 0, 2]) rotate([90, 0, 0]) cylinder(d = 2.6, h = 10, center = true);
    }
}

module temple_left() { mirror([0, 1, 0]) temple(); }

// ---------------------------------------------------------------- checks
echo(str("VoVi frame: temples ", round(-2 * yT), " mm apart (head ", head_w, "), temple ", round(zT),
         " mm above the pupils over the modules, ear ", ear_x, " / ", ear_z));
if (-2 * yT < head_w - 12) echo("WARNING: temples much narrower than the head - they will squeeze");
if (-2 * yT > head_w + 12) echo("WARNING: temples much wider than the head - the frame will be loose");
if (xA < ear_x + 10) echo("WARNING: the modules reach the ears - shorten the module (slide) or move ear_x");

// ---------------------------------------------------------------- render
if (PART == "assembly") {
    color("dimgray") front();
    color("dimgray") for (s = [-1, 1]) nose_arm(s);
    color("gray") temple();
    color("gray") temple_left();
    color("orange") for (s = [-1, 1]) translate([0, s * ipd / 2, 0]) sphere(d = 8);   // pupils
    if (MODULES >= 1) translate([0, -ipd / 2, 0]) color("darkslategray", 0.8) { housing(); bs_clamp(); }
    if (MODULES >= 2) translate([0, ipd / 2, 0]) mirror([0, 1, 0]) color("darkslategray", 0.8) { housing(); bs_clamp(); }
}
if (PART == "front") front();
if (PART == "nose_arm") translate([0, 0, -(zT - 3 - 2.3)]) nose_arm_local();      // print 2 per frame
if (PART == "temple_right") temple();
if (PART == "temple_left") temple_left();
