#!/usr/bin/env python3
"""Generate theme mapping + LaTeX descriptive findings section for Clinical XAI subset."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def doi_key(doi: str) -> str:
    d = (doi or "").strip().lower()
    return "doi" + re.sub(r"[^a-z0-9]+", "_", d).strip("_")


def pick_recent(df: pd.DataFrame, mask: pd.Series, n: int = 4) -> list[str]:
    sub = df.loc[mask].copy()
    sub["year_num"] = pd.to_numeric(sub.get("year"), errors="coerce").fillna(0).astype(int)
    sub["doi"] = sub["doi"].fillna("").astype(str).str.strip()
    sub = sub[sub["doi"].ne("") & sub["doi"].str.lower().ne("nan")]
    sub = sub.sort_values(["year_num"], ascending=False)
    keys: list[str] = []
    seen: set[str] = set()
    for _, r in sub.iterrows():
        doi = str(r.get("doi") or "").strip()
        if not doi or doi in seen:
            continue
        seen.add(doi)
        keys.append(doi_key(doi))
        if len(keys) >= n:
            break
    return keys


def _chunked(items: list[str], n: int) -> list[list[str]]:
    return [items[i : i + n] for i in range(0, len(items), n)]


def main() -> int:
    root = _repo_root()
    in_scope_path = root / "data" / "clinical_xai_overclaim" / "in_scope_clinical_xai.tsv"
    out_map = root / "data" / "clinical_xai_overclaim" / "theme_map_clinical_xai.tsv"
    out_findings_paths = [
        root
        / "surveys"
        / "04_clinical_xai_overclaim"
        / "aime"
        / "sections"
        / "03c_descriptive_findings.tex",
    ]
    out_counts_paths = [
        root
        / "surveys"
        / "04_clinical_xai_overclaim"
        / "aime"
        / "sections"
        / "03e_theme_counts_table.tex",
    ]
    out_traceability_paths = [
        root
        / "surveys"
        / "04_clinical_xai_overclaim"
        / "aime"
        / "sections"
        / "A3_theme_to_papers.tex",
    ]

    if not in_scope_path.exists():
        raise SystemExit(f"Missing {in_scope_path}. Run export_in_scope_clinical_xai.py first.")

    df = pd.read_csv(in_scope_path, sep="\t")
    for c in ["doi", "year", "title", "main_findings", "conclusions", "notes", "evaluation_design", "interaction_design"]:
        if c not in df.columns:
            df[c] = ""
        df[c] = df[c].fillna("").astype(str)

    df["doi"] = df["doi"].str.strip()
    df = df[df["doi"].ne("") & df["doi"].str.lower().ne("nan")].copy()
    df = df.drop_duplicates(subset=["doi"], keep="first")

    narrative = (
        df["title"].astype(str)
        + " "
        + df["main_findings"].astype(str)
        + " "
        + df["conclusions"].astype(str)
        + " "
        + df["notes"].astype(str)
        + " "
        + df["evaluation_design"].astype(str)
        + " "
        + df["interaction_design"].astype(str)
    ).str.lower()

    themes: list[tuple[str, str, list[str]]] = [
        (
            "External validation, generalization, and distribution shift",
            r"(?:external validation|multi-?center|cross-?site|independent cohort|generaliz|distribution shift|"
            r"out-of-distribution|ood|domain shift)",
	            [
	                "Many clinical-XAI papers include interpretability claims without strong evidence of generalization. "
	                "This theme captures papers that explicitly discuss external validation, multi-center evaluation, or distribution shift.",
	                "Overclaim risk: claims of clinical utility are hard to justify without reporting external cohorts, shift handling, or failure modes.",
	                "Reporting implication: state the validation regime explicitly (internal vs external/temporal), describe cohort provenance "
	                "and shift sources (site/time/device/practice), and report subgroup and failure-case behavior so that generalization claims remain auditable.",
	            ],
	        ),
        (
            "Proxy tasks, endpoints, and clinical utility overclaim",
            r"(?:proxy task|surrogate endpoint|clinical utility|decision support|workflow|deployment|real-?world|"
            r"actionable|impact|improve diagnosis|reduce error|triage)",
	            [
	                "A recurring issue is the jump from predictive performance on a proxy dataset to claims about clinical usefulness. "
	                "This theme groups papers that mention workflow/utility/endpoints and are therefore at higher risk of overclaim if reporting is incomplete.",
	                "Overclaim risk: missing details about decision rights, intervention points, and error costs makes results non-auditable.",
	                "Reporting implication: define clinically meaningful endpoints, specify the intended workflow placement, and clarify which decisions are affected "
	                "(and by whom). When impact studies are infeasible, reduce overclaim by stating what evidence tier is missing for utility claims and what additional evaluation would be needed.",
	            ],
	        ),
        (
            "Interpretability method pitfalls (post-hoc explanations and faithfulness)",
            r"(?:faithful|faithfulness|fidelity|sanity check|clever hans|spurious|shortcut|saliency|grad-?cam|"
            r"shap|lime|counterfactual|feature importance)",
	            [
	                "Clinical papers often use post-hoc methods (SHAP/LIME/Grad-CAM) but vary widely in how they justify or validate them. "
	                "This theme captures method-centric discussions and common pitfalls (salience effects, spurious cues, weak faithfulness arguments).",
	                "Overclaim risk: explanation artifacts are sometimes interpreted as mechanistic evidence (e.g., causal biomarkers) or as safety guarantees without checks for instability, spurious cues, or mismatch between explainer assumptions and the model/data.",
	                "Reporting implication: state the explanation objective (debugging, justification, actionability, reliability communication), report sanity/robustness checks and negative cases, and avoid causal interpretations unless supported by appropriate study design and sensitivity analysis.",
	            ],
	        ),
        (
            "Uncertainty, calibration, and reliability communication",
            r"(?:uncertaint|calibrat|confidence|risk stratification|reliab|warning|limitations|failure mode)",
	            [
	                "For clinical adoption, reliability communication matters as much as raw accuracy. "
	                "This theme covers uncertainty/calibration language and failure-mode discussions.",
	                "Overclaim risk: explanations can increase confidence even when models fail; papers should report behavior under error/uncertainty regimes.",
	                "Reporting implication: characterize uncertainty and calibration, clarify error-handling behavior (escalation/abstention), and report performance and explanation behavior on hard cases and clinically relevant subgroups.",
	            ],
	        ),
        (
            "Human factors and clinician-facing evaluation",
            r"(?:clinician|physician|radiolog|user study|questionnaire|survey\\b|interview|think-?aloud|eye-?tracking|"
            r"human factors|acceptance|usability|workflow\\b)",
            [
                "A smaller subset evaluates XAI with intended clinical stakeholders. "
                "This theme groups human-centered evidence (trust/acceptance/workflow-fit) and helps separate attitudinal claims from behavioral outcomes.",
                "Overclaim risk: perceived trust or satisfaction is sometimes treated as evidence of safe reliance, even though appropriate use is behavioral and conditional on correctness and uncertainty.",
                "Reporting implication: report participant expertise and task realism, include behavioral measures when feasible, and avoid equating attitudinal outcomes with safety without correctness-conditioned reliance reporting.",
            ],
        ),
    ]

    # Build theme_map rows
    rows: list[dict[str, str]] = []
    for theme, pat, _ in themes:
        m = narrative.str.contains(re.compile(pat, re.I), regex=True)
        for doi in df.loc[m, "doi"].tolist():
            doi = str(doi).strip()
            if not doi or doi.lower() == "nan":
                continue
            rows.append({"theme": theme, "doi": doi, "bibkey": doi_key(doi)})

    tm = pd.DataFrame(rows).drop_duplicates()
    out_map.parent.mkdir(parents=True, exist_ok=True)
    tm.to_csv(out_map, sep="\t", index=False)
    print(f"Wrote {out_map} (rows={len(tm)})")

    # Theme counts table
    counts = tm.groupby("theme")["doi"].nunique().sort_values(ascending=False)
    lines_counts: list[str] = []
    lines_counts.append("% Auto-generated by scripts/clinical_xai_overclaim/generate_clinical_themes.py\n\n")
    lines_counts.append("\\begin{table}[t]\n")
    lines_counts.append(
        "\\caption{Clinical-XAI evidence themes and number of DOI-identified papers mapped to each theme.}"
        "\\label{tab:clinical-theme-counts}\n"
    )
    lines_counts.append("\\begin{tabular}{p{0.72\\linewidth}r}\n\\toprule\nTheme & Papers\\\\\n\\midrule\n")
    for theme, c in counts.items():
        lines_counts.append(f"{str(theme).replace('&', '\\\\&')} & {int(c)}\\\\\n")
    lines_counts.append("\\bottomrule\n\\end{tabular}\n\\end{table}\n")
    for out_counts in out_counts_paths:
        out_counts.parent.mkdir(parents=True, exist_ok=True)
        out_counts.write_text("".join(lines_counts), encoding="utf-8")
    print("Wrote " + ", ".join(str(p) for p in out_counts_paths))

    # Findings section (narrative scaffold + exemplar citations)
    lines: list[str] = []
    lines.append("% Auto-generated by scripts/clinical_xai_overclaim/generate_clinical_themes.py\n\n")
    lines.append(
        "% Theme-level narrative scaffold (body text lives in sections/03_synthesis.tex).\n"
        "% Themes are assigned via keyword matches over extraction sheet narrative fields.\n\n"
    )

    for theme, pat, bullets in themes:
        m = narrative.str.contains(re.compile(pat, re.I), regex=True)
        ex_keys = pick_recent(df, m, n=4)
        cite = ("\\cite{" + ",".join(ex_keys) + "}") if ex_keys else ""

        lines.append("\\subsection{" + theme.replace("&", "\\&") + "}\n\n")
        for b in bullets:
            lines.append(b.replace("%", "\\%") + "\n\n")
        if cite:
            lines.append(f"Representative examples include {cite}.\n\n")

    for out_findings in out_findings_paths:
        out_findings.parent.mkdir(parents=True, exist_ok=True)
        out_findings.write_text("".join(lines), encoding="utf-8")
    print("Wrote " + ", ".join(str(p) for p in out_findings_paths))

    # Appendix traceability: theme -> full DOI list (as citations) + unmapped list
    theme_to_keys: dict[str, list[str]] = {}
    for theme, g in tm.groupby("theme"):
        keys = sorted({doi_key(str(d).strip()) for d in g["doi"].tolist() if str(d).strip()})
        theme_to_keys[str(theme)] = keys

    all_dois = sorted({str(d).strip() for d in df["doi"].tolist() if str(d).strip()})
    all_keys = {doi_key(d) for d in all_dois}
    mapped_keys = {k for ks in theme_to_keys.values() for k in ks}
    unmapped = sorted(all_keys - mapped_keys)

    trace_lines: list[str] = []
    trace_lines.append("% Auto-generated by scripts/clinical_xai_overclaim/generate_clinical_themes.py\n\n")
    trace_lines.append("\\section{Theme-to-paper traceability (Appendix)}\\label{sec:appendix-theme-trace}\n\n")
    trace_lines.append(
        "This appendix lists the full DOI-keyed paper set associated with each evidence theme used in the synthesis. "
        "A paper may appear under multiple themes. Lists are generated automatically from the project extraction sheet "
        "and should be interpreted as a traceability aid rather than a quality signal.\n\n"
    )

    for theme in sorted(theme_to_keys.keys()):
        keys = theme_to_keys[theme]
        trace_lines.append("\\subsection{" + theme.replace("&", "\\&") + "}\n")
        if not keys:
            trace_lines.append("\\noindent None.\n\n")
            continue
        trace_lines.append("\\noindent\n")
        for chunk in _chunked(keys, 12):
            trace_lines.append("\\cite{" + ",".join(chunk) + "}.\n\n")

    trace_lines.append("\\subsection{Unmapped in-scope papers}\n")
    trace_lines.append(
        "\\noindent Papers in the in-scope DOI corpus that were not tagged to any theme by the current keyword rules:\n\n"
    )
    if unmapped:
        trace_lines.append("\\noindent\n")
        for chunk in _chunked(unmapped, 12):
            trace_lines.append("\\cite{" + ",".join(chunk) + "}.\n\n")
    else:
        trace_lines.append("\\noindent None.\n\n")

    for out_traceability in out_traceability_paths:
        out_traceability.parent.mkdir(parents=True, exist_ok=True)
        out_traceability.write_text("".join(trace_lines), encoding="utf-8")
    print("Wrote " + ", ".join(str(p) for p in out_traceability_paths))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
