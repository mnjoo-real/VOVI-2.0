// VoVi "near-eye" display versions (2026-11-24): the display hangs from the brow bar straight in front
// of the RIGHT eye - no side optics housing, no mirror / beam splitter. Kept next to the folded-optics
// module (vovi_glasses_module.scad), which stays the main design.
//
// DISPLAY = "toled"  Waveshare-type 1.51" TRANSPARENT OLED, 128 x 64, SSD1309, SPI/I2C (2 bought).
//                    Thin bezel holds the glass by its edges; the flex cable goes UP into a small box on
//                    top of the brow bar with the driver board. You see the world through it.
//           "lcd"    the 1.69" 240 x 280 LCD we have (opaque) in a pocket in front of the eye.
// LENS = true (lcd only): a short magnifier lens (Google-Cardboard type, dia 25, f ~45) at EYE_RELIEF in
//                    front of the eye and the LCD at the lens's focus distance -> the screen floats at 1.5 m
//                    and is sharp (a light-tight tube in between). Longer forward, but readable.
//
// !! FOCUS: a display 20-30 mm from the eye cannot be focused. Young eyes focus no closer than about
//    70-100 mm, adults 250 mm+. Without a lens the picture is a blur: big shapes (an arrow, a dot) may
//    still be recognisable, text and hand shapes will not. Test it before printing (FINAL_DESIGN.md 7).
//
// Mount: one arm on the temple side of the display (keeps the view ncl) up to a snap clip on the
// brow bar; the clip slides along the bar to match the eye (IPD). Electronics: XIAO pod on the right
// temple's outer face (cable ties), display wires along the bar.
//
// Coordinates as glasses_frame.scad: right pupil at y = -ipd/2, x forward, z up (pupils at z = 0).
// PART: "assembly" | "holder" | "driver_box" | "driver_lid"            MEASURE = placeholder until measured

include <params.scad>
include <module_geom.scad>
use <glasses_frame.scad>
use <pods.scad>

PART = "assembly";
DISPLAY = "toled";              // "toled" | "lcd"
LENS = false;                   // lcd only
D = 20;                         // eye-side face of the display, mm in front of the pupil (no lens). Lashes ~10, brow bar back face ~22
Z_OFF = 0;                      // display centre height vs the pupil (+ = up: look under it)
Y_OFF = -3;                     // no-lens versions: shift toward the temple so the bezel clears the nose arm

// ---------------------------------------------------------------- parts (MEASURE)
toled      = [42.0, 27.1, 1.3];     // glass width, height, thickness - MEASURED 2026-11-25
toled_area = [35.7, 18.6];          // active area - MEASURED (2.5 from the left edge, 3.1 from the top, flex cable at the BOTTOM)
// Mounted UPSIDE DOWN (flex cable up, the 3.8 mm opaque strip at the top): the image is turned 180 deg in software.
// In that position the active area sits 0.65 mm toward the temple and 1.15 mm low of the glass centre (seen from the eye),
// and the flex cable (centre 19.6 from the left edge as delivered) 1.4 mm toward the temple.
toled_off  = [-0.65, -1.15];        // active area centre - glass centre: along the lens (y, + = nose side), up (z)
toled_fpc  = 12.6;                  // flex cable width - MEASURED (length 35.5)
toled_fpc_dy = -1.4;                // flex cable centre - glass centre (y)
toled_drv  = [41.1, 22.9, 7.2];     // driver board: length, width, height incl. the connector - MEASURED (holes 20.1 apart, dia 3.5)
lcd_board  = [31.1, 48.0, 3.1];     // 1.69" LCD module board: width, height, thickness - MEASURED 2026-11-24 (glass 30.0 x 37.5 x 1.8, centred top/bottom)
lcd_area   = [27.97, 32.63];        // LCD active area (datasheet)
lens       = [25, 4.0, 45];         // magnifier: diameter, edge thickness (slot), focal length - MEASURE
EYE_RELIEF = 18;                    // lens plane in front of the pupil (clears the lashes)
V = 1500;                           // where the lens version's image floats

ipd = 61;
brow_x = 20;                        // glasses_frame.scad
zT = top_z + 4.5 + 3;               // brow bar height (glasses_frame.scad)
bar = [5, 6];                       // brow bar: depth (x), height (z)
// brow bar centre x at the right eye: the bar runs [brow_x+3, -ipd/2-8] -> [brow_x+7, -ipd/4]
function bar_x_at(y) = let(t = (y - (-ipd / 2 - 8)) / ((-ipd / 4) - (-ipd / 2 - 8))) brow_x + 3 + 4 * t;
eye_y = -ipd / 2;
bx = bar_x_at(eye_y);

w = 1.6; ncl = 0.2; $fn = 48;

// ---------------------------------------------------------------- derived: what sits where (x = distance from the pupil)
d_img = lens[2] * V / (lens[2] + V);                 // lens -> LCD for a virtual image at V
use_lens = DISPLAY == "lcd" && LENS;
pnl_x  = use_lens ? EYE_RELIEF + d_img : D;          // eye-side face of the panel
panel   = DISPLAY == "toled" ? [toled[0], toled[1]] : [lcd_board[0], lcd_board[1]];
area    = DISPLAY == "toled" ? toled_area : lcd_area;
depth   = DISPLAY == "toled" ? toled[2] : lcd_board[2];
fov     = use_lens ? 2 * atan(area[0] / 2 / d_img) : 2 * atan(area[0] / 2 / D);
echo(str("near-eye ", DISPLAY, use_lens ? " + lens" : "", ": panel at ", round(pnl_x), " mm from the eye, ",
         "covers ", round(fov), " deg wide",
         use_lens ? str(", image at ", V / 1000, " m (sharp), ", round(240 / fov * 10) / 10, " px/deg")
                  : str(" - TOO CLOSE TO FOCUS (eyes focus from ~70-100 mm young, 250 mm adult): blurred")));
if (use_lens && 2 * EYE_RELIEF * tan(fov / 2) + 6 > lens[0]) echo("WARNING: lens too small for this field of view (edges cut)");
if (!use_lens && pnl_x < 14) echo("WARNING: display closer than ~14 mm will touch the lashes");

cz = Z_OFF;
cy = use_lens ? eye_y : eye_y + Y_OFF;                 // panel centre across (lens version: on the eye axis)
bez = 2.5;                                            // bezel border around the panel
hold_w = panel[0] + 2 * bez; hold_h = panel[1] + 2 * bez;

// ---------------------------------------------------------------- holder (bezel / pocket / lens tube) + arm + bar clip
// bezel: eye-side lip 0.8, panel groove (depth + 0.4), back lip 0.8; window = active area + 1 mm
module bezel() {
    t = 0.8 + depth + 0.4 + 0.8;
    difference() {
        translate([pnl_x - 0.8, cy - hold_w / 2, cz - hold_h / 2]) cube([t, hold_w, hold_h]);
        aoff = DISPLAY == "toled" ? toled_off : [0, 0];
        translate([pnl_x - 2, cy + aoff[0] - area[0] / 2 - 0.5, cz + aoff[1] - area[1] / 2 - 0.5]) cube([t + 4, area[0] + 1, area[1] + 1]);   // window
        translate([pnl_x, cy - panel[0] / 2 - ncl, cz - panel[1] / 2 - ncl])                                      // groove, open at the top
            cube([depth + 0.4, panel[0] + 2 * ncl, panel[1] + 2 * ncl + bez + 1]);
        if (DISPLAY == "lcd")                                                                                              // LCD: wires / pins out of the back
            translate([pnl_x + 0.5, cy - panel[0] / 2 + 3, cz - panel[1] / 2 + 3]) cube([t, panel[0] - 6, panel[1] - 6]);
    }
}
// lens version: lens ring at EYE_RELIEF, light-tight tube to the LCD pocket
module lens_tube() {
    tin = [lcd_area[0] + 4, lcd_area[1] + 4];
    lx = EYE_RELIEF - lens[1] / 2;
    difference() {
        union() {
            hull() {
                translate([lx - w, cy, cz]) rotate([0, 90, 0]) cylinder(d = lens[0] + 2 * w + 0.4, h = lens[1] + 2 * w);
                translate([pnl_x - 1, cy - tin[0] / 2 - w, cz - tin[1] / 2 - w]) cube([1, tin[0] + 2 * w, tin[1] + 2 * w]);
            }
        }
        hull() {                                                                                      // light path inside
            translate([lx + lens[1], cy, cz]) rotate([0, 90, 0]) cylinder(d = lens[0] - 3, h = 0.1);
            translate([pnl_x - 1.1, cy - tin[0] / 2, cz - tin[1] / 2]) cube([1.3, tin[0], tin[1]]);
        }
        translate([lx, cy, cz]) rotate([0, 90, 0]) cylinder(d = lens[0] + 0.4, h = lens[1] + 0.2);     // lens slot (glue / tape)
        translate([lx - w - 1, cy, cz]) rotate([0, 90, 0]) cylinder(d = lens[0] - 3, h = w + 2);        // eye hole
        translate([lx, cy - lens[0] / 2 - 2, cz + lens[0] / 2 - 1]) cube([lens[1] + 0.2, lens[0] + 4, 10]);  // lens drops in from the top
    }
}
// the arm runs up from the bezel's temple-side top corner to the bar clip
arm = [2.4, 6];                                        // thickness (x), width (y)
arm_y = cy - hold_w / 2 + arm[1] / 2;               // temple side
clip_in = [bar[0] + 1.8, bar[1] + 0.3];                // bar clip opening (x has room: the bar runs at a slight angle)
clip_w = 10;                                           // along the bar
bxa = bar_x_at(arm_y);                                 // bar centre x where the clip sits
module bar_clip() {                                    // U around the bar, open toward the eye, snap lips
    x0 = bxa - clip_in[0] / 2; z0 = zT - clip_in[1] / 2;
    difference() {
        translate([x0, arm_y - clip_w / 2, z0 - w]) cube([clip_in[0] + w, clip_w, clip_in[1] + 2 * w]);
        translate([x0 - 1, arm_y - clip_w / 2 - 1, z0]) cube([clip_in[0] + 1, clip_w + 2, clip_in[1]]);
    }
    for (z = [z0, z0 + clip_in[1] - 0.6]) translate([x0, arm_y - clip_w / 2, z]) cube([0.8, clip_w, 0.6]);   // lips
}
module arm_() {
    ax = use_lens ? pnl_x - 6 : pnl_x + 0.4;          // lens version: arm from the tube's top
    top = cz + hold_h / 2;
    zb = zT - clip_in[1] / 2 - w;
    hull() {
        translate([ax, arm_y - arm[1] / 2, top - 4]) cube([arm[0], arm[1], 4]);
        translate([ax, arm_y - arm[1] / 2, top + 4]) cube([arm[0], arm[1], 1]);
    }
    hull() {
        translate([ax, arm_y - arm[1] / 2, top + 4]) cube([arm[0], arm[1], 1]);
        translate([bxa + clip_in[0] / 2 - arm[0] + w, arm_y - arm[1] / 2, zb]) cube([arm[0], arm[1], 1]);
    }
}
module holder() {
    if (use_lens) { lens_tube(); bezel(); } else bezel();
    arm_();
    bar_clip();
}

// ---------------------------------------------------------------- TOLED driver box on top of the brow bar
dbin = [toled_drv[0] + 1, toled_drv[1] + 1, toled_drv[2] + 1];
db_x0 = bx - 6;                                        // box spans from just behind the bar forward
module driver_box() {
    o = [dbin[1] + 2 * w, dbin[0] + 2 * w, dbin[2] + w];        // x (depth), y (along the bar), z
    difference() {
        translate([db_x0, eye_y - o[1] / 2, zT + bar[1] / 2 - 2]) cube(o);
        translate([db_x0 + w, eye_y - dbin[0] / 2, zT + bar[1] / 2 - 2 + w]) cube([dbin[1], dbin[0], dbin[2] + 1]);
        translate([bx - bar[0] / 2 - 0.3, eye_y - o[1] / 2 - 1, zT - bar[1] / 2]) cube([bar[0] + 0.6, o[1] + 2, bar[1] / 2 + 2 + 0.01]);  // sits on the bar
        translate([bx + bar[0] / 2 + 1, eye_y + toled_fpc_dy - toled_fpc / 2 - 1, zT]) cube([2.5, toled_fpc + 2, 10]);   // flex cable in (front of the bar)
        translate([db_x0 - 1, eye_y + o[1] / 2 - 9, zT + bar[1] / 2 - 2 + w + 1]) cube([w + 2, 6, 3]);           // wires to the XIAO (toward the right temple: -y side below)
        for (y = [eye_y - o[1] * 0.3, eye_y + o[1] * 0.3])                                                          // cable-tie tunnels across the bar
            translate([db_x0 - 1, y - 2.3, zT + bar[1] / 2 - 2 + 0.6]) cube([o[0] + 2, 4.6, 1.6]);
    }
}
module driver_lid() { o = [dbin[1] + 2 * w, dbin[0] + 2 * w]; cube([o[0], o[1], 1.2]); translate([w + ncl, w + ncl, 1.19]) difference() { cube([dbin[1] - 2 * ncl, dbin[0] - 2 * ncl, 1.5]); translate([1.2, 1.2, -1]) cube([dbin[1] - 2 * ncl - 2.4, dbin[0] - 2 * ncl - 2.4, 4]); } }

// ---------------------------------------------------------------- preview content
module panel_ghost() {
    if (DISPLAY == "toled") color([0.75, 0.9, 1.0, 0.35]) translate([pnl_x, cy - toled[0] / 2, cz - toled[1] / 2]) cube([toled[2], toled[0], toled[1]]);
    else {
        color([0.1, 0.35, 0.2]) translate([pnl_x + 1.5, cy - lcd_board[0] / 2, cz - lcd_board[1] / 2]) cube([lcd_board[2] - 1.5, lcd_board[0], lcd_board[1]]);
        color([0.05, 0.05, 0.08]) translate([pnl_x, cy - lcd_area[0] / 2 - 1, cz - lcd_area[1] / 2 - 1]) cube([1.5, lcd_area[0] + 2, lcd_area[1] + 2]);
    }
    if (use_lens) color([0.6, 0.8, 1.0, 0.5]) translate([EYE_RELIEF - lens[1] / 2, cy, cz]) rotate([0, 90, 0]) cylinder(d = lens[0], h = lens[1]);
}
yT = -ipd / 2 + clip_y; T_t = 5; T_in = 1.5;
module xiao_pod_on_temple() {                          // XIAO + battery + switch pod (pods.scad), tied to the right temple's outer face
    translate([-44, yT - (T_t - T_in), zT + 2 - 14]) mirror([0, 1, 0]) elec_pod();
}

if (PART == "assembly") {
    color([0.20, 0.22, 0.25]) { front(); for (s = [-1, 1]) nose_arm(s); temple(); temple_left(); }
    color([0.85, 0.45, 0.12]) holder();
    panel_ghost();
    if (DISPLAY == "toled") color([0.85, 0.45, 0.12]) driver_box();
    color([0.85, 0.45, 0.12]) xiao_pod_on_temple();
    color([0.2, 0.2, 0.2]) for (s = [-1, 1]) translate([0, s * ipd / 2, 0]) sphere(d = 9);   // pupils
}
if (PART == "holder") holder();
if (PART == "driver_box") driver_box();
if (PART == "driver_lid") driver_lid();
