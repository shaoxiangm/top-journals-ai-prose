"""Step 1: build and freeze the fixed two-tier journal panel from OpenAlex.
Rules (all programmatic, documented in data/panel_rules.json):
 1. For each field x year (2018-2026), group eligible works (English journal articles with abstracts whose primary
    topic is in the field) by primary source; keep the 200 highest-volume sources per field-year (OpenAlex group_by page).
 2. Active/continuous pool: sources present with >= MIN_PER_YEAR eligible field articles in EVERY year 2018-2026.
 3. A source in several fields' pools is assigned to the field where it has the most eligible articles; it must also
    devote >= MIN_FIELD_SHARE of all its eligible 2018-2026 articles to that field (field-dominant journals only).
 4. Impact = mean of within-field percentile ranks of summary_stats.2yr_mean_citedness and summary_stats.h_index.
 5. Top/Selective tier = top N_TOP by impact.  Standard/Broad tier = N_STD sources evenly spaced in impact rank
    within the 25th-65th impact percentile band of the field pool.
"""
import json, os
import numpy as np, pandas as pd
from oa_client import get, ROOT, utcnow
from s00_taxonomy import FIELDS

YEARS = list(range(2018, 2027))
COMMON = "has_abstract:true,language:en,type:article,primary_location.source.type:journal"
MIN_PER_YEAR, MIN_FIELD_SHARE, N_TOP, N_STD, BAND = 10, 0.3, 12, 18, (0.25, 0.65)
TOP_MAX_SHARE = 0.35  # small pools: top tier capped at 35% of the eligible field pool


def slug(s):
    return s.lower().replace(" & ", "_").replace(" ", "_")


def sid(u):
    return u.rsplit("/", 1)[-1]


def main():
    counts = []
    for f, (g, flt, _) in FIELDS.items():
        for y in YEARS:
            d = get("/works", {"filter": f"{COMMON},{flt},publication_year:{y}", "group_by": "primary_location.source.id",
                               "per-page": 200}, f"panel/gb_{slug(f)}_{y}")
            for x in d["group_by"]:
                if x["key"] and x["key"] != "unknown":
                    counts.append(dict(field=f, year=y, source_id=sid(x["key"]), name=x["key_display_name"], n=x["count"]))
    c = pd.DataFrame(counts)
    wide = c.pivot_table(index=["field", "source_id"], columns="year", values="n", aggfunc="sum").reindex(columns=YEARS)
    ok = wide.notna().all(axis=1) & (wide.fillna(0) >= MIN_PER_YEAR).all(axis=1)
    pool = wide[ok].copy()
    pool["n_field_2018_2026"] = pool[YEARS].sum(axis=1)
    pool = pool.reset_index()
    print("continuous pool per field:", pool.groupby("field").size().to_dict(), flush=True)
    # field assignment for multi-field sources
    pool = pool.sort_values("n_field_2018_2026", ascending=False)
    pool["n_fields_in_pool"] = pool.groupby("source_id")["field"].transform("size")
    pool = pool.drop_duplicates("source_id", keep="first")
    ids = pool.source_id.tolist()
    meta, tot = [], {}
    for i in range(0, len(ids), 100):
        b = ids[i:i + 100]
        d = get("/sources", {"filter": "openalex:" + "|".join(b), "per-page": 100,
                             "select": "id,display_name,type,issn_l,host_organization_name,works_count,cited_by_count,summary_stats,counts_by_year"},
                f"panel/sources_{i // 100:03d}")
        for s in d["results"]:
            ss = s.get("summary_stats") or {}
            cby = {x["year"]: x["works_count"] for x in s.get("counts_by_year") or []}
            meta.append(dict(source_id=sid(s["id"]), display_name=s["display_name"], source_type=s.get("type"), issn_l=s.get("issn_l"),
                             publisher=s.get("host_organization_name"), works_count=s.get("works_count"),
                             two_yr_mean_citedness=ss.get("2yr_mean_citedness"), h_index=ss.get("h_index"), i10_index=ss.get("i10_index"),
                             works_2018_2026_all_types=int(sum(cby.get(y, 0) for y in YEARS))))
        d = get("/works", {"filter": f"{COMMON},publication_year:2018-2026,primary_location.source.id:" + "|".join(b),
                           "group_by": "primary_location.source.id", "per-page": 200}, f"panel/totals_{i // 100:03d}")
        for x in d["group_by"]:
            tot[sid(x["key"])] = x["count"]
    m = pd.DataFrame(meta)
    pool = pool.merge(m, on="source_id", how="left")
    pool["n_eligible_all_fields_2018_2026"] = pool.source_id.map(tot)
    pool["field_share"] = pool.n_field_2018_2026 / pool.n_eligible_all_fields_2018_2026
    pool["excluded_reason"] = ""
    pool.loc[pool.source_type != "journal", "excluded_reason"] = "not journal"
    pool.loc[(pool.excluded_reason == "") & (pool.field_share < MIN_FIELD_SHARE), "excluded_reason"] = "field share < 0.3"
    pool.loc[(pool.excluded_reason == "") & (pool.two_yr_mean_citedness.isna() | pool.h_index.isna()), "excluded_reason"] = "missing impact stats"
    pool.to_csv(os.path.join(ROOT, "data", "journal_pool_candidates.csv"), index=False)
    el = pool[pool.excluded_reason == ""].copy()
    el["pct_2yr"] = el.groupby("field").two_yr_mean_citedness.rank(pct=True)
    el["pct_h"] = el.groupby("field").h_index.rank(pct=True)
    el["impact_score"] = (el.pct_2yr + el.pct_h) / 2
    el["impact_pct"] = el.groupby("field").impact_score.rank(pct=True, method="first")
    panel = []
    for f in FIELDS:
        e = el[el.field == f].sort_values(["impact_score", "two_yr_mean_citedness"], ascending=False)
        top = e.head(min(N_TOP, int(np.floor(TOP_MAX_SHARE * len(e))))).assign(tier="Top")
        band = e[(e.impact_pct >= BAND[0]) & (e.impact_pct <= BAND[1]) & ~e.source_id.isin(top.source_id)].sort_values("impact_score", ascending=False)
        if len(band) > N_STD:
            idx = np.unique(np.round(np.linspace(0, len(band) - 1, N_STD)).astype(int))
            band = band.iloc[idx]
        std = band.assign(tier="Standard")
        print(f, "eligible", len(e), "top", len(top), "standard", len(std), flush=True)
        panel += [top, std]
    p = pd.concat(panel)
    p["group"] = p.field.map({k: v[0] for k, v in FIELDS.items()})
    cols = ["source_id", "display_name", "field", "group", "tier", "two_yr_mean_citedness", "h_index", "i10_index", "impact_score", "impact_pct",
            "works_count", "works_2018_2026_all_types", "n_field_2018_2026", "n_eligible_all_fields_2018_2026", "field_share",
            "issn_l", "publisher", "n_fields_in_pool"] + YEARS
    p = p[cols].rename(columns={y: f"n_field_{y}" for y in YEARS})
    p.to_csv(os.path.join(ROOT, "data", "journal_panel.csv"), index=False)
    json.dump(dict(created_utc=utcnow(), common_filter=COMMON, years=YEARS, min_per_year=MIN_PER_YEAR, min_field_share=MIN_FIELD_SHARE,
                   n_top=N_TOP, n_std=N_STD, std_band=BAND, groupby_page_size=200, doc=__doc__,
                   pool_sizes=pool.groupby("field").size().to_dict(), eligible_sizes=el.groupby("field").size().to_dict()),
              open(os.path.join(ROOT, "data", "panel_rules.json"), "w"), indent=1)
    print("panel size", len(p))
    print(p.groupby(["field", "tier"]).agg(n=("source_id", "size"), med2yr=("two_yr_mean_citedness", "median"), medh=("h_index", "median")).to_string())


if __name__ == "__main__":
    main()
