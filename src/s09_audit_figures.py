"""Step 9: automated border audit of every PNG in figures/ (outer 8-px frame must be one uniform background colour)."""
import os, glob, json
import numpy as np
from PIL import Image
from oa_client import ROOT
res = []
for fp in sorted(glob.glob(os.path.join(ROOT, "figures", "*.png"))):
    a = np.asarray(Image.open(fp).convert("RGB")).astype(int); h, w, _ = a.shape; b = 8
    frame = np.concatenate([a[:b].reshape(-1, 3), a[-b:].reshape(-1, 3), a[:, :b].reshape(-1, 3), a[:, -b:].reshape(-1, 3)])
    bg = frame[0]; bad = int((np.abs(frame - bg).max(1) > 0).sum())
    res.append(dict(file=os.path.basename(fp), width=w, height=h, aspect=round(w / h, 4), bg=list(map(int, bg)), nonuniform_border_pixels=bad, pass_=bad == 0))
    print(res[-1])
json.dump(dict(all_pass=all(r["pass_"] for r in res), figures=res), open(os.path.join(ROOT, "results", "figure_border_audit.json"), "w"), indent=1)
print("ALL PASS" if all(r["pass_"] for r in res) else "FAIL")
