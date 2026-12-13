"""Step 3: parse raw pages -> frozen dataset + SHA256 manifest; then mandatory audit -> analysis dataset."""
import glob, gzip, json, os, re, html
import numpy as np, pandas as pd
from multiprocessing import Pool
from oa_client import ROOT, RAW, sha256, utcnow
from s00_taxonomy import FIELDS
from s02_sample import N_PER, SEED, COMMON, SELECT
ANGLO = {"US", "GB", "CA", "AU", "NZ", "IE"}
HTML_RE = re.compile(r"</?[a-zA-Z][^>]{0,80}>|&[a-z]{2,8};|&#\d+;")
COPY_RE = re.compile(r"(©|\(c\)\s*(19|20)\d\d|\bcopyright\b|\ball rights reserved\b|\bpublished by elsevier\b|\bthis article is protected by copyright\b).*$", re.I | re.S)
HEAD_WORDS = r"(background|objectives?|aims?|purpose|introduction|methods?|methodology|materials and methods|design|setting|participants|interventions?|measurements?|results?|findings|conclusions?|discussion|significance|context|implications)"
HEAD_RE = re.compile(r"(^|(?<=[.!?]\s))" + HEAD_WORDS + r"\s*[:：]\s*", re.I)
HEAD_CAPS_RE = re.compile(r"\b(BACKGROUND|OBJECTIVES?|AIMS?|PURPOSE|INTRODUCTION|METHODS?|RESULTS?|FINDINGS|CONCLUSIONS?|DISCUSSION)\b\s*[:：]?\s*")
EMERALD_RE = re.compile(r"\b(Design/methodology/approach|Originality/value|Research limitations/implications|Practical implications|Social implications)\b\s*[:：]?\s*")
NONLATIN_RE = re.compile(r"[\u0400-\u04FF\u0590-\u06FF\u0900-\u097F\u3040-\u30FF\u3400-\u9FFF\uAC00-\uD7AF]")


def reconstruct(inv):
    if not inv: return ""
    pos = {p: w for w, ps in inv.items() for p in ps}
    return " ".join(pos[i] for i in sorted(pos))


def aid(a):
    i = ((a or {}).get("author") or {}).get("id") or ""
    return i.rsplit("/", 1)[-1] or None


def lang_of(countries):
    c = [x for x in (countries or []) if x]
    if not c: return None
    a = [x in ANGLO for x in c]
    return "Anglophone" if all(a) else ("Non-Anglophone" if not any(a) else "Mixed")


def langcheck(t):
    from langdetect import detect, DetectorFactory
    DetectorFactory.seed = 0
    w = t.split(); h = len(w) // 2; out = []
    for seg in (t, " ".join(w[:h]), " ".join(w[h:])):
        try: out.append(detect(seg))
        except Exception: out.append("unk")
    return out


def build():
    panel = pd.read_csv(os.path.join(ROOT, "data", "journal_panel.csv"))
    tier_of = dict(zip(panel.source_id, panel.tier)); field_of = dict(zip(panel.source_id, panel.field))
    rows, strata = [], []
    for fp in sorted(glob.glob(os.path.join(RAW, "works", "*.json.gz"))):
        blob = json.load(gzip.open(fp, "rt"))
        name = os.path.basename(fp).replace(".json.gz", "")
        for w in blob["response"]["results"]:
            au = w.get("authorships") or []
            first = next((a for a in au if a.get("author_position") == "first"), au[0] if au else None)
            last = next((a for a in au if a.get("author_position") == "last"), au[-1] if au else None)
            cids = set(w.get("corresponding_author_ids") or [])
            corr = next((a for a in au if (a.get("author") or {}).get("id") in cids), None) or next((a for a in au if a.get("is_corresponding")), None)
            lc = corr if corr is not None else last
            allc = sorted({c for a in au for c in (a.get("countries") or []) if c})
            cby = {d["year"]: d["cited_by_count"] for d in (w.get("counts_by_year") or [])}
            src = ((w.get("primary_location") or {}).get("source") or {})
            s = (src.get("id") or "").rsplit("/", 1)[-1]
            y = w.get("publication_year")
            per_author = [lang_of(a.get("countries")) for a in au]
            rows.append(dict(work_id=w["id"].rsplit("/", 1)[-1], doi=w.get("doi"), title=w.get("title"), stratum_file=name,
                             field=field_of.get(s), tier=tier_of.get(s), year=y, pub_date=w.get("publication_date"), language=w.get("language"),
                             source_id=s, source_name=src.get("display_name"), n_authors=len(au), countries_all=";".join(allc),
                             intl_collab=int((w.get("countries_distinct_count") or 0) > 1),
                             first_author_id=aid(first), last_author_id=aid(last),
                             first_lang=lang_of((first or {}).get("countries")), lastcorr_lang=lang_of((lc or {}).get("countries")),
                             all_lang=("Anglophone" if per_author and all(x == "Anglophone" for x in per_author) else
                                       "Non-Anglophone" if per_author and all(x == "Non-Anglophone" for x in per_author) else
                                       ("Mixed" if per_author and all(x is not None for x in per_author) else None)),
                             cited_by_count=w.get("cited_by_count"), cit_t0=cby.get(y, 0), cit_t1=cby.get((y or 0) + 1, 0),
                             referenced_works_count=w.get("referenced_works_count"),
                             abstract_raw=reconstruct(w.get("abstract_inverted_index"))))
    df = pd.DataFrame(rows)
    n_ret = len(df)
    df = df.drop_duplicates("work_id")
    df["cit_2y"] = df.cit_t0 + df.cit_t1
    out = os.path.join(ROOT, "data", "frozen"); os.makedirs(out, exist_ok=True)
    df.to_parquet(os.path.join(out, "dataset.parquet"), index=False)
    raw = sorted(glob.glob(os.path.join(RAW, "**", "*.json.gz"), recursive=True))
    log = [json.loads(l) for l in open(os.path.join(RAW, "request_log.jsonl"))]
    paid = [r for r in log if r.get("credits_used") not in (None, "0")]
    man = dict(created_utc=utcnow(), source="OpenAlex REST API (no key, mailto polite pool)",
               sampling=dict(method="OpenAlex sample=N&seed=S per (field,tier,year) stratum; OR-filter on frozen panel source ids",
                             n_per_stratum=N_PER, seed=SEED, common_filter=COMMON, select=SELECT,
                             field_definitions={k: dict(group=v[0], filter=v[1]) for k, v in FIELDS.items()}),
               n_records_returned=int(n_ret), n_unique=int(len(df)),
               api_calls_logged=len(log), api_calls_with_credit_cost=len(paid),
               last_credits_remaining=log[-1].get("credits_remaining"),
               files={"data/journal_panel.csv": sha256(os.path.join(ROOT, "data", "journal_panel.csv")),
                      "data/frozen/dataset.parquet": sha256(os.path.join(out, "dataset.parquet"))},
               raw_files_sha256={os.path.relpath(f, ROOT): sha256(f) for f in raw})
    json.dump(man, open(os.path.join(ROOT, "data", "manifest.json"), "w"), indent=1)
    print("returned", n_ret, "unique", len(df))
    return df


def audit(df):
    steps = [("sampled_unique", "Sampled records (unique work ids)", len(df), 0, "n/a")]
    m = df.abstract_raw.fillna("").str.strip().eq("")
    steps.append(("empty", "Empty reconstructed abstract", len(df), int(m.sum()), "dropped")); df = df[~m].copy()
    t = df.abstract_raw
    fl = t.str.contains(HTML_RE); t = t.str.replace(HTML_RE, " ", regex=True).map(html.unescape)
    steps.append(("html", "HTML tags/entities stripped", len(df), int(fl.sum()), "stripped"))
    fl = t.str.contains(COPY_RE); t = t.str.replace(COPY_RE, "", regex=True)
    steps.append(("copyright", "Copyright tail stripped", len(df), int(fl.sum()), "stripped"))
    fl = t.str.contains(HEAD_RE) | t.str.contains(HEAD_CAPS_RE) | t.str.contains(EMERALD_RE)
    t = t.str.replace(EMERALD_RE, "", regex=True).str.replace(HEAD_CAPS_RE, "", regex=True).str.replace(HEAD_RE, "", regex=True)
    t = t.str.replace(r"\s+", " ", regex=True).str.strip()
    steps.append(("headings", "Structured-abstract headings stripped", len(df), int(fl.sum()), "stripped"))
    df["abstract"] = t
    nl = t.map(lambda s: len(NONLATIN_RE.findall(s)) / max(len(s), 1))
    with Pool(8) as p: langs = p.map(langcheck, t.tolist(), chunksize=200)
    whole = np.array([l[0] for l in langs]); half_bad = np.array([(l[1] != "en") or (l[2] != "en") for l in langs])
    m = (whole != "en") | (nl.values > 0.01)
    steps.append(("non_english", "Non-English (langdetect or >1% non-Latin script)", len(df), int(m.sum()), "dropped"))
    df = df[~m].copy(); half_bad = half_bad[~m]
    m = half_bad & (df.abstract.str.split().str.len().values >= 40)
    steps.append(("bilingual", "Bilingual leakage (one half not English)", len(df), int(m.sum()), "dropped")); df = df[~m].copy()
    df["n_words"] = df.abstract.str.split().str.len()
    m = df.abstract.str.contains(r"(\.\.\.|…)\s*$", regex=True)
    steps.append(("truncated", "Truncated (ends with ellipsis)", len(df), int(m.sum()), "dropped")); df = df[~m].copy()
    m = df.n_words < 100
    steps.append(("short", "Short abstract (<100 words)", len(df), int(m.sum()), "dropped")); df = df[~m].copy()
    m = df.n_words > 600
    steps.append(("long", "Over-long abstract (>600 words)", len(df), int(m.sum()), "dropped")); df = df[~m].copy()
    m = df.duplicated("abstract")
    steps.append(("dup_text", "Duplicate abstract text", len(df), int(m.sum()), "dropped")); df = df[~m].copy()
    df["month"] = pd.to_datetime(df.pub_date, errors="coerce").dt.month
    df["janoct"] = (df.month <= 10).astype(int)
    steps.append(("final", "Final audited analysis sample", len(df), 0, "n/a"))
    steps.append(("final_janoct", "of which published Jan-Oct (matched-month sample)", len(df), int(df.janoct.sum()), "subset"))
    a = pd.DataFrame(steps, columns=["step", "description", "n_in", "n_affected", "action"])
    a.to_csv(os.path.join(ROOT, "results", "audit_summary.csv"), index=False)
    mc = df.groupby(["year", "month"]).size().rename("n").reset_index()
    mc["share_of_year"] = mc.n / mc.groupby("year").n.transform("sum")
    mc.to_csv(os.path.join(ROOT, "results", "monthly_coverage.csv"), index=False)
    df.groupby(["field", "tier", "year"]).agg(n=("work_id", "size"), n_janoct=("janoct", "sum"),
        n_venues=("source_id", "nunique")).reset_index().to_csv(os.path.join(ROOT, "results", "stratum_counts.csv"), index=False)
    df.drop(columns=["abstract_raw"]).to_parquet(os.path.join(ROOT, "data", "frozen", "analysis_dataset.parquet"), index=False)
    man = json.load(open(os.path.join(ROOT, "data", "manifest.json")))
    man["files"]["data/frozen/analysis_dataset.parquet"] = sha256(os.path.join(ROOT, "data", "frozen", "analysis_dataset.parquet"))
    json.dump(man, open(os.path.join(ROOT, "data", "manifest.json"), "w"), indent=1)
    print(a.to_string())


if __name__ == "__main__":
    audit(build())
