"""Step 11: build x_release/*.md from results/ ONLY (every number is a placeholder filled from results/*.csv|json)."""
import os, json, re
import pandas as pd
from oa_client import ROOT
R = os.path.join(ROOT, "results"); X = os.path.join(ROOT, "x_release"); os.makedirs(X, exist_ok=True)
rd = lambda f: pd.read_csv(os.path.join(R, f))
ms = json.load(open(os.path.join(R, "model_summary.json"))); der = json.load(open(os.path.join(R, "derived_summary.json")))
ins = json.load(open(os.path.join(R, "instrument_summary.json")))
sg = lambda x, d=3: f"{x:+.{d}f}"
pf = lambda p: "<0.001" if p < 0.001 else f"{p:.3f}"
mk = rd("excess_vocabulary_markers.csv").set_index("word")
CLEAN_W1 = ["intricate", "encompassing", "utilizing", "crucial"]
CLEAN_W2 = ["underscores", "underscore", "actionable", "underexplored", "integrates", "insufficiently", "emphasizing", "aligns"]
for w in CLEAN_W1: assert mk.loc[w, "wave"] == "Wave-1", w
for w in CLEAN_W2: assert mk.loc[w, "wave"] == "Wave-2", w
N = {}
N["nfinal"] = f"{ms['n_total']:,}"; N["panel"] = str(der["n_panel"]); N["top"] = str(der["n_top"]); N["std"] = str(der["n_std"])
N["nraw"] = f"{json.load(open(os.path.join(ROOT, 'data', 'manifest.json')))['n_unique']:,}"; N["njanoct"] = f"{ms['n_janoct']:,}"
a = rd("audit_summary.csv").set_index("step"); N["nshort"] = f"{int(a.loc['short', 'n_affected']):,}"; N["nlong"] = f"{int(a.loc['long', 'n_affected']):,}"
N["nw1"] = str(ins["n_wave1"]); N["nw2"] = str(ins["n_wave2"]); N["auc"] = f"{ins['mean_auc']:.3f}"; N["auc_excess"] = f"{ins['excess_rate_auc']:.3f}"; N["nstyvocab"] = str(ins["n_style_vocab"])
for w in CLEAN_W1 + CLEAN_W2:
    r = mk.loc[w]
    for k, c in [("0", "rate_P0"), ("1", "rate_P1"), ("2", "rate_P2")]: N[f"r_{w}_{k}"] = f"{100 * r[c]:.2f}"
r1 = rd("rq1_late_vs_early.csv"); g = r1[r1.field.isna()].set_index("outcome")
N["late_c"] = sg(g.loc["style_shift_z", "coef"], 2); N["late_c3"] = sg(g.loc["style_shift_z", "coef"]); N["late_lo"] = sg(g.loc["style_shift_z", "lo"]); N["late_hi"] = sg(g.loc["style_shift_z", "hi"])
N["w1_c"] = sg(g.loc["wave1_rate", "coef"]); N["w1_p"] = pf(g.loc["wave1_rate", "p"]); N["w2_c"] = sg(g.loc["wave2_rate", "coef"]); N["w2_lo"] = sg(g.loc["wave2_rate", "lo"]); N["w2_hi"] = sg(g.loc["wave2_rate", "hi"])
fl = r1[(r1.outcome == "style_shift_z") & r1.field.notna()]; N["f_min"] = f"{fl.coef.min():.2f}"; N["f_max"] = f"{fl.coef.max():.2f}"; N["f_n"] = str(int(((fl.p < 0.05)).sum()))
N["f_min_name"] = fl.loc[fl.coef.idxmin(), "field"]; N["f_max_name"] = fl.loc[fl.coef.idxmax(), "field"]
t = rd("yearly_trajectories.csv"); al = t[(t.group == "All") & (t["var"] == "style_shift_z")].set_index("year")["mean"]
for y in [2018, 2022, 2023, 2024, 2025, 2026]: N[f"z{y}"] = f"{al[y]:.2f}"
wr = t[(t.group == "All") & (t["var"] == "wave1_rate")].set_index("year")["mean"]
N["wr2024"] = f"{wr[2024]:.2f}"; N["wr2025"] = f"{wr[2025]:.2f}"; N["wr2026"] = f"{wr[2026]:.2f}"
tt = t[(t["var"] == "style_shift_z") & t.tier.isin(["Top", "Standard"]) & t.group.isin(["STEM", "HSS"])].set_index(["group", "tier", "year"])["mean"]
for gg in ["STEM", "HSS"]:
    for tr_ in ["Top", "Standard"]:
        for y in [2022, 2026]: N[f"t_{gg}_{tr_}_{y}"] = f"{tt[(gg, tr_, y)]:.2f}"
r2 = rd("rq2_tier_post.csv"); q = r2[(r2.outcome == "style_shift_z")].set_index(["sample", "group"])
for s_, sn in [("janoct", ""), ("fullyear", "fy")]:
    for gg in ["All", "STEM", "HSS"]:
        for c in ["coef", "lo", "hi"]: N[f"tier{sn}_{gg}_{c}"] = sg(q.loc[(s_, gg), c])
        N[f"tier{sn}_{gg}_p"] = pf(q.loc[(s_, gg), "p"])
d3 = rd("rq3_did.csv"); d3 = d3[d3.outcome == "style_shift_z"]; rules = {"First author": "first", "Last/corresponding author": "last", "All authors": "all"}
for rule, k in rules.items():
    s_ = d3[(d3.rule == rule) & d3.spec.str.startswith("DiD")].iloc[0]; p_ = d3[(d3.rule == rule) & d3.spec.str.startswith("Temporal")].iloc[0]
    N[f"did_{k}"] = sg(s_.coef); N[f"did_{k}_lo"] = sg(s_.lo); N[f"did_{k}_hi"] = sg(s_.hi); N[f"plac_{k}_p"] = pf(p_.p); N[f"plac_{k}"] = sg(p_.coef)
es = rd("rq3_event_study.csv"); e1 = es[(es.rule == "First author") & (es.outcome == "style_shift_z")].set_index("year")
for y in [2023, 2024, 2025, 2026]: N[f"es{y}"] = sg(e1.loc[y, "coef"], 2)
N["es2026_lo"] = sg(e1.loc[2026, "lo"], 2); N["es2026_hi"] = sg(e1.loc[2026, "hi"], 2)
for rule, k in rules.items():
    N[f"pre_{k}"] = f"{es[(es.rule == rule) & (es.outcome == 'style_shift_z') & (es.year == 2018)].pretrend_p.iloc[0]:.2f}"
for k in ["n_cells", "trunc_sig_up", "trunc_sig_down", "full_sig_up", "full_sig_down", "mattr_sig_up", "num_sig_up", "num_sig_down"]: N["h_" + k] = str(der[k])
hs = rd("rq3_homogenization_shift.csv"); tr = hs[hs.measure == "trunc100"]
N["h_absmax"] = f"{tr['shift'].abs().max():.4f}"
c4 = rd("rq4_citations.csv").set_index(["spec", "model"])
for sp, sn in [("Pooled 2019-2021", "pre"), ("Pooled 2023-2024", "post"), ("Interaction (post - pre)", "int")]:
    for mo, mn in [("PPML", "ppml"), ("NB2", "nb"), ("OLS log(1+c)", "ols")]:
        for c in ["coef", "lo", "hi"]: N[f"c_{sn}_{mn}_{c}"] = sg(c4.loc[(sp, mo), c])
        N[f"c_{sn}_{mn}_p"] = pf(c4.loc[(sp, mo), "p"])
    N[f"c_n_{sn}"] = f"{int(c4.loc[(sp, 'PPML'), 'n']):,}"
N["c_n"] = f"{ms['rq4_n']:,}"; N["c_ret"] = f"{100 * ms['rq4_retention']:.1f}"; N["c_spec"] = str(ms["rq4_n_specs"])
N["int_p_min"] = pf(min(c4.loc[("Interaction (post - pre)", m), "p"] for m in ["PPML", "NB2", "OLS log(1+c)"]))
N["int_p_max"] = pf(max(c4.loc[("Interaction (post - pre)", m), "p"] for m in ["PPML", "NB2", "OLS log(1+c)"]))
json.dump(N, open(os.path.join(R, "x_release_values.json"), "w"), indent=1)

T1 = open(os.path.join(ROOT, "src", "x_tweet_template.md")).read()
T2 = open(os.path.join(ROOT, "src", "x_article_template.md")).read()
open(os.path.join(X, "tweet_1_short.md"), "w").write(T1.format(**N))
open(os.path.join(X, "tweet_2_x_article.md"), "w").write(T2.format(**N))
print("built", len(N), "values")
