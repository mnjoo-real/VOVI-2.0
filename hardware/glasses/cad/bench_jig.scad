// Bench-test jig for the glasses optics (print now - it does not depend on face / glasses sizes)
//
// A straight rail with a mm scale and sliding holders:  display -> lens -> 45° beam splitter -> eye
// (the mirror only folds the path, so it is left out here: the straight distance display->lens
//  equals the folded path a + b in the glasses module).
// Use: tape the display to its holder, put the lens and the beam splitter in theirs, look into the
// beam splitter at something across the room and slide the display until the text is sharp.
// Read the display-lens distance on the scale at the two index notches (each notch marks its optical
// plane: the display panel face / the lens centre) - compare with optics.py: f 110 -> 102.5 mm.
//
// PART: "assembly" | "rail" | "display" | "lens" | "bs" | "coupon"   (print one of each + coupon)

PART = "assembly";

lens_d   = 50;          // lens diameter (bought: 5 cm biconvex, f ~11 cm)
lens_t   = 2.5;         // lens EDGE thickness (2 mm + clearance; the 7 mm centre sits in the aperture)
bs       = [25, 20, 3.2];   // beam splitter plate (width, height, thickness): 3 mm acrylic half-mirror
board_max = 46;         // largest display board that fits the display holder

rail     = [160, 20, 6];    // length (x), width, height
axis_z   = 32;          // optical axis height above the table
clear    = 0.3;
wall     = 3;
car_l    = 16;          // carriage length along the rail
$fn = 72;

// ---------------------------------------------------------------- rail with a mm scale
module rail() {
    difference() {
        cube(rail);
        for (x = [0 : 1 : rail[0] - 1]) {                       // ticks: 1 mm, 5 mm, 10 mm
            h = (x % 10 == 0) ? 4 : (x % 5 == 0) ? 2.5 : 1.5;
            translate([x + 0.5 - 0.2, rail[1] - h, rail[2] - 0.6]) cube([0.4, h + 1, 1]);
        }
        for (x = [0 : 10 : rail[0] - 10])
            translate([x + 0.5, 2, rail[2] - 0.6]) linear_extrude(1) text(str(x), size = 3.2, halign = "center");
    }
}

// carriage: U-shape that slides over the rail, M3 thumb screw on the side, index notch at notch_x
// (the optical plane of what the carriage holds: read the scale there)
module carriage(notch_x = 0) {
    w = rail[1] + 2 * clear;
    difference() {
        translate([-car_l / 2, -wall, -wall]) cube([car_l, w + 2 * wall, rail[2] + clear + 2 * wall]);
        translate([-car_l / 2 - 1, 0, -wall - 1]) cube([car_l + 2, w, rail[2] + clear + wall + 1]);
        translate([0, -wall - 1, rail[2] / 2]) rotate([-90, 0, 0]) cylinder(d = 2.6, h = wall + 2);   // M3 (self-tapping)
        translate([notch_x - 0.4, w - 1, rail[2] + clear - 0.01]) cube([0.8, wall + 2, wall + 1]);     // index notch
    }
}

// upright plate on a carriage, plate normal = x. The plate sits at the carriage's +x END, so the
// part prints LYING DOWN (plate flat on the bed, carriage standing up from it) - see make_plates.py
module upright(h_above = 25, t = 3, notch_x = 0) {
    carriage(notch_x);
    translate([car_l / 2 - t, -wall, rail[2] + clear + wall - 0.01])
        cube([t, rail[1] + 2 * clear + 2 * wall, axis_z - rail[2] - clear - wall + h_above]);
}

module display_holder() {
    difference() {
        union() {
            upright(board_max / 2 + 2, 3, car_l / 2);                         // notch = panel face (+x)
            translate([car_l / 2 - 3, rail[1] / 2 - board_max / 2 - 2, axis_z - board_max / 2 - 2])
                cube([3, board_max + 4, board_max + 4]);
        }
        translate([car_l / 2 - 4.5, rail[1] / 2 - 15, axis_z - 15]) cube([6, 30, 30]);     // window behind the panel
    }
}

module lens_holder() {
    lx = car_l / 2 - (lens_t + 3) / 2;                                          // ring centre = lens centre
    difference() {
        union() {
            upright(lens_d / 2 + 4, lens_t + 3, lx);                            // notch = lens centre
            translate([lx, rail[1] / 2, axis_z]) rotate([0, 90, 0]) cylinder(d = lens_d + 8, h = lens_t + 3, center = true);
        }
        translate([lx, rail[1] / 2, axis_z]) rotate([0, 90, 0]) {
            hull() {                                                            // aperture, 45-deg roof
                cylinder(d = lens_d - 3, h = 20, center = true);
                translate([-(lens_d - 3) / 2 * 1.414, 0, 0]) cylinder(d = 0.1, h = 20, center = true);
            }
            translate([0, 0, -(lens_t + 2 * clear) / 2 + 0.75])
                cylinder(d = lens_d + 2 * clear, h = lens_t + 2 * clear);      // lens seat (lens drops in from the top)
            translate([-(lens_d / 2 + 6), -(lens_d / 2 + clear), -(lens_t + 2 * clear) / 2 + 0.75])
                cube([lens_d / 2 + 6, lens_d + 2 * clear, lens_t + 2 * clear]);
        }
    }
}

// beam splitter at 45° about the vertical axis: light along +x turns toward -y (to the eye at the side)
module bs_holder() {
    difference() {
        union() {
            carriage();
            translate([-car_l / 2, -wall, rail[2] + clear + wall - 0.01]) cube([car_l, rail[1] + 2 * clear + 2 * wall, axis_z - bs[1] / 2 - rail[2] - clear - wall + 2]);
        }
        translate([0, rail[1] / 2, axis_z - bs[1] / 2 - 0.5]) rotate([0, 0, 45])
            translate([-(bs[0] + 1) / 2, -(bs[2] + 2 * clear) / 2, 0]) cube([bs[0] + 1, bs[2] + 2 * clear, 4]);
    }
}

// tolerance coupon: holes for the lens and slots for the plates, printed sizes marked in mm
module coupon() {
    ds = [lens_d - 0.2, lens_d + 0.2, lens_d + 0.6];
    ts = [1.0, 1.2, 2.4, 3.2, 3.4, 3.6];     // mirror 1 mm, mirror + foam, half-mirror 3 mm
    difference() {
        cube([max(len(ds) * (lens_d + 6) + 4, 6 * 28 + 10), lens_d + 26, 3]);
        for (i = [0 : len(ds) - 1]) {
            translate([2 + (lens_d + 6) * (i + 0.5), lens_d / 2 + 4, -1]) cylinder(d = ds[i], h = 5);
            translate([2 + (lens_d + 6) * (i + 0.5), lens_d + 9, 2.4]) linear_extrude(1)
                text(str(ds[i]), size = 3.5, halign = "center");
        }
        for (i = [0 : 5]) {
            translate([8 + i * 28, lens_d + 13, 1]) cube([ts[i], 20, 5]);
            translate([12 + i * 28, lens_d + 16, 2.4]) linear_extrude(1) text(str(ts[i]), size = 3);
        }
    }
}

// ---------------------------------------------------------------- layout
d_disp = 102.5;         // optics.py: f 110 -> display 102.5 mm from the lens
x_lens = 120; x_bs = 145;
if (PART == "assembly") {
    color("dimgray") rail();
    color("darkslategray") translate([x_lens - d_disp - car_l / 2, 0, 0]) display_holder();
    color("gray") translate([x_lens - (car_l / 2 - (lens_t + 3) / 2), 0, 0]) lens_holder();
    color("gray") translate([x_bs, 0, 0]) bs_holder();
    color("lightblue", 0.5) translate([x_lens, rail[1] / 2, axis_z]) rotate([0, 90, 0]) cylinder(d = lens_d, h = lens_t, center = true);
    color("white", 0.4) translate([x_bs, rail[1] / 2, axis_z]) rotate([0, 0, 45]) cube([bs[0], bs[2], bs[1]], center = true);
    color("red") hull() { translate([x_lens - d_disp, rail[1] / 2, axis_z]) sphere(0.6); translate([x_bs, rail[1] / 2, axis_z]) sphere(0.6); }
    color("red") hull() { translate([x_bs, rail[1] / 2, axis_z]) sphere(0.6); translate([x_bs, rail[1] / 2 - 40, axis_z]) sphere(0.6); }
    color("orange") translate([x_bs, rail[1] / 2 - 40, axis_z]) sphere(4);
}
if (PART == "rail") rail();
if (PART == "display") display_holder();
if (PART == "lens") lens_holder();
if (PART == "bs") bs_holder();
if (PART == "coupon") coupon();
