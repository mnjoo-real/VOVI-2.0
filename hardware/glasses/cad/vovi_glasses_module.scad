// VoVi glasses display module - parametric (OpenSCAD, https://openscad.org)
//
// Folded magnifier, right eye (set EYE = "left" to mirror it):
//   OLED --a--> 45° mirror --b--> lens (f) --c--> 45° beam splitter --s--> eye
// Distances come from params.scad, written by hardware/glasses/optics/optics.py --write.
//
// Coordinates: eye pupil at the origin, x = forward, y = toward the nose, z = up (mm).
// PART selects what is rendered: "assembly" (with ghost optics + light path) or one printable
// part: "housing", "lid", "carriage", "bs_clamp". Export each part as STL (F6, then
// File > Export > STL). Print in matte black PLA/PETG, 0.2 mm layers.
//
// MEASURE before printing (marked MEASURE): OLED board size, mirror / beam splitter / lens
// sizes, and where your glasses temple runs (temple_*).

include <params.scad>

PART = "assembly";      // "assembly" | "housing" | "lid" | "carriage" | "bs_clamp"
EYE = "right";
SHOW_LID = true;        // assembly: false shows the light path inside

// ---------------------------------------------------------------- parts you buy (MEASURE)
board = [46, 46, 5];         // display board pocket: width (y), height (z), board + panel thickness (x).
                             // LOOSE by default: any board up to 45 x 45 x 4.5 fits; fill the gap with foam tape
board_back = 8;              // room behind the board for pins / cable
lens_t = 5.5;                // lens slot width: any edge thickness 3-5 mm, shim with tape
// mirror / beam splitter must cover the ray bundle: mirror_min / bs_min come from optics.py
// default: the minimum from optics.py rounded up + 2 mm - replace with the size you cut / buy
mirror = [ceil(mirror_min[0]) + 2, ceil(mirror_min[1]) + 2, 2.4];   // FRONT-SURFACE mirror: width (along 45°), height,
                             // gap behind the 45° plane: 1-2 mm glass + foam tape behind it (reflecting face on the plane)
bs = [ceil(bs_min[0]) + 2, ceil(bs_min[1]) + 2, 2.2];               // beam splitter plate (30R/70T); slot fits 1-2 mm, glue / tape
m2 = 2.4;                    // M2 screw clearance

// ---------------------------------------------------------------- design choices
wall = 2.0;
clear = 0.35;                // printing clearance per side (loose)
car_wall = 1.6;              // carriage side / top walls
car_floor = 4.0;             // carriage floor (M2 thread)
lip = 1.2;                   // carriage front lip (holds the board, window for the panel)
slide = 15;                  // OLED focus travel, +-mm (focus moves ~1 m per mm, see optics.py)
TEMPLE_MOUNT = "ziptie";     // "ziptie": 2 bridges with a tunnel, any temple (cable ties around it) | "clip": snap clips
temple = [4.5, 7];           // clip mount only: glasses temple cross-section width (y), height (z) - MEASURE
temple_y = undef;            // temple centre y (eye axis = 0); undef = over the housing's inner edge - MEASURE
temple_z = 2;                // gap between the housing top and the temple
$fn = 72;

// ---------------------------------------------------------------- derived geometry
bs_x   = bs_to_eye;                              // beam splitter and mirror share this x
ax_y   = -axis_lat;                              // optical axis along the temple
lens_y = ax_y + path_b;                          // lens centre (its axis along +y)
disp_x = bs_x - path_a;                          // OLED panel surface at nominal focus
in_w   = max(board[0] + 2 * car_wall, lens_d) + 2 * clear;      // cavity width (y)
z_lo   = -board[1] / 2 - car_floor - clear;                      // cavity bottom
z_hi   = max(board[1] / 2 + car_wall, lens_d / 2) + clear;       // cavity top
top_z  = z_hi + wall;
car_l  = board[2] + board_back + lip;            // carriage length (x)
rear_x = disp_x - slide - car_l - wall;          // rear end of the housing
leg2_w = lens_d + 2 * clear;                     // cavity width (x) of the leg toward the eye
leg2_end = lens_y + lens_t / 2 + wall;           // end wall with the exit aperture
clip_x = [rear_x + 6, disp_x + slide + 4];       // temple clip positions
clip_y = is_undef(temple_y) ? ax_y + in_w / 2 + wall - temple[0] / 2 - wall : temple_y;

// half-space beyond the mirror plane (through the mirror centre, along direction (1,1))
module beyond_mirror(offset) {
    translate([bs_x, ax_y, 0]) rotate([0, 0, -45]) translate([offset, -200, -200]) cube([400, 400, 400]);
}

// ---------------------------------------------------------------- housing (open top)
module housing() {
    difference() {
        difference() {
            union() {
                translate([rear_x, ax_y - in_w / 2 - wall, z_lo - wall])
                    cube([bs_x + in_w / 2 + 2 * wall - rear_x, in_w + 2 * wall, top_z - z_lo + wall]);
                translate([bs_x - leg2_w / 2 - wall, ax_y, z_lo - wall])
                    cube([leg2_w + 2 * wall, leg2_end - ax_y, top_z - z_lo + wall]);
                temple_clips();
            }
            beyond_mirror(mirror[2] + wall);             // outer corner = 45° wall behind the mirror
        }
        difference() {                                    // cavity, open at the top
            union() {
                translate([rear_x + wall, ax_y - in_w / 2, z_lo])
                    cube([bs_x + in_w - rear_x, in_w, top_z - z_lo + 1]);
                translate([bs_x - leg2_w / 2, ax_y, z_lo])
                    cube([leg2_w, lens_y - ax_y, top_z - z_lo + 1]);
            }
            beyond_mirror(mirror[2]);                     // mirror glass sits in this gap
        }
        // lens slot (drops in from the top), exit aperture toward the beam splitter
        translate([bs_x - lens_d / 2 - clear, lens_y - lens_t / 2 - clear, 0])
            cube([lens_d + 2 * clear, lens_t + 2 * clear, top_z + 1]);
        translate([bs_x, lens_y - lens_t / 2 - clear, 0]) rotate([-90, 0, 0])
            cylinder(d = lens_d + 2 * clear, h = lens_t + 2 * clear);
        translate([bs_x, lens_y, 0]) rotate([-90, 0, 0]) cylinder(d = lens_d - 3, h = 40);
        // focus slot in the floor (M2 screw into the carriage floor)
        translate([disp_x - car_l / 2 - slide, ax_y - m2 / 2, z_lo - wall - 1]) cube([2 * slide, m2, wall + 2]);
        // cable hole in the rear wall
        translate([rear_x - 1, ax_y - 5, 0]) cube([wall + 2, 10, 8]);
    }
}

// C-clips on the housing top that snap over the glasses temple (it runs along x)
mount_w = TEMPLE_MOUNT == "ziptie" ? 12 : temple[0] + 2 * wall;    // footprint across the temple (y)
module temple_clips() {
    if (TEMPLE_MOUNT == "ziptie")
        for (x = clip_x)                                  // bridge with a tunnel for a 2.5-4 mm cable tie
            translate([x, clip_y - mount_w / 2, top_z - 0.01]) difference() {
                cube([8, mount_w, 4.5]);
                translate([(8 - 4.6) / 2, -1, 1.2]) cube([4.6, mount_w + 2, 2]);
            }
    else for (x = clip_x)
        translate([x, clip_y, top_z - 0.01]) difference() {
            translate([0, -temple[0] / 2 - wall, 0]) cube([8, temple[0] + 2 * wall, temple_z + temple[1] + wall]);
            translate([-1, -temple[0] / 2 - clear, temple_z]) cube([10, temple[0] + 2 * clear, temple[1] + clear]);
            translate([-1, -temple[0] / 2 + 0.8, temple_z + temple[1]]) cube([10, temple[0] - 1.6, wall + 1]);
        }
}

// ---------------------------------------------------------------- lid
module lid() {
    difference() {
        union() {
            translate([rear_x, ax_y - in_w / 2 - wall, top_z])
                cube([bs_x + in_w / 2 + 2 * wall - rear_x, in_w + 2 * wall, wall]);
            translate([bs_x - leg2_w / 2 - wall, ax_y, top_z]) cube([leg2_w + 2 * wall, leg2_end - ax_y, wall]);
        }
        beyond_mirror(mirror[2] + wall);
        for (x = clip_x)                                  // openings for the temple clips
            translate([x - clear, clip_y - mount_w / 2 - clear, top_z - 1])
                cube([8 + 2 * clear, mount_w + 2 * clear, wall + 2]);
    }
    // tab that keeps the lens down in its slot
    translate([bs_x - 4, lens_y - lens_t / 2, lens_d / 2 + clear]) cube([8, lens_t, top_z - lens_d / 2 - clear]);
}

// ---------------------------------------------------------------- OLED carriage (slides in x)
// The panel surface sits at disp_x; the board slides in from the back against the front lip.
module carriage() {
    w = in_w - 2 * clear;
    x0 = disp_x - board[2] - board_back;
    difference() {
        translate([x0, ax_y - w / 2, z_lo + clear]) cube([car_l, w, z_hi - z_lo - 2 * clear]);
        translate([x0 - 1, ax_y - (board[0] + 0.4) / 2, -(board[1] + 0.4) / 2])          // board pocket
            cube([disp_x - x0 + 1, board[0] + 0.4, board[1] + 0.4]);
        translate([disp_x - 0.1, ax_y - (disp_active[0] + 1) / 2, -(disp_active[1] + 1) / 2])   // window
            cube([lip + 1, disp_active[0] + 1, disp_active[1] + 1]);
        translate([x0 + car_l / 2, ax_y, z_lo]) cylinder(d = 1.8, h = car_floor);       // M2x8 self-tapping screw (1.8 mm pilot hole)
    }
}

// ---------------------------------------------------------------- beam splitter clamp
// holds the plate by its outer (temple-side) vertical edge: an arm outside the light bundle,
// so nothing sits above or below the plate in the line of sight
module bs_clamp() {
    e = bs[0] / 2 * cos(45);                      // plate edge offset from its centre (x and y)
    px = bs_x + e; py = -e;                       // outer edge of the plate
    arm_x = max(px + 4, bs_x + lens_d / 2 - 1);   // arm stays outside the bundle
    x1 = bs_x + leg2_w / 2 + wall;                // outer face of the lens leg
    zb = bs[1] / 2 + 2;
    difference() {
        union() {
            translate([arm_x, leg2_end - 4, -zb]) cube([x1 - arm_x, py + 3 - leg2_end + 4, 2 * zb]);   // arm
            translate([px - 2.5, py - 3, -zb]) cube([x1 - px + 2.5, 6, 2 * zb]);                    // edge holder
        }
        translate([bs_x, 0, 0]) rotate([0, 0, -45])                                              // plate slot
            translate([-(bs[0] + 0.5) / 2, -(bs[2] + 2 * clear) / 2, -(bs[1] + 2 * clear) / 2])
                cube([bs[0] + 0.5, bs[2] + 2 * clear, bs[1] + 2 * clear]);
    }
}

// ---------------------------------------------------------------- ghost optics and light path
module optics_ghost() {
    color("cyan", 0.5) translate([bs_x, ax_y, 0]) rotate([0, 0, 45])           // mirror, glass behind
        translate([-mirror[0] / 2, -mirror[2], -mirror[1] / 2]) cube([mirror[0], mirror[2], mirror[1]]);
    color("lightblue", 0.5) translate([bs_x, lens_y - lens_t / 2, 0]) rotate([-90, 0, 0])
        cylinder(d = lens_d, h = lens_t);
    color("white", 0.35) translate([bs_x, 0, 0]) rotate([0, 0, -45])           // beam splitter
        translate([-bs[0] / 2, -bs[2] / 2, -bs[1] / 2]) cube([bs[0], bs[2], bs[1]]);
    color("green", 0.8) translate([disp_x - 0.5, ax_y - disp_active[0] / 2, -disp_active[1] / 2])
        cube([0.5, disp_active[0], disp_active[1]]);
    color("red") {                                                               // chief ray
        hull() { translate([disp_x, ax_y, 0]) sphere(0.6); translate([bs_x, ax_y, 0]) sphere(0.6); }
        hull() { translate([bs_x, ax_y, 0]) sphere(0.6); translate([bs_x, 0, 0]) sphere(0.6); }
        hull() { translate([bs_x, 0, 0]) sphere(0.6); sphere(0.6); }
    }
    color("orange") sphere(4);                                                   // eye (pupil at origin)
}

echo(str("VoVi module: f ", lens_f, " lens dia ", lens_d, " | OLED->mirror ", path_a, ", mirror->lens ", path_b,
         ", lens->splitter ", path_c, " | mirror ", mirror[0], "x", mirror[1], ", splitter ", bs[0], "x", bs[1],
         " | housing inner wall at y = ", ax_y + in_w / 2 + wall, " (face must be outside)"));
if (mirror[0] < mirror_min[0] || mirror[1] < mirror_min[1]) echo("WARNING: mirror smaller than the ray bundle");
if (bs[0] < bs_min[0] || bs[1] < bs_min[1]) echo("WARNING: beam splitter smaller than the ray bundle");
if (-bs[0] / 2 / sqrt(2) < leg2_end + 1) echo("WARNING: beam splitter hits the lens holder - increase path_c");

module eye_side() { if (EYE == "left") mirror([0, 1, 0]) children(); else children(); }

eye_side() {
    if (PART == "assembly") {
        color("dimgray") housing();
        if (SHOW_LID) color("gray", 0.6) lid();
        color("darkslategray") carriage();
        color("dimgray") bs_clamp();
        optics_ghost();
    }
    if (PART == "housing") housing();
    if (PART == "lid") lid();
    if (PART == "carriage") carriage();
    if (PART == "bs_clamp") bs_clamp();
}
