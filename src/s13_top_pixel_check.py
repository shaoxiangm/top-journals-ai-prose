"""Strict pixel check: top 15 rows and the outer 8-px border of every PNG must be pure background; report y_first (first row with any non-background pixel)."""
import os, json
import numpy as np
from PIL import Image
from oa_client import ROOT
names = ["fig1_vocab_evolution.png", "fig2_top_vs_standard.png", "fig3_linguistic_did.png", "fig4_homogenization_controlled.png",
         "fig5_citation_returns.png", "x_cover.png", "paper_page1_preview.png"]
res = []
for n in names:
    a = np.asarray(Image.open(os.path.join(ROOT, "figures", n)).convert("RGB")).astype(int); h, w, _ = a.shape
    bg = a[0, 0]; d = (np.abs(a - bg).max(2) > 0)
    border = np.zeros_like(d); b = 8
    border[:b] = border[-b:] = True; border[:, :b] = border[:, -b:] = True
    rows = np.where(d.any(1))[0]; y_first = int(rows[0]) if len(rows) else None
    r = dict(file=n, W=w, H=h, bg=[int(v) for v in bg], y_first=y_first, top15_nonbg_pixels=int(d[:15].sum()), border8_nonbg_pixels=int((d & border).sum()))
    r["pass"] = r["top15_nonbg_pixels"] == 0 and r["border8_nonbg_pixels"] == 0
    res.append(r)
    print(f"{n:38s} (W, H)=({w}, {h})  y_first={y_first}  top15_nonbg={r['top15_nonbg_pixels']}  border8_nonbg={r['border8_nonbg_pixels']}  {'PASS' if r['pass'] else 'FAIL'}")
json.dump(dict(all_pass=all(r["pass"] for r in res), figures=res), open(os.path.join(ROOT, "results", "top_pixel_check.json"), "w"), indent=1)
print("ALL PASS" if all(r["pass"] for r in res) else "FAIL")
