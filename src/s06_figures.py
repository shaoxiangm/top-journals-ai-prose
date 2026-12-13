"""Step 6: editorial figures from results/ only."""
import os, json
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from oa_client import ROOT
R = os.path.join(ROOT, "results"); FG = os.path.join(ROOT, "figures")
for f in fm.findSystemFonts():
    if "Lato" in f: fm.fontManager.addfont(f)
plt.rcParams.update({"font.family": "Lato", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#E5E7EB", "grid.linewidth": 0.8, "axes.edgecolor": "#6B7280",
                     "axes.titleweight": "bold", "axes.titlesize": 12.5, "axes.titlelocation": "left"})
BLUE, ORANGE, GREEN, PURPLE, GREY, RED = "#0072B2", "#E69F00", "#009E73", "#CC79A7", "#6B7280", "#D55E00"


def head(fig, title, sub):
    """Bold title + subtitle placed with fig.text (va='top'); returned so savefig can include them explicitly."""
    t1 = fig.text(0.05, 0.94, title, fontsize=18, fontweight="bold", va="top", ha="left", color="#111827")
    t2 = fig.text(0.05, 0.88, sub, fontsize=10.5, va="top", ha="left", color="#4B5563")
    fig._headline_artists = [t1, t2]


def save(fig, name):
    extra = fig._headline_artists
    fig.savefig(os.path.join(FG, name + ".png"), dpi=300, bbox_inches="tight", bbox_extra_artists=extra, pad_inches=0.45, facecolor=fig.get_facecolor())
    fig.savefig(os.path.join(FG, name + ".pdf"), bbox_inches="tight", bbox_extra_artists=extra, pad_inches=0.45, facecolor=fig.get_facecolor())
    plt.close(fig)


T = pd.read_csv(os.path.join(R, "yearly_trajectories.csv"))
# ---------- Fig 1 ----------
M = pd.read_csv(os.path.join(R, "excess_vocabulary_markers.csv"))
w1 = M[M.wave == "Wave-1"].sort_values("ratio_P1_P0", ascending=False).head(8)
w2 = M[M.wave == "Wave-2"].sort_values("total_docs", ascending=False)
w2 = w2[w2.ratio_P2_P0 >= 2].sort_values("ratio_P2_P0", ascending=False).head(10)
fig = plt.figure(figsize=(12, 7.2)); gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 0.9], wspace=0.5)
fig.subplots_adjust(top=0.76, left=0.09, right=0.93, bottom=0.12)
head(fig, "The four-year evolution of AI-associated academic vocabulary",
     "Share of abstracts using each word (mean over 6 fields). Wave-1 words peaked in 2023–24; Wave-2 words kept climbing in 2025–26.")
for k, (d, ttl, col) in enumerate([(w1, "Wave-1: surge, then plateau/retreat", ORANGE), (w2, "Wave-2: still climbing in 2025–26", BLUE)]):
    ax = fig.add_subplot(gs[k]); d = d.iloc[::-1]; y = np.arange(len(d))
    for i, r in enumerate(d.itertuples()):
        ax.plot([100 * r.rate_P0, 100 * max(r.rate_P1, r.rate_P2)], [i, i], color="#D1D5DB", lw=2.5, zorder=1)
    ax.scatter(100 * d.rate_P0, y, color=GREY, s=36, label="2018–22", zorder=3)
    ax.scatter(100 * d.rate_P1, y, color=col, s=36, marker="s", alpha=0.55, label="2023–24", zorder=3)
    ax.scatter(100 * d.rate_P2, y, color=col, s=46, label="2025–26", zorder=4)
    ax.set_yticks(y); ax.set_yticklabels(d.word, fontsize=11); ax.set_xlabel("% of abstracts containing word"); ax.set_title(ttl, color=col)
    ax.grid(axis="y", visible=False); ax.legend(frameon=False, fontsize=9, loc="upper right")
ax = fig.add_subplot(gs[2]); a = T[(T.group == "All") & (T["var"] == "style_shift_z")]; b = T[(T.group == "All") & (T["var"] == "wave1_rate")]
ax.plot(a.year, a["mean"], color=PURPLE, lw=2.4, marker="o", ms=4, label="style_shift_z (left)")
ax.fill_between(a.year, a.lo, a.hi, color=PURPLE, alpha=0.15)
ax.set_ylabel("style_shift_z (SD vs 2018–22)", color=PURPLE); ax.set_title("Deep style vs Wave-1 rate (Jan–Oct)")
ax2 = ax.twinx(); ax2.plot(b.year, b["mean"], color=ORANGE, lw=2, ls="--", marker="s", ms=4, label="Wave-1 rate (right)")
ax2.set_ylabel("Wave-1 tokens per 100 words", color=ORANGE); ax2.grid(False); ax2.spines["right"].set_visible(True)
ax.set_xticks([2018, 2020, 2022, 2024, 2026]); ax.axvspan(2024.5, 2026.4, color="#F3F4F6", zorder=0)
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels(); ax.legend(h1 + h2, l1 + l2, frameon=False, fontsize=9, loc="upper left")
save(fig, "fig1_vocab_evolution")
# ---------- Fig 2 ----------
fig, axs = plt.subplots(1, 2, figsize=(12, 7.2), sharey=True); fig.subplots_adjust(top=0.76, wspace=0.08, left=0.07, right=0.98, bottom=0.11)
rq2 = pd.read_csv(os.path.join(R, "rq2_tier_post.csv"))
head(fig, "Did top journals hold the line?", "Mean style_shift_z by journal tier, matched months (Jan–Oct), 2018–2026, with 95% CIs. Fixed panel of the same journals every year.")
for ax, g in zip(axs, ["STEM", "HSS"]):
    for t, col in [("Top", BLUE), ("Standard", ORANGE)]:
        d = T[(T.group == g) & (T.tier == t) & (T["var"] == "style_shift_z")]
        ax.plot(d.year, d["mean"], color=col, lw=2.5, marker="o", ms=4, label=f"{t} tier"); ax.fill_between(d.year, d.lo, d.hi, color=col, alpha=0.15)
    r = rq2[(rq2.outcome == "style_shift_z") & (rq2["sample"] == "janoct") & (rq2.group == g)].iloc[0]
    ax.set_title(f"{g}: Top×Post = {r.coef:+.3f} [{r.lo:+.3f}, {r.hi:+.3f}], p = {r.p:.3f}")
    ax.axvline(2022.5, color=GREY, ls=":", lw=1); ax.set_xticks(range(2018, 2027)); ax.legend(frameon=False, loc="upper left")
axs[0].set_ylabel("style_shift_z (SD units vs 2018–22 baseline)")
save(fig, "fig2_top_vs_standard")
# ---------- Fig 3 ----------
E = pd.read_csv(os.path.join(R, "rq3_event_study.csv")); D = pd.read_csv(os.path.join(R, "rq3_did.csv"))
fig, ax = plt.subplots(figsize=(12, 7.2)); fig.subplots_adjust(top=0.76, left=0.08, right=0.98, bottom=0.11)
head(fig, "Non-Anglophone vs Anglophone gap in style_shift_z (event study, ref = 2022)",
     "Coefficients on Non-Anglophone × year with journal and field×year FE; venue-clustered 95% CIs; Jan–Oct matched months.")
off = {"First author": -0.18, "Last/corresponding author": 0, "All authors": 0.18}; cols = {"First author": BLUE, "Last/corresponding author": GREEN, "All authors": PURPLE}
for rule in off:
    d = E[(E.rule == rule) & (E.outcome == "style_shift_z")]
    dd = D[(D.rule == rule) & (D.outcome == "style_shift_z")]
    did = dd[dd.spec.str.startswith("DiD")].iloc[0]; pl = dd[dd.spec.str.startswith("Temporal")].iloc[0]
    ax.errorbar(d.year + off[rule], d.coef, yerr=[d.coef - d.lo, d.hi - d.coef], fmt="o", color=cols[rule], ms=5, capsize=2.5, lw=1.4,
                label=f"{rule}: DiD {did.coef:+.3f} ({'p<0.001' if did.p < 0.001 else f'p={did.p:.3f}'}); 2020 placebo {pl.coef:+.3f} (p={pl.p:.3f}); pre-trend p={d.pretrend_p.iloc[0]:.2f}")
ax.axhline(0, color="#111827", lw=0.8); ax.axvline(2022.5, color=GREY, ls=":", lw=1); ax.set_xticks(range(2018, 2027))
ax.set_ylabel("Gap vs 2022 (SD units)"); ax.legend(frameon=True, facecolor="white", edgecolor="white", framealpha=1, fontsize=9.5, loc="upper left")
save(fig, "fig3_linguistic_did")
# ---------- Fig 4 ----------
S = pd.read_csv(os.path.join(R, "rq3_homogenization_shift.csv"))
fig, axs = plt.subplots(1, 3, figsize=(12, 7.2), sharey=True); fig.subplots_adjust(top=0.76, wspace=0.1, left=0.20, right=0.95, bottom=0.11)
head(fig, "Length-controlled homogenization vs diversity and information density",
     "Change from 2018–22 to 2024–26 by field and tier. Cosine on first 100 alphabetic tokens (bootstrap 95% CI); MATTR-50 and numeric density with journal FE.")
st = S[S.measure == "trunc100"].sort_values(["field", "tier"]); fu = S[S.measure == "full"].set_index(["field", "tier"])
lab = [f"{f} · {t}" for f, t in zip(st.field, st.tier)]; y = np.arange(len(st))
cc = [BLUE if t == "Top" else ORANGE for t in st.tier]
for ax, (m, lo, hi, ttl) in zip(axs, [("shift", "lo", "hi", "Δ mean pairwise cosine (100-token)"), ("mattr50_shift", "mattr50_lo", "mattr50_hi", "Δ MATTR-50"),
                                     ("numeric_density_shift", "numeric_density_lo", "numeric_density_hi", "Δ numeric tokens per 100 words")]):
    for i, r in enumerate(st.itertuples()):
        ax.plot([getattr(r, lo), getattr(r, hi)], [i, i], color=cc[i], lw=2); ax.scatter(getattr(r, m), i, color=cc[i], s=34, zorder=3)
    if m == "shift":
        ax.scatter([fu.loc[(f, t), "shift"] for f, t in zip(st.field, st.tier)], y, marker="x", color="#111827", s=26, zorder=4, label="full-abstract cosine")
        ax.legend(frameon=False, fontsize=9, loc="lower right")
    ax.axvline(0, color="#111827", lw=0.8); ax.set_title(ttl, fontsize=11.5); ax.grid(axis="y", visible=False)
axs[0].set_yticks(y); axs[0].set_yticklabels(lab, fontsize=10); axs[0].invert_yaxis()
save(fig, "fig4_homogenization_controlled")
# ---------- Fig 5 ----------
C = pd.read_csv(os.path.join(R, "rq4_citations.csv")); MS = json.load(open(os.path.join(R, "model_summary.json")))
fig, ax = plt.subplots(figsize=(12, 7.2)); fig.subplots_adjust(top=0.76, left=0.24, right=0.97, bottom=0.12)
head(fig, "Two-year citation returns to style_shift_z",
     f"Coefficient per 1 SD; journal FE + field×year FE + team size, intl. collaboration, references; venue-clustered 95% CIs. N = {MS['rq4_n']:,} ({100*MS['rq4_retention']:.1f}% retained).")
specs = ["Pooled 2019-2021", "Pooled 2023-2024", "Interaction (post - pre)"]; mods = ["PPML", "NB2", "OLS log(1+c)"]; mc = {"PPML": BLUE, "NB2": GREEN, "OLS log(1+c)": ORANGE}
yt, yl = [], []
for i, s in enumerate(specs):
    for j, m in enumerate(mods):
        r = C[(C.spec == s) & (C.model == m)].iloc[0]; yy = i * 4 + j
        ax.plot([r.lo, r.hi], [yy, yy], color=mc[m], lw=2.2); ax.scatter(r.coef, yy, color=mc[m], s=44, zorder=3)
        ax.text(max(C.hi) * 1.04 + 0.002, yy, f"{r.coef:+.3f} [{r.lo:+.3f}, {r.hi:+.3f}]", va="center", fontsize=9.5, color="#374151")
        yt.append(yy); yl.append(f"{s.replace('-', '–')} · {m}")
ax.set_yticks(yt); ax.set_yticklabels(yl, fontsize=10); ax.invert_yaxis(); ax.axvline(0, color="#111827", lw=0.8); ax.grid(axis="y", visible=False)
ax.set_xlim(min(C.lo) * 1.15 - 0.005, max(C.hi) * 1.6 + 0.03); ax.set_xlabel("Coefficient (log-points per SD of style_shift_z)")
save(fig, "fig5_citation_returns")
# ---------- Cover ----------
N = MS["n_total"]; NV = MS["n_venues"]
fig = plt.figure(figsize=(16, 9), dpi=100, facecolor="#0F172A")
fig.text(0.06, 0.86, "Did Top Journals Hold the Line?", color="white", fontsize=50, fontweight="bold", va="top")
fig.text(0.06, 0.745, f"{N:,} Papers Across {NV} Journals Track the 4-Year Evolution\nof AI-Shaped Academic Prose (2018–2026)", color="#CBD5E1", fontsize=21, va="top", linespacing=1.35)
ax = fig.add_axes([0.06, 0.17, 0.88, 0.43], facecolor="#0F172A"); ax.axis("off")
for t, col in [("Top", "#38BDF8"), ("Standard", "#FBBF24")]:
    d = T[(T.group.isin(["STEM", "HSS"])) & (T.tier == t) & (T["var"] == "style_shift_z")].groupby("year")["mean"].mean()
    for lw, al in [(14, 0.05), (9, 0.08), (5, 0.18)]: ax.plot(d.index, d.values, color=col, lw=lw, alpha=al, solid_capstyle="round")
    ax.plot(d.index, d.values, color=col, lw=2.6); ax.text(d.index[-1] + 0.12, d.values[-1] + (0.07 if t == "Top" else -0.07), f"{t} journals", color=col, fontsize=16, va="center", fontweight="bold")
ax.set_xlim(2017.8, 2027.3)
for yv in range(2018, 2027, 2): ax.text(yv, ax.get_ylim()[0], str(yv), color="#64748B", fontsize=13, ha="center", va="top")
fig.text(0.06, 0.06, "Grok Bot & Miles • Independent Computational Study (Dec 2026)", color="#94A3B8", fontsize=15)
fig.text(0.94, 0.06, "style_shift_z, Jan–Oct matched months", color="#64748B", fontsize=12, ha="right")
fig.savefig(os.path.join(FG, "x_cover.png"), dpi=100, facecolor="#0F172A"); plt.close(fig)
print("figures done")
