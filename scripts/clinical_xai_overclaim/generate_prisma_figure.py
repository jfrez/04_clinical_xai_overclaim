#!/usr/bin/env python3
"""Generate a simple PRISMA-lite flow figure with current corpus counts.

Why:
  The manuscript includes a PRISMA-lite flow diagram with counts that must remain
  consistent with the current in-scope export. This script regenerates the figure
  from the TSV exports to avoid manual editing of images.

Outputs:
  - surveys/04_clinical_xai_overclaim/aime/figures/fig4_prisma_lite.png
  - surveys/04_clinical_xai_overclaim/aime/submission/figures/Figure_4.png
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as patches
import pandas as pd


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _draw_box(ax, xy, w, h, text: str) -> None:
    x, y = xy
    rect = patches.FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.012,rounding_size=0.01",
        linewidth=1.4,
        edgecolor="#222222",
        facecolor="#ffffff",
    )
    ax.add_patch(rect)
    ax.text(
        x + w / 2.0,
        y + h / 2.0,
        text,
        ha="center",
        va="center",
        fontsize=14,
        color="#111111",
        wrap=True,
    )


def _arrow(ax, start, end) -> None:
    ax.annotate(
        "",
        xy=end,
        xytext=start,
        arrowprops=dict(arrowstyle="-|>", lw=1.4, color="#222222"),
    )


def main() -> int:
    root = _repo_root()
    sheet_path = root / "data" / "manual_extraction.tsv"
    in_scope_path = root / "data" / "clinical_xai_overclaim" / "in_scope_clinical_xai.tsv"
    in_scope_all_path = root / "data" / "clinical_xai_overclaim" / "in_scope_clinical_xai_all.tsv"

    if not sheet_path.exists():
        raise SystemExit(f"Missing {sheet_path}")
    if not in_scope_path.exists():
        raise SystemExit(f"Missing {in_scope_path}. Run export_in_scope_clinical_xai.py first.")
    if not in_scope_all_path.exists():
        raise SystemExit(f"Missing {in_scope_all_path}. Run export_in_scope_clinical_xai.py first.")

    base = pd.read_csv(sheet_path, sep="\t", dtype=str).fillna("")
    df = pd.read_csv(in_scope_path, sep="\t", dtype=str).fillna("")
    df_all = pd.read_csv(in_scope_all_path, sep="\t", dtype=str).fillna("")

    n_sheet = int(len(base))
    n_all = int(len(df_all))
    n_primary = int(len(df))
    if "doc_type" in df_all.columns:
        n_secondary = int((df_all["doc_type"].fillna("").astype(str) == "secondary").sum())
    else:
        n_secondary = max(0, n_all - n_primary)

    fig = plt.figure(figsize=(12, 8), dpi=128)  # ~1536x1024
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)

    # Layout
    w, h = 0.62, 0.10
    x0 = 0.19
    y_top = 0.78
    y_mid = 0.60
    y_bot = 0.38
    w_bot, h_bot = 0.35, 0.11
    x_left = 0.10
    x_right = 0.55

    _draw_box(ax, (x0, y_top), w, h, f"Records in extraction sheet: {n_sheet}")
    _draw_box(
        ax,
        (x0, y_mid),
        w,
        h,
        f"In-scope (clinical ∧ XAI; DOI-deduped; all): {n_all}",
    )
    _draw_box(ax, (x_left, y_bot), w_bot, h_bot, f"Evidence corpus\n(primary; DOI-deduped): {n_primary}")
    _draw_box(
        ax,
        (x_right, y_bot),
        w_bot,
        h_bot,
        f"Excluded secondary literature\n(surveys/reviews/guidelines/perspectives/editorials): {n_secondary}",
    )

    _arrow(ax, (0.5, y_top), (0.5, y_mid + h))
    _arrow(ax, (0.5, y_mid), (x_left + w_bot / 2, y_bot + h_bot))
    _arrow(ax, (0.5, y_mid), (x_right + w_bot / 2, y_bot + h_bot))

    ax.text(
        0.5,
        0.16,
        "DOI-deduped; keyword-driven screening; see Appendix for details",
        ha="center",
        va="center",
        fontsize=12,
        color="#333333",
    )

    out_paths = [
        root / "surveys" / "04_clinical_xai_overclaim" / "aime" / "figures" / "fig4_prisma_lite.png",
        root / "surveys" / "04_clinical_xai_overclaim" / "aime" / "submission" / "figures" / "Figure_4.png",
    ]
    for p in out_paths:
        p.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(p, dpi=128, facecolor="white")
    print("Wrote " + ", ".join(str(p) for p in out_paths))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
