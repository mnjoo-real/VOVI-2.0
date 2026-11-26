// VoVi Watch - wrist body (XIAO ESP32S3 + 602535 LiPo + slide switch) with a pop-up display lid
// (1.69" 240x280 ST7789 LCD, LANDSCAPE: 280 px across the arm-wise long side).
//
// Axes: x = along the forearm (+x = 3 o'clock, toward the hand: USB-C and switch side),
//       y = across the wrist (+y = 12 o'clock, away from the wearer), z = up from the wrist.
// The lid hinges on the 6 o'clock edge (the edge nearest the wearer's face when reading the watch):
//   closed (0°)  - display face up, lying on the body like a watch face
//   open (~70°)  - the lid stands up at the near edge, display facing the wearer; the back of the lid
//                  faces the person across the table (where a camera goes later)
// Hinge pin: a piece of 1.75 mm filament, ~55 mm, through 3 lid knuckles and 2 body knuckles.
// Strap: 20 mm strap on two bars between the lugs (filament bars by default, see bar_d).
//
//   openscad -o body.stl  -D 'PART="body"'  vovi_watch.scad      (render_watch.py does all of them)
// PART: "assembly" | "body" | "cover" | "lid" | "lid_back"
// OPEN: lid angle for the assembly view (0 = closed)

PART = "assembly";
OPEN = 70;
TOLED = false;               // view only: transparent OLED in the lid (no back plate, see-through glass)

// ---- parts (MEASURE the display board before printing: board[] is the one number that matters) ----
board    = [44.0, 32.0];     // display PCB (long side along x, short side along y) - MEASURE
board_t  = 5.0;              // PCB + LCD panel + solder joints on the back
active   = [32.63, 27.97];   // LCD active area (landscape: 280 px along x)
disp_off = [0, 0];           // active area centre relative to the board centre (MEASURE if off-centre)
battery  = [26, 40, 6.5];    // YJ602535 35 x 25 x 6 lying with its long side along y (+ PCM bulge)
xiao     = [21.0, 17.8];     // XIAO ESP32S3 board
usb      = [10, 4.5];        // USB-C opening (y, z)
sw_slot  = [9.5, 4.5];       // SS-12F15 lever slot in the +x wall (y, z)

// ---- body ----
X = 55;  Y = 48;             // outer footprint
wall  = 2;
floor_t = 1.4;
cav_h = 7.0;                 // cavity height (battery 6.5)
cover_t = 1.2;
r_xy  = 4;                   // footprint corner radius
clear = 0.2;
body_top = floor_t + cav_h + cover_t;     // 9.6 - top of the cover = where the closed lid rests

// ---- lid / hinge ----
front_t = 1.0;               // bezel over the LCD
back_t  = 1.0;               // back plate
lid_t   = front_t + board_t + back_t;     // 7.0
hr      = lid_t / 2;                       // knuckle radius
pin_d   = 1.75;
pin_hole_body = 1.85;        // tight: friction holds the lid at any angle (prints ~0.1 small)
pin_hole_lid  = 2.10;        // loose
hy = -Y / 2;                 // hinge axis y (on the body's outer 6 o'clock face)
hz = body_top + hr;          // hinge axis z
kn_body = [[10.6, 18.1]];    // body knuckles: |x| ranges (mirrored to both sides)
kn_gap  = 0.4;
pocket_y0 = hy + hr + kn_gap + 0.2 + 1.6; // pocket starts behind the knuckle notches (+1.6 wall)
lid_y1  = pocket_y0 + board[1] + 0.6 + 2.0;
wire_x  = [4, 16];           // wire slot (display -> XIAO), over the XIAO

// ---- strap lugs ----
strap_w = 20;
lug_t   = 3;
lug_l   = 7;                 // beyond the body
lug_h   = 6;
bar_d   = 1.8;               // 1.8 = 1.75 filament bar (glue the ends); 1.2 = spring bars (blind holes)
bar_y   = 4;                 // bar centre beyond the body face

$fn = 64;

module rrect(size, r, h) {   // rounded rectangle centred in xy, z from 0 to h
    linear_extrude(h) offset(r) square([size[0] - 2 * r, size[1] - 2 * r], center = true);
}

// knuckle profile in the (y, z) plane around the hinge axis: upper half circle + 45° chin
// (stays inside the radius-hr circle, so it never collides with the turning lid; prints without support)
module knuckle_yz(r) {
    hull() {
        intersection() { circle(r); translate([-r, 0]) square([2 * r, r]); }
        translate([0, -r]) square(0.01, center = true);
    }
}

// ---------------------------------------------------------------- body
module lugs() {
    for (sy = [-1, 1]) for (sx = [-1, 1])
        difference() {
            translate([sx > 0 ? strap_w / 2 + 0.2 : -strap_w / 2 - 0.2 - lug_t, sy > 0 ? Y / 2 - 1 : -Y / 2 - lug_l, 0])
                cube([lug_t, lug_l + 1, lug_h]);
        }
}

module body_knuckles() {
    for (sx = [-1, 1]) for (k = kn_body) {
        x0 = sx > 0 ? k[0] : -k[1];
        translate([x0, 0, 0]) rotate([90, 0, 90]) linear_extrude(k[1] - k[0]) {
            translate([hy, hz]) knuckle_yz(hr);
            translate([hy - hr, 0]) square([hr + 0.01, hz]);      // rib down the outer face to the wrist
        }
    }
}

module body() {
    difference() {
        union() {
            rrect([X, Y], r_xy, floor_t + cav_h);
            lugs();
            body_knuckles();
        }
        translate([0, 0, floor_t]) rrect([X - 2 * wall, Y - 2 * wall], r_xy - wall, cav_h + 1);
        // pin holes (tight)
        translate([-X, hy, hz]) rotate([0, 90, 0]) cylinder(d = pin_hole_body, h = 2 * X);
        // strap bars
        for (sy = [-1, 1]) translate([-X, sy * (Y / 2 + bar_y), lug_h / 2]) rotate([0, 90, 0])
            if (bar_d >= 1.75) cylinder(d = bar_d, h = 2 * X);
            else for (sx = [-1, 1]) translate([0, 0, X + sx * (strap_w / 2 + 0.2) - (sx > 0 ? 0 : 1.6)])
                cylinder(d = bar_d, h = 1.6);                       // spring bar: 1.6 deep each side
        // USB-C, +x wall, centred on the XIAO
        translate([X / 2 - wall - 1, xiao_y() - usb[0] / 2, usb_z() - usb[1] / 2]) cube([wall + 2, usb[0], usb[1]]);
        // slide switch lever slot, +x wall, beside the XIAO
        translate([X / 2 - wall - 1, 12 - sw_slot[0] / 2, floor_t + 2.5 - sw_slot[1] / 2]) cube([wall + 2, sw_slot[0], sw_slot[1]]);
    }
    // XIAO standoffs: 4 posts, 1.5 high (room for the BAT wires under the board)
    for (px = [xiao_x0() + 1.5, xiao_x0() + xiao[0] - 1.5]) for (py = [xiao_y() - xiao[1] / 2 + 1.5, xiao_y() + xiao[1] / 2 - 1.5])
        translate([px, py, floor_t - 0.01]) cylinder(d = 2.5, h = 1.5);
    // battery fence (keeps the cell off the XIAO)
    translate([-X / 2 + wall + battery[0] + 0.5, -Y / 2 + wall + 2, floor_t - 0.01]) cube([1, Y - 2 * wall - 4, 3]);
}
function xiao_x0() = X / 2 - wall - 0.5 - xiao[0];
function xiao_y()  = -Y / 2 + wall + 0.5 + xiao[1] / 2;
function usb_z()   = floor_t + 1.5 + 1.2 + 1.6;

// ---------------------------------------------------------------- cover (sits on the walls, lip inside)
module cover() {
    lip = 1.0;                                       // clears the battery top (6 mm cell)
    difference() {
        union() {
            translate([0, 0, lip]) rrect([X, Y], r_xy, cover_t);
            rrect([X - 2 * wall - 2 * clear, Y - 2 * wall - 2 * clear], max(r_xy - wall - clear, 0.5), lip + 0.01);
        }
        translate([0, 0, -1]) rrect([X - 2 * wall - 2 * clear - 2.4, Y - 2 * wall - 2 * clear - 2.4], 1, lip + 1);
        translate([wire_x[0], pocket_y0 + 0.5, -1]) cube([wire_x[1] - wire_x[0], 3, lip + cover_t + 2]);   // wires
    }
}

// ---------------------------------------------------------------- lid (local z: 0 = back, lid_t = display face)
module lid_shape() {
    difference() {
        union() {
            // plate from the knuckle line to the far end, far corners rounded
            hull() {
                translate([-X / 2, hy, 0]) cube([X, 0.01, lid_t]);
                for (sx = [-1, 1]) translate([sx * (X / 2 - r_xy), lid_y1 - r_xy, 0]) cylinder(r = r_xy, h = lid_t);
            }
            // knuckle (whole width; body knuckle zones are cut below)
            translate([-X / 2, 0, 0]) rotate([90, 0, 90]) linear_extrude(X) translate([hy, hr]) circle(hr);
        }
        // nothing in front of the hinge axis except the round knuckle
        translate([-X, hy - 2 * hr, -1]) cube([2 * X, 2 * hr, lid_t + 2]);
    }
    translate([-X / 2, 0, 0]) rotate([90, 0, 90]) linear_extrude(X) intersection() {
        translate([hy, hr]) circle(hr);
        translate([hy - hr, 0]) square([hr, lid_t]);
    }
}

module lid() {
    pocket = [board[0] + 0.6, board[1] + 0.6];
    pc = [0, pocket_y0 + pocket[1] / 2];
    difference() {
        lid_shape();
        // notches for the body knuckles
        for (sx = [-1, 1]) for (k = kn_body)
            translate([sx > 0 ? k[0] - kn_gap : -k[1] - kn_gap, hy - 2 * hr, -1])
                cube([k[1] - k[0] + 2 * kn_gap, 2 * hr + hr + kn_gap + 0.2, lid_t + 2]);
        // board pocket, open at the back
        translate([pc[0] - pocket[0] / 2, pc[1] - pocket[1] / 2, -1]) cube([pocket[0], pocket[1], back_t + board_t + 1]);
        // back plate recess (slightly larger)
        translate([pc[0] - pocket[0] / 2 - 0.8, pc[1] - pocket[1] / 2 - 0.8, -1]) cube([pocket[0] + 1.6, pocket[1] + 1.6, back_t + 1]);
        // window over the active area, 45° chamfer outward
        translate([pc[0] + disp_off[0], pc[1] + disp_off[1], back_t + board_t - 0.01]) hull() {
            translate([0, 0, 0.005]) cube([active[0] + 1, active[1] + 1, 0.01], center = true);
            translate([0, 0, front_t + 0.01]) cube([active[0] + 1 + 2 * front_t, active[1] + 1 + 2 * front_t, 0.01], center = true);
        }
        // pin hole (loose)
        translate([-X, hy, hr]) rotate([0, 90, 0]) cylinder(d = pin_hole_lid, h = 2 * X);
    }
}

module lid_back() {
    pocket = [board[0] + 0.6, board[1] + 0.6];
    difference() {
        translate([-(pocket[0] + 1.6 - 0.3) / 2, pocket_y0 - 0.8 + 0.15, 0]) cube([pocket[0] + 1.6 - 0.3, pocket[1] + 1.6 - 0.3, back_t]);
        translate([wire_x[0], pocket_y0 + 0.5, -1]) cube([wire_x[1] - wire_x[0], 3, back_t + 2]);
    }
}

// ---------------------------------------------------------------- views
C_body = [0.22, 0.24, 0.27]; C_lid = [0.30, 0.50, 0.57]; C_lcd = [0.05, 0.08, 0.12];

module lid_assembled() {
    color(C_lid) lid();
    if (!TOLED) color(C_lid) lid_back();
    pocket = [board[0] + 0.6, board[1] + 0.6];
    color(TOLED ? [0.70, 0.88, 0.98, 0.3] : C_lcd) translate([disp_off[0], pocket_y0 + pocket[1] / 2 + disp_off[1], lid_t - front_t - 0.3])
        cube([active[0], active[1], 0.3], center = true);
}

module assembly() {
    color(C_body) body();
    color([0.32, 0.34, 0.37]) translate([0, 0, floor_t + cav_h - 1.0]) cover();
    color([0.85, 0.85, 0.85]) translate([-X / 2 - 0.5, hy, hz]) rotate([0, 90, 0]) cylinder(d = pin_d, h = X + 1);   // pin
    // lid: rotate about the hinge axis; positive angle lifts the far (12 o'clock) end
    translate([0, hy, hz]) rotate([OPEN, 0, 0]) translate([0, -hy, -hr]) lid_assembled();
    // strap stubs
    color([0.12, 0.12, 0.12]) for (sy = [-1, 1]) translate([-strap_w / 2, sy > 0 ? Y / 2 + bar_y - 1.2 : -Y / 2 - bar_y - 30 + 1.2, 1.5])
        cube([strap_w, 30, 1.2]);
}

if (PART == "assembly" && is_undef(NOASM)) assembly();
else if (PART == "body") body();
else if (PART == "cover") translate([0, 0, 1.0 + cover_t]) rotate([180, 0, 0]) cover();   // top face down
else if (PART == "lid") translate([0, 0, lid_t]) rotate([180, 0, 0]) lid();              // display face down
else if (PART == "lid_back") lid_back();
