// VoVi deaf glasses with the vibration motors (preview for slides).
// 2 motors (2026-11-24): one clip per temple, MOTOR_D mm behind the temple screw - on the slope behind
// the display module, where the temples rest on the head in front of the ears (the right temple runs
// over the module further forward, so it cannot touch the skin there).
//   openscad -o out.png -D MOTOR_D=70 glasses_deaf_haptics.scad

include <params.scad>
include <module_geom.scad>
use <glasses_frame.scad>
use <glasses_assembled.scad>
use <haptic_parts.scad>

MOTOR_D = 70;                  // both clips: mm behind the temple screw (clips fit 29..103, see the frame's echo)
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
clip_at(MOTOR_D);                                                     // left
mirror([0, 1, 0]) clip_at(MOTOR_D);                                   // right
