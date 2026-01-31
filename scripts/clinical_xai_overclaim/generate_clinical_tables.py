#!/usr/bin/env python3
"""Generate descriptive LaTeX tables for the Clinical XAI survey subset."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _tag_counts(blob: pd.Series, tags: dict[str, str]) -> list[tuple[str, int]]:
    out: list[tuple[str, int]] = []
    for name, pat in tags.items():
        c = int(blob.str.contains(re.compile(pat, re.I), regex=True).sum())
        out.append((name, c))
    return out


def _latex_cell(s: str) -> str:
    s = (s or "").strip()
    if not s:
        return s
    repl = {
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
    }
    s = "".join(repl.get(ch, ch) for ch in s)
    # Prevent LaTeX interpreting a leading `[` as an optional argument to a preceding `\\`.
    if s.startswith("["):
        s = "{" + s + "}"
    return s


def main() -> int:
    root = _repo_root()
    in_scope_path = root / "data" / "clinical_xai_overclaim" / "in_scope_clinical_xai.tsv"
    in_scope_all_path = root / "data" / "clinical_xai_overclaim" / "in_scope_clinical_xai_all.tsv"
    base_sheet = root / "data" / "manual_extraction.tsv"
    theme_map_path = root / "data" / "clinical_xai_overclaim" / "theme_map_clinical_xai.tsv"
    out_tex_paths = [
        root
        / "surveys"
        / "04_clinical_xai_overclaim"
        / "aime"
        / "sections"
        / "A2_mapping_tables_generated.tex",
    ]

    if not in_scope_path.exists():
        raise SystemExit(f"Missing {in_scope_path}. Run export_in_scope_clinical_xai.py first.")

    base = pd.read_csv(base_sheet, sep="\t")
    df = pd.read_csv(in_scope_path, sep="\t")
    df_all: pd.DataFrame | None = None
    if in_scope_all_path.exists():
        df_all = pd.read_csv(in_scope_all_path, sep="\t")

    for c in [
        "doi",
        "year",
        "venue",
        "title",
        "abstract",
        "domain",
        "task",
        "notes",
        "evaluation_design",
        "interaction_design",
        "explanation_techniques",
        "data_modality",
        "model",
    ]:
        if c not in df.columns:
            df[c] = ""
        df[c] = df[c].fillna("").astype(str)

    blob = df[
        [
            "title",
            "abstract",
            "domain",
            "task",
            "notes",
            "evaluation_design",
            "interaction_design",
            "explanation_techniques",
            "data_modality",
            "model",
        ]
    ].astype(str).agg(" ".join, axis=1).str.lower()

    modalities = {
        "Imaging (X-ray/CT/MRI/US)": r"(?:x-?ray|ct\b|mri\b|ultrasound|radiograph|mammograph|retina|dermatolog|histopath|fundus)",
        "EHR / tabular": r"(?:ehr|electronic health record|tabular|laboratory|lab values|claims data)",
        "Signals (ECG/EEG/audio)": r"(?:ecg|eeg|ppg|signal|audio|speech)",
        "Genomics / omics": r"(?:genom|transcript|proteom|metabolom|multi-omics)",
        "Text": r"(?:clinical note|note\b|report\b|text\b|nlp)",
    }
    models = {
        "Tree/GBM (RF/XGBoost)": r"(?:random forest|xgboost|lightgbm|gradient boosting|gbm)",
        "CNN/ViT": r"(?:cnn|convolution|resnet|densenet|\bvit\b|vision transformer)",
        "Transformer (general)": r"(?:transformer|bert|gpt|llm|language model)",
        "Linear/logistic": r"(?:logistic regression|linear model)",
        "SVM": r"\bsvm\b",
        "Neural net (generic)": r"(?:neural network|deep learning|mlp)",
    }
    explainers = {
        "SHAP": r"\bshap\b",
        "LIME": r"\blime\b",
        "Grad-CAM / CAM": r"(?:grad-?cam|class activation|\bcam\b)",
        "Saliency (generic)": r"saliency",
        "Counterfactual": r"counterfactual",
        "Rule/surrogate": r"(?:surrogate|rule list|decision tree|rule-based)",
        "Attention visualization": r"(?:attention visualization|attention map)",
        "Concept-based (TCAV)": r"(?:tcav|concept activation|concept-based)",
    }
    validation = {
        "External validation / multi-center": r"(?:external validation|multi-?center|multi-?centre|cross-?site|"
        r"independent cohort|held-?out hospital|hospital-?to-?hospital)",
        "Prospective / deployment": r"(?:prospective|deployment|in the wild|real-?world|clinical workflow)",
        "Randomized / trial": r"(?:randomi[sz]ed|trial|rct|controlled study)",
        "Cross-validation": r"(?:cross-?validation|\bcv\b|k-?fold)",
        "Train/test holdout": r"(?:train/test|hold-?out|test set)",
        "Ablation / robustness": r"(?:ablation|robust|sensitivity analysis|stress test|shift|out-of-distribution|ood)",
    }

    modality_counts = _tag_counts(blob, modalities)
    model_counts = _tag_counts(blob, models)
    expl_counts = _tag_counts(blob, explainers)
    val_counts = _tag_counts(blob, validation)

    # Reporting completeness (missingness) in the in-scope subset
    def nonempty(col: str) -> int:
        if col not in df.columns:
            return 0
        s = df[col].fillna("").astype(str).str.strip()
        return int((s.ne("") & s.str.lower().ne("nan")).sum())

    fields = [
        ("Has data modality", "data_modality"),
        ("Has model description", "model"),
        ("Has explanation techniques", "explanation_techniques"),
        ("Has evaluation design", "evaluation_design"),
        ("Has participant count", "n_participants"),
        ("Has participant type", "participant_type"),
        ("Has trust metrics", "metrics_trust"),
        ("Has reliance metrics", "metrics_reliance"),
        ("Has understanding metrics", "metrics_understanding"),
        ("Has performance metrics", "metrics_performance"),
    ]

    lines: list[str] = []
    lines.append("% Auto-generated by scripts/clinical_xai_overclaim/generate_clinical_tables.py\n\n")
    lines.append("\\subsection{Descriptive tables}\\label{sec:appendix-descriptive}\n\n")

    # PRISMA-lite table
    lines.append("\\begin{table}[h]\n")
    lines.append("\\caption{PRISMA-lite descriptive counts (project extraction sheet).}\\label{tab:prisma-lite-clinical}\n")
    lines.append("\\begin{tabular}{p{0.72\\linewidth}r}\n\\toprule\nStage & Count\\\\\n\\midrule\n")
    lines.append(f"Extraction sheet (rows) & {len(base)}\\\\\n")
    if df_all is not None and "doc_type" in df_all.columns:
        sec = int((df_all["doc_type"].fillna("").astype(str) == "secondary").sum())
        prim = int((df_all["doc_type"].fillna("").astype(str) != "secondary").sum())
        lines.append(f"In-scope (clinical $\\wedge$ XAI; DOI-deduped; all) & {len(df_all)}\\\\\n")
        lines.append(f"Evidence corpus (primary; DOI-deduped) & {len(df)}\\\\\n")
        lines.append(
            f"Excluded secondary literature (surveys/reviews/guidelines/perspectives/editorials) & {sec}\\\\\n"
        )
        # Sanity: prim should match len(df) when using default exporter behavior.
        if prim != len(df):
            lines.append(f"Primary (from all-file doc\\_type) & {prim}\\\\\n")
    else:
        lines.append(f"In-scope (clinical $\\wedge$ XAI; DOI-deduped) & {len(df)}\\\\\n")
    lines.append("\\bottomrule\n\\end{tabular}\n\\end{table}\n\n")

    def simple_table(label: str, caption: str, rows: list[tuple[str, int]]) -> None:
        rows_sorted = sorted(rows, key=lambda x: (-x[1], x[0].lower()))
        lines.append("\\begin{table}[h]\n")
        lines.append(f"\\caption{{{caption}}}\\label{{{label}}}\n")
        lines.append("\\begin{tabular}{p{0.72\\linewidth}r}\n\\toprule\nTag & Count\\\\\n\\midrule\n")
        for name, c in rows_sorted:
            if c <= 0:
                continue
            lines.append(f"{name.replace('&', '\\\\&')} & {c}\\\\\n")
        lines.append("\\bottomrule\n\\end{tabular}\n\\end{table}\n\n")

    simple_table(
        "tab:clinical-modality",
        "Data-modality tags (non-exclusive; heuristic keyword matches).",
        modality_counts,
    )
    simple_table(
        "tab:clinical-models",
        "Model-family tags (non-exclusive; heuristic keyword matches).",
        model_counts,
    )
    simple_table(
        "tab:clinical-explainers",
        "Explanation-technique tags (non-exclusive; heuristic keyword matches).",
        expl_counts,
    )
    simple_table(
        "tab:clinical-validation",
        "Validation/reporting tags (non-exclusive; heuristic keyword matches).",
        val_counts,
    )

    # Year and venue orientation tables
    df["_year_num"] = pd.to_numeric(df["year"], errors="coerce").fillna(0).astype(int)
    year_counts = (
        df[df["_year_num"].gt(0)]
        .groupby("_year_num")["doi"]
        .count()
        .sort_index(ascending=False)
    )
    lines.append("\\begin{table}[h]\n")
    lines.append("\\caption{Year distribution for the in-scope subset (DOI-deduped).}\\label{tab:clinical-years}\n")
    lines.append("\\begin{tabular}{lr}\n\\toprule\nYear & Papers\\\\\n\\midrule\n")
    for y, c in year_counts.items():
        lines.append(f"{int(y)} & {int(c)}\\\\\n")
    lines.append("\\bottomrule\n\\end{tabular}\n\\end{table}\n\n")

    venue_series = df["venue"].fillna("").astype(str).str.strip()
    venue_series = venue_series[venue_series.ne("") & venue_series.str.lower().ne("nan")]
    def normalize_venue(v: str) -> str:
        v = (v or "").strip()
        # Remove leading bracket tags like "[general]" that come from sheet annotations.
        v = re.sub(r"^\[[^\]]+\]\s*", "", v)
        # Remove parenthetical suffixes like "(Article)" that fragment counts.
        v = re.sub(r"\s*\([^\)]*\)\s*$", "", v).strip()
        return v

    venue_norm = venue_series.map(normalize_venue)
    venue_counts = venue_norm.value_counts().head(12)
    lines.append("\\begin{table}[h]\n")
    lines.append("\\caption{Top venues in the in-scope subset (by count; DOI-deduped).}\\label{tab:clinical-venues}\n")
    lines.append("\\begin{tabular}{p{0.72\\linewidth}r}\n\\toprule\nVenue & Papers\\\\\n\\midrule\n")
    for v, c in venue_counts.items():
        lines.append(f"{_latex_cell(str(v))} & {int(c)}\\\\\n")
    lines.append("\\bottomrule\n\\end{tabular}\n\\end{table}\n\n")

    # Domain orientation (tokenized tags from the sheet)
    dom = df["domain"].fillna("").astype(str)
    toks: list[str] = []
    for s in dom.tolist():
        for part in re.split(r"[;,]", s):
            t = part.strip()
            if not t:
                continue
            toks.append(t)
    if toks:
        dom_counts = pd.Series(toks).value_counts().head(12)
        lines.append("\\begin{table}[h]\n")
        lines.append("\\caption{Top domain tags in the in-scope subset (tokenized from the extraction sheet).}\\label{tab:clinical-domains}\n")
        lines.append("\\begin{tabular}{p{0.72\\linewidth}r}\n\\toprule\nDomain tag & Papers\\\\\n\\midrule\n")
        for dtag, c in dom_counts.items():
            lines.append(f"{_latex_cell(str(dtag))} & {int(c)}\\\\\n")
        lines.append("\\bottomrule\n\\end{tabular}\n\\end{table}\n\n")

    # Reporting completeness table
    lines.append("\\begin{table}[h]\n")
    lines.append("\\caption{Availability of key extraction fields in the in-scope subset.}\\label{tab:clinical-availability}\n")
    lines.append("\\begin{tabular}{p{0.72\\linewidth}r}\n\\toprule\nField & Non-empty\\\\\n\\midrule\n")
    for name, col in fields:
        lines.append(f"{name} & {nonempty(col)}\\\\\n")
    lines.append("\\midrule\n")
    lines.append(f"Total in-scope & {len(df)}\\\\\n")
    lines.append("\\bottomrule\n\\end{tabular}\n\\end{table}\n")

    # Construct-metric field completeness (as in many human-centered checklists)
    metric_cols = ["metrics_trust", "metrics_reliance", "metrics_understanding", "metrics_performance"]
    for c in metric_cols:
        if c not in df.columns:
            df[c] = ""
        df[c] = df[c].fillna("").astype(str)

    def filled(s: pd.Series) -> pd.Series:
        s = s.fillna("").astype(str).str.strip()
        return s.ne("") & s.str.lower().ne("nan")

    filled_counts = sum(filled(df[c]).astype(int) for c in metric_cols)
    at_least_1 = int((filled_counts >= 1).sum())
    at_least_2 = int((filled_counts >= 2).sum())
    all_4 = int((filled_counts >= 4).sum())

    lines.append("\\begin{table}[h]\n")
    lines.append("\\caption{Availability of construct-metric fields (\\texttt{metrics\\_\\*}) in the extraction sheet for the in-scope subset.}\\label{tab:clinical-metrics-availability}\n")
    lines.append("\\begin{tabular}{lr}\n\\toprule\nCriterion & Count\\\\\n\\midrule\n")
    lines.append(f"At least 1 \\texttt{{metrics\\_\\*}} field filled & {at_least_1}\\\\\n")
    lines.append(f"At least 2 \\texttt{{metrics\\_\\*}} fields filled & {at_least_2}\\\\\n")
    lines.append(f"All 4 \\texttt{{metrics\\_\\*}} fields filled & {all_4}\\\\\n")
    lines.append("\\midrule\n")
    lines.append(f"Total in-scope & {len(df)}\\\\\n")
    lines.append("\\bottomrule\n\\end{tabular}\n\\end{table}\n")

    # Traceability overview (theme -> unique DOIs)
    if theme_map_path.exists():
        tm = pd.read_csv(theme_map_path, sep="\t", dtype=str).fillna("")
        if {"theme", "doi"}.issubset(set(tm.columns)):
            # Sanity checks for non-exclusive theme tagging.
            df_dois = (
                df["doi"]
                .fillna("")
                .astype(str)
                .str.strip()
                .str.lower()
                .replace({"nan": ""})
            )
            tm_dois = (
                tm["doi"]
                .fillna("")
                .astype(str)
                .str.strip()
                .str.lower()
                .replace({"nan": ""})
            )
            df_dois = df_dois[df_dois.ne("")]
            tm_dois = tm_dois[tm_dois.ne("")]

            per_doi = tm.groupby(tm_dois)["theme"].nunique()
            # Ensure 0-theme DOIs are counted.
            per_doi = per_doi.reindex(df_dois.unique(), fill_value=0)
            n0 = int((per_doi == 0).sum())
            n1 = int((per_doi == 1).sum())
            n2p = int((per_doi >= 2).sum())
            max_themes = int(per_doi.max()) if len(per_doi) else 0
            avg_themes = float(per_doi.mean()) if len(per_doi) else 0.0

            counts = tm.groupby("theme")["doi"].nunique().sort_values(ascending=False)
            lines.append("\n\\subsection{Traceability overview (themes to DOI corpus)}\n")
            lines.append(
                "Table~\\ref{tab:clinical-theme-overview} provides a compact traceability overview by mapping each evidence theme "
                "used in the synthesis to the number of unique DOI-identified papers tagged with that theme.\n\n"
            )

            lines.append(
                "Because theme tags are assigned heuristically and are non-exclusive, we report a compact sanity summary "
                "in Table~\\ref{tab:clinical-theme-sanity} that indicates how many DOI-identified papers receive zero, one, "
                "or multiple theme tags.\n\n"
            )
            lines.append("\\begin{table}[h]\n")
            lines.append(
                "\\caption{Theme-mapping sanity summary for the in-scope DOI corpus (non-exclusive tags).}"
                "\\label{tab:clinical-theme-sanity}\n"
            )
            lines.append("\\begin{tabular}{lr}\n\\toprule\nCriterion & Count\\\\\n\\midrule\n")
            lines.append(f"Papers with 0 theme tags (unmapped) & {n0}\\\\\n")
            lines.append(f"Papers with exactly 1 theme tag & {n1}\\\\\n")
            lines.append(f"Papers with 2+ theme tags & {n2p}\\\\\n")
            lines.append("\\midrule\n")
            lines.append(f"Max themes per paper & {max_themes}\\\\\n")
            lines.append(f"Avg. themes per paper & {avg_themes:.2f}\\\\\n")
            lines.append("\\midrule\n")
            lines.append(f"Total in-scope (DOI-deduped) & {len(df_dois.unique())}\\\\\n")
            lines.append("\\bottomrule\n\\end{tabular}\n\\end{table}\n")

            lines.append("\\begin{table}[h]\n")
            lines.append("\\caption{Traceability overview: themes and corpus size.}\\label{tab:clinical-theme-overview}\n")
            lines.append("\\begin{tabular}{p{0.72\\linewidth}r}\n\\toprule\nTheme & Unique DOIs\\\\\n\\midrule\n")
            for theme, c in counts.items():
                lines.append(f"{_latex_cell(str(theme))} & {int(c)}\\\\\n")
            lines.append("\\bottomrule\n\\end{tabular}\n\\end{table}\n")

    for out_tex in out_tex_paths:
        out_tex.parent.mkdir(parents=True, exist_ok=True)
        out_tex.write_text("".join(lines), encoding="utf-8")
    print("Wrote " + ", ".join(str(p) for p in out_tex_paths))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
