# fig05 device renders (Watch / HUD / Glasses)

OpenSCAD (manifold backend) exports each design as a coloured 3MF, three.js renders it on the slide background (#222).

```bash
mkdir -p models out && npm install three@0.170.0
openscad --backend manifold -o models/watch.3mf   -D OPEN=70 ../../../../hardware/watch/cad/vovi_watch.scad
openscad --backend manifold -o models/watch_toled.3mf -D OPEN=70 -D TOLED=true ../../../../hardware/watch/cad/vovi_watch.scad   # transparent OLED look
openscad --backend manifold -o models/hud.3mf     ../../../../hardware/hud/cad/vovi_hud.scad
# from hardware/glasses/cad (ARM_D=30: the 3 cm arm, the reference look)
openscad --backend manifold -o models/deaf.3mf    -D 'VARIANT="deaf"'    -D 'DISPLAY="lcd_side_fixed"'   -D ARM_D=30 -D HEAD=false glasses_3m.scad
openscad --backend manifold -o models/hearing.3mf -D 'VARIANT="hearing"' -D 'DISPLAY="toled_side_fixed"' -D ARM_D=30 -D HEAD=false glasses_3m.scad
node server.js   # then open http://localhost:8765/?m=hud&v=main&save=hud_front.png  (m = watch|hud|deaf|hearing, v = main|back)
                 # and http://localhost:8765/compose.html for slide_composite.png
```
The HUD screen UI and the watch screen are drawn in index.html (layout from hardware/hud/HUD Design.jpg); avatar.png = hardware/glasses/avatar_neon_preview.png.

Translucent body (how it is worn): add `&body=1&v=body&z=<zoom>` (watch_toled z=2.0, glasses z=0.92) — a procedural head / forearm
from body.js (SDF -> surface nets, x-ray skin shader), in the CAD coordinates. `compose.html?body=1` -> slide_composite_body.png.

White slides: add `&theme=light` to every URL (dark black-PLA parts, dark UI ink, files end in `_white`), e.g. `compose.html?body=1&theme=light`.
Screens are blank by default; add `&ui=1` to draw the HUD / watch UI (arrows, avatar, caption).
Front views (flat person silhouette wearing the 3D device, orthographic): `/?m=deaf|hearing|watch_toled|hud&front=1&w=1200&h=1240` + `&theme=light&bg=%232a2a2a&sil=%23ffffff` (dark) or `&bg=%23ffffff&sil=%232a2a2a` (white) -> 05_why_glasses/front/.
