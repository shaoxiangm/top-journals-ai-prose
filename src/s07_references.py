"""Verify every reference via live Crossref (DOI) or OpenAlex lookup; write paper/references.bib from returned metadata only."""
import json, os, re, requests
from oa_client import ROOT, MAILTO, get
REFS = {"kobak2025": "10.1126/sciadv.adt3813", "liang2023detectors": "10.1016/j.patter.2023.100779",
        "santossilva2006": "10.1162/rest.88.4.641", "cameron1990": "10.1016/0304-4076(90)90014-k",
        "mccarthy2010": "10.3758/brm.42.2.381", "covington2010": "10.1080/09296171003643098",
        "amano2023": "10.1371/journal.pbio.3002184", "priem2022": "10.48550/arxiv.2205.01833",
        "liang2024mapping": "10.48550/arxiv.2404.01268", "liang2024monitoring": "10.48550/arxiv.2403.07183",
        "gray2024": "10.48550/arxiv.2403.16887", "fortunato2018": "10.1126/science.aao0185"}
out, log = [], {}
for key, doi in REFS.items():
    r = requests.get(f"https://api.crossref.org/works/{doi}", params={"mailto": MAILTO}, timeout=60)
    if r.status_code == 200:
        m = r.json()["message"]
        title = m["title"][0]; authors = [f"{a.get('family','')}, {a.get('given','')}".strip(", ") for a in m.get("author", [])]
        year = (m.get("published-print") or m.get("published-online") or m.get("issued"))["date-parts"][0][0]
        venue = (m.get("container-title") or [""])[0]; src = "crossref"
    else:
        w = get(f"/works/doi:{doi}", {}, f"refs/{key}")
        title = w["title"]; authors = [a["author"]["display_name"] for a in w["authorships"]]
        year = w["publication_year"]; venue = ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or "arXiv"; src = "openalex"
        if doi.startswith("10.48550"):
            venue_oa = venue; venue = "arXiv preprint (OpenAlex primary venue: " + venue_oa + ")" if venue_oa != "arXiv" else "arXiv preprint"
    log[key] = dict(doi=doi, source=src, title=title, year=year, venue=venue, n_authors=len(authors))
    esc = lambda s: re.sub(r"([&%#_])", r"\\\1", s or "")
    out.append(f"@article{{{key},\n  author = {{{' and '.join(esc(a) for a in authors)}}},\n  title = {{{{{esc(title)}}}}},\n  journal = {{{esc(venue)}}},\n  year = {{{year}}},\n  doi = {{{doi}}}\n}}\n")
    print(key, src, year, title[:70], "|", venue[:40])
os.makedirs(os.path.join(ROOT, "refs"), exist_ok=True) if False else None
os.makedirs(os.path.join(ROOT, "data", "raw", "refs"), exist_ok=True)
open(os.path.join(ROOT, "paper", "references.bib"), "w").write("\n".join(out))
json.dump(log, open(os.path.join(ROOT, "results", "reference_verification.json"), "w"), indent=1)
