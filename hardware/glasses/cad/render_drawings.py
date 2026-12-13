"""Assembly drawings of the deaf user's glasses for slides: hardware/glasses/drawings/*.png

    .venv/bin/python hardware/glasses/cad/render_drawings.py          (needs openscad)

Renders glasses_assembled.scad with OpenSCAD, then adds English labels / dimensions with Pillow.
Label positions come from the 3-D coordinates (params.scad / module_geom.scad), projected with the
same camera, so they follow the design when it changes.
"""
from __future__ import annotations

import math
import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

CAD = Path(__file__).resolve().parent
OUT = CAD.parent / "drawings"
FONT = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
FOV = 22.5                                   # OpenSCAD default (vertical, degrees)
IPD = 61.0


def geom() -> dict:
    """Numbers from params.scad + module_geom.scad (via an OpenSCAD echo)."""
    probe = OUT / "_probe.scad"
    probe.write_text(f'include <{CAD}/params.scad>\ninclude <{CAD}/module_geom.scad>\n'
                     'echo(G=[rear_x, disp_x, bs_x, lens_y, ax_y, in_w, z_lo, top_z, wall, path_a, path_b, '
                     'path_c, lens_f, lens_d, bs_to_eye]);\ncube(1);\n')
    r = subprocess.run(["openscad", "-o", str(OUT / "_probe.stl"), str(probe)], capture_output=True, text=True)
    for f in (probe, OUT / "_probe.stl"):
        f.unlink(missing_ok=True)
    v = [float(x) for x in re.search(r"G = \[([^\]]*)\]", r.stderr).group(1).split(",")]
    k = "rear_x disp_x bs_x lens_y ax_y in_w z_lo top_z wall path_a path_b path_c lens_f lens_d bs_to_eye".split()
    g = dict(zip(k, v))
    for line in (CAD / "params.scad").read_text().splitlines():
        if "FOV" in line:
            g["fov"] = float(re.search(r"FOV ([\d.]+)", line).group(1))
    return g


def render(name: str, size, camera: str, ortho: bool = False, **defs) -> Image.Image:
    out = OUT / f"_{name}.png"
    cmd = ["openscad", "-o", str(out), f"--imgsize={size[0]},{size[1]}", f"--camera={camera}",
           "--colorscheme=Tomorrow"] + (["--projection=o"] if ortho else [])
    for k, v in defs.items():
        v = str(v).lower() if isinstance(v, bool) else v
        cmd += ["-D", f'{k}={v}' if not isinstance(v, str) or v in ("true", "false") else f'{k}="{v}"']
    subprocess.run(cmd + [str(CAD / "glasses_assembled.scad")], check=True, capture_output=True)
    im = Image.open(out).convert("RGB")
    out.unlink()
    return im


class Persp:
    """OpenSCAD vector camera (eye, center), z up -> pixel."""

    def __init__(self, eye, center, size):
        self.e = np.array(eye, float)
        f = np.array(center, float) - self.e
        self.f = f / np.linalg.norm(f)
        r = np.cross(self.f, [0, 0, 1])
        self.r = r / np.linalg.norm(r)
        self.u = np.cross(self.r, self.f)
        self.W, self.H = size
        self.t = math.tan(math.radians(FOV / 2))

    def __call__(self, p):
        d = np.array(p, float) - self.e
        z = d @ self.f
        return (self.W / 2 + (d @ self.r) / z / self.t * self.H / 2,
                self.H / 2 - (d @ self.u) / z / self.t * self.H / 2)


class Ortho:
    """Gimbal camera, orthographic: view "top" (x right, y up) or "side" (x right, z up)."""

    def __init__(self, center, dist, size, view):
        self.c, self.W, self.H, self.view = center, *size, view
        self.s = self.H / (2 * dist * math.tan(math.radians(FOV / 2)))

    def __call__(self, p):
        a, b = (0, 1) if self.view == "top" else (0, 2)
        return self.W / 2 + (p[a] - self.c[a]) * self.s, self.H / 2 - (p[b] - self.c[b]) * self.s


def font(n):
    return ImageFont.truetype(FONT, n, index=6 if n >= 40 else 2)       # Bold / Medium


INK, MUTED, ACCENT, RED = (30, 33, 38), (95, 100, 110), (214, 101, 18), (210, 35, 30)


def badge(dr, xy, n, r=26):
    x, y = xy
    dr.ellipse([x - r, y - r, x + r, y + r], fill=ACCENT, outline="white", width=4)
    t = str(n)
    f = font(30)
    w = dr.textlength(t, font=f)
    dr.text((x - w / 2, y - 19), t, fill="white", font=f)


def callout(dr, target, label_xy, n, text=None, sub=None, side=None):
    """Leader line from a 3-D point (projected) to a numbered badge (+ text left / right of it)."""
    dr.line([target, label_xy], fill=INK, width=3)
    dr.ellipse([target[0] - 7, target[1] - 7, target[0] + 7, target[1] + 7], fill=INK)
    badge(dr, label_xy, n)
    if text:
        left = label_xy[0] < target[0] if side is None else side == "left"
        f = font(34)
        w = dr.textlength(text, font=f)
        x = label_xy[0] - 40 - w if left else label_xy[0] + 40
        dr.text((x, label_xy[1] - 22), text, fill=INK, font=f)
        if sub:
            fs = font(26)
            ws = dr.textlength(sub, font=fs)
            dr.text((label_xy[0] - 40 - ws if left else x, label_xy[1] + 18), sub, fill=MUTED, font=fs)


def dim(dr, a, b, text, off=(0, 0), vertical=False):
    """Dimension line between two pixel points with end ticks and a centred label."""
    a = (a[0] + off[0], a[1] + off[1])
    b = (b[0] + off[0], b[1] + off[1])
    dr.line([a, b], fill=MUTED, width=3)
    for p in (a, b):
        if vertical:
            dr.line([(p[0] - 12, p[1]), (p[0] + 12, p[1])], fill=MUTED, width=3)
        else:
            dr.line([(p[0], p[1] - 12), (p[0], p[1] + 12)], fill=MUTED, width=3)
    f = font(30)
    w = dr.textlength(text, font=f)
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    if vertical:
        dr.rectangle([m[0] + 14, m[1] - 20, m[0] + 22 + w, m[1] + 20], fill=(248, 248, 248))
        dr.text((m[0] + 18, m[1] - 18), text, fill=INK, font=f)
    else:
        dr.rectangle([m[0] - w / 2 - 6, m[1] - 44, m[0] + w / 2 + 6, m[1] - 8], fill=(248, 248, 248))
        dr.text((m[0] - w / 2, m[1] - 44), text, fill=INK, font=f)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    g = geom()
    yR = -IPD / 2                                            # right pupil (module coordinates + yR)
    ay = g["ax_y"] + yR                                      # optical axis along the temple
    outer = g["ax_y"] - g["in_w"] / 2 - g["wall"] + yR       # module outer wall
    mod_len = g["bs_x"] + g["in_w"] / 2 + 2 * g["wall"] - g["rear_x"]
    mod_h = g["top_z"] - g["z_lo"] + 2 * g["wall"]
    mod_w = g["in_w"] + 2 * g["wall"]
    P = {                                                    # parts, world coordinates (mm)
        "frame": (20, 0, 31), "temple": (-75, IPD / 2 + 10, 31), "nose": (10, -8.5, -6),
        "lid": (-30, ay, g["top_z"] + g["wall"]), "housing": (-10, ay - mod_w / 2, -10),
        "splitter": (g["bs_x"] + 4, yR - 4, 8), "pupil": (0, yR, 0),
        "pod": (g["rear_x"] + 30, outer - 3 - 17.5, 6), "lcd": (g["disp_x"], ay, 0),
        "mirror": (g["bs_x"], ay, 0), "lens": (g["bs_x"], g["lens_y"] + yR, 0),
        "usb": (g["rear_x"] + 53, outer - 12, -5),
    }

    # ---------------------------------------------------------------- 1. hero (front right, closed)
    S = (2000, 1500)
    eye, ctr = (430, -260, 250), (-25, -40, -5)
    hero = render("hero", S, ",".join(map(str, eye + ctr)), VIEW="closed", HEAD=False)
    pj = Persp(eye, ctr, S)
    dr = ImageDraw.Draw(hero)
    items = [  # key, badge position (px), text, sub
        ("frame", (1500, 230), "3D-printed frame", "brow bar · keeps the line of sight clear"),
        ("lid", (650, 230), "Display module", f"length {mod_len:.0f} mm · one eye"),
        ("pod", (110, 430), "Electronics pod", "XIAO ESP32S3 + 500 mAh + switch"),
        ("splitter", (1530, 1080), "Half mirror", "screen overlaid on the real view"),
        ("pupil", (1750, 820), "Right eye", None),
        ("nose", (1750, 560), "Nose pad", None),
        ("usb", (300, 1100), "USB-C charging", None),
    ]
    for i, (k, xy, t, sub) in enumerate(items, 1):
        callout(dr, pj(P[k]), xy, i, t, sub, side="right" if xy[0] < 400 and k == "pod" else None)
    hero.save(OUT / "glasses_assembled_3d.png")

    # ---------------------------------------------------------------- 2. top view, lid off: light path
    S2 = (2000, 1220)
    c2, d2 = (-12, -52, 0), 430
    top = render("top", S2, f"{c2[0]},{c2[1]},{c2[2]},0,0,0,{d2}", True, VIEW="cutaway", HEAD=False)
    po = Ortho(c2, d2, S2, "top")
    dr = ImageDraw.Draw(top)
    for k, xy, t, sub in [
        ("lcd", (420, 420), "LCD 1.69\" 240×280", "on the focus-adjust slide"),
        ("mirror", (1500, 1130), "45° mirror", None),
        ("lens", (1640, 820), f"Convex lens f {g['lens_f']:.0f} mm", f"diameter {g['lens_d']:.0f} mm"),
        ("splitter", (1640, 300), "Half mirror (45°)", None),
        ("pupil", (900, 300), "Eye", None),
    ]:
        callout(dr, po(P[k]), xy, None or {"lcd": 1, "mirror": 2, "lens": 3, "splitter": 4, "pupil": 5, "pod": 6}[k], t, sub,
                side="right" if k == "lcd" else None)
    # light path lengths
    a0, a1 = po((g["disp_x"], ay, 0)), po((g["bs_x"], ay, 0))
    dim(dr, a0, a1, f"a = {g['path_a']:.1f} mm", off=(0, 70))
    b0, b1, c1 = po((g["bs_x"], ay, 0)), po((g["bs_x"], g["lens_y"] + yR, 0)), po((g["bs_x"], yR, 0))
    dim(dr, b0, b1, f"b = {g['path_b']:.0f}", off=(150, 0), vertical=True)
    dim(dr, b1, c1, f"c = {g['path_c']:.1f}", off=(150, 0), vertical=True)
    dim(dr, po((0, yR, 0)), c1, f"{g['bs_to_eye']:.0f} mm", off=(0, -70))
    f = font(30)
    dr.text((60, 50), "Red line = light path: LCD → mirror → lens → half mirror → eye", fill=RED, font=f)
    dr.text((60, 95), f"Virtual image: 1.5 m in front of the eye · field of view {g.get('fov', 15.5):.1f}°", fill=MUTED, font=f)
    top.save(OUT / "glasses_top_lightpath.png")

    # ---------------------------------------------------------------- 3. side view (from the right) + size
    S3 = (2000, 1000)
    c3, d3 = (-30, 0, 0), 470
    side = render("side", S3, f"{c3[0]},{c3[1]},{c3[2]},90,0,0,{d3}", True, VIEW="closed", HEAD=False)
    ps = Ortho(c3, d3, S3, "side")
    dr = ImageDraw.Draw(side)
    x0, x1 = g["rear_x"], g["bs_x"] + g["in_w"] / 2 + 2 * g["wall"]
    zb, zt = g["z_lo"] - g["wall"], g["top_z"] + g["wall"]
    dim(dr, ps((x0, 0, zb)), ps((x1, 0, zb)), f"{mod_len:.0f} mm", off=(0, 90))
    dim(dr, ps((x1, 0, zb)), ps((x1, 0, zt)), f"{mod_h:.0f} mm", off=(60, 0), vertical=True)
    callout(dr, ps((P["pod"][0], 0, P["pod"][2])), (560, 130), 1, "Electronics pod", "outer side of module · cable tie")
    callout(dr, ps((-104, 0, -12)), (420, 820), 2, "Ear hook", None, side="right")
    side.save(OUT / "glasses_side.png")

    # ---------------------------------------------------------------- 4. one slide: all three
    W, H = 3840, 2160
    sheet = Image.new("RGB", (W, H), (248, 248, 248))
    sheet.paste(hero.resize((2160, 1620)), (0, 330))
    sheet.paste(top.resize((1640, 1000)), (2180, 190))
    sheet.paste(side.resize((1640, 820)), (2180, 1300))
    dr = ImageDraw.Draw(sheet)
    dr.text((90, 80), "VoVi Deaf user's glasses — full assembly", fill=INK, font=font(84))
    dr.text((95, 200), "Single-eye (right) version · 3D-printed frame + display module + electronics pod",
            fill=MUTED, font=font(40))
    for (x, y), t in [((2200, 120), "Top view (lid off): optical path"), ((2200, 1250), "Side view: dimensions")]:
        dr.text((x, y), t, fill=INK, font=font(40))
    dr.line([(2170, 150), (2170, 2100)], fill=(220, 220, 225), width=3)
    sheet.save(OUT / "glasses_assembly_sheet.png")
    print("wrote", *sorted(p.name for p in OUT.glob("*.png")))


if __name__ == "__main__":
    main()
