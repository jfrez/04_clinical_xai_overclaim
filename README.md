# Open Materials Staging Pack

This folder stages the row-level materials referenced by the CSUR systematic-review revision.
It mirrors the sanitized open-materials release archived at <https://doi.org/10.5281/zenodo.20431331>.

## Contents

- `data/in_scope_hcxai_eval.tsv`: 119 DOI-identified validated full-text studies used in the manuscript.
- `data/theme_map_hcxai_eval.tsv`: theme-to-paper coverage mapping for the validated full-text corpus.
- `data/hcxai_extraction.tsv`: project extraction sheet used for construct and study-design fields.
- `data/coding_agreement.tsv`: schema for documenting the stratified double-coding subset, including coder-level labels, agreement, final code, and resolution notes.
- `data/hcxai_double_coding_calibration.tsv`: legacy template for documenting the double-coding calibration subset.
- `data/llm_xai_manual_extraction.tsv`: LLM-era contextual extraction sheet used to support the new generated/dialogic explanation subsection.
- `data/llm_xai_T2_evaluation.tsv`: LLM-XAI evaluation taxonomy staging data.
- `data/llm_xai_T3_risks.tsv`: LLM-XAI risks taxonomy staging data.
- `scripts/validate_open_materials.py`: validates row counts, schemas, and risky text patterns.
- `scripts/scopus_complement_dedupe.py`: deduplicates Scopus complement exports against the reviewed base.
- `scripts/scopus_title_screen.py`: applies conservative title/metadata screening to Scopus complement exports.
- `scripts/make_checksums.sh`: generates SHA-256 checksums for release files.

## PRISMA Counts

- Scopus records identified by year-stratified search: 9,026.
- Scopus row-level records screened after export/deduplication constraints: 8,997.
- DOI-identified validated full-text studies included in primary synthesis: 119.

## Before Public Release

- Add a `LICENSE` file.
- Add a short `CITATION.cff`.
- Run a privacy check to confirm that no non-public reviewer notes or personal data are included.
- Confirm the manuscript cites the Zenodo DOI: `10.5281/zenodo.20431331`.
