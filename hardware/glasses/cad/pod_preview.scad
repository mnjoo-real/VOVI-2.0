// What goes inside the electronics pod (pods.scad) - preview only, nothing to print.
//   BOARD = "xiao" (deaf glasses) | "supermini" (hearing glasses: + the camera's 3.3 V LDO)
//   VIEW  = "open" (lid off, front wall see-through) | "exploded" (parts lifted out above the pod)
//   openscad -o pod.png -D 'BOARD="xiao"' -D 'VIEW="exploded"' pod_preview.scad
// Layout (pod coordinates: x = along the pod, USB-C end at +x; y = across, the pod's back = y 0, the
// face tied to the module / temple; z = up, the lid on top):
//   back layer:  battery 602535 standing on its long edge (35 x 25, 6 thick)
//   front layer: board standing on its long edge at the USB-C end (components facing out),
//                switch hanging from the lid over the empty half of this layer, LDO below it

include <pods.scad>
PART = "none";                  // pods.scad renders nothing by itself
BOARD = "xiao";
VIEW = "open";

bat_real = [35, 25, 6];         // YJ602535 without the pocket's slack
brd = BOARD == "xiao" ? xiao : supermini;
brd_t = 4.5 - brd[2];           // parts on the board (XIAO: 4.5 total with the shield can) - MEASURE for the Super Mini
o = [ein[0] + 2 * wall, ein[1] + 2 * wall, ein[2] + wall];
lift = VIEW == "exploded" ? 34 : 0;

module battery_() {
    color([0.55, 0.6, 0.7]) cube([bat_real[0], bat_real[2], bat_real[1]]);
    color([0.85, 0.85, 0.85]) translate([bat_real[0] - 0.01, 1, bat_real[1] - 8]) cube([4, bat_real[2] - 2, 6]);   // protection board
    color("red") translate([bat_real[0] + 1.5, 2, bat_real[1] - 2]) cylinder(d = 1.2, h = 5, $fn = 8);     // leads up, then to the
    color("black") translate([bat_real[0] + 1.5, 4, bat_real[1] - 2]) cylinder(d = 1.2, h = 5, $fn = 8);   // switch / BAT pads
}
module board_() {               // PCB in the x-z plane, parts toward +y, USB-C at +x
    color(BOARD == "xiao" ? [0.15, 0.45, 0.2] : [0.1, 0.12, 0.15]) cube([brd[0], brd[2], brd[1]]);
    color([0.75, 0.75, 0.78]) translate([brd[0] * 0.25, brd[2], brd[1] * 0.2]) cube([brd[0] * 0.55, brd_t, brd[1] * 0.6]);   // shield / chip
    color([0.7, 0.7, 0.72]) translate([brd[0] - 6.2, brd[2], brd[1] / 2 - 4.5]) cube([7.5, 3.2, 9]);                        // USB-C (1.3 out)
}
module switch_body() {          // SS-12F15: plate glued under the lid, body hangs down, lever up through the lid
    color([0.25, 0.25, 0.28]) translate([-sw_plate[0] / 2, -2.75, -0.6]) cube([19.6, 5.5, 0.6]);
    color([0.3, 0.3, 0.33]) translate([-5.75, -2.75, -5.6]) cube([11.5, 5.5, 5]);
    color([0.1, 0.1, 0.1]) translate([-1.5, -1.5, 0]) cube([3, 3, lid_t + 4]);
}
module ldo_() { color([0.9, 0.7, 0.2]) cube([16, 4.5, 12]); }

// the pod; "open" = cutaway: the front wall (the side away from the module / temple) removed so the inside shows
color([0.85, 0.45, 0.12]) difference() {
    elec_pod();
    if (VIEW == "open") translate([-1, o[1] - wall - 0.01, wall + 3]) cube([o[0] + 2, wall + 1, o[2]]);
}
// lid (with the switch) above the open top
lid_z = o[2] + (VIEW == "open" ? 22 : 4) + lift * 1.6;
color([0.95, 0.62, 0.30], 0.9) translate([0, o[1], lid_z]) mirror([0, 1, 0]) elec_lid();
translate([o[0] * sw_x_f, sw_y_box, lid_z]) switch_body();

// battery (back layer) and board (front layer, at the USB-C end), standing on the floor
translate([wall + clear, wall + clear, wall + clear + lift * 0.6]) battery_();
by = wall + clear + battery[2] + 1;
translate([o[0] - wall - brd[0] + 1.3 - 0.1, by, wall + clear + lift]) board_();
if (BOARD == "supermini") translate([wall + clear + 2, by, wall + clear + lift * 0.8]) ldo_();
