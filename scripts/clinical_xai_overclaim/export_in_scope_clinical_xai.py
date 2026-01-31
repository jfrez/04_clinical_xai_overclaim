#!/usr/bin/env python3
"""Export in-scope subset for the Clinical XAI overclaim/validation survey.

Rule (heuristic, reproducible):
  - Clinical/healthcare signal in text (strong signals; avoid generic "disease")
  - AND XAI/interpretability signal in text

Defaults:
  - require DOI (stable citations)
  - dedupe by DOI
  - exclude secondary literature (surveys/reviews/guidelines) from the evidence corpus

Reads:
  - repo root: data/manual_extraction.tsv

Writes:
  - data/clinical_xai_overclaim/in_scope_clinical_xai.tsv
  - data/clinical_xai_overclaim/in_scope_clinical_xai_all.tsv (includes secondary literature)
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--sheet",
        type=Path,
        default=_repo_root() / "data" / "manual_extraction.tsv",
        help="Input extraction sheet (TSV).",
    )
    ap.add_argument(
        "--out",
        type=Path,
        default=_repo_root() / "data" / "clinical_xai_overclaim" / "in_scope_clinical_xai.tsv",
        help="Output TSV.",
    )
    ap.add_argument("--require-doi", action="store_true", default=True)
    ap.add_argument("--keep-non-doi", action="store_true", default=False)
    ap.add_argument("--dedupe-doi", action="store_true", default=True)
    ap.add_argument(
        "--include-secondary",
        action="store_true",
        default=False,
        help="Include surveys/reviews/guidelines in the exported evidence TSV (default: exclude).",
    )
    args = ap.parse_args()

    df = pd.read_csv(args.sheet, sep="\t")

    text_cols = [
        "title",
        "abstract",
        "domain",
        "task",
        "evaluation_design",
        "interaction_design",
        "explanation_techniques",
        "data_modality",
        "model",
    ]
    for c in text_cols:
        if c not in df.columns:
            df[c] = ""
    # Build separate text blobs to reduce leakage from free-form notes:
    # - clinical signal should primarily come from bibliographic framing (title/abstract/venue/domain/task)
    # - xai/eval signals can leverage extraction fields and narrative notes
    df["venue"] = df.get("venue", "").fillna("").astype(str)
    df["notes"] = df.get("notes", "").fillna("").astype(str)

    blob_full = df[text_cols + ["notes", "venue"]].fillna("").astype(str).agg(" ".join, axis=1)
    blob_clinical = (
        df[["title", "abstract", "domain", "task", "data_modality", "venue"]]
        .fillna("")
        .astype(str)
        .agg(" ".join, axis=1)
    )

    # Strong clinical/healthcare signals. Avoid generic "disease" because it triggers non-clinical domains
    # (e.g., plant disease). Prefer terms tied to healthcare settings, populations, and workflows.
    clinical_strong_pat = re.compile(
        r"(?:\bclinical\b|\bhospital\b|\bpatient(?:s)?\b|\bhealthcare\b|\bhealth care\b|\bmedical\b|\bmedicine\b|"
        r"\bphysician(?:s)?\b|\bclinician(?:s)?\b|\bnurs(?:e|es|ing)\b|\bradiolog(?:y|ist|ists)\b|"
        r"\bpatholog(?:y|ist|ists)\b|\boncolog(?:y|ist|ists)\b|\bcardiolog(?:y|ist|ists)\b|"
        r"\bneurolog(?:y|ist|ists)\b|\bdermatolog(?:y|ist|ists)\b|\bpublic health\b|\bepidemiolog(?:y|ist|ists)\b|"
        r"\behr\b|\bemr\b|\belectronic health record\b|\bicu\b|\btriage\b|\btelehealth\b|"
        r"\bdiagnos(?:is|tic|e|ed|ing)\b|\bprognos(?:is|tic|e|ed|ing)\b|\btherap(?:y|ies)\b|\btreatment\b|"
        r"\bx-?ray\b|\bmri\b|\bultrasound\b|\bmammograph(?:y|ic)?\b|\bhistopatholog(?:y|ic|ical)?\b|\bretina\b|\bfundus\b)",
        re.I,
    )
    venue_med_pat = re.compile(
        r"(?:medical|medicine|health|clinical|radiolog|digital medicine|informatics|oncolog|cardiolog|neurolog|"
        r"infectious|epidemiolog|public health|mhealth|telemedicine|imaging|patholog)",
        re.I,
    )
    domain_med_pat = re.compile(r"(?:health|healthcare|medical|medicine|clinical|hospital|patient)", re.I)

    # Hard negatives for scope hygiene: obvious non-clinical domains that sometimes co-occur with "XAI".
    nonclinical_pat = re.compile(
        r"(?:\bplant\b|\bleaf\b|\bcorn\b|\bcrop\b|\bagric(?:ultur(?:e|al))?\b|\bforgery\b|\bdeepfake\b|"
        r"\bsentiment(?:al)?\b|\bpower electronics\b|\bdrive systems\b|\btraffic\b|"
        r"\bx-?ray diffraction\b|\bdiffraction patterns?\b|\bcrystallograph(?:y|ic)\b|\bspace group\b|"
        r"\bxanes\b|\bxas\b|\bx-?ray absorption\b|\bnear-?edge\b|\bx-?ray absorption near-?edge\b|"
        r"\bspectrum-?property\b|\bx-?ray diffraction patterns?\b|\bmaterials informatics\b|\bcomputational materials\b)",
        re.I,
    )
    xai_pat = re.compile(
        r"(?:explainable|interpretable|interpretability|\bxai\b|saliency|grad-?cam|class activation|shap|\blime\b|"
        r"counterfactual|feature importance|surrogate|rule list|decision tree|prototype|example-based|tcav|"
        r"concept activation|attention visualization)",
        re.I,
    )

    # Empirical/evaluation signal to exclude purely conceptual or philosophical discussions from the primary evidence corpus.
    eval_pat = re.compile(
        r"(?:\bdataset\b|\bcohort\b|\bretrospective\b|\bprospective\b|\btrial\b|\brandomi[sz]ed\b|\bimpact\b|"
        r"\bexternal validation\b|\btemporal split\b|\bcross-?validation\b|\bk-?fold\b|\btrain/test\b|\btest set\b|"
        r"\bauroc\b|\broc\b|\bauc\b|\bsensitivity\b|\bspecificity\b|\bprecision\b|\brecall\b|\bf1\b|"
        r"\bcalibration\b|\bbrier\b|\bdecision curve\b|\bsubgroup\b|\bablation\b|\brobust(?:ness)?\b)",
        re.I,
    )

    clinical_signal = (
        blob_clinical.str.contains(clinical_strong_pat, regex=True)
        | df.get("venue", "").fillna("").astype(str).str.contains(venue_med_pat, regex=True)
        | df.get("domain", "").fillna("").astype(str).str.contains(domain_med_pat, regex=True)
    )
    xai_signal = blob_full.str.contains(xai_pat, regex=True)
    empirical_signal = blob_full.str.contains(eval_pat, regex=True) | df.get("evaluation_design", "").fillna("").astype(str).str.strip().ne("")
    in_scope = clinical_signal & xai_signal & empirical_signal & ~blob_full.str.contains(nonclinical_pat, regex=True)
    sub_all = df[in_scope].copy()

    # Document type heuristic (primary vs secondary literature).
    secondary_pat = re.compile(
        r"(?:\bsystematic review\b|\bscoping review\b|\breview\b|\bsurvey\b|\bmeta-?analysis\b|\bguideline(?:s)?\b|"
        r"\bconsensus\b|\boverview\b|\bpipeline\b|\btutorial\b|\bposition paper\b|\beditorial\b|\bcommentary\b|\bperspective\b)",
        re.I,
    )
    sub_all["doc_type"] = "primary"
    title_is_secondary = sub_all.get("title", "").fillna("").astype(str).str.contains(secondary_pat, regex=True)
    venue_is_secondary = sub_all.get("venue", "").fillna("").astype(str).str.contains(secondary_pat, regex=True)
    sub_all.loc[title_is_secondary | venue_is_secondary, "doc_type"] = "secondary"

    # Optional: use OpenAlex type (if available locally) to improve review/survey detection.
    openalex_csv = _repo_root() / "data" / "openalex_works_2015_2025_xl.csv"
    if openalex_csv.exists():
        oa = pd.read_csv(openalex_csv, dtype=str).fillna("")
        if {"doi", "type"}.issubset(set(oa.columns)):
            oa["_doi_norm"] = oa["doi"].fillna("").astype(str).str.strip().str.lower()
            oa["_type"] = oa["type"].fillna("").astype(str).str.strip().str.lower()
            sub_all["_doi_norm"] = sub_all["doi"].fillna("").astype(str).str.strip().str.lower()
            sub_all = sub_all.merge(oa[["_doi_norm", "_type"]], on="_doi_norm", how="left")
            sub_all.loc[sub_all["_type"].isin(["review", "systematic-review", "meta-analysis"]), "doc_type"] = "secondary"
            sub_all = sub_all.drop(columns=["_doi_norm", "_type"], errors="ignore")

    # Normalize DOI for filtering/deduping
    if "doi" not in sub_all.columns:
        sub_all["doi"] = ""
    sub_all["doi"] = sub_all["doi"].fillna("").astype(str).str.strip()
    sub_all = sub_all[sub_all["doi"].str.lower().ne("nan")].copy()

    require_doi = args.require_doi and not args.keep_non_doi
    if require_doi:
        sub_all = sub_all[sub_all["doi"].ne("")].copy()
    if args.dedupe_doi:
        sub_all = sub_all.drop_duplicates(subset=["doi"], keep="first")

    sub = sub_all.copy()
    if not args.include_secondary:
        sub = sub[sub["doc_type"].eq("primary")].copy()

    # Sort by year desc when possible
    def _sort_year(d: pd.DataFrame) -> pd.DataFrame:
        if "year" not in d.columns:
            return d
        d = d.copy()
        d["_year"] = pd.to_numeric(d["year"], errors="coerce").fillna(0).astype(int)
        return d.sort_values(["_year"], ascending=False).drop(columns=["_year"])

    sub = _sort_year(sub)
    sub_all = _sort_year(sub_all)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    sub.to_csv(args.out, sep="\t", index=False)
    print(f"Wrote {args.out} (rows={len(sub)})")

    out_all = args.out.with_name("in_scope_clinical_xai_all.tsv")
    sub_all.to_csv(out_all, sep="\t", index=False)
    print(f"Wrote {out_all} (rows={len(sub_all)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
