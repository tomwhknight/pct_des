"""Command-line example: baseline vs higher stop adherence.

    python run.py
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent / "src"))

from pct_des import compare  # noqa: E402


def main():
    result = compare(
        baseline={"stop_adherence": 0.5, "stop_adherence_early": 0.5},
        intervention={"stop_adherence": 0.8, "stop_adherence_early": 0.8},
    )
    pd.set_option("display.width", 120)
    print("Baseline (mean across runs, 95% CI)\n", result["baseline"]["summary"].round(2))
    print("\nIntervention minus baseline\n", result["difference"].round(2))


if __name__ == "__main__":
    main()
