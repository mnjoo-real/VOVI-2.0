// VoVi on 3M 1611 (Visitor) safety glasses instead of the printed frame - full assembly preview.
//   VARIANT = "deaf"    right display module + XIAO pod, 4 mics, 2 vibration motors
//   VARIANT = "hearing" right display module + Super Mini pod, ESP32-CAM pod on the left
//
// !! The safety-glasses shape below is an ESTIMATE (3M publishes no frame dimensions: 39 g, one PC lens,
//    fixed temples, brow guard, vented side shields). Replace the MEASURE values when the glasses arrive;
//    the clamps that hold the parts on them are designed after that. Mounting is not modelled here.
// Known clash to check: the display module's inner wall (y = -71.4) touches the side shield (~ -71..-73).
//
//   openscad -o out.png -D 'VARIANT="hearing"' glasses_3m.scad
// Coordinates: pupils at y = +-ipd/2 (right eye -), x forward, z up, pupils at z = 0.

include <params.scad>
include <module_geom.scad>
use <glasses_assembled.scad>
use <cam_esp32.scad>

VARIANT = "deaf";
HEAD = true;
ipd = 61;

// ---------------------------------------------------------------- 3M 1611 (ESTIMATE - MEASURE)
g_R      = 100;         // lens curvature radius in top view (wraparound)
g_front  = 22;          // lens front at the nose bridge, mm in front of the pupils
g_ang    = 45;          // lens wraps this far round each side (deg)
g_lens_z = [-28, 22];   // lens bottom / top (pupils = 0)
g_t      = 2;           // lens / shield thickness
g_brow   = 9;           // brow guard depth (back from the lens top)
g_shield = [33, -18, 20];   // side shield: length back from the lens edge, bottom z, top z
g_temple = [3, 10, 13];     // temple thickness, height, centre z
g_ear_x  = -100;            // temple to the ear bend
g_hook   = [18, 26];        // ear hook: back, down
gc = [g_front - g_R, 0];                                  // lens circle centre (top view)
g_edge = [gc[0] + g_R * cos(g_ang), g_R * sin(g_ang)];    // lens side edge (x, |y|)

module lens_band(r_out, r_in, z0, z1) {
    translate([gc[0], 0, z0]) linear_extrude(z1 - z0) intersection() {
        difference() { circle(r_out, $fn = 180); circle(r_in, $fn = 180); }
        polygon([[0, 0], [2 * g_R * cos(g_ang), -2 * g_R * sin(g_ang)], [2 * g_R, 0], [2 * g_R * cos(g_ang), 2 * g_R * sin(g_ang)]]);
    }
}
module safety_glasses() {
    difference() {
        union() {
            lens_band(g_R, g_R - g_t, g_lens_z[0], g_lens_z[1]);                      // lens
            lens_band(g_R, g_R - g_brow, g_lens_z[1] - 2, g_lens_z[1] + 1);           // brow guard
        }
        translate([g_front + 5, 0, g_lens_z[0] - 2]) scale([1, 0.55, 1]) rotate([0, 90, 0]) cylinder(r = 22, h = 60, center = true);   // nose
    }
    for (s = [-1, 1]) {
        sy = s * g_edge[1];
        // side shield with vent slots
        difference() {
            translate([g_edge[0] - g_shield[0], sy - (s > 0 ? 0 : g_t), g_shield[1]]) cube([g_shield[0] + 1, g_t, g_shield[2] - g_shield[1]]);
            for (i = [0 : 4]) translate([g_edge[0] - 8 - 5 * i, sy - 2, -6]) cube([2, 4, 18]);
        }
        // temple + ear hook
        ty = sy + s * g_temple[0] / 2;
        hull() {
            translate([g_edge[0] - g_shield[0], ty, g_temple[2]]) cube([1, g_temple[0], g_temple[1]], center = true);
            translate([g_ear_x, ty, g_temple[2]]) cube([1, g_temple[0], g_temple[1]], center = true);
        }
        hull() {
            translate([g_ear_x, ty, g_temple[2]]) cube([1, g_temple[0], g_temple[1]], center = true);
            translate([g_ear_x - g_hook[0], ty, g_temple[2] - g_hook[1]]) rotate([90, 0, 0]) cylinder(d = 6, h = g_temple[0], center = true);
        }
    }
}

// ---------------------------------------------------------------- add-ons (shown, not yet mounted)
module mic(p, out = 1) {                      // INMP441 round board on a surface, facing out (+y side if out = 1)
    color([0.1, 0.45, 0.35]) translate(p) rotate([out * 90, 0, 0]) cylinder(d = 14, h = 3, $fn = 40);
}
module motor_cup(p, s) {                      // cup on the temple's head side, s = +1 left temple / -1 right
    color([0.3, 0.6, 0.8]) translate(p) rotate([s * -90, 0, 0]) cylinder(d = 14, h = 5, $fn = 40);
}

color([0.80, 0.88, 0.95, 0.45]) safety_glasses();
translate([0, -ipd / 2, 0]) display_module();            // right eye: module + electronics pod (as glasses_assembled.scad)
mod_top = top_z;                                          // top of the module housing

if (VARIANT == "deaf") {
    ty = g_edge[1] + g_temple[0];                         // temple outer face |y|
    mic([g_edge[0] - 10, ty + 3, 8]);                     // 1 left front: side shield, outer face
    mic([g_ear_x + 4, ty + 3, g_temple[2]]);              // 2 left back: ear bend
    translate([20, -ipd / 2 + ax_y, mod_top + 3]) color([0.1, 0.45, 0.35]) cylinder(d = 14, h = 3, $fn = 40);   // 3 right front: on the module (shield is covered)
    mic([g_ear_x + 4, -ty, g_temple[2]], -1);             // 4 right back: ear bend
    for (s = [-1, 1]) motor_cup([-75, s * g_edge[1], g_temple[2]], s);   // motors in front of the ears
}
if (VARIANT == "hearing") {                               // ESP32-CAM pod on the left side shield, lens forward + 10 deg down
    translate([g_edge[0] - 1 - cam_pod_len(), g_edge[1] - cam_pod_temple_y() + g_t, 6]) {
        color([0.85, 0.45, 0.12]) pod();
        color([0.95, 0.62, 0.30]) lid_placed();
    }
}
if (HEAD) head();
