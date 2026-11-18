"""Optics of the VoVi glasses display module (monocular, folded magnifier + beam splitter).

    python hardware/glasses/optics/optics.py                     # default: f 100 mm dia 30 lens, 1.5" OLED
    python hardware/glasses/optics/optics.py --f 50 75 100       # compare lenses
    python hardware/glasses/optics/optics.py --display 0.96 --write   # also write ../cad/params.scad

Light path (top view, right eye; x forward, y toward the nose, eye at the origin):

    OLED ──a──▶ 45° mirror ──b──▶ lens (f) ──c──▶ 45° beam splitter ──▶ eye
    (along the temple, +x)   (turns +y)          (reflects toward -x)   (s = beam splitter to eye)

The OLED sits slightly inside the lens focal length, so the eye sees a magnified virtual image
floating V mm away (thin-lens magnifier):
    display-lens path   d = a + b = f V / (f + V)
    field of view       FOV = 2 atan(W / 2 / d)          (W = active display width)
    lens diameter       D >= 2 e tan(FOV / 2) + eyebox  (e = c + s, lens to eye; eyebox = room
                                                         for the pupil to move without cropping)
    focus sensitivity   moving the OLED 1 mm changes V a lot -> the OLED holder must slide.
All formulas are first-order (thin lens, paraxial); the bench test decides the final distances.
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

DISPLAYS = {   # active area width x height (mm), pixels - check the seller's datasheet
    # board = PCB width (y): sets how wide the housing is (MEASURE yours)
    "1.5": {"name": 'Waveshare 1.5" RGB OLED (SSD1351)', "w": 27.0, "h": 27.0, "px": 128, "board": 40.0},
    "0.96": {"name": '0.96" mono OLED (SSD1306, KCF prototype)', "w": 21.7, "h": 10.9, "px": 128, "board": 27.0},
    "1.54": {"name": '1.54" 240x240 IPS LCD (ST7789)', "w": 27.7, "h": 27.7, "px": 240, "board": 40.0},
    "1.3": {"name": '1.3" 240x240 IPS LCD (ST7789)', "w": 23.4, "h": 23.4, "px": 240, "board": 30.0},
    "1.69": {"name": '1.69" 240x280 IPS LCD (ST7789, bought)', "w": 27.97, "h": 32.63, "px": 240, "board": 46.0},
}


def image_distance(f: float, d: float) -> float:
    """Virtual image distance (mm) for the display d mm from a lens of focal length f (d < f)."""
    return math.inf if d >= f else f * d / (f - d)


def design(f: float, V: float, W: float, px: int, s: float, lat: float, b: float, eyebox: float, H: float | None = None) -> dict:
    d = f * V / (f + V)
    fov = 2 * math.degrees(math.atan(W / 2 / d))
    c = lat - b
    e = c + s
    D = 2 * e * math.tan(math.radians(fov / 2)) + eyebox
    # ray bundle sizes (half-extents): at the mirror, rays from the display edge to the far lens
    # edge; at the beam splitter, only rays that still reach the eyebox (lens edge -> eyebox edge)
    R = D / 2
    t = (d - b) / d
    mirror_half = max(abs(W / 2 * (1 - t) + sg * R * t) for sg in (1, -1))
    bs_half = eyebox / 2 + s * math.tan(math.radians(fov / 2))   # every field angle still hits the eyebox
    # heights from the screen's height (a 240x280 panel is taller than wide)
    H = H or W
    vfov = 2 * math.degrees(math.atan(H / 2 / d))
    Rv = (2 * e * math.tan(math.radians(vfov / 2)) + eyebox) / 2
    mirror_hh = max(abs(H / 2 * (1 - t) + sg * Rv * t) for sg in (1, -1))
    bs_hh = eyebox / 2 + s * math.tan(math.radians(vfov / 2))
    D = max(D, 2 * Rv)
    return {"f": f, "d": d, "a": d - b, "b": b, "c": c, "e": e, "fov": fov, "D_min": D,
            "mirror": (2 * mirror_half * math.sqrt(2) + 2, 2 * mirror_hh + 2),
            "bs": (2 * bs_half * math.sqrt(2) + 2, 2 * bs_hh + 2),
            "px_per_deg": px / fov,
            "V_minus1": image_distance(f, d - 1), "V_plus1": image_distance(f, d + 1)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--f", type=float, nargs="+", default=[110.0], help="lens focal length(s), mm (bought: 5 cm biconvex, f ~11 cm)")
    ap.add_argument("--V", type=float, default=1500.0, help="where the image should float, mm (conversation)")
    ap.add_argument("--display", default="1.69", choices=list(DISPLAYS))
    ap.add_argument("--lens-d", type=float, default=50.0, help="lens diameter, mm (bought: 50)")
    ap.add_argument("--s", type=float, default=30.0,
                    help="beam splitter centre to eye, mm (a 36 mm plate at 45° is ~25 mm deep: clear the glasses lens ~12 mm from the eye)")
    ap.add_argument("--lat", type=float, default=None,
                    help="eye axis to the temple-side optical axis (mirror), mm; default: from --face")
    ap.add_argument("--face", type=float, default=38.0,
                    help="MEASURE: pupil to the side of your face (skin at the outer eye corner / temple), mm. "
                         "The housing's inner wall must stay outside it")
    ap.add_argument("--b", type=float, default=23.0,
                    help="mirror to lens, mm (lens close to the beam splitter keeps e and D small)")
    ap.add_argument("--eyebox", type=float, default=6.0)
    ap.add_argument("--board", type=float, default=46.0,
                    help="display board pocket width, mm (default: the display's board; the CAD uses 46 = loose)")
    ap.add_argument("--write", action="store_true", help="write ../cad/params.scad for the first --f")
    a = ap.parse_args()
    disp = DISPLAYS[a.display]
    half_house = (a.board or disp["board"]) / 2 + 1.6 + 0.35 + 2.0   # carriage wall + clearance + housing wall
    lat_min = a.face + 2 + half_house                          # 2 mm air gap to the skin
    if a.lat is None:
        a.lat = lat_min
    elif a.lat < lat_min:
        print(f"!! --lat {a.lat:.0f}: the housing would touch the face (needs >= {lat_min:.0f} for --face {a.face:.0f})")
    print(f"display: {disp['name']}  active {disp['w']} x {disp['h']} mm, {disp['px']} px wide")
    print(f"image floats at V = {a.V / 1000:.1f} m, beam splitter {a.s:.0f} mm from the eye, "
          f"optical axis {a.lat:.0f} mm beside the eye (face {a.face:.0f} mm + half housing {half_house:.0f} mm + 2)\n")
    print(f"{'f':>5} {'d=a+b':>7} {'a':>6} {'b':>5} {'c':>5} {'e':>5} {'FOV':>6} {'px/deg':>7} {'D min':>6}  "
          f"{'display -1 mm':>13} {'+1 mm':>8}")
    rows = []
    for f in a.f:
        r = design(f, a.V, disp["w"], disp["px"], a.s, a.lat, a.b, a.eyebox, disp["h"])
        rows.append(r)
        ok = "ok" if r["D_min"] <= a.lens_d else f"> {a.lens_d:.0f} mm lens!"
        fmt = lambda v: "inf" if math.isinf(v) else f"{v / 1000:.2f} m"   # noqa: E731
        print(f"{f:5.0f} {r['d']:7.1f} {r['a']:6.1f} {r['b']:5.1f} {r['c']:5.1f} {r['e']:5.1f} "
              f"{r['fov']:5.1f}° {r['px_per_deg']:7.1f} {r['D_min']:5.1f} {ok:>4}  "
              f"{fmt(r['V_minus1']):>13} {fmt(r['V_plus1']):>8}")
        print(f"      mirror >= {r['mirror'][0]:.0f} x {r['mirror'][1]:.0f} mm (along 45° x height), "
              f"beam splitter >= {r['bs'][0]:.0f} x {r['bs'][1]:.0f} mm; the splitter's near edge reaches "
              f"y = {-r['bs'][0] / 2 / math.sqrt(2):.1f}, the lens holder ends at y = {-(a.lat - r['b']) + 4.25:.1f} (eye axis 0)")
        if r["a"] < 15:
            print(f"      a = {r['a']:.1f} mm is too short for the display board: lower --b")
    print("\n'display -1 / +1 mm': where the image floats if the OLED is 1 mm closer to / farther from the lens")
    print("-> make the OLED slide +-10 mm along the temple and lock it with a screw.")
    if a.write:
        r = rows[0]
        out = Path(__file__).resolve().parents[1] / "cad" / "params.scad"
        out.write_text(
            "// generated by hardware/glasses/optics/optics.py - edit there, not here\n"
            f"// {disp['name']}, f {r['f']:.0f} mm, image at {a.V / 1000:.1f} m, FOV {r['fov']:.1f} deg\n"
            f"lens_f = {r['f']:.2f};\nlens_d = {a.lens_d:.2f};\n"
            f"path_a = {r['a']:.2f};   // OLED -> mirror\npath_b = {r['b']:.2f};   // mirror -> lens\n"
            f"path_c = {r['c']:.2f};   // lens -> beam splitter\nbs_to_eye = {a.s:.2f};\n"
            f"axis_lat = {a.lat:.2f};  // eye axis -> temple-side optical axis\n"
            f"disp_active = [{disp['w']:.2f}, {disp['h']:.2f}];\n"
            f"mirror_min = [{r['mirror'][0]:.1f}, {r['mirror'][1]:.1f}];   // along 45°, height\n"
            f"bs_min = [{r['bs'][0]:.1f}, {r['bs'][1]:.1f}];\n", encoding="utf-8")
        print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
