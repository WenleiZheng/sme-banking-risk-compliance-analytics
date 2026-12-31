"""Draw the README figure from outputs/evaluation.json.

Run: python scripts/make_figures.py (needs matplotlib).
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
BLUE, GREY = "#257de0", "#c4c4c4"
INK, MUTED = "#191919", "#666666"
plt.rcParams.update({"font.size": 11, "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": INK})


def main():
    data = json.loads((ROOT / "outputs" / "evaluation.json").read_text())
    rules = sorted(data["rules"].items(), key=lambda item: item[1]["precision"])
    worst_name, worst = rules[0]

    fig, ax = plt.subplots(figsize=(9, 4.8))
    for i, (_, m) in enumerate(rules):
        for shift, key, color in ((0.2, "precision", BLUE), (-0.2, "recall", GREY)):
            ax.barh(i + shift, m[key], height=0.38, color=color,
                    label=key if i == 0 else None)
            ax.text(m[key] + 0.01, i + shift, f"{m[key]:.2f}", va="center", fontsize=10)
    ax.set_yticks(range(len(rules)), [name for name, _ in rules])
    ax.set_xlim(0, 1.1)
    ax.set_xticks([])
    fig.suptitle(f"{worst_name}: recall {worst['recall']:.2f}, "
                 f"but precision only {worst['precision']:.2f}",
                 x=0.02, ha="left", fontsize=13, fontweight="bold")
    fig.text(0.02, 0.89, f"Customer-level, against planted scenarios in {data['seeds']} "
             "synthetic datasets", fontsize=10, color=MUTED)
    ax.legend(frameon=False, fontsize=10, loc="upper center", bbox_to_anchor=(0.45, 0.0), ncols=2)
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    ax.tick_params(length=0)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    out = ROOT / "docs" / "rule_precision.png"
    out.parent.mkdir(exist_ok=True)
    fig.savefig(out, dpi=160, facecolor="white")


if __name__ == "__main__":
    main()
