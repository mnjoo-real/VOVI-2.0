// DoctorSIGN - tabletop beam-splitter HUD for a hospital desk (CONCEPTUAL DESIGN, not built).
// Derived from hardware/hud/cad/vovi_hud.scad (VOVI tabletop HUD, panel W 300 x H 200):
//   VOVI HUD      : ~12" transparent display panel, tilted back 10 deg, cam front + back, 2 mics on the back
//   DoctorSIGN    : display lies flat in the base, a 45 deg half-mirror plate reflects it toward the
//                   patient (teleprompter optics); one camera on the top bar faces the patient;
//                   a small text display + directional mic face the clinician (initial demo layout).
// Drawn in doctorsign/figures/fig03_hardware_optics (same numbers as P in doctorsign/make_figures.py).
//
// Axes: x = right (as the patient sees it), y = toward the clinician (-y = patient side), z = up. mm.
//   openscad -o doctorsign_hud.stl doctorsign_hud.scad

W        = 300;        // plate / display width (vovi_hud.scad W)
PL       = 280;        // plate length along the 45 deg slope -> ~198 mm visible height
ANG      = 45;         // half-mirror angle (reflects the flat display horizontally toward the patient)
BASE     = [W + 30, 260, 40];   // base: display driver + compute unit inside
DISP_D   = 190;        // display depth (lies face-up under the plate)
STAFF    = [180, 8, 110];       // clinician-side small text display
STAFF_TILT = 20;       // leans back toward the clinician
GLASS_T  = 3;

y_top = -BASE[1] / 2 + 10;                 // plate top edge (patient side)
y_bot = y_top + PL * cos(ANG);
z_top = BASE[2] + PL * sin(ANG);

C_base = [0.85, 0.85, 0.86];
C_disp = [0.17, 0.18, 0.21];
C_glass = [0.62, 0.78, 0.90, 0.45];
C_frame = [0.36, 0.37, 0.40];
C_mic = [0.38, 0.31, 0.84];

module base() color(C_base) translate([-BASE[0] / 2, -BASE[1] / 2, 0]) cube(BASE);

module display() color(C_disp) translate([-W / 2, y_top, BASE[2]]) cube([W, DISP_D, 1]);

module plate()       // half-mirror: top edge toward the patient
    color(C_glass) translate([-W / 2, y_bot, BASE[2]]) rotate([ANG, 0, 0]) translate([0, -GLASS_T, 0])
        mirror([0, 1, 0]) cube([W, GLASS_T, PL]);

module side_posts() color(C_frame) for (x = [-W / 2 - 8, W / 2]) translate([x, y_top - 2, BASE[2]]) cube([8, 6, z_top - BASE[2]]);

module top_bar() {
    color(C_frame) translate([-W / 2 - 8, y_top - 12, z_top - 2]) cube([W + 16, 12, 12]);
    color([0.05, 0.05, 0.05]) translate([0, y_top - 12, z_top + 4]) rotate([90, 0, 0]) cylinder(d = 9, h = 1.5, $fn = 40);  // patient camera
}

module hood() color(C_frame) translate([-W / 2, y_top - 4, BASE[2]]) cube([W, 2, 30]);   // blocks the direct view of the display

module staff_side() {
    sy = BASE[1] / 2 - 14;
    color(C_frame) translate([-STAFF[0] / 2, sy, BASE[2]]) rotate([-STAFF_TILT, 0, 0]) cube(STAFF);
    translate([0, sy + STAFF[2] * sin(STAFF_TILT) + 6, BASE[2] + STAFF[2] * cos(STAFF_TILT) + 10])
        color(C_mic) rotate([-90, 0, 0]) cylinder(d = 14, h = 20, $fn = 32);                     // directional mic
}

base();
display();
plate();
side_posts();
top_bar();
hood();
staff_side();
