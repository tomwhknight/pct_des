"""Write docs/parameters.md from PARAM_INFO in src/pct_des/g.py.

    python scripts/make_parameter_table.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pct_des import parameter_table  # noqa: E402

HEADER = """# Parameters

Generated from `src/pct_des/g.py` by `scripts/make_parameter_table.py`. Edit `g.py`, not this file.

**Source:** E = empirical (your data or a trial's data), L = literature, A = assumption.
**Setting:** where the number comes from (ED, ICU, Ward). "TRE item n" refers to the routine-data
extraction list; those values replace the placeholder when available.
**Scenario lever:** can differ between baseline and intervention in the app.

"""


def to_markdown(df):
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, row in df.iterrows():
        lines.append("| " + " | ".join(str(row[c]) for c in cols) + " |")
    return "\n".join(lines)


def main():
    df = parameter_table()
    parts = [HEADER]
    for group, sub in df.groupby("Group", sort=False):
        parts.append(f"## {group}\n\n{to_markdown(sub.drop(columns='Group'))}\n")
    out = ROOT / "docs" / "parameters.md"
    out.write_text("\n".join(parts))
    counts = df["Source"].value_counts().to_dict()
    print(f"Wrote {out} ({len(df)} parameters; by source: {counts})")


if __name__ == "__main__":
    main()
