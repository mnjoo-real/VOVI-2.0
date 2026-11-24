// VoVi deaf glasses with the vibration motors (preview for slides / experiment E1).
// Left temple: L-front and L-back motor clips SPACING mm apart (3 / 5 / 7 cm, ticks on the temple).
// Right temple: R-back clip on the slope; R-front motor cup is foam-taped to the display module's
// head-side wall (the right temple runs over the module there).
//   openscad -o out.png -D SPACING=50 glasses_deaf_haptics.scad

include <params.scad>
include <module_geom.scad>
use <glasses_frame.scad>
use <glasses_assembled.scad>
use <haptic_parts.scad>

SPACING = 50;                  // L-front -> L-back, mm along the temple
FRONT_D = 30;                  // L-front clip: mm behind the temple screw (clips fit 30..103, see the frame's echo)
CUP = 5;

ipd = 61;
yT = -ipd / 2 + clip_y;
T_in = 1.5;

// put a clip at distance d behind the screw on the LEFT temple
module clip_at(d) {
    a = along(d); p = a[0]; dir = a[1]; n = [-dir[1], dir[0]];
    f = clip_fit();
    org = [p[0], -yT - T_in - f, p[1]] + (-5 - f) * [n[0], 0, n[1]] - clip_len() / 2 * [dir[0], 0, dir[1]];
    multmatrix([[0, n[0], dir[0], org[0]], [1, 0, 0, org[1]], [0, n[1], dir[1], org[2]], [0, 0, 0, 1]])
        clip_with_cup(CUP);
}

color([0.20, 0.22, 0.25]) { front(); for (s = [-1, 1]) nose_arm(s); temple(); temple_left(); }
translate([0, -ipd / 2, 0]) display_module();
clip_at(FRONT_D);
clip_at(FRONT_D + SPACING);
mirror([0, 1, 0]) clip_at(FRONT_D + SPACING + 15);                     // R-back
// R-front: cup on the module's head-side wall
color([0.3, 0.6, 0.8]) translate([rear_x + 14, -ipd / 2 + ax_y + in_w / 2 + wall, 10]) rotate([-90, 0, 0]) cylinder(d = 14, h = CUP + 2.4);
