"""Step 5: RQ1-RQ4 estimation (venue-clustered SEs). All outputs -> results/."""
import os, json, warnings
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
import statsmodels.api as sm
from scipy import stats
from oa_client import ROOT
warnings.filterwarnings("ignore")
R = os.path.join(ROOT, "results")
df = pd.read_parquet(os.path.join(ROOT, "data", "frozen", "features.parquet"))
df["fy"] = df.field + "_" + df.year.astype(str)
df["post"] = (df.year >= 2023).astype(int)
df["top"] = (df.tier == "Top").astype(int)
df["group"] = np.where(df.field.isin(["Computer Science", "Physics & Astronomy", "Medicine"]), "STEM", "HSS")
JO = df[df.janoct == 1].copy()
out = {}


import patsy


def fe_fit(formula, d):
    """OLS with journal (source) fixed effects absorbed exactly by within-journal demeaning (FWL), exactly collinear
    columns (e.g. field x year dummies nested in journals) dropped via pivoted QR, and journal-clustered SEs."""
    f = formula.replace(" + C(source_id)", "").replace("C(source_id) + ", "")
    yv, X = patsy.dmatrices(f, d, return_type="dataframe", NA_action="raise")
    X = X.drop(columns=[c for c in X.columns if c == "Intercept"]); gk = d.source_id.values
    yw = yv.iloc[:, 0] - yv.iloc[:, 0].groupby(gk).transform("mean"); Xw = X - X.groupby(gk).transform("mean")
    from scipy.linalg import qr
    _, Rm, piv = qr(Xw.values, mode="economic", pivoting=True)
    rank = int((np.abs(np.diag(Rm)) > 1e-8 * np.abs(Rm[0, 0])).sum())
    Xw = Xw.iloc[:, sorted(piv[:rank])]
    return sm.OLS(yw.values, Xw).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(d.source_id)[0]})


def ols(formula, d, term):
    m = fe_fit(formula, d)
    ci = m.conf_int().loc[term]
    return dict(coef=m.params[term], se=m.bse[term], p=m.pvalues[term], lo=ci[0], hi=ci[1], n=int(m.nobs), n_clusters=int(d.source_id.nunique())), m


def meanci(x):
    x = np.asarray(x); n = len(x); se = x.std(ddof=1) / np.sqrt(n); return x.mean(), x.mean() - 1.96 * se, x.mean() + 1.96 * se, n

# ---------- RQ1: yearly trajectories (Jan-Oct) ----------
rows = []
for (g, t, y), d in JO.groupby(["group", "tier", "year"]):
    for v in ["style_shift_z", "wave1_rate", "wave2_rate", "excess_rate"]:
        m, lo, hi, n = meanci(d[v]); rows.append(dict(group=g, tier=t, year=y, var=v, mean=m, lo=lo, hi=hi, n=n))
for y, d in JO.groupby("year"):
    for v in ["style_shift_z", "wave1_rate", "wave2_rate", "excess_rate", "mattr50", "numeric_density"]:
        m, lo, hi, n = meanci(d[v]); rows.append(dict(group="All", tier="All", year=y, var=v, mean=m, lo=lo, hi=hi, n=n))
for (f, y), d in JO.groupby(["field", "year"]):
    for v in ["style_shift_z", "wave1_rate", "wave2_rate"]:
        m, lo, hi, n = meanci(d[v]); rows.append(dict(group=f, tier="All", year=y, var=v, mean=m, lo=lo, hi=hi, n=n))
pd.DataFrame(rows).to_csv(os.path.join(R, "yearly_trajectories.csv"), index=False)
# 2025-26 vs 2023-24 contrasts (venue FE, Jan-Oct)
d = JO[JO.year >= 2023].copy(); d["late"] = (d.year >= 2025).astype(int)
rq1 = []
for v in ["style_shift_z", "wave1_rate", "wave2_rate", "excess_rate"]:
    r, _ = ols(f"{v} ~ late + C(source_id)", d, "late"); r["outcome"] = v; rq1.append(r)
    for f, dd in d.groupby("field"):
        r, _ = ols(f"{v} ~ late + C(source_id)", dd, "late"); r["outcome"] = v; r["field"] = f; rq1.append(r)
pd.DataFrame(rq1).to_csv(os.path.join(R, "rq1_late_vs_early.csv"), index=False)
print("RQ1 done", flush=True)
# ---------- RQ2: Top x Post ----------
rq2 = []
for sample, dd in [("janoct", JO), ("fullyear", df)]:
    for v in ["style_shift_z", "excess_rate", "wave1_rate", "wave2_rate"]:
        for grp in ["All", "STEM", "HSS"]:
            s = dd if grp == "All" else dd[dd.group == grp]
            r, _ = ols(f"{v} ~ top:post + C(source_id) + C(fy)", s, "top:post")
            r.update(outcome=v, sample=sample, group=grp); rq2.append(r)
pd.DataFrame(rq2).to_csv(os.path.join(R, "rq2_tier_post.csv"), index=False)
es = []
for y in range(2018, 2027):
    if y != 2022: JO[f"top_y{y}"] = ((JO.year == y) & (JO.top == 1)).astype(int)
terms = [f"top_y{y}" for y in range(2018, 2027) if y != 2022]
m = fe_fit("style_shift_z ~ " + "+".join(terms) + " + C(source_id) + C(fy)", JO)
for y in range(2018, 2027):
    if y == 2022: es.append(dict(year=y, coef=0, lo=0, hi=0, p=np.nan)); continue
    t = f"top_y{y}"; ci = m.conf_int().loc[t]; es.append(dict(year=y, coef=m.params[t], lo=ci[0], hi=ci[1], p=m.pvalues[t]))
pd.DataFrame(es).to_csv(os.path.join(R, "rq2_event_study.csv"), index=False)
print("RQ2 done", flush=True)
# ---------- RQ3: Anglophone vs Non-Anglophone ----------
did, esr = [], []
for rule, col in [("First author", "first_lang"), ("Last/corresponding author", "lastcorr_lang"), ("All authors", "all_lang")]:
    s = JO[JO[col].isin(["Anglophone", "Non-Anglophone"])].copy(); s["na"] = (s[col] == "Non-Anglophone").astype(int)
    for v in ["style_shift_z", "excess_rate"]:
        r, _ = ols(f"{v} ~ na:post + na + C(source_id) + C(fy)", s, "na:post"); r.update(rule=rule, outcome=v, spec="DiD 2018-2026 (post>=2023)"); did.append(r)
        p = s[s.year <= 2022].copy(); p["fake"] = (p.year >= 2020).astype(int)
        r, _ = ols(f"{v} ~ na:fake + na + C(source_id) + C(fy)", p, "na:fake"); r.update(rule=rule, outcome=v, spec="Temporal placebo 2018-2022 (fake post>=2020)"); did.append(r)
        for y in range(2018, 2027):
            if y != 2022: s[f"na_y{y}"] = ((s.year == y) & (s.na == 1)).astype(int)
        tt = [f"na_y{y}" for y in range(2018, 2027) if y != 2022]
        m = fe_fit(f"{v} ~ " + "+".join(tt) + " + na + C(source_id) + C(fy)", s)
        pre = [f"na_y{y}" for y in range(2018, 2022)]
        jt = m.f_test(np.vstack([(np.array(m.params.index) == t).astype(float) for t in pre]))
        for y in range(2018, 2027):
            if y == 2022: esr.append(dict(rule=rule, outcome=v, year=y, coef=0, lo=0, hi=0, p=np.nan, pretrend_p=float(jt.pvalue))); continue
            t = f"na_y{y}"; ci = m.conf_int().loc[t]
            esr.append(dict(rule=rule, outcome=v, year=y, coef=m.params[t], lo=ci[0], hi=ci[1], p=m.pvalues[t], pretrend_p=float(jt.pvalue)))
pd.DataFrame(did).to_csv(os.path.join(R, "rq3_did.csv"), index=False)
pd.DataFrame(esr).to_csv(os.path.join(R, "rq3_event_study.csv"), index=False)
print("RQ3 DiD done", flush=True)
# homogenization period shifts (bootstrap, from year cells)
H = pd.read_csv(os.path.join(R, "homogenization_cells.csv"))
hs = []
for (meas, f, t), g in H.groupby(["measure", "field", "tier"]):
    a = g[g.year <= 2022]; b = g[g.year >= 2024]
    ba = np.mean([json.loads(x) for x in a.bs], 0); bb = np.mean([json.loads(x) for x in b.bs], 0)
    diff = bb - ba; est = b.cos.mean() - a.cos.mean()
    hs.append(dict(measure=meas, field=f, tier=t, pre=a.cos.mean(), post=b.cos.mean(), shift=est, lo=np.percentile(diff, 2.5), hi=np.percentile(diff, 97.5)))
HS = pd.DataFrame(hs)
for v in ["mattr50", "numeric_density"]:
    vals = []
    for (f, t), g in df[(df.year <= 2022) | (df.year >= 2024)].groupby(["field", "tier"]):
        g = g.copy(); g["p2"] = (g.year >= 2024).astype(int)
        r, _ = ols(f"{v} ~ p2 + C(source_id)", g, "p2"); vals.append(dict(field=f, tier=t, **{f"{v}_shift": r["coef"], f"{v}_lo": r["lo"], f"{v}_hi": r["hi"], f"{v}_p": r["p"]}))
    HS = HS.merge(pd.DataFrame(vals), on=["field", "tier"], how="left")
HS.to_csv(os.path.join(R, "rq3_homogenization_shift.csv"), index=False)
print("RQ3 hom done", flush=True)
# ---------- RQ4: citations ----------
c = df[df.year.isin([2019, 2020, 2021, 2023, 2024])].copy()
n_cohort = len(c)
c["postc"] = (c.year >= 2023).astype(int)
c["log_team"] = np.log(c.n_authors.clip(lower=1)); c["log_refs"] = np.log1p(c.referenced_works_count.fillna(0)); c["log1p_cit"] = np.log1p(c.cit_2y)
c = c.dropna(subset=["style_shift_z", "cit_2y", "log_team", "intl_collab"])
ret = len(c) / n_cohort
venue_counts = c.source_id.value_counts(); retained_fe = c.source_id.map(venue_counts).ge(2).mean()
cit = []
base = "C(source_id) + C(fy) + log_team + intl_collab + log_refs"
specs = [("Pooled 2019-2021", c[c.postc == 0], "style_shift_z"), ("Pooled 2023-2024", c[c.postc == 1], "style_shift_z"),
         ("Interaction (post - pre)", c, "style_shift_z:postc")]
for label, d, term in specs:
    rhs = ("style_shift_z + style_shift_z:postc + " if term.endswith("postc") else "style_shift_z + ") + base
    g = pd.factorize(d.source_id)[0]
    # PPML
    m = smf.glm("cit_2y ~ " + rhs, d, family=sm.families.Poisson()).fit(cov_type="cluster", cov_kwds={"groups": g}, maxiter=200)
    ci = m.conf_int().loc[term]; conv = bool(m.converged)
    cit.append(dict(spec=label, model="PPML", coef=m.params[term], se=m.bse[term], p=m.pvalues[term], lo=ci[0], hi=ci[1], n=int(m.nobs), converged=conv))
    # NB2
    y, X = m.model.endog, m.model.exog
    nb = sm.NegativeBinomial(y, X, loglike_method="nb2").fit(start_params=np.append(m.params.values, 0.5), method="bfgs", maxiter=3000, disp=0,
                                                             cov_type="cluster", cov_kwds={"groups": g})
    if not nb.mle_retvals.get("converged", False):
        nb = sm.NegativeBinomial(y, X, loglike_method="nb2").fit(start_params=nb.params, method="newton", maxiter=200, disp=0, cov_type="cluster", cov_kwds={"groups": g})
    k = list(m.params.index).index(term); nci = nb.conf_int()[k]
    cit.append(dict(spec=label, model="NB2", coef=nb.params[k], se=nb.bse[k], p=nb.pvalues[k], lo=nci[0], hi=nci[1], n=int(nb.nobs),
                    converged=bool(nb.mle_retvals.get("converged", False)), alpha=float(nb.params[-1])))
    # full venue-FE OLS via within-venue demeaning (FWL; absorbs all 140 journal FE exactly)
    import patsy
    yv, Xd = patsy.dmatrices("log1p_cit ~ " + rhs.replace("C(source_id) + ", ""), d, return_type="dataframe")
    Xd = Xd.drop(columns=["Intercept"]); gk = d.source_id.values
    yw = yv.iloc[:, 0] - yv.iloc[:, 0].groupby(gk).transform("mean"); Xw = Xd - Xd.groupby(gk).transform("mean")
    Xw = Xw.loc[:, Xw.abs().sum() > 1e-10]
    keepc = []
    for col in [term] + [x for x in Xw.columns if x != term]:  # drop exactly collinear FE columns (rank-preserving)
        if np.linalg.matrix_rank(Xw[keepc + [col]].values, tol=1e-8) == len(keepc) + 1: keepc.append(col)
    Xw = Xw[keepc]
    o = sm.OLS(yw.values, Xw).fit(cov_type="cluster", cov_kwds={"groups": g}); oci = o.conf_int().loc[term]
    cit.append(dict(spec=label, model="OLS log(1+c)", coef=o.params[term], se=o.bse[term], p=o.pvalues[term], lo=oci[0], hi=oci[1], n=int(o.nobs), converged=True))
CT = pd.DataFrame(cit); CT.to_csv(os.path.join(R, "rq4_citations.csv"), index=False)
# field-level PPML
fl = []
for (f, pc), d in c.groupby(["field", "postc"]):
    m = smf.glm("cit_2y ~ style_shift_z + " + base, d, family=sm.families.Poisson()).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(d.source_id)[0]}, maxiter=200)
    ci = m.conf_int().loc["style_shift_z"]
    fl.append(dict(field=f, period="2023-2024" if pc else "2019-2021", coef=m.params["style_shift_z"], lo=ci[0], hi=ci[1], p=m.pvalues["style_shift_z"], n=int(m.nobs), converged=bool(m.converged)))
pd.DataFrame(fl).to_csv(os.path.join(R, "rq4_citations_by_field.csv"), index=False)
out.update(rq4_cohort_n=int(n_cohort), rq4_n=int(len(c)), rq4_retention=float(ret), rq4_venue_nonsingleton_share=float(retained_fe),
           rq4_all_converged=bool(CT.converged.all() and pd.DataFrame(fl).converged.all()), rq4_n_specs=int(len(CT) + len(fl)),
           n_total=int(len(df)), n_janoct=int(len(JO)), n_venues=int(df.source_id.nunique()))
json.dump(out, open(os.path.join(R, "model_summary.json"), "w"), indent=1)
print(CT.to_string()); print(out)
