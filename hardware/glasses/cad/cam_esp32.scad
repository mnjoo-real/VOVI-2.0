// ESP32-CAM camera pod (AI-Thinker ESP32-CAM + OV2640) for the VoVi hearing glasses.
// Replaces cam_pod in pods.scad (that one is for the XIAO ESP32S3 Sense, sold out).
//
// The pod is cable-tied to the OUTER side of the LEFT temple, right behind the frame's screw tab:
//   - the ESP32-CAM board stands on edge along the temple (40 mm along the temple, 27 mm tall),
//   - the OV2640 camera is folded 90 deg on its stock ~21 mm flex cable and sits in a cradle in the
//     pod's front wall, looking forward and TILT deg down (a signer's upper body 1-1.5 m away),
//   - power: 3.3 V from an LDO that sits in the XIAO pod on the right temple (free space beside the
//     XIAO), 2 wires along the brow bar into the ESP32-CAM 3V3 pin. PWR_IN_POD / POD_BATTERY add an
//     outer layer for the LDO / its own LiPo instead (thicker pod; a LiPo also needs a charger board).
//   - compact (v2, 2026-11-24): no inner layer, 2 cable ties around the whole pod + temple (shallow
//     grooves keep them in place), 1.2 mm lid - about 52 x 12 x 30 mm instead of 56 x 22 x 31.
// The camera sits ~80 mm left of the midline: at 1.5 m that is a 3 deg offset, nothing for recognition.
// The right temple keeps the display module + XIAO pod, so the two sides weigh about the same.
//
// Local coordinates: x forward (along the temple), y outward (y = 0 is the temple's outer face),
// z up (z = 0 is the temple's centre line). Walls 1.2-1.6 mm, temple-side wall 2.6 mm (1.4 mm temple
// channel). Print: pod on its temple side (channel down), lid flat - no supports.
// The pin headers must come OFF the ESP32-CAM (with headers it is ~15 mm thick).
//
// PART: "assembly" | "pod" | "lid"            Every value marked MEASURE is a placeholder until the
// parts arrive: measure with the calliper (0.1 mm) and type the number in.

PART = "assembly";
PWR_IN_POD  = false;            // false: the 3.3 V LDO sits in the XIAO pod (right), 3.3 V + GND come along the brow bar
POD_BATTERY = false;            // true: own LiPo in an outer layer (+ charger board needed)

// ---------------------------------------------------------------- parts (MEASURE)
esp      = [40.5, 27.0, 7.0];   // ESP32-CAM: length, width, thickness (PCB + ESP32 shield + SD slot, NO pin headers) - MEASURE
cam_hold = [8.5, 8.5, 4.0];     // OV2640 lens holder: width, height, depth (front face to its PCB) - MEASURE
cam_pcb  = [9.0, 9.0, 1.0];     // OV2640 small PCB behind the holder (the flex cable leaves one edge) - MEASURE
cam_lens = [7.0, 3.0];          // lens barrel: diameter, how far it sticks out of the holder - MEASURE
cam_hfov = 66;                  // horizontal field of view of the lens (66 normal, 120/160 wide) - MEASURE / from the seller
pwr      = [16, 12, 4.5];       // 3.3 V LDO board (e.g. AP2112K / ME6211): length, height, thickness - MEASURE
battery  = [36, 26, 6.5];       // YJ602535 + bulge (only with POD_BATTERY)
temple   = [5, 10];             // frame temple cross-section: thickness (y), height (z) - glasses_frame.scad (T_t, T_h)

TILT = 10;                      // camera looks this many degrees down
wall = 1.6; wall_tb = 1.2; wall_in = 2.6; clear = 0.4; lid_t = 1.2; $fn = 40;
tie = [4.2, 0.5];               // cable-tie grooves (3.6 mm TIS ties): width, depth
bay   = 4;                      // room between the board's front edge and the camera cradle (flex cable bend)
front = cam_hold[2] + 1.2 + 0.3; // front wall (camera cradle): holder depth + lip + 0.3
lip   = 1.2;                    // the holder's front face stops against this lip

// ---------------------------------------------------------------- derived
lay2 = max(POD_BATTERY ? battery[2] : 0, PWR_IN_POD ? pwr[2] : 0);   // optional outer layer
cin  = [esp[0] + 2 * clear + bay, esp[2] + 2 * clear + (lay2 > 0 ? lay2 + 0.6 : 0), esp[1] + 2 * clear];   // cavity x, y, z
out  = [wall + cin[0] + front, wall_in + cin[1], cin[2] + 2 * wall_tb];                  // outer box (lid on top of it)
tie_x = [out[0] * 0.25, out[0] * 0.62];       // cable ties (away from the camera cradle)
z0   = -out[2] + temple[1] / 2 + 2;            // pod bottom: top of the pod 2 mm above the temple's top
cam_c = [wall + cin[0] + front, (out[1] + lid_t) / 2, z0 + wall_tb + cin[2] / 2 - 4];        // lens centre on the front face (low: the frame's screw tab stays above the view)
if (POD_BATTERY && PWR_IN_POD && battery[0] + pwr[0] > cin[0]) echo("WARNING: battery + power board longer than the cavity");
if (max(cam_hold[0], cam_pcb[0]) + 2 * clear > out[1] + lid_t) echo("WARNING: camera wider than the pod");
echo(str("ESP32-CAM pod: ", out[0], " x ", out[1] + lid_t, " x ", out[2], " mm (along temple x outward x tall)"));

// for other files (use <cam_esp32.scad>): pod length, and where the temple's outer face is in pod y
function cam_pod_len() = out[0];
function cam_pod_temple_y() = 1.4;             // the temple sits 1.4 mm deep in the channel
function cam_lens_c() = cam_c;

// ---------------------------------------------------------------- pod
module cam_axis() {                            // at the lens centre, +x along the camera axis (TILT down)
    translate(cam_c) rotate([0, TILT, 0]) children();
}
module pod() {
    difference() {
        translate([0, 0, z0]) cube(out);
        // cavity, open on the outer side (closed by the lid)
        translate([wall, wall_in, z0 + wall_tb]) cube([cin[0], cin[1] + 1, cin[2]]);
        // camera cradle: holder pocket from inside, lip with the barrel hole, flared opening (no vignetting).
        // The pocket may open to the outer side: the camera then slides in from the side and the lid closes it.
        cam_axis() {
            translate([-front - 1, -cam_hold[0] / 2 - clear / 2, -cam_hold[1] / 2 - clear / 2])
                cube([front + 1 - lip, cam_hold[0] + clear, cam_hold[1] + clear]);
            translate([-front - 1, -cam_pcb[0] / 2 - clear, -cam_pcb[1] / 2 - clear])
                cube([front + 1 - lip - cam_hold[2], cam_pcb[0] + 2 * clear, cam_pcb[1] + 2 * clear]);
            translate([-lip - 1, 0, 0]) rotate([0, 90, 0]) cylinder(d = cam_lens[0] + 0.6, h = lip + 2);
            // view cone from the lens tip: keeps the whole diagonal FOV (4:3) clear of the pod
            translate([-lip + cam_lens[1], 0, 0]) rotate([0, 90, 0])
                cylinder(d1 = cam_lens[0] + 0.6, d2 = cam_lens[0] + 0.6 + 2 * 12 * tan(min(80, cam_hfov * 0.62)), h = 12);
        }
        // temple channel along the whole inner face
        translate([-1, -0.01, -temple[1] / 2 - 0.3]) cube([out[0] + 2, 1.4, temple[1] + 0.6]);
        // cable-tie grooves on the top and bottom faces (the ties go round pod + temple)
        for (x = tie_x, z = [z0 - 1, z0 + out[2] - tie[1]])
            translate([x - tie[0] / 2, -1, z]) cube([tie[0], out[1] + 2, tie[1] + 1]);
        // back wall: 3.3 V + GND in, 5-wire programming tail out (5V, GND, U0T, U0R, IO0)
        translate([-1, wall_in + 0.5, z0 + wall_tb + 3]) cube([wall + 2, max(3, cin[1] - 1), 4]);
    }
}
module lid() {                                 // outer side plate with a locating lip (lip side down onto the pod)
    difference() {
        cube([out[0], out[2], lid_t]);
        for (x = tie_x) translate([x - tie[0] / 2, -1, -0.01]) cube([tie[0], out[2] + 2, tie[1]]);   // tie grooves (outer face)
    }
    translate([wall + clear, wall_tb + clear, lid_t - 0.01]) difference() {
        cube([cin[0] - 2 * clear, cin[2] - 2 * clear, 2]);
        translate([1.2, 1.2, -1]) cube([cin[0] - 2 * clear - 2.4, cin[2] - 2 * clear - 2.4, 4]);
    }
}

// ---------------------------------------------------------------- contents (preview only)
module contents() {
    color([0.1, 0.35, 0.2]) translate([wall + clear, wall_in + clear, z0 + wall_tb + clear]) cube([esp[0], esp[2], esp[1]]);   // ESP32-CAM
    if (PWR_IN_POD) color([0.75, 0.6, 0.1]) translate([wall + clear + 2, wall_in + clear + esp[2] + 0.6, z0 + wall_tb + cin[2] - pwr[1] - 1])
        cube([pwr[0], pwr[2], pwr[1]]);                                                                                     // LDO
    if (POD_BATTERY) color([0.6, 0.6, 0.65]) translate([wall + cin[0] - battery[0] - 1, wall_in + clear + esp[2] + 0.6, z0 + wall_tb + clear])
        cube([battery[0], battery[2], battery[1]]);
    cam_axis() {
        color([0.15, 0.15, 0.15]) translate([-lip - cam_hold[2], -cam_hold[0] / 2, -cam_hold[1] / 2]) cube([cam_hold[2], cam_hold[0], cam_hold[1]]);
        color([0.2, 0.2, 0.3]) translate([-lip, 0, 0]) rotate([0, 90, 0]) cylinder(d = cam_lens[0], h = cam_lens[1] + lip);
        color([0.1, 0.4, 0.2]) translate([-lip - cam_hold[2] - cam_pcb[2], -cam_pcb[0] / 2, -cam_pcb[1] / 2]) cube([cam_pcb[2], cam_pcb[0], cam_pcb[1]]);
    }
}
module fov(len = 60) {                          // horizontal FOV wedge and the camera axis (preview only)
    cam_axis() {
        color([1, 0.85, 0.1, 0.25]) hull() { sphere(0.5); for (s = [-1, 1]) translate([len, s * len * tan(cam_hfov / 2), 0]) sphere(0.5); }
        color([1, 0.2, 0.1]) rotate([0, 90, 0]) cylinder(d = 0.8, h = len * 1.3);
    }
}
module lid_placed() { translate([0, out[1] + lid_t, z0]) rotate([90, 0, 0]) lid(); }
module temple_stub() { color("gray") translate([-10, 1.4 - temple[0], -temple[1] / 2]) cube([out[0] + 20, temple[0], temple[1]]); }

if (PART == "assembly") {
    color([0.85, 0.45, 0.12]) pod();
    contents();
    color([0.95, 0.62, 0.30, 0.5]) lid_placed();
    temple_stub();
    fov();
}
if (PART == "pod") pod();
if (PART == "lid") lid();
