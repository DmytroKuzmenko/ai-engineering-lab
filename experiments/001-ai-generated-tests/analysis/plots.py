"""One point per observed suite. Empty arms and missing measurements stay visible."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, MaxNLocator
import numpy as np

ARMS = "ABCD"
INK, MUTED = "#112F42", "#395568"
COLORS = ["#006B9B", "#C65415", "#007D68", "#7052A0"]
plt.rcParams.update({"font.size": 12, "axes.spines.top": False, "axes.spines.right": False,
                     "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.edgecolor": "#93A9B2", "svg.fonttype": "none",
                     "svg.hashsalt": "retail-001", "axes.axisbelow": True})


def charts(rows, summary, title, out):
    def canvas(heading, caption, panels=1):
        fig, axes = plt.subplots(1, panels, figsize=(11, 6.25), squeeze=False)
        fig.subplots_adjust(left=.13, right=.96, top=.76, bottom=.19, wspace=.35)
        fig.text(.055, .925, heading, weight="bold", size=21)
        fig.text(.055, .855, caption, color=MUTED)
        fig.text(.055, .045, "001   /   " + title, weight="bold", color="#964115" if "controls" in title else INK)
        return fig, axes[0]

    def save(fig, name):
        fig.savefig(out / (name + ".svg"), metadata={"Date": None})
        fig.savefig(out / (name + ".png"), dpi=220)
        plt.close(fig)

    def by_arm(ax, metric, label, ceiling=None):
        ticks = []
        for i, arm in enumerate(ARMS):
            subset = [r[metric] for r in rows if r["condition"] == arm and r[metric] is not None]
            ticks.append(f"{arm}\nn={len(subset)}")
            if subset:
                xs = np.linspace(i - .15, i + .15, len(subset)) if len(subset) > 1 else [i]
                ax.scatter(xs, subset, s=78, color=COLORS[i], edgecolor="white", zorder=4)
                ax.hlines(np.mean(subset), i - .28, i + .28, lw=3, color=INK)
        ax.set(xticks=range(4), xticklabels=ticks, xlim=(-.5, 3.5), ylabel=label)
        ax.grid(axis="y", color="#DBE6EB")
        if ceiling:
            ax.set_ylim(-.04 * ceiling, 1.04 * ceiling)
        elif all(t.endswith("=0") for t in ticks):
            ax.set_yticks([])
            ax.text(.5, .5, "No observations", transform=ax.transAxes, ha="center")
        else:
            ax.set_ylim(bottom=-.04 * max(1, ax.get_ylim()[1]))

    fig, (ax,) = canvas("Which faults did the suites detect?",
                        "Each dot is one attempt. Lines show arm means. Failed attempts earn zero detections.")
    by_arm(ax, "detection_rate", "Confirmed faults / 12", 1)
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    save(fig, "detection")

    fig, (ax, other) = canvas("Which faults did the suites reinforce?",
                              "One dot per attempt. Lines show means. Repeated assertions count once per fault.", 2)
    by_arm(ax, "reinforced", "Distinct faults / 12", 12)
    by_arm(other, "reinforcing_cases", "Confirmed test cases")
    other.yaxis.set_major_locator(MaxNLocator(integer=True))
    save(fig, "reinforcement")

    for key, label in [("line", "Line coverage"), ("mutation", "Mutation score")]:
        points = [r for r in rows if r[key] is not None]
        fig, (ax,) = canvas(label + " and business fault detection",
                            f"Passing reference baselines with measurements, n={len(points)} of {len(rows)} attempts. Coincident points may overlap.")
        for arm, color, marker in zip(ARMS, COLORS, "os^D"):
            subset = [r for r in points if r["condition"] == arm]
            ax.scatter([r[key] for r in subset], [r["detection_rate"] for r in subset], s=100, marker=marker,
                       color=color, alpha=.8, label=f"{arm}  n={len(subset)}")
        ax.set(xlim=(-.03, 1.03), ylim=(-.04, 1.04), xlabel=label, ylabel="Confirmed faults / 12")
        for axis in (ax.xaxis, ax.yaxis):
            axis.set_major_formatter(PercentFormatter(1))
        ax.grid(color="#DBE6EB")
        ax.legend(ncol=4, loc="lower center", bbox_to_anchor=(.5, .992), frameon=False, fontsize=10)
        save(fig, "coverage" if key == "line" else "mutation")

    fig, (ax,) = canvas("Detection by business fault",
                        "Cells show attempts with a confirmed detection / attempts in that arm. A dash means no attempts.")
    counts = [summary[a]["attempted"] for a in ARMS]
    data = np.array([[n / g["n"] if g["n"] else np.nan for n in g["detected_ids"].values()] for g in counts])
    ax.imshow(data, aspect="auto", cmap="Blues", vmin=0, vmax=1)
    ax.set(xticks=range(12), xticklabels=[f"D{i:02}" for i in range(1, 13)],
           yticks=range(4), yticklabels=list(ARMS), ylabel="Condition")
    for i, g in enumerate(counts):
        for j, hits in enumerate(g["detected_ids"].values()):
            ax.text(j, i, f'{hits}/{g["n"]}' if g["n"] else "—", ha="center", va="center",
                    color="white" if data[i, j] > .55 else INK, weight="bold")
    save(fig, "heatmap")

    fig, axes = canvas("Time and token use by condition",
                       "Dots show measured runs. Lines show means. Token totals include cache reads and writes.", 3)
    manual = any(row.get("session_seconds") is not None for row in rows)
    timing = "session_seconds" if manual else "generation_seconds"
    duration = "Operator session (s)" if manual else "Generation (s)"
    for ax, metric, label in zip(axes, [timing, "evaluation_seconds", "tokens"],
                                [duration, "Evaluation (s)", "Reported tokens"]):
        by_arm(ax, metric, label)
        ax.tick_params(labelsize=10)
    save(fig, "resources")
