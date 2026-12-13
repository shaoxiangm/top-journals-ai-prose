"""Step 2: stratified sample per (field, tier, year) from the frozen panel via OR-filter on source IDs, sample=N, seed=42."""
import os, sys
import pandas as pd
from oa_client import get, ROOT
from s00_taxonomy import FIELDS
from s01_panel import slug
YEARS = list(range(2018, 2027)); N_PER = 400; SEED = 42
COMMON = "has_abstract:true,language:en,type:article"
SELECT = ("id,doi,title,publication_year,publication_date,language,type,primary_location,authorships,abstract_inverted_index,"
          "cited_by_count,counts_by_year,primary_topic,referenced_works_count,countries_distinct_count,corresponding_author_ids")

def stratum_filter(field, ids, year):
    return f"{COMMON},{FIELDS[field][1]},publication_year:{year},primary_location.source.id:" + "|".join(ids)

if __name__ == "__main__":
    p = pd.read_csv(os.path.join(ROOT, "data", "journal_panel.csv"))
    for (f, t), g in p.groupby(["field", "tier"]):
        for y in YEARS:
            flt = stratum_filter(f, g.source_id.tolist(), y)
            n = 0
            for page in range(1, N_PER // 200 + 1):
                d = get("/works", {"filter": flt, "sample": N_PER, "seed": SEED, "per-page": 200, "page": page, "select": SELECT},
                        f"works/{slug(f)}_{t.lower()}_{y}_p{page}")
                n += len(d["results"])
                if len(d["results"]) < 200: break
            print(f, t, y, n, d["meta"]["count"], flush=True)
