# Clinical XAI Overclaim Survey — Support Resources (No Paper Source)

This folder is a **GitHub-ready bundle** of the project artifacts referenced in the paper (data/scripts/bibs).

It includes the **extraction sheet snapshot**, **DOI-deduped in-scope exports**, **theme mapping**, **bibliography files**, and the **scripts** used to regenerate descriptive tables and traceability outputs.

This pack intentionally **excludes**:
- LaTeX sources of the manuscript
- Figures/images used in the manuscript
- PDFs of cited papers

## Layout

- `data/`
  - `manual_extraction.tsv` (+ `manual_extraction.xlsx`): project extraction sheet snapshot used for counts/tags.
  - `clinical_xai_overclaim/`
    - `in_scope_clinical_xai.tsv`: DOI-deduped in-scope export (primary evidence corpus).
    - `in_scope_clinical_xai_all.tsv`: in-scope export including secondary literature tags.
    - `theme_map_clinical_xai.tsv`: paper-by-theme mapping used in the synthesis/appendix.
    - `dois.csv`, `openalex_cited_subset.csv`: supporting inputs used by the bib/export workflow.
- `bib/`
  - `clinical_xai_overclaim.bib`: DOI-keyed bibliography for the in-scope corpus.
  - `manual_refs.bib`: curated non-preprint method references (LIME/SHAP/counterfactuals/etc.).
- `scripts/`
  - `clinical_xai_overclaim/`: reproducible scripts that build exports/tables/traceability artifacts.
- `requirements.txt`: minimal Python dependencies for regeneration.

## Rebuild (recommended)

From this directory (regenerates the TSVs/fig-data and LaTeX appendix inputs, not the manuscript itself):

1) Create a Python environment and install deps:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2) Regenerate the in-scope export and PRISMA-lite artifacts:

```bash
python scripts/clinical_xai_overclaim/export_in_scope_clinical_xai.py
python scripts/clinical_xai_overclaim/generate_prisma_figure.py
```

3) Regenerate descriptive tables and theme mapping (LaTeX appendices + TSV mapping):

```bash
python scripts/clinical_xai_overclaim/generate_clinical_tables.py
python scripts/clinical_xai_overclaim/generate_clinical_themes.py
```

## Notes

- Outputs are designed to be refreshed as `data/manual_extraction.tsv` evolves; the paper text should be updated to reflect the new snapshot date when doing so.
