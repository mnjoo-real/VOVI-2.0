"""AI-Hub importer on a synthetic sample (no dataset needed).

    .venv/bin/python -m tests.test_aihub      (or: pytest tests/)
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np


def test_convert_and_render():
    from vovi_hud.sign import aihub
    from vovi_hud.sign.dictionary import SignDictionary
    from vovi_hud.sign.svgrender import PRESETS, SvgRenderer

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        subprocess.run([sys.executable, str(Path(__file__).with_name("fake_aihub.py")), str(tmp / "src")], check=True)
        written = aihub.convert(tmp / "src", out_dir=tmp / "signs")
        assert len(written) == 1
        d = SignDictionary(tmp / "signs").load()
        assert d.word_index["생각"] == "생각1"                    # lemma without the homonym number
        clip = d.clips["생각1"]
        assert abs(clip.duration - (1.2 + 2 * aihub.PAD_S)) < 0.1  # morpheme span + padding
        f = clip.frames[0]
        assert np.allclose(f["pose"][11, :2], [0.5, 0], atol=0.05)   # signer's left shoulder at +0.5
        assert all(fr["lh"] is not None for fr in clip.frames)       # 5-frame dropout interpolated
        mid = clip.frames[len(clip.frames) // 2]
        assert mid["rh"][0][1] < -0.1                              # right hand raised to the chin
        assert mid["nmm"]["browInnerUp"] > 0.5                     # brows raised during the sign
        assert mid["nmm"].get("jawOpen", 0) < 0.1                  # mouth stays at rest
        svg = SvgRenderer().to_svg(mid, PRESETS["sketch"])
        assert 'fill="#4a90e2"' in svg and 'opacity="0.75"' in svg  # palm facing the viewer is filled


if __name__ == "__main__":
    test_convert_and_render()
    print("ok")
