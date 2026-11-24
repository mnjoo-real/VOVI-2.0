// Electronics pod (XIAO ESP32S3 + LiPo + switch) and camera pod (XIAO ESP32S3 Sense, hearing glasses).
//
// elec_pod: taped (thin VHB) to the OUTER side wall of a display module, plus a cable tie around
// the module through its two back tunnels. Holds the XIAO (USB-C opening at the front end), a LiPo up
// to 35 x 25 x 6 mm, a slide switch on top, and a wire exit at the back toward the display.
// The hearing glasses use the same pod for the battery only (the XIAO Sense sits in the camera pod).
// cam_pod: sits on top of the brow bar's middle (channel + 2 cable ties), the camera looking
// forward and 10 deg down (a signer's upper body 1-1.5 m away). XIAO Sense stack + camera on its
// flex cable; lens hole in the front wall, USB-C and wire exit in the back.
// Walls 1.6 mm (4 perimeters), open-top boxes printed upright, lids printed flat: no supports.
//
// PART: "assembly" | "elec_pod" | "elec_lid" | "cam_pod" | "cam_lid"     MEASURE: xiao, sense_h, battery

PART = "assembly";

xiao     = [21.5, 17.6, 1.2];   // board MEASURED 2026-11-24: 21.5 x 17.6, 4.5 thick with the shield can, USB-C sticks out 1.3, U.FL at the far end from the USB
// hearing glasses: ESP32-S3 Super Mini (about 23 x 18 mm, pin headers removed or cut flush) - it fits the same pod:
// the pod length is set by the battery (40 > 23 + 14) and its height by the battery (26 > 18).
supermini = [23.0, 18.0, 1.2];  // MEASURE when it arrives
xiao_h   = 6;                   // board + parts (4.5), widened so the SS-12F15 switch body (5.5 wide) hangs above the XIAO
sense_h  = 16;                  // XIAO + Sense board stack (wiki 15) incl. camera connector; heat sink adds height - MEASURE
battery  = [40, 26, 6.5];       // YJ602535 (35 x 25 x 6 mm, 500 mAh) + PCM / tape bulge / wire bend room
usb      = [10, 4.5];           // USB-C opening (w, h)
switch_  = [9.5, 4.5];          // lid opening: SS-12D00G3 body pokes through / SS-12F15 lever (3 wide, 3.2 travel) moves in it
sw_plate = [20.5, 6.4];         // SS-12F15 mounting plate 19.6 x 5.5 (+clearance): glued under the lid, lip notched for it
sw_x_f   = 0.3;                 // switch position along the lid (fraction of the length; away from the XIAO at the front end)
wall = 1.6; clear = 0.4; lid_t = 1.6; $fn = 40;
// switch centre across the pod: over the XIAO zone (clear of the battery). The lid is printed lip-up and
// flipped over its long edge onto the box, so in the lid's own coordinates y is mirrored.
sw_y_box = wall + clear + battery[2] + 1 + xiao_h / 2;

// ---------------------------------------------------------------- electronics pod
ein = [max(battery[0], xiao[0] + 14) + 2 * clear, battery[2] + 1 + xiao_h + 2 * clear, battery[1] + 2 * clear];  // x, y, z
module elec_pod() {
    o = [ein[0] + 2 * wall, ein[1] + 2 * wall, ein[2] + wall];
    difference() {
        union() {
            cube(o);
            for (x = [o[0] * 0.25, o[0] * 0.75])                         // cable-tie tunnels on the back face
                translate([x - 4, -3, 0]) difference() {
                    cube([8, 3.01, o[2]]);
                    translate([(8 - 4.6) / 2, 0.5, -1]) cube([4.6, 2, o[2] + 2]);
                }
        }
        translate([wall, wall, wall]) cube([ein[0], ein[1], ein[2] + 1]);
        // USB-C (front end): the connector is centred on the board's short edge, and the board stands on
        // the floor -> opening centre = board half-width above the floor (was wall + 7: board could not sit down)
        translate([o[0] - wall - 1, wall + battery[2] + 1 + xiao_h / 2 - usb[1] / 2 + clear,
                   wall + clear + max(xiao[1], supermini[1]) / 2 - usb[0] / 2])
            cube([wall + 2, usb[1], usb[0]]);
        translate([-1, wall + 1, o[2] - 7]) cube([wall + 2, 4, 5]);       // wire exit (back end)
    }
}
module elec_lid() {                                    // lid with switch slot, lip into the box
    o = [ein[0] + 2 * wall, ein[1] + 2 * wall];
    difference() {
        union() {
            cube([o[0], o[1], lid_t]);
            translate([wall + clear, wall + clear, lid_t - 0.01]) difference() {
                cube([ein[0] - 2 * clear, ein[1] - 2 * clear, 2]);
                translate([1.2, 1.2, -1]) cube([ein[0] - 2 * clear - 2.4, ein[1] - 2 * clear - 2.4, 4]);
            }
        }
        sw_y = o[1] - sw_y_box;
        translate([o[0] * sw_x_f - switch_[0] / 2, sw_y - switch_[1] / 2, -1]) cube([switch_[0], switch_[1], 5]);
        translate([o[0] * sw_x_f - sw_plate[0] / 2, sw_y - sw_plate[1] / 2, lid_t]) cube([sw_plate[0], sw_plate[1], 3]);  // lip notch
    }
}

// ---------------------------------------------------------------- camera pod
cin = [22, 26, sense_h + 2];                           // inside: x (depth), y (width), z
tilt = 10;
bar = [5, 6];                                          // brow bar: depth (x), height (z)
module cam_pod() {
    o = [cin[0] + 2 * wall, cin[1] + 2 * wall, cin[2] + wall];
    base = 4;                                          // wedge base: bar channel + tie tunnels
    difference() {
        union() {
            translate([0, 0, base]) rotate([0, tilt, 0]) translate([0, 0, 0]) difference() {
                cube(o);
                translate([wall, wall, wall]) cube([cin[0], cin[1], cin[2] + 1]);
                translate([o[0] - wall - 1, o[1] / 2, wall + cin[2] / 2]) rotate([0, 90, 0])   // lens hole
                    hull() { cylinder(d = 9, h = wall + 2); translate([-9 / 2 * 1.414, 0, 0]) cylinder(d = 0.1, h = wall + 2); }
                translate([-1, o[1] / 2 - usb[0] / 2, wall + 2]) cube([wall + 2, usb[0], usb[1]]);   // USB-C (back)
                translate([-1, 2, wall + 8]) cube([wall + 2, 5, 4]);                                 // wires to display / battery
            }
            translate([0, 0, 0]) cube([o[0] * cos(tilt), o[1], base + 0.01]);
        }
        translate([o[0] * cos(tilt) / 2 - (bar[0] + 2 * clear) / 2, -1, -0.01]) cube([bar[0] + 2 * clear, o[1] + 2, 3]);  // bar channel
        for (y = [o[1] * 0.2, o[1] * 0.8])                                                          // cable-tie tunnels across the bar
            translate([-1, y - 2.3, 3.2]) cube([o[0] + 2, 4.6, 1.8]);
    }
}
module cam_lid() {
    o = [cin[0] + 2 * wall, cin[1] + 2 * wall];
    cube([o[0], o[1], lid_t]);
    translate([wall + clear, wall + clear, lid_t - 0.01]) difference() {
        cube([cin[0] - 2 * clear, cin[1] - 2 * clear, 2]);
        translate([1.2, 1.2, -1]) cube([cin[0] - 2 * clear - 2.4, cin[1] - 2 * clear - 2.4, 4]);
    }
}

if (PART == "assembly") {
    color("dimgray") elec_pod();
    color("gray") translate([0, 0, ein[2] + wall + 6]) elec_lid();
    color("dimgray") translate([60, 0, 0]) cam_pod();
}
if (PART == "elec_pod") elec_pod();
if (PART == "elec_lid") elec_lid();
if (PART == "cam_pod") cam_pod();
if (PART == "cam_lid") cam_lid();
if (supermini[0] + 14 > ein[0] - 2 * clear || supermini[1] > ein[2] - 2 * clear)
    echo("WARNING: the Super Mini does not fit the electronics pod - make the pod bigger");
