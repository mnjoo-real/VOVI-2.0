"""Writes notebooks/train_ksl_colab.ipynb (KSL recognition) with vovi_recog/train.py embedded.

    python notebooks/build_colab_ksl.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
code = (ROOT / "vovi_recog" / "train.py").read_text(encoding="utf-8")


def md(s):
    return {"cell_type": "markdown", "metadata": {}, "source": s.strip("\n").splitlines(keepends=True)}


def py(s):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": s.strip("\n").splitlines(keepends=True)}


cells = [
    md("""
# VoVi - KSL sign recognition training (Colab)

Trains the isolated-sign recogniser on KSL packs made by `python -m vovi_recog.ksl --pack 300 880`:
**train** = AI-Hub 「수어 영상」 word keypoints (REAL signers, 5 camera views), **val / test** = the
공유마당 「일상생활 수어」 videos of the same words - a signer *and* a tracker (MediaPipe, as in the
live camera) the model never saw. Pack names: `ksl_kp_<signs>_s<AI-Hub signers>.npz`, so the table
below shows **accuracy vs. number of training signers**.

**Before running**
1. Upload the packs from `data/ksl_recog/` to Google Drive folder **`MyDrive/VoVi/ksl/`**.
2. *Runtime > Change runtime type > T4 GPU*, then *Runtime > Run all*.
3. Each pack is trained once; results go to `MyDrive/VoVi/ksl/runs/<pack>/` (re-running skips finished
   ones). Download the best run's folder into the project as `models/recog/ksl/` - the HUD uses it for
   `--lang ko`.

AI-Hub licence: no redistribution - keep the packs and models in your own Drive only.
"""),
    py("!nvidia-smi -L\n!pip -q install onnx onnxscript onnxruntime"),
    py("""
from google.colab import drive
drive.mount('/content/drive')
import os, glob, shutil
DRIVE = '/content/drive/MyDrive/VoVi/ksl'
os.makedirs(f'{DRIVE}/runs', exist_ok=True)
PACKS = sorted(glob.glob(f'{DRIVE}/ksl_kp_*.npz'))
print([os.path.basename(p) for p in PACKS])
"""),
    md("## Training script (`vovi_recog/train.py`, embedded)"),
    py("%%writefile train.py\n" + code),
    md("""
## Settings
Same model as the ASL recogniser, no face channel (AI-Hub keypoints have no blendshapes). Augmentation for an
unseen signer / tracker / head-worn camera: `--kp-noise 0.02` (keypoint noise), `--yaw-aug` (turned signer),
`--stabilize` (per-frame shoulder frame). ~1-3 min per run on a T4 for one signer, longer with more.
"""),
    py("""
OPTS = "--no-face --stabilize --kp-noise 0.02 --yaw-aug"
EPOCHS = 80
WORKERS = max(2, (os.cpu_count() or 2) - 1)   # data loading (augmentation) is the bottleneck, not the GPU
print('CPU cores:', os.cpu_count(), '-> data workers:', WORKERS)
"""),
    md("## Train"),
    py("""
import subprocess
for src in PACKS:
    name = os.path.basename(src)[:-4]
    out = f"{DRIVE}/runs/{name}"
    if os.path.exists(f'{out}/metrics.json'):
        print('done already:', out); continue
    if not os.path.exists(os.path.basename(src)):
        shutil.copy(src, '.')                    # local copy: faster than Drive
    cmd = f"python train.py --data {os.path.basename(src)} --out {out} --epochs {EPOCHS} --workers {WORKERS} {OPTS}"
    print('>>', cmd, flush=True)
    p = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in p.stdout:
        if line.startswith('[train]'):
            print(line, end='', flush=True)
    if p.wait() != 0:
        raise RuntimeError(f'training failed: {cmd}')
"""),
    md("## Results (val / test = unseen 공유마당 signer)"),
    py("""
import json, re
import pandas as pd
rows = []
for f in sorted(glob.glob(f'{DRIVE}/runs/*/metrics.json')):
    m = json.load(open(f)); name = f.split('/')[-2]
    k = re.search(r'_s(\\d+)$', name)
    rows.append({'run': name, 'signs': m['glosses'], 'signers': int(k.group(1)) if k else None,
                 'train_clips': m['videos']['train'], 'test_top1': m['test_top1'], 'test_top5': m['test_top5'],
                 'val_top1': m['val_top1'], 'best_epoch': m['best_epoch'], 'minutes': m['minutes']})
df = pd.DataFrame(rows).sort_values(['signs', 'signers'])
df.to_csv(f'{DRIVE}/runs/summary.csv', index=False)
df
"""),
    py("""
import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(5, 3.5))
for n, d in df.groupby('signs'):
    ax.plot(d.signers, d.test_top1 * 100, 'o-', label=f'{n} signs top-1')
    ax.plot(d.signers, d.test_top5 * 100, 'o:', alpha=.6, label=f'{n} signs top-5')
ax.set_xlabel('AI-Hub signers in training'); ax.set_ylabel('accuracy on an unseen signer (%)')
ax.grid(alpha=.3); ax.legend(fontsize=8); plt.tight_layout()
plt.savefig(f'{DRIVE}/runs/accuracy_vs_signers.png', dpi=200)
"""),
]

nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"provenance": []},
                                   "kernelspec": {"name": "python3", "display_name": "Python 3"}},
      "nbformat": 4, "nbformat_minor": 0}
out = ROOT / "notebooks" / "train_ksl_colab.ipynb"
out.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
print(out)
