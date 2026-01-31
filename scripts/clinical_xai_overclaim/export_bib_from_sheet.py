#!/usr/bin/env python3
"""Export a local BibTeX file for the Clinical XAI survey subset from the extraction sheet.

Why: relying on online DOI->BibTeX services (or incomplete metadata exports) can leave many
doi-key citations unresolved. This script produces stable entries keyed as `doi10_...`
directly from `data/manual_extraction.tsv` + the current in-scope list.
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import pandas as pd


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


# Some sources in the extraction sheet lack structured author metadata, but
# ACM-Reference-Format relies on author/year labels. We keep manual overrides
# small and targeted to avoid bibitems that can break natbib label generation.
_AUTHOR_OVERRIDES: dict[str, str] = {
    "10.1148/rg.220105": (
        "Choi, Youngwon and Yu, Wenxi and Nagarajan, Mahesh B. and Teng, Pangyu and "
        "Goldin, Jonathan G. and Raman, Steven S. and Enzmann, Dieter R. and "
        "Kim, Grace Hyun J. and Brown, Matthew S."
    ),
}

_DEFAULT_AUTHOR = "Unknown, U."


def doi_key(doi: str) -> str:
    d = (doi or "").strip().lower()
    return "doi" + re.sub(r"[^a-z0-9]+", "_", d).strip("_")


def _latex_escape(s: str) -> str:
    s = (s or "").strip()
    if not s:
        return s
    # Avoid raw bracket tags (e.g., "[general]") breaking BibTeX styles that may
    # place derived strings in optional arguments.
    s = s.replace("[", "(").replace("]", ")")
    # Keep it conservative; enough to avoid BibTeX/LaTeX choking on common chars.
    repl = {
        "\\": r"\\",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(repl.get(ch, ch) for ch in s)


def _normalize_doi(doi: str) -> str:
    d = (doi or "").strip()
    if d.lower().startswith("doi:"):
        d = d.split(":", 1)[1].strip()
    return d


def _strip_leading_tag(s: str) -> str:
    s = (s or "").strip()
    # Remove leading bracket tags like "[general]" that are used as local annotations.
    s = re.sub(r"^\[[^\]]+\]\s*", "", s)
    return s.strip()


def _authors_to_bibtex(authors: str) -> str:
    # OpenAlex export uses ";" as separator and provides "First Last" names.
    parts = [p.strip() for p in (authors or "").split(";") if p.strip()]
    return " and ".join(parts)


_SPECIAL_CHAR_MAP: dict[str, str] = {
    "\u00a0": " ",  # NBSP
    "’": "'",
    "–": "-",
    "‐": "-",
}

# Minimal Greek transliteration to keep classic BibTeX stable.
_GREEK_MAP: dict[str, str] = {
    "Α": "A",
    "Β": "B",
    "Γ": "G",
    "Δ": "D",
    "Ε": "E",
    "Ζ": "Z",
    "Η": "I",
    "Θ": "Th",
    "Ι": "I",
    "Κ": "K",
    "Λ": "L",
    "Μ": "M",
    "Ν": "N",
    "Ξ": "X",
    "Ο": "O",
    "Π": "P",
    "Ρ": "R",
    "Σ": "S",
    "Τ": "T",
    "Υ": "Y",
    "Φ": "F",
    "Χ": "Ch",
    "Ψ": "Ps",
    "Ω": "O",
    "α": "a",
    "β": "b",
    "γ": "g",
    "δ": "d",
    "ε": "e",
    "ζ": "z",
    "η": "i",
    "θ": "th",
    "ι": "i",
    "κ": "k",
    "λ": "l",
    "μ": "m",
    "ν": "n",
    "ξ": "x",
    "ο": "o",
    "π": "p",
    "ρ": "r",
    "σ": "s",
    "ς": "s",
    "τ": "t",
    "υ": "u",
    "φ": "f",
    "χ": "ch",
    "ψ": "ps",
    "ω": "o",
}

_EXTRA_LATIN_MAP: dict[str, str] = {
    "ß": "ss",
    "Ø": "O",
    "ø": "o",
    "Ł": "L",
    "ł": "l",
}


def _ascii_sanitize(s: str) -> str:
    s = (s or "").strip()
    if not s:
        return s
    for k, v in _SPECIAL_CHAR_MAP.items():
        s = s.replace(k, v)
    s = "".join(_GREEK_MAP.get(ch, ch) for ch in s)
    s = "".join(_EXTRA_LATIN_MAP.get(ch, ch) for ch in s)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.encode("ascii", "ignore").decode("ascii")
    return " ".join(s.split())


def _extract_cite_keys(tex: str) -> set[str]:
    keys: set[str] = set()
    # Capture \cite{...}, \citet{...}, \citep{...}, etc. (simple heuristic).
    for m in re.finditer(r"\\cite[a-zA-Z*]*\{([^}]+)\}", tex):
        parts = [p.strip() for p in m.group(1).split(",")]
        for p in parts:
            if p:
                keys.add(p)
    return keys


def main() -> int:
    root = _repo_root()
    sheet_path = root / "data" / "manual_extraction.tsv"
    in_scope_path = root / "data" / "clinical_xai_overclaim" / "in_scope_clinical_xai.tsv"
    out_bib_root = root / "bib" / "clinical_xai_overclaim.bib"
    out_bib_aime = (
        root
        / "surveys"
        / "04_clinical_xai_overclaim"
        / "aime"
        / "bib"
        / "clinical_xai_overclaim.bib"
    )
    manuscript_dir = root / "surveys" / "04_clinical_xai_overclaim" / "aime"
    openalex_subset_csv = (
        root / "data" / "clinical_xai_overclaim" / "openalex_cited_subset.csv"
    )
    openalex_csv = root / "data" / "openalex_works_2015_2025_xl.csv"

    if not sheet_path.exists():
        raise SystemExit(f"Missing {sheet_path}")
    if not in_scope_path.exists():
        raise SystemExit(f"Missing {in_scope_path}. Run export_in_scope_clinical_xai.py first.")

    sheet = pd.read_csv(sheet_path, sep="\t", dtype=str).fillna("")
    in_scope = pd.read_csv(in_scope_path, sep="\t", dtype=str).fillna("")

    if "doi" not in in_scope.columns:
        raise SystemExit(f"Expected 'doi' column in {in_scope_path}")

    oa_by_doi: dict[str, dict[str, str]] = {}
    oa_by_key: dict[str, str] = {}
    openalex_source: Path | None = None
    if openalex_subset_csv.exists():
        openalex_source = openalex_subset_csv
    elif openalex_csv.exists():
        openalex_source = openalex_csv

    if openalex_source is not None:
        oa = pd.read_csv(openalex_source, dtype=str).fillna("")
        if "doi" in oa.columns:
            oa["_doi_norm"] = oa["doi"].map(_normalize_doi).str.lower().str.strip()
            oa = oa[oa["_doi_norm"].ne("") & oa["_doi_norm"].ne("nan")].copy()
            # Prefer the first record; the export is already deduped in practice for DOIs.
            oa = oa.drop_duplicates(subset=["_doi_norm"], keep="first")
            oa_by_doi = {str(r["_doi_norm"]): {k: str(v) for k, v in r.items()} for _, r in oa.iterrows()}
            oa_by_key = {doi_key(d): d for d in oa_by_doi.keys()}

    for col in ["doi", "year", "title", "venue"]:
        if col not in sheet.columns:
            sheet[col] = ""
        sheet[col] = sheet[col].fillna("").astype(str)

    sheet["_doi_norm"] = sheet["doi"].map(_normalize_doi).str.lower().str.strip()
    in_scope["_doi_norm"] = in_scope["doi"].map(_normalize_doi).str.lower().str.strip()

    sheet = sheet[sheet["_doi_norm"].ne("") & sheet["_doi_norm"].ne("nan")].copy()
    in_scope = in_scope[in_scope["_doi_norm"].ne("") & in_scope["_doi_norm"].ne("nan")].copy()

    # Prefer the first non-empty title for a DOI.
    sheet = sheet.sort_values(
        by=["_doi_norm", "title"], ascending=[True, False], kind="mergesort"
    ).drop_duplicates(subset=["_doi_norm"], keep="first")
    by_doi = {str(r["_doi_norm"]): r for _, r in sheet.iterrows()}
    by_key = {doi_key(str(r["_doi_norm"])): str(r["_doi_norm"]) for _, r in sheet.iterrows()}

    dois: set[str] = set(in_scope["_doi_norm"].tolist())

    # Also include DOIs that are cited in the manuscript (e.g., prior surveys/guidelines),
    # so that compilation does not depend on the in-scope evidence TSV alone.
    cite_keys: set[str] = set()
    if manuscript_dir.exists():
        for p in manuscript_dir.rglob("*.tex"):
            try:
                cite_keys |= _extract_cite_keys(p.read_text(encoding="utf-8", errors="ignore"))
            except OSError:
                continue
    for k in cite_keys:
        if not k.startswith("doi"):
            continue
        d = by_key.get(k) or oa_by_key.get(k)
        if d:
            dois.add(d)

    dois_sorted = sorted(dois)

    lines: list[str] = []
    lines.append("% Auto-generated by scripts/clinical_xai_overclaim/export_bib_from_sheet.py\n")
    lines.append("% Keys are normalized as doi10_... to match the manuscript citations.\n\n")

    missing = 0
    missing_openalex = 0
    missing_authors = 0
    for d in dois_sorted:
        r = by_doi.get(d)
        oa = oa_by_doi.get(d, {})

        # Prefer OpenAlex metadata for bibliographic fields (it is structured and typically
        # does not contain local annotation tags like "[general]").
        title_raw = (oa.get("title") or "").strip() or (str(r["title"]) if r is not None else "")
        venue_raw = (oa.get("venue") or "").strip() or (str(r["venue"]) if r is not None else "")
        year_raw = (oa.get("publication_year") or "").strip() or (str(r["year"]) if r is not None else "")

        title = _latex_escape(_ascii_sanitize(_strip_leading_tag(title_raw)))
        venue = _latex_escape(_ascii_sanitize(_strip_leading_tag(venue_raw)))
        year = re.sub(r"[^0-9]", "", year_raw)[:4]
        doi = d
        url = f"https://doi.org/{doi}"

        key = doi_key(doi)

        # Minimal, compilation-oriented entry. If metadata is missing, keep it usable.
        entry_type = "article" if venue else "misc"
        lines.append(f"@{entry_type}{{{key},\n")
        author = _AUTHOR_OVERRIDES.get(doi.lower().strip(), "")
        if not author:
            author = _authors_to_bibtex(oa.get("authors", "")) if oa else ""
        if not author:
            missing_authors += 1
            author = _DEFAULT_AUTHOR
        lines.append(f"  author = {{{_latex_escape(_ascii_sanitize(author))}}},\n")
        if title:
            lines.append(f"  title = {{{title}}},\n")
        else:
            missing += 1
            lines.append("  title = {Unknown title},\n")
        if year:
            lines.append(f"  year = {{{year}}},\n")
        if venue:
            # ACM-Reference-Format is fine with either journal or booktitle; we pick journal as default.
            lines.append(f"  journal = {{{venue}}},\n")
        if not oa:
            missing_openalex += 1
        lines.append(f"  doi = {{{doi}}},\n")
        lines.append(f"  url = {{{url}}},\n")
        lines.append("}\n\n")

    for out_bib in [out_bib_root, out_bib_aime]:
        out_bib.parent.mkdir(parents=True, exist_ok=True)
        out_bib.write_text("".join(lines), encoding="utf-8")

    extra = []
    if openalex_source is None:
        extra.append("openalex_csv=missing")
    else:
        extra.append(f"openalex_missing={missing_openalex}")
    extra.append(f"missing_title={missing}")
    extra.append(f"missing_authors={missing_authors}")
    extra_s = ", ".join(extra)
    print(f"Wrote {out_bib_root} and {out_bib_aime} (entries={len(dois_sorted)}, {extra_s})")

    # Keep a small, repo-local OpenAlex subset for portability (authors/title/year/venue)
    # so builds remain usable without the large project-wide export.
    if openalex_source == openalex_csv and oa_by_doi:
        subset_rows: list[dict[str, str]] = []
        keep_cols = ["doi", "title", "authors", "publication_year", "venue", "source_type", "type"]
        for d in dois_sorted:
            row = oa_by_doi.get(d)
            if not row:
                continue
            subset_rows.append({k: str(row.get(k, "")) for k in keep_cols})
        if subset_rows:
            openalex_subset_csv.parent.mkdir(parents=True, exist_ok=True)
            pd.DataFrame(subset_rows).drop_duplicates(subset=["doi"], keep="first").to_csv(
                openalex_subset_csv, index=False
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
