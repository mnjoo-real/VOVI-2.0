// VoVi hearing person's glasses, fully assembled (for drawings / fit checks): printed brow-bar frame +
// right-eye display module + XIAO pod (display only) + ESP32-CAM camera pod on the LEFT temple.
// The two sides each carry one pod, so the glasses do not lean to one side.
//
//   openscad -o out.png glasses_hearing.scad
// VIEW: "closed" | "cutaway" (lids off, contents + camera view wedge)

include <params.scad>
include <module_geom.scad>
use <glasses_frame.scad>
use <glasses_assembled.scad>
use <cam_esp32.scad>

VIEW = "closed";
HEAD = true;

ipd = 61;
brow_x = 20; tab = [10, 3, 8];                 // as in glasses_frame.scad
yT = -ipd / 2 + clip_y;                        // right temple centre (left = -yT)
zT = top_z + 4.5 + 3;                          // brow bar height (glasses_frame.scad)
zTt = zT + 2; T_t = 5; T_in = 1.5;             // temple centre line, thickness, inner-face offset (glasses_frame.scad)
cam_x = brow_x - tab[0] - 1;                   // pod front face: 1 mm behind the screw tab

module cam_side() {                            // left temple: outward = +y, so the pod is used as is
    translate([cam_x - cam_pod_len(), -yT + (T_t - T_in) - cam_pod_temple_y(), zTt]) {
        color([0.85, 0.45, 0.12]) pod();
        if (VIEW == "cutaway") { contents(); fov(120); }
        else color([0.95, 0.62, 0.30]) translate([0, 0, 0]) lid_placed();
    }
}

color([0.20, 0.22, 0.25]) { front(); for (s = [-1, 1]) nose_arm(s); temple(); temple_left(false); }   // no mics on the hearing glasses
translate([0, -ipd / 2, 0]) display_module();
cam_side();
if (HEAD) {
    color([0.93, 0.80, 0.70, 0.22]) translate([-85, 0, 10]) scale([1.05, 0.78, 1.05]) sphere(r = 92, $fn = 64);
    color([0.2, 0.2, 0.2]) for (s = [-1, 1]) translate([0, s * ipd / 2, 0]) sphere(d = 9, $fn = 24);
}

// check: does the camera see the frame (front end of the temple + screw tab)? (its outer, front, bottom corner seen from the lens)
hfov = 66;                                     // = cam_hfov in cam_esp32.scad; try 80 / 90 / 120
lc = cam_lens_c();
lens_w = [cam_x - cam_pod_len() + lc[0], -yT + (T_t - T_in) - cam_pod_temple_y() + lc[1], zTt + lc[2]];
corner = [brow_x, -yT + T_t - T_in, zT - tab[2] / 2];   // front end of the temple / screw tab, outer bottom corner (the lowest, outermost frame point ahead of the lens)
h_off = atan2(lens_w[1] - corner[1], corner[0] - lens_w[0]);               // sideways, off the axis
v_off = atan2(corner[2] - lens_w[2], corner[0] - lens_w[0]) + 10;          // up, off the axis tilted 10 deg down
vfov = 2 * atan(0.75 * tan(hfov / 2));                                      // 4:3 sensor
echo(str("camera: lens ", round(lens_w[1]), " mm left of the midline, ", round(lens_w[2]), " mm above the pupils; ",
         "frame tab corner ", round(h_off), " deg sideways / ", round(v_off), " deg up off the axis -> ",
         (h_off < hfov / 2 && v_off < vfov / 2) ? "IN VIEW (corner of the image)" : "out of view",
         " for a ", hfov, " deg lens"));
