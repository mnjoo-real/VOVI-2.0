"""Export every glasses part and lay them out as print-ready plates (one STL per build plate).

    python hardware/glasses/cad/make_plates.py              # bed 220 x 220 mm
    python hardware/glasses/cad/make_plates.py --bed 256    # bigger bed (e.g. 256 x 256)

Each part is turned into its print orientation (no supports needed):
    lids / glasses front   upside down (flat face on the bed)
    temples, nose arms     on their side (flat 3 mm face on the bed)
    carriages, jig display / lens holders   lying down: front plate flat on the bed, the rest rises from it
    housings, clamps, pods, jig rail / beam-splitter holder   as designed (open top up, wide base)
then packed onto plates with 6 mm gaps. Long thin parts get "mouse ears": 12 mm discs, 0.4 mm thick,
at their ends - they hold the ends down against warping and tear off after printing.
Writes stl/plates/*.stl, stl/parts/*.stl and stl/plates/plates.md (sizes, filament, time estimate).
"""
from __future__ import annotations

import argparse
import struct
import subprocess
from pathlib import Path

import numpy as np

CAD = Path(__file__).resolve().parent
OPENSCAD = "/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD"
GAP = 6.0

# (file, PART, extra defines, print orientation, mouse ears)
PARTS = {
    "housing_R": ("vovi_glasses_module.scad", "housing", {}, "none", False),
    "lid_R": ("vovi_glasses_module.scad", "lid", {}, "flip", False),
    "carriage_R": ("vovi_glasses_module.scad", "carriage", {}, "lay", False),
    "bs_clamp_R": ("vovi_glasses_module.scad", "bs_clamp", {}, "none", False),
    "housing_L": ("vovi_glasses_module.scad", "housing", {"EYE": "left"}, "none", False),
    "lid_L": ("vovi_glasses_module.scad", "lid", {"EYE": "left"}, "flip", False),
    "carriage_L": ("vovi_glasses_module.scad", "carriage", {"EYE": "left"}, "lay", False),
    "bs_clamp_L": ("vovi_glasses_module.scad", "bs_clamp", {"EYE": "left"}, "none", False),
    "frame_front": ("glasses_frame.scad", "front", {}, "flip", True),
    "nose_arm_R": ("glasses_frame.scad", "nose_arm", {}, "side", False),
    "nose_arm_L": ("glasses_frame.scad", "nose_arm", {}, "side", False),
    "temple_shell_R": ("glasses_frame.scad", "temple_shell_right", {}, "side", True),
    "temple_cover_R": ("glasses_frame.scad", "temple_cover_right", {}, "side", True),
    "temple_shell_L": ("glasses_frame.scad", "temple_shell_left", {}, "side_l", True),
    "temple_cover_L": ("glasses_frame.scad", "temple_cover_left", {}, "side_l", True),
    "temple_shell_L_nomic": ("glasses_frame.scad", "temple_shell_left_nomic", {}, "side_l", True),
    "temple_cover_L_nomic": ("glasses_frame.scad", "temple_cover_left_nomic", {}, "side_l", True),
    "motor_clip": ("haptic_parts.scad", "clip", {}, "none", False),
    "motor_cup_3": ("haptic_parts.scad", "cup", {"CUP_H": 3}, "none", False),
    "motor_cup_5": ("haptic_parts.scad", "cup", {"CUP_H": 5}, "none", False),
    "motor_cup_7": ("haptic_parts.scad", "cup", {"CUP_H": 7}, "none", False),
    "elec_pod": ("pods.scad", "elec_pod", {}, "none", False),
    "elec_lid": ("pods.scad", "elec_lid", {}, "flip", False),
    "cam_pod": ("pods.scad", "cam_pod", {}, "none", False),
    "cam_lid": ("pods.scad", "cam_lid", {}, "flip", False),
    "cam32_pod": ("cam_esp32.scad", "pod", {}, "side", False),
    "cam32_lid": ("cam_esp32.scad", "lid", {}, "none", False),
    "near_holder_toled": ("near_eye.scad", "holder", {"DISPLAY": "toled"}, "lay_r", False),
    "near_holder_lcd": ("near_eye.scad", "holder", {"DISPLAY": "lcd"}, "lay_r", False),
    "near_holder_lcd_lens": ("near_eye.scad", "holder", {"DISPLAY": "lcd", "LENS": True}, "lay_r", False),
    "toled_driver_box": ("near_eye.scad", "driver_box", {"DISPLAY": "toled"}, "none", False),
    "toled_driver_lid": ("near_eye.scad", "driver_lid", {"DISPLAY": "toled"}, "none", False),
    "toled_mount_3m": ("glasses_3m.scad", "toled_mount", {"DISPLAY": "toled"}, "none", False),
    "toled_lid_3m": ("glasses_3m.scad", "toled_lid", {"DISPLAY": "toled"}, "none", False),
    "lcd_mount_3m": ("glasses_3m.scad", "lcd_mount", {"DISPLAY": "lcd"}, "none", False),
    "lcd_lens_mount_3m": ("glasses_3m.scad", "lcd_lens_mount", {"DISPLAY": "lcd_lens"}, "none", False),
    "rail_mount_3m": ("glasses_3m.scad", "rail_mount", {"DISPLAY": "lcd_rail"}, "none", True),
    "rail_lcd_3m": ("glasses_3m.scad", "rail_lcd", {"DISPLAY": "lcd_rail"}, "none", False),
    "rail_mag_3m": ("glasses_3m.scad", "rail_mag", {"DISPLAY": "lcd_rail"}, "none", False),
    "srail_3m": ("glasses_3m.scad", "srail", {"DISPLAY": "lcd_side_rail"}, "none", True),
    "srail_lcd_3m": ("glasses_3m.scad", "srail_lcd", {"DISPLAY": "lcd_side_rail"}, "lay_r", False),
    "sbase_3m": ("glasses_3m.scad", "sbase", {"DISPLAY": "lcd_side_arm"}, "none", False),
    "sfixed_30_3m": ("glasses_3m.scad", "sfixed", {"DISPLAY": "lcd_side_fixed", "ARM_D": 30}, "none", True),
    "sfixed_50_3m": ("glasses_3m.scad", "sfixed", {"DISPLAY": "lcd_side_fixed", "ARM_D": 50}, "none", True),
    "sfixed_70_3m": ("glasses_3m.scad", "sfixed", {"DISPLAY": "lcd_side_fixed", "ARM_D": 70}, "none", True),
    "sfixed_90_3m": ("glasses_3m.scad", "sfixed", {"DISPLAY": "lcd_side_fixed", "ARM_D": 90}, "none", True),
    "sfixed_120_3m": ("glasses_3m.scad", "sfixed", {"DISPLAY": "lcd_side_fixed", "ARM_D": 120}, "none", True),
    "tfixed_30_3m": ("glasses_3m.scad", "tfixed", {"DISPLAY": "toled_side_fixed", "ARM_D": 30}, "none", True),
    "tfixed_50_3m": ("glasses_3m.scad", "tfixed", {"DISPLAY": "toled_side_fixed", "ARM_D": 50}, "none", True),
    "tfixed_70_3m": ("glasses_3m.scad", "tfixed", {"DISPLAY": "toled_side_fixed", "ARM_D": 70}, "none", True),
    "tfixed_90_3m": ("glasses_3m.scad", "tfixed", {"DISPLAY": "toled_side_fixed", "ARM_D": 90}, "none", True),
    "tfixed_120_3m": ("glasses_3m.scad", "tfixed", {"DISPLAY": "toled_side_fixed", "ARM_D": 120}, "none", True),
    "sarm_30_3m": ("glasses_3m.scad", "sarm", {"DISPLAY": "lcd_side_arm", "ARM_D": 30}, "none", False),
    "sarm_50_3m": ("glasses_3m.scad", "sarm", {"DISPLAY": "lcd_side_arm", "ARM_D": 50}, "none", False),
    "sarm_70_3m": ("glasses_3m.scad", "sarm", {"DISPLAY": "lcd_side_arm", "ARM_D": 70}, "none", False),
    "sarm_90_3m": ("glasses_3m.scad", "sarm", {"DISPLAY": "lcd_side_arm", "ARM_D": 90}, "none", False),
    "sarm_120_3m": ("glasses_3m.scad", "sarm", {"DISPLAY": "lcd_side_arm", "ARM_D": 120}, "none", False),
    "jig_rail": ("bench_jig.scad", "rail", {}, "none", True),
    "jig_display": ("bench_jig.scad", "display", {}, "lay", False),
    "jig_lens": ("bench_jig.scad", "lens", {}, "lay", False),
    "jig_bs": ("bench_jig.scad", "bs", {}, "none", False),
    "jig_coupon": ("bench_jig.scad", "coupon", {}, "none", False),
}

# plate -> (parts, how many times to print it, what it is for)
PLATES = {          # sized for the Bambu Lab X1 Carbon (256 x 256 mm bed)
    "A_module_right": (["housing_R", "lid_R", "carriage_R", "bs_clamp_R", "elec_pod", "elec_lid"], 3,
                       "right display module + electronics pod - one each for: deaf mono, deaf binocular, hearing"),
    "B_module_left_camera": (["housing_L", "lid_L", "carriage_L", "bs_clamp_L", "cam_pod", "cam_lid"], 1,
                             "left display module (deaf binocular) + camera pod (hearing)"),
    "C_frame": (["frame_front", "nose_arm_R", "nose_arm_L"], 3, "printed glasses front + nose arms - one per pair of glasses"),
    "D_temple_R": (["temple_shell_R", "temple_cover_R"], 3, "right hollow temple (shell + cover, mic bosses) - every pair of glasses"),
    "D_temple_L": (["temple_shell_L", "temple_cover_L"], 2, "left hollow temple with mic bosses - deaf glasses (mono, binocular)"),
    "D_temple_L_hearing": (["temple_shell_L_nomic", "temple_cover_L_nomic"], 1,
                           "left hollow temple without mics - hearing glasses (the camera pod goes there)"),
    "G_haptics": (["motor_clip"] * 2 + ["motor_cup_3", "motor_cup_5", "motor_cup_7"] * 2, 2,
                  "vibration motor clips (2: left + right temple) + cups 3/5/7 mm x 2 - per deaf glasses"),
    "F_camera_esp32": (["cam32_pod", "cam32_lid"], 1,
                       "ESP32-CAM camera pod for the left temple (hearing glasses) - measure the parts first"),
    "H_near_eye": (["near_holder_toled", "toled_driver_box", "toled_driver_lid", "near_holder_lcd", "near_holder_lcd_lens"], 1,
                   "near-eye display versions (transparent OLED / LCD / LCD + lens) - eye side down, tree supports under the arm + clip"),
    "I_near_eye_3m": (["toled_mount_3m", "toled_lid_3m", "lcd_mount_3m", "lcd_lens_mount_3m"], 1,
                      "near-eye displays on the 3M safety glasses: transparent OLED (bezel + brow-guard hook + driver box, lid), "
                      "LCD pocket, LCD + magnifier tube - ESTIMATED glasses shape: print the chosen one after measuring, tree supports"),
    "J_distance_rig_3m": (["rail_mount_3m", "rail_lcd_3m", "rail_mag_3m"], 1,
                          "distance test rig on the 3M safety glasses: rail over the brow guard (ticks = LCD distance from the eye), "
                          "sliding LCD pocket + magnifier ring, M2 screws lock them - print after measuring the brow guard"),
    "K_demo1128_per_glasses": (["srail_3m", "srail_lcd_3m", "elec_pod", "elec_lid"], 2,
                               "11/28 demo, ONE SET PER GLASSES (deaf + hearing = x2): side-shield rail held by 2 cable ties + sliding LCD "
                               "carriage (lock at the 120 mm tick) + electronics pod (Super Mini + battery + switch) and lid - no glasses measurements needed"),
    "L_lcd_arms_3to12cm": (["sbase_3m", "sarm_30_3m", "sarm_50_3m", "sarm_70_3m", "sarm_90_3m", "sarm_120_3m"], 1,
                           "swappable fixed LCD arms on the side-shield socket base (tied like plate K): LCD 3 / 5 / 7 / 9 / 12 cm "
                           "from the eye, cm number raised on each arm, M2 screw locks the arm - tree supports under the LCD pockets"),
    "M1_lcd_onepiece_3_5_7cm": (["sfixed_30_3m", "sfixed_50_3m", "sfixed_70_3m"], 1,
                                "ONE-PIECE LCD holders (tied side-shield plate + bar + LCD case, no joint): 3 / 5 / 7 cm from the eye - tree supports under the case"),
    "M2_lcd_onepiece_9_12cm": (["sfixed_90_3m", "sfixed_120_3m"], 1,
                               "ONE-PIECE LCD holders: 9 / 12 cm from the eye (12 cm = the 11/28 demo distance; print x2 for both glasses)"),
    "N1_toled_onepiece_3_5_7cm": (["tfixed_30_3m", "tfixed_50_3m", "tfixed_70_3m"], 1,
                                  "HEARING glasses, 11/28: ONE-PIECE transparent-OLED holders (tied side-shield plate + bar + bezel + driver tray): "
                                  "3 / 5 / 7 cm from the eye - glass slides in from the top, flex cable up - tree supports under the bezel and tray"),
    "N2_toled_onepiece_9_12cm": (["tfixed_90_3m", "tfixed_120_3m"], 1,
                                 "HEARING glasses: one-piece transparent-OLED holders 9 / 12 cm from the eye"),
    "E_bench_jig": (["jig_rail", "jig_display", "jig_lens", "jig_bs", "jig_coupon"], 1,
                    "optics bench test + fit coupon - print first"),
}

ROT = {
    "none": np.eye(3),
    "flip": np.diag([1.0, -1.0, -1.0]),                                       # 180 deg about x
    "side": np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]),             # +90 about x: y -> z
    "side_l": np.array([[1.0, 0, 0], [0, 0, 1.0], [0, -1.0, 0]]),           # -90 about x (mirrored temple)
    "lay": np.array([[0, 0, 1.0], [0, 1.0, 0], [-1.0, 0, 0]]),              # +90 about y: the +x end face on the bed
    "lay_r": np.array([[0, 0, -1.0], [0, 1.0, 0], [1.0, 0, 0]]),            # -90 about y: the -x (eye-side) face on the bed
}


def export(name: str, out: Path) -> Path:
    f, part, defs, _, _ = PARTS[name]
    p = out / f"{name}.stl"
    cmd = [OPENSCAD, "-o", str(p), "--export-format", "binstl", "-D", f'PART="{part}"']
    for k, v in defs.items():
        cmd += ["-D", f'{k}="{v}"' if isinstance(v, str) else f"{k}={str(v).lower() if isinstance(v, bool) else v}"]
    r = subprocess.run(cmd + [str(CAD / f)], capture_output=True, text=True)
    if r.returncode or "WARNING" in r.stderr or "ERROR" in r.stderr:
        raise RuntimeError(f"{name}: {r.stderr[-800:]}")
    return p


def read_stl(p: Path) -> np.ndarray:
    b = p.read_bytes()
    n = struct.unpack("<I", b[80:84])[0]
    a = np.frombuffer(b[84:84 + n * 50], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    return a["v"].reshape(-1, 3, 3).astype(np.float64)


def write_stl(p: Path, tris: np.ndarray):
    tris = tris.astype(np.float32)
    nrm = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    rec = np.zeros(len(tris), dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    rec["n"], rec["v"] = nrm, tris.reshape(-1, 9)
    p.write_bytes(b"VoVi glasses plate".ljust(80, b" ") + struct.pack("<I", len(tris)) + rec.tobytes())


def disc(cx, cy, r=6.0, h=0.4, n=32) -> np.ndarray:
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    rim = np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1)
    t = []
    for i in range(n):
        p0, p1 = rim[i], rim[(i + 1) % n]
        t += [[[cx, cy, 0], [p1[0], p1[1], 0], [p0[0], p0[1], 0]],              # bottom
              [[cx, cy, h], [p0[0], p0[1], h], [p1[0], p1[1], h]],              # top
              [[p0[0], p0[1], 0], [p1[0], p1[1], 0], [p1[0], p1[1], h]],        # side
              [[p0[0], p0[1], 0], [p1[0], p1[1], h], [p0[0], p0[1], h]]]
    return np.array(t, float)


def volume_area(t: np.ndarray) -> tuple[float, float]:
    v = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6
    a = (np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2).sum()
    return abs(v), a


def mass_g(v_mm3, a_mm2, shell=1.6, infill=0.2, density=1.24) -> float:
    """Printed mass: walls/top/bottom (shell mm) solid, the rest at the infill ratio."""
    shell_v = min(v_mm3, a_mm2 * shell / 2)
    return (shell_v + infill * max(0.0, v_mm3 - shell_v)) / 1000 * density


def oriented(name, out):
    t = read_stl(out / f"{name}.stl") @ ROT[PARTS[name][3]].T
    lo = t.reshape(-1, 3).min(0)
    t -= lo
    if PARTS[name][4]:                                                   # mouse ears at both ends
        v = t.reshape(-1, 3)
        base = v[v[:, 2] < 0.6]
        ears = [disc(*base[np.argmin(base[:, 0])][:2]), disc(*base[np.argmax(base[:, 0])][:2])]
        t = np.concatenate([t] + ears)
        lo = t.reshape(-1, 3).min(0)
        t -= [lo[0], lo[1], 0]
    v = t.reshape(-1, 3)
    if v[:, 1].max() > v[:, 0].max():                                    # long side along x: packs better
        t = t[..., [1, 0, 2]] * [1, -1, 1]                               # (x, y) -> (y, -x): a 90-deg turn
        t -= [0, t.reshape(-1, 3)[:, 1].min(), 0]
    return t


def pack(items, bed):
    """Shelf packing: tallest (in y) first, rows of GAP-separated parts."""
    items = sorted(items, key=lambda kv: -kv[1].reshape(-1, 3)[:, 1].max())
    placed, x, y, row_h = [], 0.0, 0.0, 0.0
    for name, t in items:
        w, d = t.reshape(-1, 3)[:, 0].max(), t.reshape(-1, 3)[:, 1].max()
        if w > bed or d > bed:
            raise RuntimeError(f"{name} ({w:.0f} x {d:.0f} mm) does not fit a {bed:.0f} mm bed")
        if x + w > bed:
            x, y, row_h = 0.0, y + row_h + GAP, 0.0
        if y + d > bed:
            raise RuntimeError(f"plate overflow at {name}: use --bed or split the plate")
        placed.append((name, t + [x, y, 0], (x, y, w, d)))
        x += w + GAP
        row_h = max(row_h, d)
    return placed


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bed", type=float, default=256.0, help="bed size, mm (X1 Carbon: 256)")
    a = ap.parse_args()
    parts_dir, plates_dir = CAD / "stl" / "parts", CAD / "stl" / "plates"
    parts_dir.mkdir(parents=True, exist_ok=True)
    plates_dir.mkdir(parents=True, exist_ok=True)
    for n in PARTS:
        export(n, parts_dir)
    rows = []
    for plate, (names, copies, what) in PLATES.items():
        placed = pack([(n, oriented(n, parts_dir)) for n in names], a.bed - 10)   # 5 mm margin each side
        tris = np.concatenate([t for _, t, _ in placed])
        # centre on the bed
        v = tris.reshape(-1, 3)
        tris += [(a.bed - v[:, 0].max()) / 2, (a.bed - v[:, 1].max()) / 2, 0]
        write_stl(plates_dir / f"{plate}.stl", tris)
        vol, area = volume_area(tris)
        g = mass_g(vol, area)
        h_max = tris.reshape(-1, 3)[:, 2].max()
        rows.append((plate, copies, what, len(names), g, h_max, v[:, 0].max(), v[:, 1].max()))
        print(f"{plate}: {len(names)} parts, {v[:, 0].max():.0f} x {v[:, 1].max():.0f} x {h_max:.0f} mm, ~{g:.0f} g")
    # time on the X1 Carbon, 0.20 mm Standard profile: small wall-heavy parts run ~28-40 g/h
    # (acceleration and minimum layer time limit it), + ~10 min for heating / leveling / calibration
    lines = ["| plate | prints | parts | footprint (mm) | height (mm) | filament / print | X1C time / print (est.) |",
             "|---|---|---|---|---|---|---|"]
    tot_g = tot_fast = tot_slow = 0.0
    for plate, copies, what, n, g, h, w, d in rows:
        fast, slow = g / 40 + 0.17, g / 28 + 0.17
        tot_g += g * copies
        tot_fast += fast * copies
        tot_slow += slow * copies
        lines.append(f"| `{plate}.stl` — {what} | ×{copies} | {n} | {w:.0f} × {d:.0f} | {h:.0f} | ~{g:.0f} g | "
                     f"{fast:.1f} h ~ {slow:.1f} h |")
    lines.append(f"| **total** | | | | | **~{tot_g:.0f} g** | **{tot_fast:.0f} h ~ {tot_slow:.0f} h** |")
    (plates_dir / "plates.md").write_text(
        f"# Plates (Bambu Lab X1 Carbon, {a.bed:.0f} × {a.bed:.0f} mm bed)\n\nEstimate from the part volumes (0.2 mm layers, 4 walls = 1.6 mm, "
        "20 % infill, PLA 1.24 g/cm³); the slicer gives the exact time.\n\n" + "\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
