// Vibration motor mounts for the VoVi deaf glasses (phantom sensation, hardware/haptics/README.md).
//
// motor_clip: snaps onto the 5 x 10 mm hollow temple (glasses_frame.scad) from the outside and SLIDES
//   along it, so the motor spacing can be changed for experiment E1 (3 / 5 / 7 cm, ticks every 10 mm
//   on the temple's outer face). A 2.5 mm hole in its head-side plate lines up with the slot in the
//   temple cover: the motor wires go straight into the temple's wire channel.
// motor_cup: holds one coin ERM motor (MEASURED 2026-11-24: 10.0 x 3.3 mm, wires leave the BOTTOM / tape side,
//   2.0 mm tall where they exit), motor face 0.3 mm proud. A 3 x 2.2 mm groove across the pocket floor takes the
//   wire exit (turn the motor so it sits in the groove) and a 2.5 mm hole in the middle passes the wires down
//   through the foam into the clip's wire hole. Stuck on the clip's
//   head-side plate with 1 mm FOAM tape (not VHB, not glue): the foam keeps the vibration in the cup
//   instead of shaking the whole frame - otherwise the two motors' positions blur. The cup's height
//   fills the gap between temple and skin: print 3 / 5 / 7 mm floors and keep the one that just touches.
// 2 motors (2026-11-24): one clip per temple, both at the same distance behind the screw on the slope
//   behind the display module (default 70 mm). The sliding clip still lets you find the spot that touches.
//
// PART: "assembly" | "clip" | "cup"  (CUP_H = 2 | 4 | 6)          Parts are made print-ready (flat on z = 0).

PART = "assembly";
CUP_H = 5;                        // floor under the motor: 3 / 5 / 7 (min 3: the wire groove is 2.2 deep)

T_t = 5; T_h = 10;               // temple cross-section - keep equal to glasses_frame.scad
motor = [10.0, 3.3];             // coin motor: diameter, thickness without the tape - MEASURED 2026-11-24
wire_exit = [3.0, 2.2];          // groove for the wires leaving the motor's bottom: width, depth (measured exit 2.0 tall)
fit = 0.15;                      // per side: firm sliding fit on the temple (0.1 tighter / 0.25 looser)
w = 1.2;                         // walls
lip = [0.7, 1.0];                // snap lips on the temple's outer face: overlap, thickness
clip_l = 14;                     // along the temple
cup_d = 14;
$fn = 48;

oy = T_t + 2 * fit; oz = T_h + 2 * fit;   // opening
// clip profile in (a, b): a = outward from the head (head-side plate at a < 0), b = up
module clip_profile() {
    difference() {
        translate([-w, -w]) square([w + oy + lip[1], oz + 2 * w]);
        square([oy + lip[1] + 1, oz]);                                    // the temple goes here
    }
    for (b = [0, oz - lip[0]]) translate([oy, b]) square([lip[1], lip[0]]);   // lips
}
module clip() {                                                          // print: profile flat on the bed
    difference() {
        linear_extrude(clip_l) clip_profile();
        translate([-w - 1, oz / 2, clip_l / 2]) rotate([0, 90, 0]) cylinder(d = 2.5, h = w + 2);   // wire hole
        // snap: chamfer the lips' entry edges so the clip pushes on from the outside
        for (b = [0, oz]) translate([oy + lip[1], b, -1]) rotate([0, 0, b == 0 ? 45 : 225]) cube([1.2, 1.2, clip_l + 2]);
    }
}
module cup(h = CUP_H) {                                                  // print: motor pocket up
    if (h < wire_exit[1] + 0.8) echo("WARNING: cup floor thinner than the wire groove + 0.8 mm");
    difference() {
        cylinder(d = cup_d, h = h + motor[1] - 0.3);
        translate([0, 0, h]) cylinder(d = motor[0] + 0.4, h = motor[1]);            // motor pocket (motor 0.3 proud)
        translate([-(motor[0] + 0.4) / 2, -wire_exit[0] / 2, h - wire_exit[1]])       // wire groove across the floor
            cube([motor[0] + 0.4, wire_exit[0], wire_exit[1] + 0.01]);
        translate([0, 0, -1]) cylinder(d = 2.5, h = h + 1.01);                        // wires down to the clip
    }
}

module clip_with_cup(h = CUP_H) {                                       // clip + cup as mounted (for assembly views)
    color([0.85, 0.45, 0.12]) clip();
    color([0.3, 0.6, 0.8]) translate([-w - 1, oz / 2, clip_l / 2]) rotate([0, -90, 0]) cup(h);
}
// clip's local frame: a = 0 is the temple's head-side face, b = 0 its bottom face, c along the temple
function clip_fit() = fit;
function clip_len() = clip_l;

if (PART == "clip") clip();
if (PART == "cup") cup();
if (PART == "assembly") {
    color([0.85, 0.45, 0.12]) clip();
    color("gray", 0.5) translate([fit, fit, -10]) cube([T_t, T_h, clip_l + 20]);   // temple stub
    color([0.3, 0.6, 0.8]) translate([-w - 1, oz / 2, clip_l / 2]) rotate([0, -90, 0]) cup();   // on 1 mm foam
}
