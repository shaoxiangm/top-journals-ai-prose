"""Step 8: LaTeX tables + scalar macros generated ONLY from results/ and data/ files, with per-value provenance."""
import os, json
import numpy as np, pandas as pd
from oa_client import ROOT
R = os.path.join(ROOT, "results"); T = os.path.join(ROOT, "tables"); P = os.path.join(ROOT, "paper")
PROV = {"macros": {}, "tables": {}}


def load(f):
    p = os.path.join(ROOT, f)
    return pd.read_csv(p) if f.endswith(".csv") else json.load(open(p))


def fmt(x, f):
    if f == "int": return f"{int(round(x)):,}"
    if f == "pct1": return f"{100 * x:.1f}"
    if f == "p": return "<0.001" if x < 0.001 else f"{x:.3f}"
    if f.startswith("s"): return f"{x:+.{int(f[1:])}f}"
    return f"{x:.{int(f)}f}"


def val(file, col, f, filt=None, key=None):
    d = load(file)
    if key is not None:
        x = d
        for k in key: x = x[k]
    else:
        s = d
        for k, v in (filt or {}).items(): s = s[s[k] == v]
        assert len(s) == 1, (file, filt, len(s)); x = s.iloc[0][col]
    return fmt(float(x), f), dict(file=file, col=col, fmt=f, filt=filt, key=key)


macros = {}
def M(name, *a, **k):
    s, pv = val(*a, **k); macros[name] = s; PROV["macros"][name] = pv


# derived summaries (computed here from CSVs, re-derived independently by s10)
st = load("results/stratum_counts.csv"); pan = load("data/journal_panel.csv")
ps = pan.groupby(["field", "tier"]).agg(n_journals=("source_id", "size"), med_2yr=("two_yr_mean_citedness", "median"), med_h=("h_index", "median")).reset_index()
ps = ps.merge(st.groupby(["field", "tier"]).agg(n_papers=("n", "sum"), n_janoct=("n_janoct", "sum")).reset_index(), on=["field", "tier"])
ps.to_csv(os.path.join(R, "panel_summary.csv"), index=False)
H = load("results/rq3_homogenization_shift.csv")
tr = H[H.measure == "trunc100"]; fu = H[H.measure == "full"]
der = dict(n_cells=int(len(tr)), trunc_sig_up=int((tr.lo > 0).sum()), trunc_sig_down=int((tr.hi < 0).sum()),
           full_sig_up=int((fu.lo > 0).sum()), full_sig_down=int((fu.hi < 0).sum()),
           mattr_sig_up=int(((tr.mattr50_lo > 0)).sum()), mattr_sig_down=int((tr.mattr50_hi < 0).sum()),
           num_sig_up=int((tr.numeric_density_lo > 0).sum()), num_sig_down=int((tr.numeric_density_hi < 0).sum()),
           n_panel=int(len(pan)), n_top=int((pan.tier == "Top").sum()), n_std=int((pan.tier == "Standard").sum()),
           strata_min=int(st.n.min()), strata_max=int(st.n.max()), n_strata=int(len(st)))
json.dump(der, open(os.path.join(R, "derived_summary.json"), "w"), indent=1)
for k in der: M("d" + k.replace("_", "").replace("0", "o").replace("1", "i"), "results/derived_summary.json", None, "int", key=[k])

man = "data/manifest.json"
M("Nraw", man, None, "int", key=["n_records_returned"]); M("Nuniq", man, None, "int", key=["n_unique"])
M("NapiPaid", man, None, "int", key=["api_calls_with_credit_cost"]); M("NapiLogged", man, None, "int", key=["api_calls_logged"])
au = "results/audit_summary.csv"
for nm, stp in [("Nfinal", "final"), ("Njanoct", "final_janoct"), ("Dshort", "short"), ("Dlong", "long"), ("Dnoneng", "non_english"),
                ("Dtrunc", "truncated"), ("Dbiling", "bilingual"), ("Dhead", "headings"), ("Ddup", "dup_text")]:
    M(nm, au, "n_affected" if stp != "final" else "n_in", "int", filt={"step": stp})
ins = "results/instrument_summary.json"
M("NstyleVocab", ins, None, "int", key=["n_style_vocab"]); M("AUCmean", ins, None, "3", key=["mean_auc"]); M("AUCexcess", ins, None, "3", key=["excess_rate_auc"])
M("NwaveOne", ins, None, "int", key=["n_wave1"]); M("NwaveTwo", ins, None, "int", key=["n_wave2"]); M("Npersist", ins, None, "int", key=["n_persistent"])
M("Ntrain", ins, None, "int", key=["n_train"])
r1 = "results/rq1_late_vs_early.csv"
for o, nm in [("style_shift_z", "Style"), ("wave1_rate", "WaveOne"), ("wave2_rate", "WaveTwo"), ("excess_rate", "Excess")]:
    d = load(r1); d = d[d.field.isna() & (d.outcome == o)]
    for c, f in [("coef", "s3"), ("lo", "s3"), ("hi", "s3"), ("p", "p")]:
        s, pv = fmt(float(d.iloc[0][c]), f), dict(file=r1, col=c, fmt=f, filt={"outcome": o, "field": "__nan__"}, key=None)
        macros[f"Late{nm}{c.capitalize()}"] = s; PROV["macros"][f"Late{nm}{c.capitalize()}"] = pv
yt = "results/yearly_trajectories.csv"
for y in [2022, 2024, 2025, 2026]:
    M(f"StyleAll{['A','B','C','D'][[2022,2024,2025,2026].index(y)]}", yt, "mean", "2", filt={"group": "All", "tier": "All", "year": y, "var": "style_shift_z"})
r2 = "results/rq2_tier_post.csv"
for g in ["All", "STEM", "HSS"]:
    for smp, sn in [("janoct", ""), ("fullyear", "FY")]:
        for c, f in [("coef", "s3"), ("lo", "s3"), ("hi", "s3"), ("p", "p")]:
            M(f"Tier{g}{sn}{c.capitalize()}", r2, c, f, filt={"outcome": "style_shift_z", "sample": smp, "group": g})
M("TierAllExcessP", r2, "p", "p", filt={"outcome": "excess_rate", "sample": "janoct", "group": "All"})
M("TierAllExcessCoef", r2, "coef", "s3", filt={"outcome": "excess_rate", "sample": "janoct", "group": "All"})
r3 = "results/rq3_did.csv"
for rule, rn in [("First author", "First"), ("Last/corresponding author", "Last"), ("All authors", "AllAu")]:
    for o, on in [("style_shift_z", "Style"), ("excess_rate", "Excess")]:
        for spec, sp in [("DiD 2018-2026 (post>=2023)", "Did"), ("Temporal placebo 2018-2022 (fake post>=2020)", "Plac")]:
            for c, f in [("coef", "s3"), ("lo", "s3"), ("hi", "s3"), ("p", "p")]:
                M(f"{sp}{rn}{on}{c.capitalize()}", r3, c, f, filt={"rule": rule, "outcome": o, "spec": spec})
        M(f"N{rn}{on}", r3, "n", "int", filt={"rule": rule, "outcome": o, "spec": "DiD 2018-2026 (post>=2023)"})
    M(f"Pre{rn}", "results/rq3_event_study.csv", "pretrend_p", "3", filt={"rule": rule, "outcome": "style_shift_z", "year": 2018})
    M(f"Es{rn}Late", "results/rq3_event_study.csv", "coef", "s3", filt={"rule": rule, "outcome": "style_shift_z", "year": 2026})
r4 = "results/rq4_citations.csv"
for spec, sn in [("Pooled 2019-2021", "Pre"), ("Pooled 2023-2024", "Post"), ("Interaction (post - pre)", "Int")]:
    for mod, mn in [("PPML", "Ppml"), ("NB2", "Nb"), ("OLS log(1+c)", "Ols")]:
        for c, f in [("coef", "s3"), ("lo", "s3"), ("hi", "s3"), ("p", "p")]:
            M(f"Cit{sn}{mn}{c.capitalize()}", r4, c, f, filt={"spec": spec, "model": mod})
        M(f"CitN{sn}", r4, "n", "int", filt={"spec": spec, "model": "PPML"})
ms = "results/model_summary.json"
M("CitRetention", ms, None, "pct1", key=["rq4_retention"]); M("CitNonSingleton", ms, None, "pct1", key=["rq4_venue_nonsingleton_share"])
M("CitNspecs", ms, None, "int", key=["rq4_n_specs"]); M("Nvenues", ms, None, "int", key=["n_venues"]); M("CitN", ms, None, "int", key=["rq4_n"])
macros["CitAllConverged"] = "all" if load(ms)["rq4_all_converged"] else "NOT all"; PROV["macros"]["CitAllConverged"] = dict(file=ms, key=["rq4_all_converged"], fmt="bool")
cb = "results/canonical_buzzword_check.csv"
for w, wn in [("underscores", "Underscores"), ("intricate", "Intricate"), ("crucial", "Crucial"), ("delves", "Delves")]:
    for c in ["rate_P0", "rate_P1", "rate_P2"]:
        M(f"Rate{wn}{dict(zip("012","ABC"))[c[-1]]}", cb, c, "pct1", filt={"word": w})
with open(os.path.join(P, "metrics.tex"), "w") as f:
    f.write("% AUTO-GENERATED by src/s08_tables.py from results/ -- do not edit\n")
    for k, v in macros.items():
        assert k.isalpha(), k
        f.write(f"\\newcommand{{\\{k}}}{{{v.replace('<', '$<$')}}}\n")

# ---------------- tables ----------------
def table(name, cols, rows, caption, label, align):
    lines = ["\\begin{table}[t]\\centering\\small", f"\\caption{{{caption}}}\\label{{{label}}}", "\\resizebox{\\linewidth}{!}{%", f"\\begin{{tabular}}{{{align}}}", "\\toprule",
             " & ".join(cols) + " \\\\", "\\midrule"]
    lines += [" & ".join(str(c) for c in r) + " \\\\" for r in rows]
    lines += ["\\bottomrule", "\\end{tabular}}", "\\end{table}"]
    open(os.path.join(T, name + ".tex"), "w").write("\n".join(lines) + "\n")

ps = load("results/panel_summary.csv"); rows = []; prov = []
for r in ps.itertuples():
    rows.append([r.field.replace("&", "\\&"), r.tier, fmt(r.n_journals, "int"), fmt(r.med_2yr, "2"), fmt(r.med_h, "int"), fmt(r.n_papers, "int"), fmt(r.n_janoct, "int")])
    prov.append(dict(file="results/panel_summary.csv", filt={"field": r.field, "tier": r.tier}, cols=[("n_journals", "int"), ("med_2yr", "2"), ("med_h", "int"), ("n_papers", "int"), ("n_janoct", "int")], lead=2))
table("tab1_panel", ["Field", "Tier", "Journals", "Median 2yr cit.", "Median $h$", "Papers", "Jan--Oct"], rows,
      "Fixed two-tier journal panel and audited sample. Impact statistics from OpenAlex \\texttt{summary\\_stats}.", "tab:panel", "llrrrrr")
PROV["tables"]["tab1_panel"] = prov
a = load(au); rows = []; prov = []
for r in a.itertuples():
    rows.append([r.description.replace("%", "\\%").replace("<", "$<$").replace(">", "$>$"), fmt(r.n_in, "int"), fmt(r.n_affected, "int"), ("---" if pd.isna(r.action) or r.action == "n/a" else r.action)])
    prov.append(dict(file=au, filt={"step": r.step}, cols=[("n_in", "int"), ("n_affected", "int")], lead=1))
table("tab2_audit", ["Audit step", "$N$ in", "$N$ affected", "Action"], rows, "Sequential data audit.", "tab:audit", "lrrl")
PROV["tables"]["tab2_audit"] = prov
mk = load("results/excess_vocabulary_markers.csv"); rows = []; prov = []
w1 = mk[mk.wave == "Wave-1"].sort_values("ratio_P1_P0", ascending=False).head(8)
w2 = mk[(mk.wave == "Wave-2") & (mk.ratio_P2_P0 >= 2)].sort_values("ratio_P2_P0", ascending=False).head(12)
for wv, d in [("Wave-1", w1), ("Wave-2", w2)]:
    for r in d.itertuples():
        rows.append([wv, "\\textit{" + r.word + "}", fmt(r.rate_P0, "pct1"), fmt(r.rate_P1, "pct1"), fmt(r.rate_P2, "pct1"), fmt(r.ratio_P1_P0, "2"), fmt(r.ratio_P2_P1, "2"), fmt(r.n_fields_sig_up_P1, "int"), fmt(r.n_fields_sig_up_P2, "int")])
        prov.append(dict(file="results/excess_vocabulary_markers.csv", filt={"word": r.word}, cols=[("rate_P0", "pct1"), ("rate_P1", "pct1"), ("rate_P2", "pct1"), ("ratio_P1_P0", "2"), ("ratio_P2_P1", "2"), ("n_fields_sig_up_P1", "int"), ("n_fields_sig_up_P2", "int")], lead=2))
table("tab3_vocab", ["Wave", "Word", "\\% 18--22", "\\% 23--24", "\\% 25--26", "23--24/18--22", "25--26/23--24", "Fields$\\uparrow$ P1", "Fields$\\uparrow$ P2"], rows,
      "Data-driven cross-field excess vocabulary: Wave-1 (surge then plateau/retreat) and the largest-growth Wave-2 words. Rates are field-averaged shares of abstracts containing the word; Fields$\\uparrow$ counts fields (of 6) with significant growth vs.\\ 2018--22.", "tab:vocab", "llrrrrrrr")
PROV["tables"]["tab3_vocab"] = prov
rows = []; prov = []
d2 = load(r2)
for r in d2[d2.outcome.isin(["style_shift_z", "excess_rate"])].itertuples():
    rows.append(["Top$\\times$Post", r.outcome.replace("_", "\\_"), r.sample, r.group, fmt(r.coef, "s3"), f"[{fmt(r.lo, 's3')}, {fmt(r.hi, 's3')}]", fmt(r.p, "p").replace("<", "$<$"), fmt(r.n, "int")])
    prov.append(dict(file=r2, filt={"outcome": r.outcome, "sample": r.sample, "group": r.group}, cols=[("coef", "s3"), ("lo", "s3"), ("hi", "s3"), ("p", "p"), ("n", "int")], lead=4))
d3 = load(r3)
for r in d3.itertuples():
    rows.append(["NonAnglo$\\times$" + ("Post" if r.spec.startswith("DiD") else "Fake2020"), r.outcome.replace("_", "\\_"), r.rule.replace("Last/corresponding author", "Last/corr."), "Jan--Oct", fmt(r.coef, "s3"), f"[{fmt(r.lo, 's3')}, {fmt(r.hi, 's3')}]", fmt(r.p, "p").replace("<", "$<$"), fmt(r.n, "int")])
    prov.append(dict(file=r3, filt={"rule": r.rule, "outcome": r.outcome, "spec": r.spec}, cols=[("coef", "s3"), ("lo", "s3"), ("hi", "s3"), ("p", "p"), ("n", "int")], lead=4))
table("tab4_did", ["Term", "Outcome", "Sample / rule", "Group", "Coef.", "95\\% CI", "$p$", "$N$"], rows,
      "RQ2 tier and RQ3 linguistic difference-in-differences. All models include journal FE and field$\\times$year FE; SEs clustered by journal.", "tab:did", "llllrrrr")
PROV["tables"]["tab4_did"] = prov
rows = []; prov = []
for r in load(r4).itertuples():
    rows.append([r.spec.replace("-", "--"), r.model, fmt(r.coef, "s3"), f"[{fmt(r.lo, 's3')}, {fmt(r.hi, 's3')}]", fmt(r.p, "p").replace("<", "$<$"), fmt(r.n, "int"), "yes" if r.converged else "no"])
    prov.append(dict(file=r4, filt={"spec": r.spec, "model": r.model}, cols=[("coef", "s3"), ("lo", "s3"), ("hi", "s3"), ("p", "p"), ("n", "int")], lead=2))
table("tab5_citations", ["Specification", "Model", "Coef.", "95\\% CI", "$p$", "$N$", "Conv."], rows,
      "RQ4: two-year citation returns per 1 SD of \\texttt{style\\_shift\\_z} (journal FE, field$\\times$year FE, log team size, international collaboration, log references; journal-clustered SEs).", "tab:cit", "llrrrrl")
PROV["tables"]["tab5_citations"] = prov
json.dump(PROV, open(os.path.join(R, "latex_provenance.json"), "w"), indent=1, default=str)
print(len(macros), "macros;", sum(len(v) for v in PROV["tables"].values()), "table rows")
