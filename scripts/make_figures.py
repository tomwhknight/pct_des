"""Report figures.

    python scripts/make_figures.py

Figure 1: process diagram of the model  -> docs/figures/fig1_model_process.(png|svg|pdf)
Figure 2: parameter table               -> docs/figures/fig2_parameters.(png|csv|md)
Figure 3: QR code to the app            -> docs/figures/fig3_app_qr.(png|svg)

    python scripts/make_figures.py --url https://<your-app>.streamlit.app
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "src"))
OUT = ROOT / "docs" / "figures"

INK, INK_2, LINE = "#191919", "#666666", "#8a8a8a"
SOURCE_STYLE = {  # fill, edge
    "Routine data": ("#e3eefb", "#257de0"),
    "Literature": ("#fde8dd", "#e76624"),
    "Assumption": ("#f0f0f0", "#9a9a9a"),
    "Model": ("#ffffff", "#191919"),
}


# ----------------------------------------------------------------------
# Figure 1
# ----------------------------------------------------------------------
W, H = 3.0, 1.5
COL = [0.5, 4.6, 8.7, 12.8, 16.6]       # box left edges
ROW = {"A": 8.4, "B": 5.0, "C": 1.75}   # box bottoms


def box(ax, col, row, title, detail="", source="Model", decision=False):
    x, y = COL[col], ROW[row]
    fill, edge = SOURCE_STYLE[source]
    ax.add_patch(FancyBboxPatch((x, y), W, H, boxstyle="round,pad=0.02,rounding_size=0.12",
                                fc=fill, ec=edge, lw=1.8 if decision else 1.3,
                                ls=(0, (4, 2)) if decision else "-"))
    cx, cy = x + W / 2, y + H / 2
    if detail:
        ax.text(cx, cy + 0.27, title, ha="center", va="center", fontsize=10.5, fontweight="bold", color=INK)
        ax.text(cx, cy - 0.3, detail, ha="center", va="center", fontsize=8.5, color=INK_2, linespacing=1.3)
    else:
        ax.text(cx, cy, title, ha="center", va="center", fontsize=10.5, fontweight="bold", color=INK)


def path(ax, pts, label="", at=None, dashed=False, ha="center"):
    """Right-angle connector through pts; arrowhead on the last segment."""
    ls = (0, (4, 3)) if dashed else "-"
    for p, q in zip(pts[:-2], pts[1:-1]):
        ax.plot([p[0], q[0]], [p[1], q[1]], color=LINE, lw=1.3, ls=ls, solid_capstyle="butt")
    ax.add_patch(FancyArrowPatch(pts[-2], pts[-1], arrowstyle="-|>", mutation_scale=13, lw=1.3,
                                 color=LINE, ls=ls, shrinkA=0, shrinkB=1))
    if label:
        ax.text(*at, label, ha=ha, va="center", fontsize=8.5, color=INK_2, linespacing=1.25,
                bbox=dict(fc="#fafafa", ec="none", pad=1.0))


def lane(ax, y0, y1, label):
    ax.add_patch(FancyBboxPatch((0.15, y0), 19.75, y1 - y0, boxstyle="round,pad=0,rounding_size=0.15",
                                fc="#fafafa", ec="#e7e7e7", lw=1))
    ax.text(0.4, y1 - 0.25, label, ha="left", va="top", fontsize=10, fontweight="bold", color=INK_2)


def figure1():
    fig, ax = plt.subplots(figsize=(15, 8.6))
    ax.set_xlim(0, 20.1)
    ax.set_ylim(0.0, 10.75)
    ax.axis("off")
    lane(ax, 7.75, 10.65, "1  Admission")
    lane(ax, 4.45, 7.6, "2  PCT testing")
    lane(ax, 0.35, 4.3, "3  Decisions")

    mid = lambda c: COL[c] + W / 2          # noqa: E731
    top = lambda r: ROW[r] + H              # noqa: E731
    cy = lambda r: ROW[r] + H / 2           # noqa: E731
    right = lambda c: COL[c] + W            # noqa: E731

    box(ax, 0, "A", "Emergency admission", "on antibiotics; each hospital's\nrate by hour and weekday",
        "Routine data")
    box(ax, 1, "A", "Hidden PCT course", "low throughout / falls with\ntreatment / does not fall", "Routine data")
    box(ax, 2, "A", "First antibiotic dose", "sets the usual course\n(median 5 days)", "Literature")
    box(ax, 3, "A", "Stop: usual course ends", "if PCT advice has not\nstopped it first")

    box(ax, 0, "B", "PCT within 24 h?", "each hospital's rate\n(1.8% to 15.3%)", "Routine data", True)
    box(ax, 1, "B", "Sample to result", "lab turnaround", "Assumption")
    box(ax, 2, "B", "Repeat test?", "each hospital's rates", "Routine data", True)
    box(ax, 4, "B", "Outputs", "days on antibiotics,\n% stopped on PCT advice,\ndays saved per year")

    box(ax, 0, "C", "Ward round", "09:00-12:00 daily from\nthe day after the first dose", "Assumption")
    box(ax, 1, "C", "Stop rule met?", "latest PCT < 0.25 ug/L or\n>= 80% fall from peak", "Literature", True)
    box(ax, 2, "C", "Stop advice acted on?", "50% (ward trials 35-77%)", "Literature", True)
    box(ax, 3, "C", "Stop: PCT-guided", "at that ward round")

    # Lane 1
    path(ax, [(right(0), cy("A")), (COL[1], cy("A"))])
    path(ax, [(right(1), cy("A")), (COL[2], cy("A"))])
    path(ax, [(right(2), cy("A")), (COL[3], cy("A"))])
    # Lane 1 -> 2
    path(ax, [(mid(0), ROW["A"]), (mid(0), top("B"))])
    path(ax, [(mid(1), ROW["A"]), (mid(1), top("B"))], "measured by", (mid(1) + 0.15, 7.67), dashed=True,
         ha="left")
    # Lane 2
    path(ax, [(right(0), cy("B")), (COL[1], cy("B"))], "yes", (3.95, cy("B") + 0.25))
    path(ax, [(right(1), cy("B")), (COL[2], cy("B"))])
    path(ax, [(mid(2), top("B")), (mid(2), 6.95), (mid(1) + 0.4, 6.95), (mid(1) + 0.4, top("B"))],
         "yes: next morning blood round", ((mid(2) + mid(1)) / 2 + 0.2, 7.2))
    path(ax, [(right(2), cy("B")), (COL[3] + 0.3, cy("B"))])
    ax.text(COL[3] + 0.4, cy("B"), "no: testing stops", ha="left", va="center", fontsize=8.5, color=INK_2)
    # Lane 2 -> 3
    path(ax, [(mid(0), ROW["B"]), (mid(0), top("C"))], "all patients,\ntested or not", (mid(0) + 0.15, 3.6),
         ha="left")
    path(ax, [(mid(1), ROW["B"]), (mid(1), top("C"))], "latest reported result", (mid(1) + 0.15, 3.6),
         dashed=True, ha="left")
    # Lane 3
    path(ax, [(right(0), cy("C")), (COL[1], cy("C"))])
    path(ax, [(right(1), cy("C")), (COL[2], cy("C"))], "yes", (8.05, cy("C") + 0.25))
    path(ax, [(right(2), cy("C")), (COL[3], cy("C"))], "yes", (12.15, cy("C") + 0.25))
    ax.plot([mid(1), mid(1)], [ROW["C"], 1.05], color=LINE, lw=1.3)
    ax.plot([mid(2), mid(2)], [ROW["C"], 1.05], color=LINE, lw=1.3)
    path(ax, [(mid(2), 1.05), (mid(0), 1.05), (mid(0), ROW["C"])],
         "no: continue antibiotics, review at the next day's round", ((mid(0) + mid(2)) / 2, 0.68))
    for c in (1, 2):
        ax.text(mid(c) + 0.12, 1.4, "no", ha="left", va="center", fontsize=8.5, color=INK_2)
    # To outputs
    path(ax, [(right(3), cy("A")), (mid(4), cy("A")), (mid(4), top("B"))])
    path(ax, [(right(3), cy("C")), (mid(4), cy("C")), (mid(4), ROW["B"])])

    handles = [plt.Rectangle((0, 0), 1, 1, fc=SOURCE_STYLE[s][0], ec=SOURCE_STYLE[s][1], lw=1.3)
               for s in ("Routine data", "Literature", "Assumption")]
    handles.append(plt.Rectangle((0, 0), 1, 1, fc="white", ec=INK, lw=1.8, ls=(0, (4, 2))))
    ax.legend(handles, ["Value from routine data (three hospitals)", "Value from the literature",
                        "Assumption", "Decision (dashed outline)"],
              loc="upper center", bbox_to_anchor=(0.5, 0.01), ncol=4, frameon=False, fontsize=9.5)
    fig.tight_layout()
    for ext in ("png", "svg", "pdf"):
        fig.savefig(OUT / f"fig1_model_process.{ext}", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ----------------------------------------------------------------------
# Figure 2
# ----------------------------------------------------------------------
def figure2():
    from pct_des.derivation import derivation_table

    df = derivation_table()
    df.to_csv(OUT / "fig2_parameters.csv", index=False)

    md = ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
    md += ["| " + " | ".join(str(v) for v in row) + " |" for row in df.itertuples(index=False)]
    (OUT / "fig2_parameters.md").write_text("\n".join(md) + "\n")

    import textwrap
    widths = {"Area": 12, "What": 30, "Value": 32, "How it was derived": 58, "Source": 14}
    wrapped = [[textwrap.fill(str(v), widths[c]) for c, v in zip(df.columns, row)]
               for row in df.itertuples(index=False)]
    lines = [max(cell.count("\n") + 1 for cell in r) for r in wrapped]
    fig_h = 0.9 + 0.2 * sum(lines) + 0.12 * len(lines)
    fig, ax = plt.subplots(figsize=(15, fig_h))
    ax.axis("off")
    col_w = np.array([widths[c] for c in df.columns], dtype=float)
    table = ax.table(cellText=wrapped, colLabels=list(df.columns), colWidths=col_w / col_w.sum(),
                     loc="upper center", cellLoc="left", colLoc="left")
    table.auto_set_font_size(False)
    table.set_fontsize(8.6)
    total = sum(lines) + len(lines) * 0.6 + 1.6
    for (r, c), cell in table.get_celld().items():
        cell.set_edgecolor("#e7e7e7")
        cell.PAD = 0.03
        if r == 0:
            cell.set_text_props(fontweight="bold", color=INK)
            cell.set_facecolor("#f5f5f5")
            cell.set_height(1.6 / total)
        else:
            cell.set_height((lines[r - 1] + 0.6) / total)
            cell.set_text_props(color=INK if c != 0 else INK_2)
            src = wrapped[r - 1][-1]
            if c == len(df.columns) - 1:
                key = "Routine data" if src.startswith("Routine") else (
                    "Literature" if src.startswith("Literature") else "Assumption")
                cell.set_facecolor(SOURCE_STYLE[key][0])
    fig.savefig(OUT / "fig2_parameters.png", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def figure3(url):
    import segno

    qr = segno.make(url, error="h")
    qr.save(OUT / "fig3_app_qr.png", scale=20, border=2, dark=INK)
    qr.save(OUT / "fig3_app_qr.svg", scale=20, border=2, dark=INK)


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--url", help="public URL of the deployed app (for the QR code)")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    figure1()
    figure2()
    if args.url:
        figure3(args.url)
    print(f"Wrote figures to {OUT}")
