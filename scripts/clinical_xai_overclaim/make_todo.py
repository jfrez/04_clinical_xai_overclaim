#!/usr/bin/env python3
"""Create a PDF-by-PDF checklist (TODO.md) for the Clinical XAI subset."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def main() -> int:
    root = _repo_root()
    in_scope_path = root / "data" / "clinical_xai_overclaim" / "in_scope_clinical_xai.tsv"
    out_todo = root / "surveys" / "04_clinical_xai_overclaim" / "TODO.md"

    if not in_scope_path.exists():
        raise SystemExit(f"Missing {in_scope_path}. Run export_in_scope_clinical_xai.py first.")

    df = pd.read_csv(in_scope_path, sep="\t")
    for c in ["doi", "arxiv_id", "year", "title", "pdf_path"]:
        if c not in df.columns:
            df[c] = ""
        df[c] = df[c].fillna("").astype(str)

    df["_year"] = pd.to_numeric(df["year"], errors="coerce").fillna(0).astype(int)
    df = df.sort_values(["_year"], ascending=False).drop(columns=["_year"])

    lines: list[str] = []
    lines.append("# Clinical XAI — lectura (PDF-by-PDF)\n\n")
    lines.append("Workflow por paper:\n")
    lines.append("1. Skim Abstract/Methods/Results/Limitations.\n")
    lines.append("2. Completar/ajustar fila en `data/manual_extraction.tsv`.\n")
    lines.append("3. Marcar checkbox acá.\n\n")

    lines.append(f"Total papers in-scope (DOI-deduped): **{len(df)}**\n\n")
    lines.append("## Papers\n")

    for _, r in df.iterrows():
        pdf_path = str(r.get("pdf_path") or "").strip()
        if not pdf_path or pdf_path.lower() == "nan":
            continue
        # Make paths work relative to surveys/04_clinical_xai_overclaim/
        rel = pdf_path
        if not rel.startswith("../../"):
            rel = "../../" + rel
        title = str(r.get("title") or "").strip()
        year = str(r.get("year") or "").strip()
        doi = str(r.get("doi") or "").strip()
        ident = doi if doi else (("arXiv:" + str(r.get("arxiv_id") or "").strip()) if str(r.get("arxiv_id") or "").strip() else "")
        if len(title) > 140:
            title = title[:137].rstrip() + "..."
        lines.append(f"- [ ] `{rel}` — {year} — {ident} — {title}\n")

    out_todo.write_text("".join(lines), encoding="utf-8")
    print(f"Wrote {out_todo}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
