// VoVi deaf user's glasses, fully assembled (for drawings / slides): printed brow-bar frame +
// right-eye display module (housing, lid, focus carriage, beam-splitter clamp) + electronics pod
// (XIAO ESP32S3 + LiPo + switch) on the module's outer wall. Colours follow the parts, not the print.
//
//   openscad -o out.png -D 'VIEW="closed"' glasses_assembled.scad     (see render_drawings.py)
// VIEW: "closed" (as worn) | "cutaway" (lid off: LCD, mirror, lens, splitter and the light path)
// EYES: 1 (right eye, one XIAO) | 2 (both eyes, one XIAO drives both LCDs)

include <params.scad>
include <module_geom.scad>
use <vovi_glasses_module.scad>
use <glasses_frame.scad>
use <pods.scad>

VIEW = "closed";
EYES = 1;
HEAD = true;            // ghost head for scale

ipd = 61;
outer_y = ax_y - in_w / 2 - wall;                 // module outer side wall (right eye, temple side)
pod_len = 48;                                       // elec pod outer length (pods.scad: ~40 + 2 clear + walls)
pod_w = 17.5;                                       // elec pod thickness (battery 6.5 + 1 + XIAO 6 + clear + walls)
pod_h = 28.4;                                       // elec pod height

C_frame  = [0.20, 0.22, 0.25];
C_module = [0.30, 0.50, 0.57];
C_lid    = [0.47, 0.65, 0.71];
C_pod    = [0.85, 0.45, 0.12];
C_glass  = [0.55, 0.85, 1.00, 0.45];

module optics(path = true) {
    color(C_glass) translate([bs_x, ax_y, 0]) rotate([0, 0, 45])               // 45° mirror
        translate([-mirror[0] / 2, -mirror[2], -mirror[1] / 2]) cube([mirror[0], 1.2, mirror[1]]);
    color([0.6, 0.8, 1.0, 0.55]) translate([bs_x, lens_y - lens_t / 2, 0]) rotate([-90, 0, 0])
        cylinder(d = lens_d, h = lens_t, $fn = 96);                               // convex lens
    color([0.05, 0.6, 0.3]) translate([disp_x - 0.6, ax_y - disp_active[0] / 2 - 2, -disp_active[1] / 2 - 2])
        cube([0.6, disp_active[0] + 4, disp_active[1] + 4]);                       // 1.69" LCD
    if (path) color([1, 0.15, 0.1]) {                                               // light path
        hull() { translate([disp_x, ax_y, 0]) sphere(0.9); translate([bs_x, ax_y, 0]) sphere(0.9); }
        hull() { translate([bs_x, ax_y, 0]) sphere(0.9); translate([bs_x, 0, 0]) sphere(0.9); }
        hull() { translate([bs_x, 0, 0]) sphere(0.9); sphere(0.9); }
    }
}

module splitter() {                                                                  // half mirror (outside the box)
    color([0.75, 0.9, 1.0, 0.35]) translate([bs_x, 0, 0]) rotate([0, 0, -45])
        translate([-bs[0] / 2, -bs[2] / 2, -bs[1] / 2]) cube([bs[0], 1.5, bs[1]]);
}

module display_module() {
    color(C_module) housing();
    color(C_module) bs_clamp();
    splitter();
    if (VIEW == "closed") color(C_lid) lid();
    else { color([0.35, 0.35, 0.38]) carriage(); optics(true); }
    // electronics pod on the outer wall, cable-tied through its tunnels
    color(C_pod) translate([rear_x + 6, outer_y - 3, -12]) mirror([0, 1, 0]) elec_pod();
    color([0.95, 0.62, 0.30]) translate([rear_x + 6, outer_y - 3 - pod_w, -12 + pod_h]) cube([pod_len - 4, pod_w, 1.6]);   // pod lid
    color([0.15, 0.15, 0.15]) translate([rear_x + 6 + 12, outer_y - 3 - pod_w / 2 - 1.5, -12 + pod_h + 1.6]) cube([6, 3, 3]); // switch
    color([0.1, 0.1, 0.1]) translate([rear_x + 6 + pod_len - 1, outer_y - 12, -6]) cube([1.2, 6, 3]);   // USB-C
}

module head() {
    color([0.93, 0.80, 0.70, 0.22]) translate([-85, 0, 10]) scale([1.05, 0.78, 1.05]) sphere(r = 92, $fn = 64);
    color([0.2, 0.2, 0.2]) for (s = [-1, 1]) translate([0, s * ipd / 2, 0]) sphere(d = 9, $fn = 24);   // pupils
}

color(C_frame) { front(); for (s = [-1, 1]) nose_arm(s); temple(); temple_left(); }
translate([0, -ipd / 2, 0]) display_module();
if (EYES >= 2) translate([0, ipd / 2, 0]) mirror([0, 1, 0]) display_module();
if (HEAD) head();
else color([1.0, 0.55, 0.1]) for (s = [-1, 1]) translate([0, s * ipd / 2, 0]) sphere(d = 7, $fn = 24);   // pupils
