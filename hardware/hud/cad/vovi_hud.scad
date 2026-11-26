// VoVi HUD - tabletop two-sided transparent display (design: hardware/hud/HUD Design.jpg).
// Stands on the table between the deaf user (front) and the hearing person (back).
//   front (deaf user):    front camera (cam 1) top centre; on the glass: speaker direction arrows (top),
//                         speaker name (left), sign language avatar (right), caption (bottom)
//   back (hearing person): back camera (cam 2) top centre, mic module 1 / 2 at the top corners
//   a triangular side stand on each side holds the panel tilted back a little.
// Presentation model only (sizes are a ~12" transparent display, not measured parts).
//
// Axes: x = right (as the deaf user sees it), y = away from the deaf user (-y = front), z = up.
//   openscad -o hud.3mf --backend manifold vovi_hud.scad

W     = 300;          // panel outer width
H     = 200;          // panel outer height
T     = 14;           // frame depth
bez   = 10;           // side / bottom bezel
top_b = 22;           // top bar (holds the cameras)
glass = 3;            // glass thickness
TILT  = 10;           // panel leans back (deg)
base  = [W + 30, 110, 16];     // base plate (driver board + ESP32 + battery inside)
st_d  = 95;           // side stand depth at the bottom
st_h  = 120;          // side stand height
st_t  = 8;            // side stand thickness

C_frame = [0.16, 0.17, 0.19];
C_base  = [0.24, 0.25, 0.28];
C_glass = [0.70, 0.85, 0.95, 0.25];
C_lens  = [0.02, 0.02, 0.03];
C_ring  = [0.27, 0.78, 0.86];   // camera ring (accent)
C_mic   = [0.10, 0.45, 0.35];

module rbox(s, r = 3) { hull() for (x = [r, s[0] - r]) for (z = [r, s[2] - r]) translate([x, 0, z]) rotate([-90, 0, 0]) cylinder(r = r, h = s[1], $fn = 32); }

module panel() {   // local: x 0..W, y 0..T (front face y = 0), z 0..H
    color(C_frame) difference() {
        rbox([W, T, H], 6);
        translate([bez, -1, bez]) cube([W - 2 * bez, T + 2, H - bez - top_b]);
    }
    color(C_glass) translate([bez - 1, T / 2 - glass / 2, bez - 1]) cube([W - 2 * bez + 2, glass, H - bez - top_b + 2]);
    // cam 1 (front) and cam 2 (back), top centre
    for (side = [0, 1]) translate([W / 2, side == 0 ? 0 : T, H - top_b / 2]) rotate([side == 0 ? 90 : -90, 0, 0]) {
        color(C_ring) cylinder(d = 13, h = 1.2, $fn = 48);
        color(C_lens) cylinder(d = 8, h = 1.8, $fn = 48);
    }
    // mic module 1 / 2 on the back, top corners
    for (x = [16, W - 16]) translate([x, T, H - top_b / 2]) rotate([-90, 0, 0]) color(C_mic) cylinder(d = 14, h = 2.5, $fn = 40);
}

module stand(sx) {   // right-triangle stand behind the panel (the wedge in the design drawing)
    color(C_frame) translate([sx, T * cos(TILT), base[2]]) rotate([90, 0, 90])
        linear_extrude(st_t, center = true) polygon([[0, 0], [st_d, 0], [st_h * sin(TILT), st_h * cos(TILT)]]);
}

module hud() {
    color(C_base) translate([-15, -10, 0]) rbox([base[0], base[1], base[2]], 5);
    translate([0, 0, base[2]]) rotate([-TILT, 0, 0]) panel();
    for (sx = [bez / 2 + 6, W - bez / 2 - 6]) stand(sx);
}

translate([-W / 2, 0, 0]) hud();
