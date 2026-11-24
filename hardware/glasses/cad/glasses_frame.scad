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
// v2 (2026-11-24): thick HOLLOW temple, 5 mm (y) x 10 mm (z), printed as 2 flat parts:
//   shell = outer wall 1.2 + wire channel 2.6 x 7.6 (motor / mic wires run inside)
//   cover = 1.2 mm plate on the head side, glued on (CA); a 1.6 mm slot along it lets the wires of
//           the sliding motor clips (haptic_parts.scad) in anywhere along the temple
// The inner face stays where the old 3 mm temple's was (it touches the front's screw tab); the temple
// grows outward and upward (bottom still on the module's cable-tie bridges, centre zT + 2).
// Mic bosses (MICS): INMP441 round boards at the front (behind the screw) and near the ear, as far
// apart as possible (front-back time difference), each with a 1.2 mm sound hole in the outer wall.
// Ticks every 10 mm on the outer face, measured from the screw: set the motor spacing (E1: 3/5/7 cm).
T_t = 5; T_h = 10;             // temple thickness (y), height (z)
T_in = 1.5;                    // inner face: yT + T_in (unchanged from the 3 mm temple)
T_w = 1.2;                     // outer wall, top/bottom walls, cover
T_flat_end = min(xA, -45);     // horizontal part ends here, then down to the ear (>= camera pod length)
mic = [14.0, 3.0];             // INMP441 board: diameter, thickness incl. parts - MEASURE
MICS = true;                   // mic bosses (deaf glasses); the hearing glasses' left temple carries the camera pod instead
zTt = zT + 2;                  // temple centre line height on the flat part
screw_x = brow_x - tab[0] / 2;
wire_exits = [-15, -40];       // wire holes through the outer wall (to a pod on the outer face / module)

T_pts  = [[brow_x - 2, zTt], [T_flat_end, zTt], [ear_x, ear_z + 3], [ear_x - hook[0], ear_z - hook[1]]];
ch_pts = [[screw_x - 7, zTt], [T_flat_end, zTt], [ear_x, ear_z + 3]];
function unit(v) = v / norm(v);
s_dir  = unit(T_pts[2] - T_pts[1]);
mic_back_f = 1.0;              // back mic: at the ear bend (top of the ear) - leaves 7 cm+ between the mic bosses for the motor clips (E1)
mic_pts = [[brow_x - 18, zTt + 3.5],
           T_pts[1] + mic_back_f * (T_pts[2] - T_pts[1]) + 3.5 * [s_dir[1], -s_dir[0]]];
mic_bulge = max(0, mic[1] + 0.2 - (T_t - 2 * T_w));   // mic deeper than the channel -> boss bulges outward

y_out = yT - (T_t - T_in);     // right temple: outer face (more negative y = outward)
y_spl = yT + T_in - T_w;       // shell / cover split
y_in  = yT + T_in;             // head-side face

module path2d(d, pts) { for (i = [0 : len(pts) - 2]) hull() { translate(pts[i]) circle(d = d); translate(pts[i + 1]) circle(d = d); } }
module ext(y0, y1) { translate([0, y1, 0]) rotate([90, 0, 0]) linear_extrude(y1 - y0) children(); }   // 2D (x, z) -> y0..y1
module t_outline(mics) {
    path2d(T_h, T_pts);
    if (mics) for (m = mic_pts) translate(m) circle(d = mic[0] + 0.6 + 2 * T_w);
}
// point and direction at distance d behind the screw, along the centre line (for the ticks)
seg1 = screw_x - T_flat_end;
function along(d) = d <= seg1 ? [[screw_x - d, zTt], [1, 0]]
                              : [T_pts[1] + (d - seg1) * s_dir, [-s_dir[0], -s_dir[1]]];
seg_len = seg1 + norm(T_pts[2] - T_pts[1]);

module temple_shell(mics = MICS) {
    difference() {
        union() {
            ext(y_out, y_spl) t_outline(mics);
            if (mics && mic_bulge > 0) for (m = mic_pts) ext(y_out - mic_bulge, y_out + 0.01) translate(m) circle(d = mic[0] + 0.6 + 2 * T_w);
        }
        ext(y_out + T_w, y_spl + 1) path2d(T_h - 2 * T_w, ch_pts);                                    // wire channel
        if (mics) for (m = mic_pts) {
            ext(y_out - mic_bulge + T_w, y_spl + 1) translate(m) circle(d = mic[0] + 0.6);              // mic pocket
            ext(y_out - mic_bulge - 1, y_out + T_w + 0.1) translate(m) circle(d = 1.2, $fn = 16);      // sound hole
        }
        translate([screw_x, 0, zT]) rotate([90, 0, 0]) cylinder(d = 2.4, h = 400, center = true);       // M2 screw
        translate([screw_x, y_out - 0.01, zT]) rotate([-90, 0, 0]) cylinder(h = 1.3, d1 = 4.4, d2 = 2.2); // countersink
        translate([T_pts[3][0] + 2, 0, T_pts[3][1] + 2]) rotate([90, 0, 0]) cylinder(d = 2.6, h = 400, center = true);  // strap hole
        for (x = wire_exits) translate([x - 2, y_out - 1, zTt - 1.5]) cube([4, T_w + 2, 3]);           // wire exits
        for (d = [10 : 10 : seg_len - 5]) let(a = along(d))                                               // ticks
            translate([a[0][0], y_out - 0.01, a[0][1]]) rotate([0, -atan2(a[1][1], a[1][0]), 0])
                translate([-0.3, 0, -(d % 50 == 0 ? 3 : 1.75)]) cube([0.6, 0.4, d % 50 == 0 ? 6 : 3.5]);
    }
}
module temple_cover(mics = MICS) {
    difference() {
        ext(y_spl, y_in) t_outline(mics);
        ext(y_spl - 1, y_in + 1) path2d(1.6, [[screw_x - 9, zTt], [T_flat_end, zTt], [ear_x + 4, ear_z + 3 + 4 * s_dir[1] / s_dir[0]]]);   // wire slot
        translate([screw_x, 0, zT]) rotate([90, 0, 0]) cylinder(d = 2.4, h = 400, center = true);
    }
}
module temple(mics = MICS) { temple_shell(mics); temple_cover(mics); }
module temple_left(mics = MICS) { mirror([0, 1, 0]) temple(mics); }

// ---------------------------------------------------------------- checks
echo(str("VoVi frame: temples ", round(-2 * yT), " mm apart (head ", head_w, "), temple ", round(zT),
         " mm above the pupils over the modules, ear ", ear_x, " / ", ear_z));
if (-2 * yT < head_w - 12) echo("WARNING: temples much narrower than the head - they will squeeze");
if (-2 * yT > head_w + 12) echo("WARNING: temples much wider than the head - the frame will be loose");
if (xA < ear_x + 10) echo("WARNING: the modules reach the ears - shorten the module (slide) or move ear_x");
boss_r = (mic[0] + 0.6 + 2 * T_w) / 2;
clip_range = [screw_x - mic_pts[0][0] + boss_r + 7.5, seg1 + mic_back_f * norm(T_pts[2] - T_pts[1]) - boss_r - 7.5];
echo(str("VoVi motor clips slide between ", round(clip_range[0]), " and ", round(clip_range[1]),
         " mm behind the screw (clear of the mic bosses) -> spacing up to ", round(clip_range[1] - clip_range[0]), " mm"));
echo(str("VoVi temples: ", T_t, " x ", T_h, " mm hollow, flat to x = ", T_flat_end, ", centre line ", round(seg_len),
         " mm screw -> ear bend; mics ", round(norm(mic_pts[1] - mic_pts[0])), " mm apart (front-back)"));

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
if (PART == "temple_shell_right") temple_shell();
if (PART == "temple_cover_right") temple_cover();
if (PART == "temple_shell_left") mirror([0, 1, 0]) temple_shell();
if (PART == "temple_cover_left") mirror([0, 1, 0]) temple_cover();
if (PART == "temple_shell_left_nomic") mirror([0, 1, 0]) temple_shell(false);   // hearing glasses (camera pod side)
if (PART == "temple_cover_left_nomic") mirror([0, 1, 0]) temple_cover(false);
