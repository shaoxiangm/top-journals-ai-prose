"""Step 10: independent consistency check.
(a) every macro in paper/metrics.tex is recomputed from its source file (results/ or data/) and compared string-for-string;
(b) every numeric cell in tables/*.tex is recomputed from its source CSV row;
(c) derived_summary.json is re-derived from raw CSVs; (d) every macro used in paper_v2.tex is defined;
(e) every bib entry was verified live (results/reference_verification.json) and DOIs are re-resolved now via doi.org/Crossref/OpenAlex."""
import os, re, json
import numpy as np, pandas as pd, requests
from oa_client import ROOT, MAILTO
R = os.path.join(ROOT, "results")
prov = json.load(open(os.path.join(R, "latex_provenance.json")))
fails, n = [], 0


def fmt(x, f):
    if f == "int": return f"{int(round(x)):,}"
    if f == "pct1": return f"{100 * x:.1f}"
    if f == "p": return "<0.001" if x < 0.001 else f"{x:.3f}"
    if f.startswith("s"): return f"{x:+.{int(f[1:])}f}"
    return f"{x:.{int(f)}f}"


def get(pv, col=None):
    p = os.path.join(ROOT, pv["file"])
    if pv.get("key"):
        x = json.load(open(p))
        for k in pv["key"]: x = x[k]
        return x
    d = pd.read_csv(p)
    for k, v in (pv.get("filt") or {}).items():
        d = d[d[k].isna()] if v == "__nan__" else d[d[k] == v]
    assert len(d) == 1, pv
    return d.iloc[0][col or pv["col"]]


tex = open(os.path.join(ROOT, "paper", "metrics.tex")).read()
defined = dict(re.findall(r"\\newcommand\{\\(\w+)\}\{(.*)\}", tex))
for name, pv in prov["macros"].items():
    n += 1
    if pv.get("fmt") == "bool":
        exp = "all" if get(pv) else "NOT all"
    else:
        exp = fmt(float(get(pv)), pv["fmt"]).replace("<", "$<$")
    if defined.get(name) != exp: fails.append(("macro", name, defined.get(name), exp))
for tname, rows in prov["tables"].items():
    t = open(os.path.join(ROOT, "tables", tname + ".tex")).read()
    body = t.split("\\midrule")[1].split("\\bottomrule")[0].strip().split("\\\\")
    body = [b.strip() for b in body if b.strip()]
    assert len(body) == len(rows), (tname, len(body), len(rows))
    for line, pv in zip(body, rows):
        cells = [c.strip() for c in line.split("&")]
        nums = re.findall(r"[+-]?\d[\d,]*\.?\d*", " ".join(cells[pv["lead"]:]).replace("$<$", "<"))
        exp = []
        for col, f in pv["cols"]:
            s = fmt(float(get(pv, col)), f)
            exp += re.findall(r"[+-]?\d[\d,]*\.?\d*", s)
        n += len(exp)
        if nums[:len(exp)] != exp: fails.append(("table", tname, nums, exp))
# derived summary re-derivation
H = pd.read_csv(os.path.join(R, "rq3_homogenization_shift.csv")); tr = H[H.measure == "trunc100"]; fu = H[H.measure == "full"]
pan = pd.read_csv(os.path.join(ROOT, "data", "journal_panel.csv")); st = pd.read_csv(os.path.join(R, "stratum_counts.csv"))
re_der = dict(n_cells=len(tr), trunc_sig_up=int((tr.lo > 0).sum()), trunc_sig_down=int((tr.hi < 0).sum()), full_sig_up=int((fu.lo > 0).sum()),
              full_sig_down=int((fu.hi < 0).sum()), mattr_sig_up=int((tr.mattr50_lo > 0).sum()), mattr_sig_down=int((tr.mattr50_hi < 0).sum()),
              num_sig_up=int((tr.numeric_density_lo > 0).sum()), num_sig_down=int((tr.numeric_density_hi < 0).sum()), n_panel=len(pan),
              n_top=int((pan.tier == "Top").sum()), n_std=int((pan.tier == "Standard").sum()), strata_min=int(st.n.min()), strata_max=int(st.n.max()), n_strata=len(st))
der = json.load(open(os.path.join(R, "derived_summary.json")))
for k, v in re_der.items():
    n += 1
    if der[k] != v: fails.append(("derived", k, der[k], v))
af = pd.read_parquet(os.path.join(ROOT, "data", "frozen", "features.parquet"))
for k, v in [("Nfinal", f"{len(af):,}"), ("Njanoct", f"{int(af.janoct.sum()):,}"), ("Nvenues", f"{af.source_id.nunique():,}")]:
    n += 1
    if defined[k] != v: fails.append(("dataset", k, defined[k], v))
paper = open(os.path.join(ROOT, "paper", "paper_v2.tex")).read()
used = set(re.findall(r"\\([A-Za-z]+)\{?\}?", paper)) & set(prov["macros"].keys())
undefined_used = [m for m in re.findall(r"\\([A-Z][A-Za-z]+)", paper) if m not in defined and m not in {"Large"}]
# references
ver = json.load(open(os.path.join(R, "reference_verification.json")))
bib = open(os.path.join(ROOT, "paper", "references.bib")).read()
keys = re.findall(r"@article\{(\w+),", bib); cited = set(k for c in re.findall(r"\\citep?\{([^}]+)\}", paper) for k in c.split(","))
live = {}
for k in keys:
    doi = ver[k]["doi"]
    r = requests.get(f"https://api.crossref.org/works/{doi}", params={"mailto": MAILTO}, timeout=60)
    if r.status_code == 200: live[k] = ("crossref", r.json()["message"]["title"][0])
    else:
        r = requests.get(f"https://api.openalex.org/works/doi:{doi}", params={"mailto": MAILTO}, timeout=60)
        live[k] = ("openalex", r.json().get("title") if r.status_code == 200 else None)
    if not live[k][1] or live[k][1].lower()[:40] != ver[k]["title"].lower()[:40]: fails.append(("reference", k, live[k], ver[k]["title"]))
out = dict(n_checked_values=n, n_macros=len(prov["macros"]), n_table_rows=sum(len(v) for v in prov["tables"].values()), n_failures=len(fails),
           failures=fails[:50], undefined_macros_used=sorted(set(undefined_used)), refs_in_bib=len(keys), refs_cited=sorted(cited),
           refs_cited_not_in_bib=sorted(cited - set(keys)), refs_live_verified={k: v[0] for k, v in live.items()})
json.dump(out, open(os.path.join(R, "consistency_check.json"), "w"), indent=1, default=str)
print(json.dumps({k: v for k, v in out.items() if k != "refs_cited"}, indent=1, default=str)[:3000])
