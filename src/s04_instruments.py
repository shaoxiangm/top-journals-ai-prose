"""Step 4: features + Instrument A (cross-field excess vocabulary) + Instrument B (style_shift_z) + length-controlled homogenization."""
import os, re, json
import numpy as np, pandas as pd
from collections import Counter
from scipy import sparse
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer, TfidfTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score
from oa_client import ROOT
R = os.path.join(ROOT, "results")
TOK = re.compile(r"[a-z]+")
TOPIC = set("""covid coronavirus sars cov pandemic pandemics lockdown lockdowns vaccine vaccines vaccination omicron delta wuhan
llm llms gpt chatgpt openai bert transformer transformers generative genai ai artificial intelligence chatbot chatbots prompt prompts prompting
metaverse blockchain ukraine russia war invasion monkeypox mpox climate esg net zero diffusion multimodal agentic agent agents foundation
large language models model rag quantum""".split())
FIELDS = ["Computer Science", "Physics & Astronomy", "Medicine", "Economics", "Sociology", "History"]


def mattr(toks, w=50):
    if len(toks) < w: return len(set(toks)) / max(len(toks), 1)
    c = Counter(toks[:w]); vals = [len(c)]
    for i in range(w, len(toks)):
        c[toks[i]] += 1; o = toks[i - w]; c[o] -= 1
        if c[o] == 0: del c[o]
        vals.append(len(c))
    return float(np.mean(vals)) / w


def feats(text):
    toks = TOK.findall(text.lower())
    sents = [s for s in re.split(r"(?<=[.!?])\s+", text) if len(s.split()) >= 3]
    sl = np.array([len(s.split()) for s in sents]) if sents else np.array([len(text.split())])
    raw = text.split(); n = max(len(raw), 1)
    return dict(n_alpha=len(toks), sent_len_mean=sl.mean(), sent_len_sd=sl.std(), n_sent=len(sl),
                commas_per_sent=text.count(",") / len(sl), semicolon_colon_per100=100 * (text.count(";") + text.count(":")) / n,
                paren_per100=100 * text.count("(") / n, dash_per100=100 * (text.count("—") + text.count("–") + text.count(" - ")) / n,
                mattr50=mattr(toks), numeric_density=100 * sum(any(ch.isdigit() for ch in w) for w in raw) / n,
                trunc100=" ".join(toks[:100]), alpha=" ".join(toks))


def main():
    df = pd.read_parquet(os.path.join(ROOT, "data", "frozen", "analysis_dataset.parquet"))
    F = pd.DataFrame([feats(t) for t in df.abstract])
    df = pd.concat([df.reset_index(drop=True), F], axis=1)
    df["period"] = np.select([df.year <= 2022, df.year <= 2024], ["P0", "P1"], "P2")
    # ---------------- Instrument A ----------------
    cv = CountVectorizer(token_pattern=r"(?u)\b[a-z]{3,}\b", binary=True, min_df=1)
    X = cv.fit_transform(df.alpha); vocab = np.array(cv.get_feature_names_out())
    tot = np.asarray(X.sum(0)).ravel(); keep = (tot >= 50) & ~np.isin(vocab, list(TOPIC))
    X = X[:, keep]; vocab = vocab[keep]
    rows = []
    for f in FIELDS:
        for p in ["P0", "P1", "P2"]:
            m = ((df.field == f) & (df.period == p)).values
            rows.append((f, p, m.sum(), np.asarray(X[m].sum(0)).ravel()))
    stats = {}
    for f in FIELDS:
        d = {p: (n, c) for ff, p, n, c in rows if ff == f}
        n0, c0 = d["P0"]
        for p in ["P1", "P2"]:
            n1, c1 = d[p]
            r0 = (c0 + 0.5) / (n0 + 1); r1 = (c1 + 0.5) / (n1 + 1)
            lor = np.log(r1 / (1 - r1)) - np.log(r0 / (1 - r0))
            se = np.sqrt(1 / (c1 + 0.5) + 1 / (n1 - c1 + 0.5) + 1 / (c0 + 0.5) + 1 / (n0 - c0 + 0.5))
            stats[(f, p)] = (lor, lor / se, r0, r1)
    out = pd.DataFrame({"word": vocab, "total_docs": tot[keep]})
    for p in ["P1", "P2"]:
        out[f"n_fields_sig_up_{p}"] = sum(((stats[(f, p)][1] > 1.96) & (stats[(f, p)][0] > np.log(1.5))).astype(int) for f in FIELDS)
        out[f"mean_lor_{p}"] = np.mean([stats[(f, p)][0] for f in FIELDS], axis=0)
    for i, p in enumerate(["P0", "P1", "P2"]):
        out[f"rate_{p}"] = np.mean([(stats[(f, "P1")][2] if p == "P0" else stats[(f, p)][3]) for f in FIELDS], axis=0)
    out["ratio_P1_P0"] = out.rate_P1 / out.rate_P0; out["ratio_P2_P1"] = out.rate_P2 / out.rate_P1; out["ratio_P2_P0"] = out.rate_P2 / out.rate_P0
    w1 = (out.n_fields_sig_up_P1 >= 4) & (out.ratio_P2_P1 <= 1.0)
    w2 = (out.n_fields_sig_up_P2 >= 4) & (out.ratio_P2_P1 >= 1.15)
    out["wave"] = np.select([w1, w2, (out.n_fields_sig_up_P1 >= 4) | (out.n_fields_sig_up_P2 >= 4)], ["Wave-1", "Wave-2", "Persistent"], "")
    mk = out[out.wave != ""].sort_values("mean_lor_P2", ascending=False)
    mk.to_csv(os.path.join(R, "excess_vocabulary_markers.csv"), index=False)
    for w in ["delve", "delves", "intricate", "underscore", "underscores", "tapestry", "multifaceted", "pivotal", "showcasing", "notably", "realm"]:
        if w in set(out.word):
            pass
    out[out.word.isin(["delve", "delves", "delving", "intricate", "underscore", "underscores", "tapestry", "multifaceted", "pivotal", "showcasing", "notably", "realm", "nuanced", "landscape", "crucial", "enhancing", "comprehensive"])].to_csv(os.path.join(R, "canonical_buzzword_check.csv"), index=False)
    sets = {k: set(mk.word[mk.wave == k]) for k in ["Wave-1", "Wave-2", "Persistent"]}
    allm = set(mk.word)
    def rate(s, S): 
        t = s.split(); return 100 * sum(1 for x in t if x in S) / max(len(t), 1)
    df["excess_rate"] = [rate(s, allm) for s in df.alpha]
    df["wave1_rate"] = [rate(s, sets["Wave-1"]) for s in df.alpha]
    df["wave2_rate"] = [rate(s, sets["Wave-2"]) for s in df.alpha]
    print("markers", {k: len(v) for k, v in sets.items()}, flush=True)
    # ---------------- Instrument B ----------------
    cv2 = CountVectorizer(token_pattern=r"(?u)\b[a-z]{2,}\b", binary=True)
    Xb = cv2.fit_transform(df.alpha); vb = np.array(cv2.get_feature_names_out())
    rates = np.vstack([np.asarray(Xb[(df.field == f).values].mean(0)).ravel() for f in FIELDS])
    cross = (rates.min(0) >= 0.003) & (rates.max(0) / np.maximum(rates.min(0), 1e-9) <= 5) & ~np.isin(vb, list(TOPIC))
    style_vocab = vb[cross]
    pd.Series(style_vocab).to_csv(os.path.join(R, "style_vocabulary.csv"), index=False, header=["word"])
    SYN = ["sent_len_mean", "sent_len_sd", "commas_per_sent", "semicolon_colon_per100", "paren_per100", "dash_per100", "mattr50"]
    cvs = CountVectorizer(vocabulary=list(style_vocab), token_pattern=r"(?u)\b[a-z]{2,}\b")
    C = cvs.transform(df.alpha)
    lab = np.where(df.year <= 2021, 0, np.where(df.year >= 2024, 1, -1)); tr = lab >= 0
    strat = (df.field + df.tier + lab.astype(str)).values
    oof = np.full(len(df), np.nan); mid = np.zeros(len(df)); aucs = []
    idx_tr = np.where(tr)[0]; idx_mid = np.where(~tr)[0]
    skf = StratifiedKFold(5, shuffle=True, random_state=42)
    coefs = []
    for k, (a, b) in enumerate(skf.split(idx_tr, strat[idx_tr])):
        ia, ib = idx_tr[a], idx_tr[b]
        tf = TfidfTransformer(sublinear_tf=True).fit(C[ia]); sc = StandardScaler().fit(df.loc[ia, SYN])
        mk_ = lambda ii: sparse.hstack([tf.transform(C[ii]), sparse.csr_matrix(sc.transform(df.loc[ii, SYN]) * 0.3)]).tocsr()
        clf = LogisticRegression(C=1.0, max_iter=3000, solver="liblinear").fit(mk_(ia), lab[ia])
        oof[ib] = clf.decision_function(mk_(ib)); mid[idx_mid] += clf.decision_function(mk_(idx_mid)) / 5
        aucs.append(roc_auc_score(lab[ib], oof[ib])); coefs.append(clf.coef_.ravel())
    oof[idx_mid] = mid[idx_mid]
    base = df.year <= 2022
    df["style_logodds"] = oof
    df["style_shift_z"] = (oof - oof[base].mean()) / oof[base].std()
    names = list(style_vocab) + SYN; cm = np.mean(coefs, 0)
    pd.DataFrame({"feature": names, "mean_coef": cm}).sort_values("mean_coef").to_csv(os.path.join(R, "style_classifier_coefs.csv"), index=False)
    lex_auc = roc_auc_score(lab[tr], df.excess_rate.values[tr])
    json.dump(dict(n_style_vocab=int(len(style_vocab)), n_syntactic=len(SYN), fold_auc=aucs, mean_auc=float(np.mean(aucs)),
                   n_train=int(tr.sum()), n_scored_mid=int((~tr).sum()), excess_rate_auc=float(lex_auc),
                   n_wave1=len(sets["Wave-1"]), n_wave2=len(sets["Wave-2"]), n_persistent=len(sets["Persistent"]),
                   z_baseline="mean 0, SD 1 over 2018-2022 papers"), open(os.path.join(R, "instrument_summary.json"), "w"), indent=1)
    print("AUC", np.round(aucs, 3), "style vocab", len(style_vocab), flush=True)
    # ---------------- Homogenization ----------------
    rng = np.random.default_rng(42); hom = []
    elig = df.n_alpha >= 100
    for col, lab_ in [("trunc100", "trunc100"), ("alpha", "full")]:
        for f in FIELDS:
            sub = df[(df.field == f) & elig]
            V = TfidfVectorizer(token_pattern=r"(?u)\b[a-z]{2,}\b", sublinear_tf=True, min_df=2).fit(sub[col])
            for (t, y), g in sub.groupby(["tier", "year"]):
                M = V.transform(g[col]); n = M.shape[0]
                def mpc(w):
                    s = np.asarray(M.T @ w).ravel(); return (s @ s - (w ** 2).sum()) / (w.sum() ** 2 - (w ** 2).sum())
                est = mpc(np.ones(n))
                bs = [mpc(np.bincount(rng.integers(0, n, n), minlength=n).astype(float)) for _ in range(200)]
                hom.append(dict(measure=lab_, field=f, tier=t, year=y, n=n, cos=est, lo=np.percentile(bs, 2.5), hi=np.percentile(bs, 97.5), bs=json.dumps(list(np.round(bs, 6)))))
    H = pd.DataFrame(hom); H.to_csv(os.path.join(R, "homogenization_cells.csv"), index=False)
    df.drop(columns=["alpha", "trunc100"]).to_parquet(os.path.join(ROOT, "data", "frozen", "features.parquet"), index=False)
    print("done", len(df))


if __name__ == "__main__":
    main()
