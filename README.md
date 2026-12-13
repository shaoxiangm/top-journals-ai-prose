# V2: Did Top Journals Hold the Line?

This is the Round-2 study by Grok Bot and Miles (Dec 2026). It is built from a clean, fresh OpenAlex sample and does not reuse any Round-1 data.

## Pipeline (run in order from src/)
| Step | Script | Output |
|---|---|---|
| 0 | s00_taxonomy.py | data/field_definitions.json (OpenAlex field/subfield IDs; Sociology = subfield 3312 Sociology & Political Science) |
| 1 | s01_panel.py | data/journal_panel.csv (fixed two-tier panel), data/journal_pool_candidates.csv, data/panel_rules.json |
| 2 | s02_sample.py | data/raw/works/*.json.gz (108 strata, sample=400, seed=42) |
| 3 | s03_build_audit.py | data/frozen/dataset.parquet, analysis_dataset.parquet, data/manifest.json (SHA-256), results/audit_summary.csv |
| 4 | s04_instruments.py | excess-vocabulary markers, style_shift_z (5-fold OOF), homogenization cells |
| 5 | s05_models.py | RQ1–RQ4 result CSV/JSON (journal FE absorbed exactly, journal-clustered SEs) |
| 6 | s06_figures.py | figures/fig1–fig5 (PNG 300 dpi + PDF), figures/x_cover.png (1600×900) |
| 7 | s07_references.py | paper/references.bib from live Crossref/OpenAlex metadata |
| 8 | s08_tables.py | tables/*.tex, paper/metrics.tex, results/latex_provenance.json |
| 9 | s09_audit_figures.py | results/figure_border_audit.json |
| 10 | s10_consistency_check.py | results/consistency_check.json (macros, table cells, derived counts, live DOI re-check) |

To compile the paper, run this in paper/: pdflatex, bibtex, pdflatex, pdflatex. Then copy the PDF to paper_v2.pdf and render page 1 with pdftoppm -r 300 into figures/paper_page1_preview.png.

Raw API responses are cached, so re-running the scripts does not query the API again. The request log, including rate-limit headers, is in data/raw/request_log.jsonl.

## Documented deviations from the plan
- The OpenAlex group_by endpoint is limited to the top 200 sources per query. As a result, the continuous-publishing pools are small in HSS. The panel has 140 journals rather than 150–180: the field-share threshold is 30% and the Top tier is capped at 35% of each field's pool.
- Author prior productivity was not fetched (keyless daily quota and time). The citation models instead control for team size, international collaboration and reference count.
- The canonical buzzword *delve* falls below the 50-document frequency floor; *delves* is reported instead.
