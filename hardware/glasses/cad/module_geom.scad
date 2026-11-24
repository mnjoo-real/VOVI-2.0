// Shared geometry of the VoVi glasses display module (used by vovi_glasses_module.scad and
// glasses_frame.scad). Needs params.scad (optics.py --write) included first.
// Coordinates: the eye's pupil at the origin, x forward, y toward the nose, z up (right eye).

// ---------------------------------------------------------------- parts you buy (MEASURE)
board = [32.1, 49.0, 3.6];   // display board pocket: width (y), height (z), board + panel thickness (x)
                             // MEASURED 2026-11-24: board 31.1 x 48.0, total 3.1 thick (glass 1.8); glass 30.0 x 37.5,
                             // 5.0 from the top and bottom edges, flush with one long edge (0.55 off centre - ignored);
                             // pin row along the bottom edge, 1.0 from it. Pocket = measured + 1 (+0.5 thickness)
board_back = 8;              // room behind the board for pins / cable
lens_t = 5.5;                // lens slot: holds the lens EDGE (bought lens: 2 mm edge, tape shim);
                             // the 7 mm biconvex centre bulges into the open cavity / exit hole
// mirror / beam splitter must cover the ray bundle: mirror_min / bs_min come from optics.py
// default: the minimum from optics.py rounded up + 2 mm - replace with the size you cut / buy
mirror = [ceil(mirror_min[0]) + 2, ceil(mirror_min[1]) + 2, 2.4];   // FRONT-SURFACE mirror: width (along 45°), height,
                             // gap behind the 45° plane: 1-2 mm glass + foam tape behind it (reflecting face on the plane)
bs = [ceil(bs_min[0]) + 2, ceil(bs_min[1]) + 2, 3.2];               // beam splitter plate: bought acrylic half-mirror 3 mm (slot fits 1-3 mm, glue)
m2 = 2.4;                    // M2 screw clearance

// ---------------------------------------------------------------- design choices
wall = 1.6;                  // 4 perimeters of a 0.4 mm nozzle (min 0.8 mm); lighter on the head
clear = 0.35;                // printing clearance per side (loose)
car_wall = 1.6;              // carriage side / top walls
car_floor = 4.0;             // carriage floor (M2 thread)
lip = 1.2;                   // carriage front lip (holds the board, window for the panel)
slide = 8;                   // OLED focus travel, +-mm (f 75: 1 mm moves the image 1.2 <-> 2.1 m, see optics.py)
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
mount_w = TEMPLE_MOUNT == "ziptie" ? 12 : temple[0] + 2 * wall;    // footprint across the temple (y)
