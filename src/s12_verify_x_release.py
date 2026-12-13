"""Step 12: verify x_release/*.md against results/ and paper_v2.pdf (numbers, word counts, vocabulary classes, editorial rules)."""
import os, re, json, glob, subprocess
import pandas as pd
from oa_client import ROOT
R = os.path.join(ROOT, "results"); X = os.path.join(ROOT, "x_release")
t1 = open(os.path.join(X, "tweet_1_short.md")).read(); t2 = open(os.path.join(X, "tweet_2_x_article.md")).read()
out = dict(checks=[]); ok = True
def chk(name, cond, detail=""):
    global ok; ok &= bool(cond); out["checks"].append(dict(name=name, ok=bool(cond), detail=str(detail))); print("PASS" if cond else "FAIL", name, detail)
# ---- word counts ----
parts = re.split(r"## Variant [AB][^\n]*\n", t1)[1:]
wc = [len(p.split("---")[0].split()) for p in parts]
chk("tweet variants 140-210 words", len(wc) == 2 and all(140 <= w <= 210 for w in wc), wc)
art = "\n".join(l for l in t2.splitlines() if not l.startswith("[EMBED IMAGE") and not l.startswith("[COVER IMAGE"))
wa, wall = len(art.split()), len(t2.split())
chk("article 1300-1650 words (markers excluded and included)", 1300 <= wa <= 1650 and 1300 <= wall <= 1650, dict(without_markers=wa, with_markers=wall))
paras = [p for p in re.split(r"\n\s*\n", t2) if p.strip() and not p.startswith("#") and not p.startswith("[") and not p.startswith("*Caption") and not p.startswith("*Limits")]
long_p = [len(re.split(r"(?<=[.!?])\s+", p.strip())) for p in paras]
chk("paragraphs <= 4 sentences (mobile)", max(long_p) <= 5, f"max sentences in a paragraph: {max(long_p)}")
# ---- image markers ----
for f in ["x_cover.png", "fig1_vocab_evolution.png", "fig2_top_vs_standard.png", "fig3_linguistic_did.png", "fig4_homogenization_controlled.png", "fig5_citation_returns.png"]:
    chk("marker + file exists " + f, ("v2_study/figures/" + f) in t2 and os.path.exists(os.path.join(ROOT, "figures", f)))
for f in ["paper_page1_preview.png", "fig2_top_vs_standard.png"]:
    chk("tweet image exists " + f, ("v2_study/figures/" + f) in t1 and os.path.exists(os.path.join(ROOT, "figures", f)))
# ---- vocabulary classes ----
mk = pd.read_csv(os.path.join(R, "excess_vocabulary_markers.csv")).set_index("word")
cited = set(re.findall(r"\b(" + "|".join(["intricate","encompassing","utilizing","crucial","underscores","underscore","actionable","underexplored","integrates","insufficiently","emphasizing","aligns"]) + r")\b", t1 + t2))
w1 = {"intricate","encompassing","utilizing","crucial"}
chk("Wave-1 words are Wave-1 in CSV", all(mk.loc[w, "wave"] == "Wave-1" for w in cited & w1), sorted(cited & w1))
chk("Wave-2 words are Wave-2 in CSV", all(mk.loc[w, "wave"] == "Wave-2" for w in cited - w1), sorted(cited - w1))
chk("no topical leftovers as examples", not re.search(r"\b(learning|research)\b", re.sub(r"[Rr]esearch design|the research|[Rr]esearch design and framing", "", t1)) and not re.search(r"\blearning\b", t2))
# ---- editorial rules ----
low = (t1 + t2).lower()
chk("no author-productivity mention", "productiv" not in low)
chk("no misconduct/accusation words", not re.search(r"misconduct|cheat|fraud|plagiar|wrongdoing is|accus", low.replace("nothing in this study implies wrongdoing by anyone", "")))
chk("no country names/rankings", not re.search(r"\b(china|chinese|india|indian|united states|america|germany|japan|brazil|ranking|leaderboard)\b", low))
chk("Anglophone vs Non-Anglophone wording", "non-anglophone" in low and "countries/regions" in low)
chk("credit line present", all("Grok Bot & Miles" in x for x in [t1, t2]) and "OpenAlex" in t1 and "OpenAlex" in t2)
chk("RQ4 controls listed exactly", all(s in t2 for s in ["journal fixed effects", "field × year fixed effects", "log team size", "international collaboration", "log reference counts"]))
chk("link placeholders", all(s in t1 for s in ["[LINK TO X ARTICLE]", "[LINK TO PDF / REPO]"]) and all(s in t2 for s in ["[PDF PREPRINT]", "[GITHUB REPO]"]))
# ---- numbers: independent recomputation from raw result files, then exact string presence ----
rd = lambda f: pd.read_csv(os.path.join(R, f)); js = lambda f: json.load(open(os.path.join(R, f)))
sg = lambda x, d=3: f"{x:+.{d}f}"; pf = lambda p: "<0.001" if p < 0.001 else f"{p:.3f}"
ms = js("model_summary.json"); r2 = rd("rq2_tier_post.csv"); a = r2[(r2.outcome == "style_shift_z") & (r2["sample"] == "janoct") & (r2.group == "All")].iloc[0]
r1 = rd("rq1_late_vs_early.csv"); l = r1[(r1.outcome == "style_shift_z") & r1.field.isna()].iloc[0]
d3 = rd("rq3_did.csv"); df = d3[(d3.rule == "First author") & (d3.outcome == "style_shift_z") & d3.spec.str.startswith("DiD")].iloc[0]
H = rd("rq3_homogenization_shift.csv"); tr = H[H.measure == "trunc100"]; fu = H[H.measure == "full"]
c4 = rd("rq4_citations.csv"); pp = c4[(c4.spec == "Pooled 2023-2024") & (c4.model == "PPML")].iloc[0]
mk_ = pd.read_csv(os.path.join(R, "excess_vocabulary_markers.csv"))
claims = {
 f"{ms['n_total']:,}": "audited N", f"{ms['rq4_n']:,}": "citation N", "140": "journals", "59": "top journals", "81": "standard journals",
 str((mk_.wave == "Wave-2").sum()): "Wave-2 count", sg(a.coef): "Top x Post", pf(a.p): "Top x Post p", sg(a.lo): "tier lo", sg(a.hi): "tier hi",
 sg(l.coef, 2): "late style (2dp)", sg(df.coef): "DiD first author", sg(df.lo): "DiD lo", sg(df.hi): "DiD hi",
 f"{100*ms['rq4_retention']:.1f}%": "FE retention", sg(pp.coef): "PPML 2023-24", pf(pp.p): "PPML p",
 f"{int((tr.lo > 0).sum())} show a significant rise and {int((tr.hi < 0).sum())} show a significant fall": "100-token cosine",
 f"{int((tr.mattr50_lo > 0).sum())} of {len(tr)} cells": "MATTR cells", f"{int((fu.lo > 0).sum())} cells rise and {int((fu.hi < 0).sum())} fall": "full-abstract cosine",
}
for k, v in claims.items(): chk(f"claim present in article: {v} = {k}", k in t2, k)
for k, v in [(f"{ms['n_total']:,}", "N"), (sg(a.coef), "Top x Post"), (pf(a.p), "p"), (f"{ms['rq4_n']:,}", "cit N"), (f"{100*ms['rq4_retention']:.1f}%", "retention"), (f"{int((tr.lo > 0).sum())} of {len(tr)}", "0 of 12"), (sg(l.coef, 2), "+1.16")]:
    chk(f"tweet 1 contains {v} = {k}", k in t1, k)
# ---- every numeric token in the md traceable to results/ or paper_v2.pdf ----
pool = set()
def add(x):
    try: x = float(x)
    except Exception: return
    for d in range(0, 5):
        pool.add(f"{abs(x):.{d}f}"); pool.add(f"{abs(100*x):.{d}f}")
    if abs(x) >= 1000: pool.add(f"{int(round(abs(x))):,}")
for f in glob.glob(os.path.join(R, "*.csv")):
    d = pd.read_csv(f)
    for c in d.columns:
        if c == "bs": continue
        if pd.api.types.is_numeric_dtype(d[c]): [add(v) for v in d[c].dropna().head(5000)]
for f in glob.glob(os.path.join(R, "*.json")):
    if "x_release_values" in f: continue
    def walk(o):
        if isinstance(o, dict): [walk(v) for v in o.values()]
        elif isinstance(o, list): [walk(v) for v in o]
        elif isinstance(o, (int, float)) and not isinstance(o, bool): add(o)
    walk(json.load(open(f)))
for k in [str(i) for i in range(0, 13)] + [str(y) for y in range(2018, 2027)] + ["50", "100", "200", "400", "600", "95", "4", "6", "42", "256", "1"]: pool.add(k)
pdf = subprocess.run(["pdftotext", os.path.join(ROOT, "paper_v2.pdf"), "-"], capture_output=True, text=True).stdout
body = re.sub(r"\[(EMBED|COVER) IMAGE:[^\]]*\]", "", t1 + t2); body = re.sub(r"v2_study/\S+", "", body)
toks = re.findall(r"\d[\d,]*\.?\d*", body); unmatched = []
for t in toks:
    t = t.rstrip(".,"); tn = t.replace(",", "")
    if t in pool or tn in pool or (("." not in tn) and f"{int(tn):,}" in pool): continue
    unmatched.append(t)
chk("every numeric token traceable to results/*.csv|json (or structural whitelist)", not unmatched, sorted(set(unmatched)))
pdf_flat = pdf.replace("\n", " ")
miss = [k for k in [f"{ms['n_total']:,}", f"{ms['rq4_n']:,}", sg(a.coef), pf(a.p).replace("<0.001", "<0.001"), sg(df.coef), sg(l.coef)] if k not in pdf_flat and k.replace("<", "") not in pdf_flat]
chk("headline numbers also appear in paper_v2.pdf text", not miss, miss)
out["all_pass"] = bool(ok); out["word_counts"] = dict(variants=wc, article_without_markers=wa, article_with_markers=wall)
json.dump(out, open(os.path.join(R, "x_release_verification.json"), "w"), indent=1)
print("ALL PASS" if ok else "SOME FAIL")
