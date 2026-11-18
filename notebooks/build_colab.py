"""Writes notebooks/train_recog_colab.ipynb with vovi_recog/train.py embedded (re-run after editing train.py).

    python notebooks/build_colab.py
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
# VoVi - ASL sign recognition training (Colab)

Trains the isolated-sign recogniser on the ASL Citizen keypoint packs and measures
**accuracy vs. vocabulary size (100 / 300 / 500 signs)** and **with vs. without face
features** (blendshapes + head pose). Test = ASL Citizen's held-out signers.

**Before running**
1. Upload `asl_kp_100.npz`, `asl_kp_300.npz`, `asl_kp_500.npz` (from `data/aslc_recog/`) to
   Google Drive folder **`MyDrive/VoVi/`**.
2. *Runtime > Change runtime type > T4 GPU*.
3. *Runtime > Run all*. Results are written to `MyDrive/VoVi/recog/` as each run finishes,
   so a disconnected session can simply be re-run: finished runs are skipped.

ASL Citizen licence: research use only - keep the packs and trained models private and
delete them after the research.
"""),
    py("!nvidia-smi -L\n!pip -q install onnx onnxscript onnxruntime"),
    py("""
from google.colab import drive
drive.mount('/content/drive')
import os, shutil
DRIVE = '/content/drive/MyDrive/VoVi'
os.makedirs(f'{DRIVE}/recog', exist_ok=True)
print(sorted(os.listdir(DRIVE)))
"""),
    md("## Training script (`vovi_recog/train.py`, embedded)"),
    py("%%writefile train.py\n" + code),
    md("""
## Settings
`RUNS`: (signs, extra train.py options, run name). Runs already in `MyDrive/VoVi/recog/` are skipped.

**Round 2 (head-worn camera)**: the hearing-viewpoint simulation (`vovi_eval/recog_viewpoint.py`) lost
15 points of top-1 when the camera shakes with the wearer's head. Two fixes, trained separately so their
effects can be told apart: `--jitter-aug` (train with per-frame camera shake) and `--stabilize` (per-frame
shoulder tracking: the input is re-aligned every frame). Round 1 runs (t100/300/500 with / without face)
are kept for reference. Time on a T4: ~10 min per 500-sign run.
"""),
    py("""
RUNS = [
    # round 1 (done): accuracy vs vocabulary, with / without face
    (100, "", "t100_face"), (100, "--no-face", "t100_noface"),
    (300, "", "t300_face"), (300, "--no-face", "t300_noface"),
    (500, "", "t500_face"), (500, "--no-face", "t500_noface"),
    # round 2: head-worn camera robustness
    (500, "--no-face --jitter-aug", "t500_noface_jit"),
    (500, "--no-face --jitter-aug --stabilize", "t500_noface_stab"),
    # round 3: larger vocabulary - 800 = 500 + 300 conversation words (by English word frequency),
    # 2731 = all ASL Citizen glosses. Upload asl_kp_800.npz / asl_kp_2731.npz when they exist.
    (800, "--no-face", "t800_noface"),
    (800, "--no-face --jitter-aug --stabilize", "t800_noface_stab"),
    (2731, "--no-face", "t2731_noface"),
]
EPOCHS = 80
for n in sorted({r[0] for r in RUNS}):    # local copy: much faster to read than Drive
    src = f'{DRIVE}/asl_kp_{n}.npz'
    if not os.path.exists(f'asl_kp_{n}.npz') and os.path.exists(src):
        shutil.copy(src, '.')
RUNS = [r for r in RUNS if os.path.exists(f'asl_kp_{r[0]}.npz')]   # packs not uploaded yet: skipped
"""),
    md("## Train"),
    py("""
import subprocess
for n, opts, name in RUNS:
    out = f"{DRIVE}/recog/{name}"
    if os.path.exists(f'{out}/metrics.json'):
        print('done already:', out); continue
    cmd = f"python train.py --data asl_kp_{n}.npz --out {out} --epochs {EPOCHS} {opts}"
    print('>>', cmd, flush=True)
    p = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in p.stdout:              # show the script's log (incl. ONNX export) in this cell
        if line.startswith('[train]'):
            print(line, end='', flush=True)
    if p.wait() != 0:
        raise RuntimeError(f'training failed: {cmd}')
"""),
    md("## Results"),
    py("""
import json, glob
import pandas as pd
rows = []
for f in sorted(glob.glob(f'{DRIVE}/recog/*/metrics.json')):
    m = json.load(open(f))
    rows.append({'run': f.split('/')[-2], 'signs': m['glosses'], 'face': m['face'],
                 'jitter_aug': m['args'].get('jitter_aug', False), 'stabilize': m['args'].get('stabilize', False),
                 'test_top1': m['test_top1'], 'test_top5': m['test_top5'],
                 'val_top1': m['val_top1'], 'best_epoch': m['best_epoch'], 'minutes': m['minutes']})
df = pd.DataFrame(rows).sort_values(['signs', 'face'])
df.to_csv(f'{DRIVE}/recog/summary.csv', index=False)
df
"""),
    py("""
import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(5, 3.5))
base = df[~df.jitter_aug & ~df.stabilize]          # round 1 runs only
for face, style in ((True, 'o-'), (False, 's--')):
    d = base[base.face == face]
    if len(d):
        ax.plot(d.signs, d.test_top1 * 100, style, label='with face' if face else 'hands + body only')
ax.set_xlabel('vocabulary size (signs)'); ax.set_ylabel('test top-1 accuracy (%)')
ax.set_xticks(sorted(base.signs.unique())); ax.grid(alpha=.3); ax.legend()
plt.tight_layout(); plt.savefig(f'{DRIVE}/recog/accuracy_vs_vocab.png', dpi=200)
"""),
    md("""
## Most confused signs (test, largest vocabulary with face)
"""),
    py("""
import numpy as np
run = df[df.face].sort_values('signs').run.iloc[-1] if df.face.any() else df.run.iloc[-1]
conf = np.load(f'{DRIVE}/recog/{run}/confusion.npy')
gl = __import__('torch').load(f'{DRIVE}/recog/{run}/model.pt', weights_only=False)['glosses']
off = conf.copy(); np.fill_diagonal(off, 0)
pairs = sorted(((off[i, j], gl[i], gl[j]) for i, j in zip(*np.nonzero(off))), reverse=True)[:20]
pd.DataFrame(pairs, columns=['count', 'true sign', 'predicted as'])
"""),
    md("""
Files in `MyDrive/VoVi/recog/<run>/`: `metrics.json` (accuracy + per-epoch log),
`model.pt`, `model.onnx` (for the HUD), `confusion.npy`. If `model.onnx` is missing, the log
above says why; convert locally with `python -m vovi_recog.train --export models/recog/*/model.pt`. Download the folder you want to
use into `models/recog/` of the project.
"""),
]

nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"provenance": []},
                                   "kernelspec": {"name": "python3", "display_name": "Python 3"}},
      "nbformat": 4, "nbformat_minor": 0}
out = ROOT / "notebooks" / "train_recog_colab.ipynb"
out.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
print(out)
