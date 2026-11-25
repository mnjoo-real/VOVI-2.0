// VoVi on 3M 1611 (Visitor) safety glasses instead of the printed frame - full assembly preview.
//   VARIANT = "deaf"    right display module + XIAO pod, 4 mics, 2 vibration motors
//   VARIANT = "hearing" right display module + Super Mini pod, ESP32-CAM pod on the left
//   DISPLAY = "optical" the folded-optics module beside the right eye (main design)
//   DISPLAY = "toled"   the 1.51" TRANSPARENT OLED right in front of the right eye, on the OUTSIDE of the
//                       safety-glasses lens: a thin bezel against the lens, hooked over the brow guard, with the
//                       driver board in a box on top of the brow guard (one printed part + a lid). No side optics.
//                       !! ~20 mm from the eye it cannot be focused (blurred): big cues (arrows) yes, text hardly.
//                       PART = "toled_mount" | "toled_lid" for printing.
//   DISPLAY = "lcd"      the 1.69" LCD we have (opaque) in a pocket on the outside of the lens in front of the right
//                       eye, hooked over the brow guard the same way. Same focus problem (blurred). PART = "lcd_mount"
//   DISPLAY = "lcd_lens" + a short magnifier (dia 25, f ~45, Google-Cardboard type) right against the outside of the
//                       lens and a light-tight tube to the LCD: the screen floats at 1.5 m, SHARP. Sticks out ~7 cm and
//                       covers the right eye. PART = "lcd_lens_mount"
//   DISPLAY = "lcd_rail" TEST RIG: a rail hooked over the brow guard runs straight ahead of the right eye; the LCD
//                       pocket SLIDES along it (LCD_D = panel distance from the eye) and locks with an M2 screw;
//                       ticks every 10 mm = that distance. MAG = true adds a sliding magnifier carriage (focus tests).
//                       PART = "rail_mount" | "rail_lcd" | "rail_mag"
//   DISPLAY = "lcd_side_rail" 11/28 DEMO: no exact fit needed - a plate on the RIGHT SIDE SHIELD held by 2 cable ties
//                       (each goes over the shield's top edge, down between shield and head, under its bottom edge);
//                       a rail runs forward from it beside the eye (ticks = distance from the eye), the LCD carriage
//                       slides on it and an arm holds the LCD in front of the right eye. PART = "srail" | "srail_lcd"
//   DISPLAY = "lcd_side_arm" the same tied plate with a SOCKET instead of the rail, and swappable fixed-length arms with the
//                       LCD pocket on the end: the LCD sits ARM_D = 30 / 50 / 70 / 90 / 120 mm from the eye (one arm each).
//                       PART = "sbase" | "sarm" (with ARM_D)
//   DISPLAY = "lcd_side_fixed" ONE PIECE (most rigid, no joint): tied side-shield plate + bar + LCD case for ARM_D.
//                       PART = "sfixed" (with ARM_D = 30 / 50 / 70 / 90 / 120)
//   DISPLAY = "toled_side_fixed" the same one piece with the TRANSPARENT OLED (glass upside down, driver tray on top).
//                       PART = "tfixed" (with ARM_D). 11/28: hearing glasses.
//
// The safety-glasses shape below is MEASURED (2026-11-25, drawings/measure_3m.png); still estimated: lens front vs
//    the pupil (g_front), side piece top height (g_side_top), top lip depth, ear hook, and which way the louvers stand.
// Known clash to check: the display module's inner wall (y = -71.4) touches the side shield (~ -71..-73).
//
//   openscad -o out.png -D 'VARIANT="hearing"' glasses_3m.scad
// Coordinates: pupils at y = +-ipd/2 (right eye -), x forward, z up, pupils at z = 0.

include <params.scad>
include <module_geom.scad>
use <glasses_assembled.scad>
use <cam_esp32.scad>
use <pods.scad>

VARIANT = "deaf";
DISPLAY = "optical";
CAM = true;                     // hearing: show the ESP32-CAM pod (the 11/28 demo may run without it)
PART = "assembly";
HEAD = true;
ipd = 61;

// ---------------------------------------------------------------- 3M 1611 - MEASURED 2026-11-25 (drawings/measure_3m.png)
// Hinge-to-hinge 143.9 (I), hinge line -> lens front 30.0 (J) -> lens arc R 101.3, wraps 45.25 deg each side.
// Lens 58.2 tall incl. the top lip (L), lip top -> pupil 25.1 (M), nose centre -> pupil 30.9 (N: ipd ~ 62).
// Side piece = side shield + temple in ONE part, hinged at the lens corner: 45.1 tall at the front (A), tapers over
// 79.3 (B) to the 10.6 temple (C, 2.5 thick), 12.1 more to the ear bend (D). It flares out: 155.6 inside at the
// back of the wide part (K) vs 143.9 at the hinges -> ~6 deg. Trapezoid vent: 6.9 behind the lens edge (E), 27.0 long
// (F), 24.1 tall at the front / 14.4 at the back (G), top 9.2 below the shield top (H); 7.7 thick there (louvers).
g_R      = 101.3;       // lens curvature radius in top view (wraparound)
g_front  = 22;          // lens front at the nose bridge, mm in front of the pupils (ESTIMATE: not measured)
g_ang    = 45.25;       // lens wraps this far round each side (deg)
g_lens_z = [-33.1, 24.1];   // lens bottom / top below the lip (pupils = 0): lip top = +25.1
g_t      = 2;           // lens thickness
g_brow   = 9;           // top lip depth (back from the lens top) - ESTIMATE
g_side   = [79.3, 45.1, 10.6, 2.5];   // side piece: wide part length, front height, temple height, thickness
g_side_top = 21;        // side piece top edge z (ESTIMATE: the hinge sits just under the lip)
g_vent   = [6.9, 27.0, 24.1, 14.4, 9.2, 7.7];   // vent: from the lens edge, length, front / back height, below the top, depth
g_flare  = atan((155.6 / 2 + 2.5 - 143.9 / 2) / 79.3);   // side pieces open outwards going back (deg)
g_temple = [g_side[3], g_side[2], g_side_top - g_side[2] / 2];   // temple thickness, height, centre z
g_hook   = [18, 26];        // ear hook: back, down (ESTIMATE)
gc = [g_front - g_R, 0];                                  // lens circle centre (top view)
g_edge = [gc[0] + g_R * cos(g_ang), g_R * sin(g_ang)];    // lens side edge = hinge (x, |y|)
g_rear = g_edge[0] - g_side[0];                           // back of the wide part (x)
g_earx = g_rear - 12.1;                                   // ear bend (x)
function ysh(x) = g_edge[1] + (g_edge[0] - x) * tan(g_flare);   // side piece outer face |y| at x
function zbot(x) = (g_side_top - g_side[1]) + (g_edge[0] - x) / g_side[0] * (g_side[1] - g_side[2]);   // its bottom edge
vent_x = [g_edge[0] - g_vent[0] - g_vent[1], g_edge[0] - g_vent[0]];   // vent x from, to
vent_bulge = g_vent[5] - g_side[3];                       // louvers stand out this far (ASSUMED outwards - check)

module lens_band(r_out, r_in, z0, z1) {
    translate([gc[0], 0, z0]) linear_extrude(z1 - z0) intersection() {
        difference() { circle(r_out, $fn = 180); circle(r_in, $fn = 180); }
        polygon([[0, 0], [2 * g_R * cos(g_ang), -2 * g_R * sin(g_ang)], [2 * g_R, 0], [2 * g_R * cos(g_ang), 2 * g_R * sin(g_ang)]]);
    }
}
module safety_glasses() {
    difference() {
        union() {
            lens_band(g_R, g_R - g_t, g_lens_z[0], g_lens_z[1]);                      // lens
            lens_band(g_R, g_R - g_brow, g_lens_z[1] - 2, g_lens_z[1] + 1);           // brow guard
        }
        translate([g_front + 5, 0, g_lens_z[0] - 2]) scale([1, 0.55, 1]) rotate([0, 90, 0]) cylinder(r = 22, h = 60, center = true);   // nose
    }
    for (s = [-1, 1]) mirror([0, s < 0 ? 1 : 0, 0]) {                 // side pieces (built for the left, mirrored)
        // wide part: flared plate, top edge straight, bottom edge rising to the temple; trapezoid vent with louvers
        difference() {
            hull() for (x = [g_edge[0], g_rear]) translate([x, ysh(x) - g_side[3], zbot(x)]) cube([0.1, g_side[3], g_side_top - zbot(x)]);
            hull() for (i = [0, 1]) let(x = vent_x[1 - i], h = g_vent[2 + i])
                translate([x, ysh(x) - 5, g_side_top - g_vent[4] - h]) cube([0.1, 10, h]);
        }
        intersection() {                                                 // louvers, standing out
            hull() for (i = [0, 1]) let(x = vent_x[1 - i], h = g_vent[2 + i])
                translate([x, ysh(x) - g_side[3], g_side_top - g_vent[4] - h]) cube([0.1, g_vent[5], h]);
            for (k = [0 : 5]) translate([vent_x[0] + 2 + k * 4.6, 0, -40]) cube([1.2, 200, 80]);
        }
        // temple + ear hook
        hull() {
            translate([g_rear, ysh(g_rear) - g_side[3], g_side_top - g_side[2]]) cube([0.1, g_side[3], g_side[2]]);
            translate([g_earx, ysh(g_earx) - g_side[3], g_side_top - g_side[2]]) cube([0.1, g_side[3], g_side[2]]);
        }
        hull() {
            translate([g_earx, ysh(g_earx) - g_side[3], g_side_top - g_side[2]]) cube([0.1, g_side[3], g_side[2]]);
            translate([g_earx - g_hook[0], ysh(g_earx) - g_side[3] / 2, g_temple[2] - g_hook[1]]) rotate([90, 0, 0]) cylinder(d = 6, h = g_side[3], center = true);
        }
    }
}

// ---------------------------------------------------------------- transparent OLED mount (DISPLAY = "toled")
// Built in a local frame at the lens's outer surface in front of the right pupil: x = out of the lens
// (forward, normal to it), y = along the lens (left), z = up. The lens is curved, so the frame is turned to be
// tangent to it there. Sizes MEASURE: the glass, the driver board, the brow guard (estimate above).
toled      = [42.0, 27.1, 1.3];     // glass width, height, thickness - MEASURED 2026-11-25
toled_area = [35.7, 18.6];          // active area - MEASURED (2.5 from the left edge, 3.1 from the top, flex cable at the BOTTOM)
// Mounted UPSIDE DOWN (flex cable up, the 3.8 mm opaque strip at the top): the image is turned 180 deg in software.
// In that position the active area sits 0.65 mm toward the temple and 1.15 mm low of the glass centre (seen from the eye),
// and the flex cable (centre 19.6 from the left edge as delivered) 1.4 mm toward the temple.
toled_off  = [-0.65, -1.15];        // active area centre - glass centre: along the lens (y, + = nose side), up (z)
toled_fpc  = 12.6;                  // flex cable width - MEASURED (length 35.5)
toled_fpc_dy = -1.4;                // flex cable centre - glass centre (y)
toled_drv  = [41.1, 22.9, 7.2];     // driver board: length, width, height incl. the connector - MEASURED (holes 20.1 apart, dia 3.5)
TOLED_Z    = 0;                     // glass centre height vs the pupil (+ = up, look under it)
w3 = 1.6; cl3 = 0.2; bez3 = 2.5; gap3 = 0.5;
eye3 = -ipd / 2;
ang3 = asin(eye3 / g_R);                                          // lens tangent angle at the right pupil
p3 = [gc[0] + g_R * cos(ang3), g_R * sin(ang3)];                  // lens outer surface point in front of the pupil
bz_t = 0.8 + toled[2] + 0.4 + 0.8;                                // bezel thickness
hw3 = toled[0] + 2 * bez3; hh3 = toled[1] + 2 * bez3;
gtop = g_lens_z[1] + 1;                                           // brow guard top (z)
hook_w = 12;
db_in = [toled_drv[0] + 1, toled_drv[1] + 1, toled_drv[2] + 1];   // driver box inside: along y, along x, z
module toled_mount_local() {
    x0 = gap3;                                                    // bezel back face, just off the lens
    difference() {
        union() {
            translate([x0, -hw3 / 2, TOLED_Z - hh3 / 2]) cube([bz_t, hw3, hh3]);                          // bezel
            // hook (temple side): up the front of the lens, over the brow guard, down behind it
            hy = -hw3 / 2;
            translate([x0, hy, TOLED_Z + hh3 / 2 - 1]) cube([bz_t, hook_w, gtop - (TOLED_Z + hh3 / 2) + 1 + w3]);
            translate([-g_brow - cl3 - w3, hy, gtop + cl3]) cube([g_brow + cl3 + w3 + x0 + bz_t, hook_w, w3]);
            translate([-g_brow - cl3 - w3, hy, gtop - 4]) cube([w3, hook_w, 4 + cl3 + w3]);
            // driver box on top of the brow guard (its floor = the hook's top plate, widened)
            translate([-g_brow - cl3 - w3, -db_in[0] / 2 - w3, gtop + cl3])
                cube([db_in[1] + 2 * w3, db_in[0] + 2 * w3, db_in[2] + w3]);
        }
        translate([x0 - 1, toled_off[0] - toled_area[0] / 2 - 0.5, TOLED_Z + toled_off[1] - toled_area[1] / 2 - 0.5]) cube([bz_t + 2, toled_area[0] + 1, toled_area[1] + 1]);  // window
        translate([x0 + 0.8, -toled[0] / 2 - cl3, TOLED_Z - toled[1] / 2 - cl3])                       // glass groove, open at the top
            cube([toled[2] + 0.4, toled[0] + 2 * cl3, toled[1] + 2 * cl3 + bez3 + 1]);
        translate([-g_brow - cl3, -db_in[0] / 2, gtop + cl3 + w3]) cube([db_in[1], db_in[0], db_in[2] + 1]);   // box cavity
        translate([x0 + 0.8, toled_fpc_dy - toled_fpc / 2 - 1, TOLED_Z + toled[1] / 2]) cube([2.5, toled_fpc + 2, gtop + 10]); // flex cable up into the box
        translate([-g_brow - cl3 - w3 - 1, db_in[0] / 2 - 8, gtop + cl3 + w3 + 1]) cube([w3 + 2, 6, 3]);        // wires to the XIAO / Super Mini pod
    }
}
module toled_lid() { cube([db_in[1] + 2 * w3, db_in[0] + 2 * w3, 1.2]); translate([w3 + cl3, w3 + cl3, 1.19]) difference() { cube([db_in[1] - 2 * cl3, db_in[0] - 2 * cl3, 1.5]); translate([1.2, 1.2, -1]) cube([db_in[1] - 2 * cl3 - 2.4, db_in[0] - 2 * cl3 - 2.4, 4]); } }
module at_lens() { translate([p3[0], p3[1], 0]) rotate([0, 0, ang3]) children(); }
module toled_glass_local() { color([0.75, 0.9, 1.0, 0.45]) translate([gap3 + 0.8, -toled[0] / 2, TOLED_Z - toled[1] / 2]) cube([toled[2], toled[0], toled[1]]); }
fov3 = 2 * atan(toled_area[0] / 2 / (p3[0] + gap3 + 0.8));
if (DISPLAY == "toled") echo(str("transparent OLED: glass ", round(p3[0] + gap3 + 0.8), " mm in front of the pupil, ",
                                 round(fov3), " deg wide - too close to focus (blurred): fine for big cues, not text"));

// ---------------------------------------------------------------- 1.69" LCD mount (DISPLAY = "lcd" | "lcd_lens"), same local frame
lcd_b   = [31.1, 48.0, 3.1];     // LCD module board: width, height, thickness (MEASURED 2026-11-24)
lcd_a   = [27.97, 32.63];        // active area (datasheet; the glass is centred top/bottom on the board)
mag     = [25, 4.0, 45];         // magnifier: diameter, edge thickness, focal length - MEASURE when bought
V3      = 1500;                  // image distance for the lens version
LCD_Z   = 0;
d_img3  = mag[2] * V3 / (mag[2] + V3);
er3     = p3[0] + gap3 + mag[1] / 2;                     // magnifier centre, mm in front of the pupil
module hook_local(x_front, z_from) {                    // temple-side hook over the brow guard
    hy = -hook_w;                                       // centred-ish on the temple side of the eye axis
    translate([x_front - 3, hy, z_from - 1]) cube([3, hook_w, gtop - z_from + 1 + cl3 + w3]);
    translate([-g_brow - cl3 - w3, hy, gtop + cl3]) cube([g_brow + cl3 + w3 + x_front, hook_w, w3]);
    translate([-g_brow - cl3 - w3, hy, gtop - 4]) cube([w3, hook_w, 4 + cl3 + w3]);
}
module lcd_pocket_local(x0) {                           // board pocket, panel facing -x (the eye); wires out of the bottom
    pk = [lcd_b[2] + 0.5, lcd_b[0] + 2 * cl3, lcd_b[1] + 2 * cl3];
    difference() {
        translate([x0, -pk[1] / 2 - w3, LCD_Z - pk[2] / 2 - w3]) cube([pk[0] + 0.8 + w3, pk[1] + 2 * w3, pk[2] + 2 * w3]);
        translate([x0 + 0.8, -pk[1] / 2, LCD_Z - pk[2] / 2]) cube([pk[0], pk[1], pk[2] + w3 + 1]);          // pocket, open at the top
        translate([x0 - 1, -lcd_a[0] / 2 - 0.5, LCD_Z - lcd_a[1] / 2 - 0.5]) cube([3, lcd_a[0] + 1, lcd_a[1] + 1]);   // window
        translate([x0 + 0.8, -pk[1] / 2 + 3, LCD_Z - pk[2] / 2 - w3 - 1]) cube([pk[0], pk[1] - 6, w3 + 2]);  // pins / wires out of the bottom
    }
}
module lcd_mount_local() {                              // no lens: pocket against the lens
    lcd_pocket_local(gap3);
    hook_local(gap3 + 3, LCD_Z + lcd_b[1] / 2);
}
module lcd_lens_mount_local() {                         // magnifier ring against the lens, tube, LCD pocket at the focus
    tin = [lcd_a[0] + 4, lcd_a[1] + 4];
    xr = gap3;                                          // ring back face
    xl = xr + mag[1] / 2 + d_img3;                      // LCD panel (eye-side face)
    difference() {
        hull() {
            translate([xr, 0, LCD_Z]) rotate([0, 90, 0]) cylinder(d = mag[0] + 2 * w3 + 0.4, h = mag[1] + 2 * w3, $fn = 64);
            translate([xl - 1, -tin[0] / 2 - w3, LCD_Z - tin[1] / 2 - w3]) cube([1, tin[0] + 2 * w3, tin[1] + 2 * w3]);
        }
        hull() {
            translate([xr + mag[1] + w3, 0, LCD_Z]) rotate([0, 90, 0]) cylinder(d = mag[0] - 3, h = 0.1, $fn = 64);
            translate([xl - 1.1, -tin[0] / 2, LCD_Z - tin[1] / 2]) cube([1.3, tin[0], tin[1]]);
        }
        translate([xr + w3, 0, LCD_Z]) rotate([0, 90, 0]) cylinder(d = mag[0] + 0.4, h = mag[1] + 0.2, $fn = 64);   // lens slot
        translate([xr - 1, 0, LCD_Z]) rotate([0, 90, 0]) cylinder(d = mag[0] - 3, h = w3 + 2, $fn = 64);            // eye hole
        translate([xr + w3, -mag[0] / 2 - 2, LCD_Z + mag[0] / 2 - 1]) cube([mag[1] + 0.2, mag[0] + 4, 12]);         // lens drops in from the top
    }
    lcd_pocket_local(xl - 0.8);
    hook_local(xr + mag[1] + 2 * w3, LCD_Z + mag[0] / 2 + w3);
}
module lcd_ghost_local(x0) {
    color([0.1, 0.35, 0.2]) translate([x0 + 0.8 + 1.8, -lcd_b[0] / 2, LCD_Z - lcd_b[1] / 2]) cube([lcd_b[2] - 1.8, lcd_b[0], lcd_b[1]]);
    color([0.05, 0.05, 0.08]) translate([x0 + 0.8, -15, LCD_Z - 18.75]) cube([1.8, 30, 37.5]);
}
if (DISPLAY == "lcd") echo(str("LCD: panel ", round(p3[0] + gap3 + 0.8), " mm in front of the pupil - too close to focus (blurred)"));
if (DISPLAY == "lcd_lens") echo(str("LCD + lens: magnifier ", round(er3), " mm from the pupil, LCD ", round(er3 + d_img3),
    " mm, image at ", V3 / 1000, " m (sharp), ", round(2 * atan(lcd_a[0] / 2 / d_img3)), " deg wide",
    (2 * er3 * tan(atan(lcd_a[0] / 2 / d_img3)) + 6 > mag[0]) ? " - WARNING: magnifier too small, edges cut" : ""));

// ---------------------------------------------------------------- distance test rig (DISPLAY = "lcd_rail")
RAIL_L = 130;                    // rail length ahead of the lens (130: panel up to ~13 cm from the eye; 250 for adults - floppier)
LCD_D  = 120;                    // preview: panel distance from the eye (11/28 demo: 120, focused by the wearer)
MAG    = false;                  // preview: also the magnifier carriage
MAG_D  = 30;                     // preview: magnifier centre distance from the eye (closest the carriage gets: ~29)
rail   = [8, 4];                 // rail width (y), thickness (z)
sl_l   = 12;                     // carriage sleeve length (x)
pk_h   = lcd_b[1] + 2 * cl3 + 2 * w3;                             // LCD pocket outer height
rail_z0 = LCD_Z + pk_h / 2 + w3 + 0.2;                            // rail bottom: room for the sleeve's bottom wall above the pocket
x_of = function(d) d - p3[0];                                     // panel distance from the eye -> local x (the lens surface = 0)
module rail_mount_local() {
    difference() {
        union() {
            translate([-g_brow - cl3 - w3, -rail[0] / 2 - 2, gtop + cl3]) cube([g_brow + cl3 + w3 + 6, rail[0] + 4, w3]);   // plate over the brow guard
            translate([-g_brow - cl3 - w3, -rail[0] / 2 - 2, gtop - 4]) cube([w3, rail[0] + 4, 4 + cl3 + w3]);            // leg behind it
            translate([gap3, -rail[0] / 2 - 2, gtop - 6]) cube([w3, rail[0] + 4, 6 + cl3 + w3]);                       // lip in front of the lens
            translate([-g_brow - cl3 - w3, -rail[0] / 2, gtop + cl3]) cube([g_brow + cl3 + w3 + 6, rail[0], rail_z0 - gtop - cl3 + 0.01]);   // riser
            translate([-g_brow - cl3 - w3, -rail[0] / 2, rail_z0]) cube([g_brow + cl3 + w3 + RAIL_L, rail[0], rail[1]]);                   // rail
        }
        for (d = [20 : 10 : RAIL_L + p3[0]])                                                                 // ticks = panel distance
            translate([x_of(d) - 0.3, -rail[0] / 2 - 0.01, rail_z0 + (d % 50 == 0 ? 0.6 : 1.6)]) cube([0.6, 0.5, rail[1]]);
    }
}
module sleeve_local() {                                           // slides on the rail, M2 screw from the top locks it
    difference() {
        union() {
            translate([0, -rail[0] / 2 - 0.2 - w3, rail_z0 - 0.2 - w3]) cube([sl_l, rail[0] + 0.4 + 2 * w3, rail[1] + 0.4 + 2 * w3]);
            translate([sl_l / 2 - 3, -3, rail_z0 + rail[1] + 0.2 + w3 - 0.01]) cube([6, 6, 2.4]);           // screw boss
        }
        translate([-1, -rail[0] / 2 - 0.2, rail_z0 - 0.2]) cube([sl_l + 2, rail[0] + 0.4, rail[1] + 0.4]);
        translate([sl_l / 2, 0, rail_z0]) cylinder(d = 1.8, h = 20, $fn = 16);                               // M2 self-tapping
    }
}
module rail_lcd_local() {                                         // back edge of the carriage = the panel's eye-side face
    sleeve_local();
    lcd_pocket_local(0);
    translate([0, -rail[0] / 2 - 0.2 - w3, LCD_Z + pk_h / 2 - 0.01]) cube([6, rail[0] + 0.4 + 2 * w3, rail_z0 - 0.2 - w3 - LCD_Z - pk_h / 2 + 0.02]);
}
module rail_mag_local() {                                         // magnifier ring centred under the sleeve
    sleeve_local();
    ro = mag[0] + 0.4 + 2 * w3;
    difference() {
        union() {
            translate([sl_l / 2 - (mag[1] + 2 * w3) / 2, 0, LCD_Z]) rotate([0, 90, 0]) cylinder(d = ro, h = mag[1] + 2 * w3, $fn = 64);
            translate([sl_l / 2 - (mag[1] + 2 * w3) / 2, -3, LCD_Z + ro / 2 - 1]) cube([mag[1] + 2 * w3, 6, rail_z0 - LCD_Z - ro / 2 + 1]);
        }
        translate([sl_l / 2 - (mag[1] + 0.2) / 2, 0, LCD_Z]) rotate([0, 90, 0]) cylinder(d = mag[0] + 0.4, h = mag[1] + 0.2, $fn = 64);
        translate([sl_l / 2 - 5, 0, LCD_Z]) rotate([0, 90, 0]) cylinder(d = mag[0] - 3, h = 10, $fn = 64);
        translate([sl_l / 2 - (mag[1] + 0.2) / 2, -mag[0] / 2 - 2, LCD_Z]) cube([mag[1] + 0.2, mag[0] + 4, 0.01 + mag[0]]);   // lens drops in from the top
    }
}
if (DISPLAY == "lcd_rail") echo(str("distance rig: panel ", x_of(20) > sl_l ? 20 : round(p3[0] + 8), " .. ", round(p3[0] + RAIL_L - sl_l),
    " mm from the eye (ticks every 10 mm); preview at ", LCD_D, " mm: ", round(2 * atan(lcd_a[0] / 2 / LCD_D)), " deg wide",
    MAG ? str(" - with the magnifier at ", MAG_D, " mm the LCD belongs at ", round(MAG_D + d_img3), " mm (image at 1.5 m)")
        : LCD_D < 70 ? " - closer than most eyes can focus" : LCD_D < 250 ? " - young eyes focus here (adults need ~250)" : ""));

// ---------------------------------------------------------------- side-shield rail tied with cable ties (DISPLAY = "lcd_side_rail")
// World coordinates (right side). Distance from the eye = x (pupil plane x = 0).
sr_len  = 150;                    // rail reaches this far ahead of the eye (LCD up to ~140 mm)
sr_sec  = [5, 9];                 // rail thickness (y), height (z)
sr_z    = 2;                      // rail centre height (about the eye)
sp      = [vent_x[0] + 1, vent_x[1] - 1, zbot(vent_x[1]) + 4, g_side_top - 3, 3];  // plate over the vent: x from, x to, z from, z to, thickness
y_shield = -(ysh(sp[1]) + vent_bulge);   // plate inner face at its front end (on the louvers); it follows the flare going back
module flare() { translate([sp[1], 0, 0]) multmatrix([[1, 0, 0, 0], [tan(g_flare), 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]) translate([-sp[1], 0, 0]) children(); }
module splate_add() {                                              // plate + 2 tie bridges (vertical tunnels round the whole side piece)
    y0 = y_shield;
    flare() {
        translate([sp[0], y0 - sp[4], sp[2]]) cube([sp[1] - sp[0], sp[4], sp[3] - sp[2]]);
        for (x = [sp[0] + 5, sp[1] - 5]) translate([x - 4, y0 - sp[4] - 3, sp[2]]) cube([8, 3.01, sp[3] - sp[2]]);
    }
}
module splate_cut() {
    y0 = y_shield;
    flare() for (x = [sp[0] + 5, sp[1] - 5]) translate([x - tie_t[0] / 2, y0 - sp[4] - 3 + 0.5, sp[2] - 1]) cube([tie_t[0], tie_t[1], sp[3] - sp[2] + 2]);
}
tie_t   = [4.6, 2.0];             // cable-tie tunnel (3.6 mm TIS ties)
module srail() {
    y0 = y_shield;                                                 // plate inner face = shield outer face
    difference() {
        union() {
            splate_add();
            translate([sp[1] - 0.01, y0 - sr_sec[0], sr_z - sr_sec[1] / 2]) cube([sr_len - sp[1], sr_sec[0], sr_sec[1]]);   // rail
            hull() {                                                                               // root gusset
                translate([sp[1] - 14, y0 - sp[4], sr_z - sr_sec[1] / 2]) cube([14, sp[4], sr_sec[1]]);
                translate([sp[1] + 10, y0 - sr_sec[0], sr_z - sr_sec[1] / 2]) cube([0.1, sr_sec[0], sr_sec[1]]);
            }
        }
        splate_cut();
        for (d = [20 : 10 : sr_len - 5]) if (d > sp[1] + 12)                                        // ticks on top = distance from the eye
            translate([d - 0.3, y0 - sr_sec[0] - 0.01, sr_z + sr_sec[1] / 2 - 0.5]) cube([0.6, d % 50 == 0 ? sr_sec[0] + 0.02 : 2.5, 0.51]);
    }
}
module srail_lcd() {                                               // carriage: back edge = the LCD's eye-side face
    y0 = y_shield;
    sl = 12; cw = 0.25;
    yi = y0 - sr_sec[0] - cw;                                      // sleeve bore starts here (outer side)
    pk_w = lcd_b[0] + 2 * cl3 + 2 * w3;
    difference() {
        union() {
            translate([0, yi - w3, sr_z - sr_sec[1] / 2 - cw - w3]) cube([sl, sr_sec[0] + 2 * cw + 2 * w3, sr_sec[1] + 2 * cw + 2 * w3]);   // sleeve
            translate([sl / 2 - 3, yi - w3 - 2.4, sr_z - 3]) cube([6, 2.41, 6]);                                                   // screw boss (outer side)
            ya = yi + sr_sec[0] + 2 * cw + w3 - 0.01;                                                       // arm: sleeve -> pocket edge
            translate([0, ya, sr_z - 4]) cube([6, (eye3 - pk_w / 2) - ya + 0.02, 8]);
        }
        translate([-1, yi, sr_z - sr_sec[1] / 2 - cw]) cube([sl + 2, sr_sec[0] + 2 * cw, sr_sec[1] + 2 * cw]);
        translate([sl / 2, yi - w3 - 3, sr_z]) rotate([90, 0, 0]) cylinder(d = 1.8, h = 6, center = true, $fn = 16);             // M2 self-tapping
    }
    translate([0, eye3, 0]) lcd_pocket_local(0);                    // pocket centred on the right eye, panel facing the eye
}
// ---------------------------------------------------------------- tied socket base + swappable fixed arms (DISPLAY = "lcd_side_arm")
ARM_D   = 120;                                                     // LCD panel distance from the eye for this arm
ARM_SET = [30, 50, 70, 90, 120];
sk      = [sp[1], sp[1] + 18, 14];                                            // socket: x from, x to (open end), bore depth from the open end
sk_cl   = 0.25;
module sbase() {
    y0 = y_shield;
    difference() {
        union() {
            splate_add();
            translate([sk[0] - 0.01, y0 - sr_sec[0] - 2 * w3, sr_z - sr_sec[1] / 2 - w3]) cube([sk[1] - sk[0], sr_sec[0] + 2 * w3, sr_sec[1] + 2 * w3]);  // socket
            translate([sk[1] - 9, y0 - sr_sec[0] - 2 * w3 - 2.4, sr_z - 3]) cube([6, 2.41, 6]);          // screw boss
        }
        splate_cut();
        translate([sk[1] - sk[2], y0 - sr_sec[0] - w3 - sk_cl, sr_z - sr_sec[1] / 2 - sk_cl]) cube([sk[2] + 1, sr_sec[0] + 2 * sk_cl, sr_sec[1] + 2 * sk_cl]);   // bore
        translate([sk[1] - 6, y0 - sr_sec[0] - 2 * w3 - 3, sr_z]) rotate([90, 0, 0]) cylinder(d = 1.8, h = 8, center = true, $fn = 16);   // M2 locks the arm
    }
}
module sarm(d = ARM_D) {                                           // peg in the socket -> bar -> sideways arm -> LCD pocket at d
    y0 = y_shield;
    yb = y0 - sr_sec[0] - w3;                                      // bar outer face (same line as the bore)
    pk_w = lcd_b[0] + 2 * cl3 + 2 * w3;
    union() {
        translate([sk[1] - sk[2] + 0.5, yb, sr_z - sr_sec[1] / 2]) cube([d + 6 - (sk[1] - sk[2] + 0.5), sr_sec[0], sr_sec[1]]);   // peg + bar
        ya = yb + sr_sec[0] - 0.01;
        translate([d, ya, sr_z - 4]) cube([6, (eye3 - pk_w / 2) - ya + 0.02, 8]);                                                  // sideways arm
        translate([d, eye3, 0]) lcd_pocket_local(0);
        // label: the distance in cm, raised on the bar's top face
        translate([max(sk[1] + 4, d - 20), yb + 0.5, sr_z + sr_sec[1] / 2 - 0.01]) linear_extrude(0.6) text(str(d / 10), size = 4, halign = "left", valign = "bottom");
    }
}
module sfixed(d = ARM_D) {                                         // one piece: plate + bar + sideways arm + LCD pocket
    y0 = y_shield;
    pk_w = lcd_b[0] + 2 * cl3 + 2 * w3;
    difference() {
        union() {
            splate_add();
            translate([sp[1] - 0.01, y0 - sr_sec[0], sr_z - sr_sec[1] / 2]) cube([d + 6 - sp[1], sr_sec[0], sr_sec[1]]);   // bar
            hull() {                                                                                               // root gusset
                translate([sp[1] - 14, y0 - sp[4], sr_z - sr_sec[1] / 2]) cube([14, sp[4], sr_sec[1]]);
                translate([sp[1] + 10, y0 - sr_sec[0], sr_z - sr_sec[1] / 2]) cube([0.1, sr_sec[0], sr_sec[1]]);
            }
            translate([d, y0 - 0.01, sr_z - 4]) cube([6, (eye3 - pk_w / 2) - y0 + 0.02, 8]);                       // sideways arm
            translate([d, eye3, 0]) lcd_pocket_local(0);
            translate([max(sp[1] + 14, d - 20), y0 - sr_sec[0] + 0.5, sr_z + sr_sec[1] / 2 - 0.01])               // cm label
                linear_extrude(0.6) text(str(d / 10), size = 4, halign = "left", valign = "bottom");
        }
        splate_cut();
    }
}
// ---------------------------------------------------------------- one-piece TRANSPARENT OLED holders (DISPLAY = "toled_side_fixed")
// Same tied side-shield plate + bar as sfixed, but a TOLED bezel at ARM_D: the glass slides in from the top,
// mounted UPSIDE DOWN (flex cable up -> rotate the image 180 deg in the firmware), active area centred on the pupil.
// The driver board lies flat in an open tray on top of the bezel, its FPC end at the glass (cable 35.5 long:
// up out of the glass, bend forward into the connector); header wires leave at the far end. A cable tie through
// the floor slots (or tape) holds the board. PART = "tfixed" (with ARM_D = 30 / 50 / 70 / 90 / 120).
tg_c  = [-toled_off[0], -toled_off[1]];                              // glass centre vs the pupil line (y, z)
tray  = [toled_drv[0] + 1, toled_drv[1] + 1, 4];                     // tray inside: along x (forward), along y, wall height
module toled_pocket_local(x0) {                                      // bezel, eye-side face at x0, active area centred on (y, z) = 0
    yc = tg_c[0]; zc = tg_c[1];
    ty = yc + toled_fpc_dy;                                          // tray / flex cable centre (y)
    zt = zc + hh3 / 2;                                               // bezel top = tray floor bottom
    difference() {
        union() {
            translate([x0, yc - hw3 / 2, zc - hh3 / 2]) cube([bz_t, hw3, hh3]);                                     // bezel
            translate([x0 + bz_t - 0.01, ty - tray[1] / 2 - w3, zt - 0.01])                                          // tray: floor + 2 side walls + front wall
                difference() {
                    cube([tray[0] + w3, tray[1] + 2 * w3, w3 + tray[2]]);
                    translate([-1, w3, w3]) cube([tray[0] + 1, tray[1], tray[2] + 1]);
                }
            for (s = [-1, 1]) hull() {                                                                              // ribs under the tray, in the bezel's top band
                translate([x0 + bz_t - 0.01, ty + s * (tray[1] / 2 + w3 / 2) - w3 / 2, zt - 5]) cube([0.1, w3, 5]);
                translate([x0 + bz_t - 0.01, ty + s * (tray[1] / 2 + w3 / 2) - w3 / 2, zt - 0.01]) cube([18, w3, 0.1]);
            }
        }
        translate([x0 - 1, -toled_area[0] / 2 - 0.5, -toled_area[1] / 2 - 0.5]) cube([bz_t + 2, toled_area[0] + 1, toled_area[1] + 1]);   // window
        translate([x0 + 0.8, yc - toled[0] / 2 - cl3, zc - toled[1] / 2 - cl3])                                       // glass groove, open at the top
            cube([toled[2] + 0.4, toled[0] + 2 * cl3, toled[1] + 2 * cl3 + bez3 + 1]);
        translate([x0 + 0.8, ty - toled_fpc / 2 - 1, zc]) cube([2.5, toled_fpc + 2, hh3]);                          // flex cable out of the top
        for (xs = [12, tray[0] - 10]) translate([x0 + bz_t + xs, ty - tray[1] / 2 + 3, zt - 1]) cube([tie_t[1] + 1, tray[1] - 6, w3 + 2]);   // tie slots
        translate([x0 + bz_t + tray[0] - 1, ty - 7, zt + w3]) cube([w3 + 2, 14, tray[2] + 1]);                       // header wires out of the front wall
    }
}
module toled_ghost_local(x0) {
    color([0.75, 0.9, 1.0, 0.45]) translate([x0 + 0.8, tg_c[0] - toled[0] / 2, tg_c[1] - toled[1] / 2]) cube([toled[2], toled[0], toled[1]]);
    color([0.1, 0.3, 0.7]) translate([x0 + bz_t + 0.5, tg_c[0] + toled_fpc_dy - toled_drv[1] / 2, tg_c[1] + hh3 / 2 + w3]) cube([toled_drv[0], toled_drv[1], 1.6]);
    color([0.9, 0.6, 0.1]) translate([x0 + 1.2, tg_c[0] + toled_fpc_dy - toled_fpc / 2, tg_c[1] + toled[1] / 2]) cube([0.3, toled_fpc, hh3 / 2 - toled[1] / 2 + w3 + 3]);
}
module tfixed(d = ARM_D) {                                           // one piece: plate + bar + sideways arm + TOLED bezel + driver tray
    y0 = y_shield;
    ye = eye3 + tg_c[0] - hw3 / 2;                                   // bezel's temple-side edge
    difference() {
        union() {
            splate_add();
            translate([sp[1] - 0.01, y0 - sr_sec[0], sr_z - sr_sec[1] / 2]) cube([d + 6 - sp[1], sr_sec[0], sr_sec[1]]);   // bar
            hull() {                                                                                               // root gusset
                translate([sp[1] - 14, y0 - sp[4], sr_z - sr_sec[1] / 2]) cube([14, sp[4], sr_sec[1]]);
                translate([sp[1] + 10, y0 - sr_sec[0], sr_z - sr_sec[1] / 2]) cube([0.1, sr_sec[0], sr_sec[1]]);
            }
            translate([d, y0 - 0.01, sr_z - 4]) cube([6, ye - y0 + 0.02 + 1, 8]);                                  // sideways arm
            translate([d, eye3, 0]) toled_pocket_local(0);
            translate([max(sp[1] + 14, d - 20), y0 - sr_sec[0] + 0.5, sr_z + sr_sec[1] / 2 - 0.01])               // cm label
                linear_extrude(0.6) text(str(d / 10), size = 4, halign = "left", valign = "bottom");
        }
        splate_cut();
        translate([d - 1, eye3 - toled_area[0] / 2 - 0.5, -toled_area[1] / 2 - 0.5]) cube([bz_t + 2, toled_area[0] + 1, toled_area[1] + 1]);   // keep the window clear
    }
}
module tfixed_only(d) { tfixed(d); }
if (DISPLAY == "toled_side_fixed") echo(str("transparent OLED one-piece: glass ", ARM_D + 0.8, " mm from the eye, picture ",
    round(2 * atan(toled_area[0] / 2 / ARM_D)), " x ", round(2 * atan(toled_area[1] / 2 / ARM_D)), " deg"));
module sarm_only(d) { sarm(d); }
module sfixed_only(d) { sfixed(d); }                                  // for arm_set_preview.scad
if (DISPLAY == "lcd_side_arm") echo(str("swappable arm: LCD ", ARM_D, " mm from the eye (", round(2 * atan(lcd_a[0] / 2 / ARM_D)), " deg wide); set: ", ARM_SET));
if (DISPLAY == "lcd_side_rail") echo(str("side rail: ties around the right side shield; LCD panel at ", LCD_D, " mm from the eye (",
    round(2 * atan(lcd_a[0] / 2 / LCD_D)), " deg), ticks every 10 mm from ", 20, " to ", sr_len - 5));

// ---------------------------------------------------------------- add-ons (shown, not yet mounted)
module mic(p, out = 1) {                      // INMP441 round board on a surface, facing out (+y side if out = 1)
    color([0.1, 0.45, 0.35]) translate(p) rotate([out * 90, 0, 0]) cylinder(d = 14, h = 3, $fn = 40);
}
module motor_cup(p, s) {                      // cup on the temple's head side, s = +1 left temple / -1 right
    color([0.3, 0.6, 0.8]) translate(p) rotate([s * -90, 0, 0]) cylinder(d = 14, h = 5, $fn = 40);
}

if (PART == "toled_mount") rotate([0, -90, 0]) toled_mount_local();   // print: bezel face up, hook / box below - tree supports
if (PART == "toled_lid") toled_lid();
if (PART == "lcd_mount") rotate([0, -90, 0]) lcd_mount_local();
if (PART == "lcd_lens_mount") rotate([0, -90, 0]) lcd_lens_mount_local();
if (PART == "rail_mount") rotate([-90, 0, 0]) rail_mount_local();        // print on its side: rail flat, ticks up
if (PART == "rail_lcd") rotate([0, -90, 0]) rail_lcd_local();
if (PART == "rail_mag") rail_mag_local();
if (PART == "srail") rotate([-90, 0, 0]) translate([0, -y_shield, 0]) srail();         // print: plate face on the bed
if (PART == "srail_lcd") srail_lcd();
if (PART == "sbase") rotate([-90, 0, 0]) translate([0, -y_shield, 0]) sbase();
if (PART == "sarm") rotate([90, 0, 0]) sarm();
if (PART == "tfixed") rotate([-90, 0, 0]) translate([0, -y_shield, 0]) tfixed();      // print like sfixed (tree supports under the bezel / tray)
if (PART == "sfixed") rotate([-90, 0, 0]) translate([0, -y_shield, 0]) sfixed();      // print: plate face on the bed, LCD case standing (tree supports)                          // print: bar on its side, the LCD pocket standing (tree supports)
if (PART == "assembly") {
color([0.80, 0.88, 0.95, 0.45]) safety_glasses();
if (DISPLAY == "optical") translate([0, -ipd / 2, 0]) display_module();   // right eye: module + electronics pod (as glasses_assembled.scad)
else {
    if (DISPLAY == "toled") at_lens() { color([0.85, 0.45, 0.12]) toled_mount_local(); toled_glass_local(); }
    if (DISPLAY == "lcd") at_lens() { color([0.85, 0.45, 0.12]) lcd_mount_local(); lcd_ghost_local(gap3); }
    if (DISPLAY == "lcd_side_fixed") {
        color([0.85, 0.45, 0.12]) sfixed();
        translate([ARM_D, eye3, 0]) lcd_ghost_local(0);
    }
    if (DISPLAY == "toled_side_fixed") {
        color([0.85, 0.45, 0.12]) tfixed();
        translate([ARM_D, eye3, 0]) toled_ghost_local(0);
    }
    if (DISPLAY == "lcd_side_arm") {
        color([0.85, 0.45, 0.12]) sbase();
        color([0.95, 0.62, 0.30]) sarm();
        translate([ARM_D, eye3, 0]) lcd_ghost_local(0);
    }
    if (DISPLAY == "lcd_side_rail") {
        color([0.85, 0.45, 0.12]) srail();
        translate([LCD_D, 0, 0]) { color([0.95, 0.62, 0.30]) srail_lcd(); translate([0, eye3, 0]) lcd_ghost_local(0); }
    }
    if (DISPLAY == "lcd_rail") at_lens() {
        color([0.85, 0.45, 0.12]) rail_mount_local();
        translate([x_of(LCD_D), 0, 0]) { color([0.95, 0.62, 0.30]) rail_lcd_local(); lcd_ghost_local(0); }
        if (MAG) translate([x_of(MAG_D) - sl_l / 2, 0, 0]) {
            color([0.95, 0.62, 0.30]) rail_mag_local();
            color([0.6, 0.8, 1.0, 0.5]) translate([sl_l / 2 - mag[1] / 2, 0, LCD_Z]) rotate([0, 90, 0]) cylinder(d = mag[0], h = mag[1], $fn = 64);
        }
    }
    if (DISPLAY == "lcd_lens") at_lens() {
        color([0.85, 0.45, 0.12]) lcd_lens_mount_local();
        lcd_ghost_local(gap3 + mag[1] / 2 + d_img3 - 0.8);
        color([0.6, 0.8, 1.0, 0.5]) translate([gap3 + w3, 0, LCD_Z]) rotate([0, 90, 0]) cylinder(d = mag[0], h = mag[1], $fn = 64);
    }
    // electronics pod (board + battery + switch) on the right temple's outer face
    color([0.85, 0.45, 0.12]) translate([-86, -ysh(-86), g_temple[2] - 14]) mirror([0, 1, 0]) elec_pod();
}
mod_top = top_z;                                          // top of the module housing

if (VARIANT == "deaf") {
    ty = ysh(g_edge[0] - 3);                              // side piece outer face |y| near the hinge
    mic([g_edge[0] - 3, ty + 3, 8]);                      // 1 left front: side piece ahead of the vent, outer face
    mic([g_earx + 4, ysh(g_earx) + 3, g_temple[2]]);      // 2 left back: ear bend
    if (DISPLAY == "optical") translate([20, -ipd / 2 + ax_y, mod_top + 3]) color([0.1, 0.45, 0.35]) cylinder(d = 14, h = 3, $fn = 40);   // 3 right front: on the module (shield is covered)
    else if (DISPLAY == "lcd_side_rail") mic([8, y_shield - sr_sec[0] - 3, sr_z], -1);   // 3 right front: on the rail, just ahead of the shield
    else if (DISPLAY == "lcd_side_fixed" || DISPLAY == "toled_side_fixed") mic([8, y_shield - sr_sec[0] - 3, sr_z], -1);   // 3 right front: on the bar
    else if (DISPLAY == "lcd_side_arm") mic([3, y_shield - sr_sec[0] - 2 * w3 - 4, sr_z + 12], -1);   // 3 right front: above the socket
    else mic([g_edge[0] - 3, -ty - 3, 8], -1);             // 3 right front: side shield (free without the module)
    mic([g_earx + 4, -ysh(g_earx), g_temple[2]], -1);     // 4 right back: ear bend
    for (s = [-1, 1]) motor_cup([-75, s * (ysh(-75) - g_side[3]), g_temple[2]], s);   // motors in front of the ears
}
if (VARIANT == "hearing" && CAM) {                        // ESP32-CAM pod on the left side shield, lens forward + 10 deg down
    translate([g_edge[0] - 1 - cam_pod_len(), ysh(g_edge[0] - 1) + vent_bulge - cam_pod_temple_y(), 6]) {   // straight (lens forward): the flare leaves a wedge gap behind - foam tape
        color([0.85, 0.45, 0.12]) pod();
        color([0.95, 0.62, 0.30]) lid_placed();
    }
}
if (HEAD) head();
}
module toled_ghost_at(d) { translate([d, eye3, 0]) toled_ghost_local(0); }
