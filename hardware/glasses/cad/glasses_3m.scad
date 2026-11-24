// VoVi on 3M 1611 (Visitor) safety glasses instead of the printed frame - full assembly preview.
//   VARIANT = "deaf"    right display module + XIAO pod, 4 mics, 2 vibration motors
//   VARIANT = "hearing" right display module + Super Mini pod, ESP32-CAM pod on the left
//   DISPLAY = "optical" the folded-optics module beside the right eye (main design)
//   DISPLAY = "toled"   the 1.51" TRANSPARENT OLED right in front of the right eye, on the OUTSIDE of the
//                       safety-glasses lens: a thin bezel against the lens, hooked over the brow guard, with the
//                       driver board in a box on top of the brow guard (one printed part + a lid). No side optics.
//                       !! ~20 mm from the eye it cannot be focused (blurred): big cues (arrows) yes, text hardly.
//                       PART = "toled_mount" | "toled_lid" for printing.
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
use <pods.scad>

VARIANT = "deaf";
DISPLAY = "optical";
PART = "assembly";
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

// ---------------------------------------------------------------- transparent OLED mount (DISPLAY = "toled")
// Built in a local frame at the lens's outer surface in front of the right pupil: x = out of the lens
// (forward, normal to it), y = along the lens (left), z = up. The lens is curved, so the frame is turned to be
// tangent to it there. Sizes MEASURE: the glass, the driver board, the brow guard (estimate above).
toled      = [42.04, 27.22, 1.2];   // glass width, height, thickness (Waveshare-type 1.51", seller drawing) - MEASURE
toled_area = [35.05, 17.51];        // active area - MEASURE
toled_fpc  = 13;                    // flex cable width (top edge, centred) - MEASURE
toled_drv  = [37, 22, 5];           // driver board: length (along the lens), depth, height incl. parts - MEASURE
TOLED_Z    = 0;                     // glass centre height vs the pupil (+ = up, look under it)
w3 = 1.6; cl3 = 0.2; bez3 = 2.5; gap3 = 0.5;
eye3 = -ipd / 2;
ang3 = asin(eye3 / g_R);                                          // lens tangent angle at the right pupil
p3 = [gc[0] + g_R * cos(ang3), g_R * sin(ang3)];                  // lens outer surface point in front of the pupil
bz_t = 0.8 + toled[2] + 0.4 + 0.8;                                // bezel thickness
hw3 = toled[0] + 2 * bez3; hh3 = toled[1] + 2 * bez3;
gtop = g_lens_z[1] + 1;                                           // brow guard top (z)
hook_w = 12;
db_in = [toled_drv[0] + 1, toled_drv[1] + 1, toled_drv[2] + 1];   // driver box inside: along y, along x, z
module toled_mount_local() {
    x0 = gap3;                                                    // bezel back face, just off the lens
    difference() {
        union() {
            translate([x0, -hw3 / 2, TOLED_Z - hh3 / 2]) cube([bz_t, hw3, hh3]);                          // bezel
            // hook (temple side): up the front of the lens, over the brow guard, down behind it
            hy = -hw3 / 2;
            translate([x0, hy, TOLED_Z + hh3 / 2 - 1]) cube([bz_t, hook_w, gtop - (TOLED_Z + hh3 / 2) + 1 + w3]);
            translate([-g_brow - cl3 - w3, hy, gtop + cl3]) cube([g_brow + cl3 + w3 + x0 + bz_t, hook_w, w3]);
            translate([-g_brow - cl3 - w3, hy, gtop - 4]) cube([w3, hook_w, 4 + cl3 + w3]);
            // driver box on top of the brow guard (its floor = the hook's top plate, widened)
            translate([-g_brow - cl3 - w3, -db_in[0] / 2 - w3, gtop + cl3])
                cube([db_in[1] + 2 * w3, db_in[0] + 2 * w3, db_in[2] + w3]);
        }
        translate([x0 - 1, -toled_area[0] / 2 - 0.5, TOLED_Z - toled_area[1] / 2 - 0.5]) cube([bz_t + 2, toled_area[0] + 1, toled_area[1] + 1]);  // window
        translate([x0 + 0.8, -toled[0] / 2 - cl3, TOLED_Z - toled[1] / 2 - cl3])                       // glass groove, open at the top
            cube([toled[2] + 0.4, toled[0] + 2 * cl3, toled[1] + 2 * cl3 + bez3 + 1]);
        translate([-g_brow - cl3, -db_in[0] / 2, gtop + cl3 + w3]) cube([db_in[1], db_in[0], db_in[2] + 1]);   // box cavity
        translate([x0 + 0.8, -toled_fpc / 2 - 1, TOLED_Z + toled[1] / 2]) cube([2.5, toled_fpc + 2, gtop + 10]); // flex cable up into the box
        translate([-g_brow - cl3 - w3 - 1, db_in[0] / 2 - 8, gtop + cl3 + w3 + 1]) cube([w3 + 2, 6, 3]);        // wires to the XIAO / Super Mini pod
    }
}
module toled_lid() { cube([db_in[1] + 2 * w3, db_in[0] + 2 * w3, 1.2]); translate([w3 + cl3, w3 + cl3, 1.19]) difference() { cube([db_in[1] - 2 * cl3, db_in[0] - 2 * cl3, 1.5]); translate([1.2, 1.2, -1]) cube([db_in[1] - 2 * cl3 - 2.4, db_in[0] - 2 * cl3 - 2.4, 4]); } }
module at_lens() { translate([p3[0], p3[1], 0]) rotate([0, 0, ang3]) children(); }
module toled_glass_local() { color([0.75, 0.9, 1.0, 0.45]) translate([gap3 + 0.8, -toled[0] / 2, TOLED_Z - toled[1] / 2]) cube([toled[2], toled[0], toled[1]]); }
fov3 = 2 * atan(toled_area[0] / 2 / (p3[0] + gap3 + 0.8));
if (DISPLAY == "toled") echo(str("transparent OLED: glass ", round(p3[0] + gap3 + 0.8), " mm in front of the pupil, ",
                                 round(fov3), " deg wide - too close to focus (blurred): fine for big cues, not text"));

// ---------------------------------------------------------------- add-ons (shown, not yet mounted)
module mic(p, out = 1) {                      // INMP441 round board on a surface, facing out (+y side if out = 1)
    color([0.1, 0.45, 0.35]) translate(p) rotate([out * 90, 0, 0]) cylinder(d = 14, h = 3, $fn = 40);
}
module motor_cup(p, s) {                      // cup on the temple's head side, s = +1 left temple / -1 right
    color([0.3, 0.6, 0.8]) translate(p) rotate([s * -90, 0, 0]) cylinder(d = 14, h = 5, $fn = 40);
}

if (PART == "toled_mount") rotate([0, -90, 0]) toled_mount_local();   // print: bezel face up, hook / box below - tree supports
if (PART == "toled_lid") toled_lid();
if (PART == "assembly") {
color([0.80, 0.88, 0.95, 0.45]) safety_glasses();
if (DISPLAY == "optical") translate([0, -ipd / 2, 0]) display_module();   // right eye: module + electronics pod (as glasses_assembled.scad)
else {
    at_lens() { color([0.85, 0.45, 0.12]) toled_mount_local(); toled_glass_local(); }
    // electronics pod (board + battery + switch) on the right temple's outer face
    color([0.85, 0.45, 0.12]) translate([-86, -(g_edge[1] + g_temple[0]), g_temple[2] - 14]) mirror([0, 1, 0]) elec_pod();
}
mod_top = top_z;                                          // top of the module housing

if (VARIANT == "deaf") {
    ty = g_edge[1] + g_temple[0];                         // temple outer face |y|
    mic([g_edge[0] - 10, ty + 3, 8]);                     // 1 left front: side shield, outer face
    mic([g_ear_x + 4, ty + 3, g_temple[2]]);              // 2 left back: ear bend
    if (DISPLAY == "optical") translate([20, -ipd / 2 + ax_y, mod_top + 3]) color([0.1, 0.45, 0.35]) cylinder(d = 14, h = 3, $fn = 40);   // 3 right front: on the module (shield is covered)
    else mic([g_edge[0] - 10, -ty - 3, 8], -1);             // 3 right front: side shield (free without the module)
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
}
