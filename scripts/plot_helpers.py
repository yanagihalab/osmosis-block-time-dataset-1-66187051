"""Plotting functions ported from the manuscript revision of 2026-10-01."""
import csv
import math
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.patheffects as pe
from matplotlib.patches import Rectangle
from matplotlib.ticker import MaxNLocator
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
BLUE, ORANGE, GREEN, GRAY = "#0072B2", "#D55E00", "#009E73", "#5F6368"
SIDES = ("before", "after")
COLORS = {"before": "#111111", "after": "#0072B2"}
STYLES = {"before": "-", "after": (0, (5, 2.5))}
BLOCKS = 100000
def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def parse_utc(value: str) -> datetime:
    value = value.strip()
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    if "." in value:
        head, tail = value.split(".", 1)
        frac, offset = tail.split("+", 1)
        value = f"{head}.{frac[:6].ljust(6, '0')}+{offset}"
    return datetime.fromisoformat(value).astimezone(timezone.utc)

def load_multiscale_windows(path: Path) -> dict[int, list[dict[str, object]]]:
    grouped: dict[int, list[dict[str, object]]] = defaultdict(list)
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            size = int(row["window_blocks"])
            start = parse_utc(row["start_time_utc"])
            end = parse_utc(row["end_time_utc"])
            grouped[size].append(
                {
                    "time": start + (end - start) / 2,
                    "median": float(row["median_seconds"]),
                    "p99": float(row["p99_seconds"]),
                    "over2mode": float(row["ge2mode_percent"]),
                    "variance": float(row["variance_seconds_squared"]),
                }
            )
    return grouped

def load_timeout_release_markers(path: Path) -> list[dict[str, object]]:
    with path.open(encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle, delimiter="\t")
                if row["plotted_in_panel_e"] == "true"]
    for row in rows:
        if row["anchor_basis"] != "RELEASE_PUBLICATION_NOT_MAINNET_ACTIVATION":
            raise ValueError("Expected release-publication anchors")
        if row["mainnet_activation_status"] != "NOT_VERIFIED":
            raise ValueError("Unexpected mainnet activation status")
        row["time"] = parse_utc(row["time_utc"])
        if row["marker_kind"] not in ("timeout", "timestamp_validation"):
            raise ValueError("Unknown consensus marker type")
        if not datetime(2024, 1, 1, tzinfo=timezone.utc) <= row["time"] <= parse_utc("2026-07-13T00:57:55.761686683Z"):
            raise ValueError("Release marker outside the requested archive range")
    if not rows or len({row["event_id"] for row in rows}) != len(rows):
        raise ValueError("Missing or duplicate release markers")
    return rows

def build_full_history_multiscale(
    path: Path, markers_path: Path = DATA / "history/release_markers.tsv",
    validators_path: Path = DATA / "history/active_count_markers.tsv",
) -> plt.Figure:
    grouped = load_multiscale_windows(path)
    markers = load_timeout_release_markers(markers_path)
    with validators_path.open(encoding="utf-8", newline="") as handle:
        validator_rows = list(csv.DictReader(handle, delimiter="\t"))
    if not validator_rows or validator_rows[0]["point_kind"] != "carry_in" or validator_rows[-1]["point_kind"] != "end":
        raise ValueError("Validator timeline needs carry-in and archive-end points")
    validator_times = [parse_utc(r["time_utc"]) for r in validator_rows]
    validator_counts = [int(r["active_validator_count"]) for r in validator_rows]
    if any(n < 1 for n in validator_counts) or any(b <= a for a, b in zip(validator_times, validator_times[1:])):
        raise ValueError("Invalid validator count/time sequence")
    styles = {
        10_000: (GRAY, "10k", 0.75, 0.55),
        100_000: (ORANGE, "100k", 1.35, 0.78),
        1_000_000: (BLUE, "1M", 2.0, 0.95),
    }
    panels = [
        ("median", "Median\ninterval [s]"),
        ("p99", "p99\ninterval [s]"),
        ("over2mode", "Intervals\n" + r"$\geq 2\hat{\tau}$ [%]"),
        ("variance", "Variance [s$^2$]\n(log scale)"),
    ]
    fig, axes = plt.subplots(5, 1, figsize=(12, 14.4), sharex=True,
                             constrained_layout=True,
                             gridspec_kw={"height_ratios": [1, 1, 1, 1.2, 1.1]})
    fig.get_layout_engine().set(h_pad=0.16, hspace=0.06)
    for ax, (metric, ylabel) in zip(axes[:4], panels):
        for size in (10_000, 100_000, 1_000_000):
            color, label, linewidth, alpha = styles[size]
            rows = grouped[size]
            ax.plot(
                [row["time"] for row in rows],
                [row[metric] for row in rows],
                color=color,
                linewidth=linewidth,
                alpha=alpha,
                label=label,
            )
        ax.set_ylabel(ylabel, fontsize=24)
        ax.tick_params(axis="both", labelsize=19)
        if metric == "variance":
            if any(row[metric] <= 0 for rows in grouped.values() for row in rows):
                raise ValueError("Log variance panel requires strictly positive variances")
            ax.set_yscale("log")
            ax.yaxis.set_major_locator(matplotlib.ticker.LogLocator(base=10, numticks=5))
            ax.minorticks_off()
        else:
            ax.set_ylim(bottom=0)
        ax.grid(False)
    axes[0].legend(frameon=False, ncol=3, loc="upper right", fontsize=18)
    for ax in axes[:4]:
        ax.tick_params(labelbottom=False)
    chronology = axes[4]
    chronology.set_ylim(-0.6, 3.0)
    chronology.set_yticks([2, 1, 0], ["Timeout\nrelease", "Timestamp\nrelease", "Active-count\ntransition"])
    chronology.tick_params(axis="y", length=0, labelsize=16)
    chronology.tick_params(axis="x", labelsize=19)
    chronology.spines["left"].set_visible(False)
    chronology.grid(False)
    # Plot each event label once; all metric panels share its time coordinate.
    for row in markers:
        is_timeout = row["marker_kind"] == "timeout"
        style, symbol, level = ("--", "s", 2) if is_timeout else (":", "^", 1)
        for ax in axes[:4]:
            ax.axvline(row["time"], color="0.55", linestyle=style, linewidth=0.65, alpha=0.65, zorder=0)
        chronology.plot(row["time"], level, marker=symbol, markersize=6,
                        markerfacecolor="white", markeredgecolor="black", linestyle="none")
        if row["time"].year >= 2025:
            chronology.annotate(row["event_id"], (row["time"], level),
                                xytext=(0, 9), textcoords="offset points",
                                fontsize=14, ha="center", va="bottom")
    for row in validator_rows:
        if row["annotated_change"] != "true":
            continue
        t = parse_utc(row["time_utc"])
        for ax in axes[:4]:
            ax.axvline(t, color="0.25", linestyle="-.", linewidth=0.85, alpha=0.7, zorder=0)
        chronology.plot(t, 0, marker="D", markersize=6, markerfacecolor="white",
                        markeredgecolor="black", linestyle="none")
        label = row["previous_active_validator_count"] + r"$\rightarrow$" + row["active_validator_count"]
        chronology.annotate(label, (t, 0), xytext=(0, 9), textcoords="offset points",
                            fontsize=14, ha="center", va="bottom")
    chronology.set_xlim(parse_utc("2021-06-18T17:00:00Z"),
                        parse_utc("2026-07-13T00:57:55.761686683Z"))
    locator = mdates.MonthLocator(bymonth=[1, 7])
    chronology.xaxis.set_major_locator(locator)
    chronology.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    chronology.set_xlabel("Window midpoint / event time [UTC]", fontsize=24)
    for label, ax in zip("abcde", axes):
        ax.text(0, 1.02, f"({label})", transform=ax.transAxes, fontweight="bold", fontsize=19)
    return fig

def format_axes(fig, full_width=False):
    # Scale font sizes to the manuscript's full- versus half-width placement.
    scale = fig.get_figwidth() / (16 if full_width else 8)
    for ax in fig.axes:
        for label in (ax.xaxis.label, ax.yaxis.label):
            label.set_fontsize(24 * scale)
        ax.tick_params(labelsize=20 * scale)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(False)
        if ax.get_xlabel() == "Block-time interval [s]":
            ax.set_xlabel("Block interval [s]")
        legend = ax.get_legend()
        if legend:
            legend.set_frame_on(False)
            for text in legend.get_texts():
                text.set_fontsize(16 * scale)

def validate_layout(fig):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    labels = list(fig.texts)
    for ax in fig.axes:
        labels += [ax.xaxis.label, ax.yaxis.label, *ax.texts]
        for axis, limits in ((ax.xaxis, ax.get_xlim()), (ax.yaxis, ax.get_ylim())):
            labels += [tick.label1 for tick in axis.get_major_ticks()
                       if min(limits) <= tick.get_loc() <= max(limits)]
        if ax.get_legend():
            labels += ax.get_legend().get_texts()
    for legend in fig.legends:
        labels += legend.get_texts()
    for label in labels:
        if not label.get_visible() or not label.get_text():
            continue
        box = label.get_window_extent(renderer)
        assert box.x0 >= -1 and box.y0 >= -1, label.get_text()
        assert box.x1 <= fig.bbox.x1 + 1 and box.y1 <= fig.bbox.y1 + 1, label.get_text()

def timeline():
    regimes = read(DATA / "validators/active_count_regimes.tsv")
    settings = read(DATA / "validators/maxvalidators_reconstructed_regimes.tsv")
    assert int(regimes[0]["start_height"]) == 1 and int(regimes[-1]["end_height"]) == 66187051
    assert all(int(b["start_height"]) == int(a["end_height"]) + 1 for a,b in zip(regimes, regimes[1:]))
    parse = lambda value: datetime.fromisoformat(value.replace("Z", "+00:00"))
    end = parse(regimes[-1]["end_time_utc"])
    fig, ax = plt.subplots(figsize=(15, 7.5), layout="constrained")
    ax.step([parse(r["start_time_utc"]) for r in regimes] + [end],
            [int(r["active_validator_count"]) for r in regimes] + [int(regimes[-1]["active_validator_count"])],
            where="post", color="black", linewidth=3.6, label="Measured active validators")
    ax.step([parse(r["start_time_utc"]) for r in settings] + [end],
            [int(r["max_validators"]) for r in settings] + [int(settings[-1]["max_validators"])],
            where="post", color="0.4", linewidth=2.6, linestyle=(0,(7,5)),
            marker="s", markevery=list(range(1,len(settings))), markersize=8,
            markerfacecolor="white", markeredgecolor="0.25", markeredgewidth=1.8,
            path_effects=[pe.Stroke(linewidth=5.4, foreground="white"), pe.Normal()],
            label="MaxValidators (reconstructed)")
    focus = [r for r in regimes if 55852326 <= int(r["start_height"]) < 62322199]
    left = mdates.date2num(parse(focus[0]["start_time_utc"]) - timedelta(days=25))
    right = mdates.date2num(parse(focus[-1]["end_time_utc"]) + timedelta(days=25))
    ax.add_patch(Rectangle((left,82),right-left,26,fill=False,edgecolor="black",
                           linewidth=1.4,linestyle=(0,(2,2))))
    ax.set(xlabel="Date [UTC]", ylabel="Validator count / configured limit", ylim=(30,165))
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.legend(loc="lower right", frameon=False, handlelength=4.2)
    format_axes(fig, full_width=True)
    return fig

def validate_pair(summary, bins):
    """Validate all bins, including overflow, against retained-sample statistics."""
    n = int(summary["interval_count"])
    if n <= 0 or len(bins) != 41:
        raise ValueError("Expected positive sample and 40 finite bins plus overflow")
    expected_edges = np.arange(0, 10.25, .25)
    left = np.array([float(r["bin_start_seconds"]) for r in bins])
    right = np.array([float(r["bin_end_seconds_exclusive"]) for r in bins])
    counts = np.array([int(r["count"]) for r in bins])
    percentages = np.array([float(r["percentage_of_all_side_intervals"]) for r in bins])
    if (not np.array_equal(left, expected_edges)
            or not np.array_equal(right[:-1], expected_edges[1:])
            or right[-1] != math.inf or np.any(counts < 0)):
        raise ValueError("Unexpected histogram boundaries or counts")
    if counts.sum() != n or counts[-1] != int(summary["ge10_count"]):
        raise ValueError("Histogram counts disagree with sample or tail count")
    if not np.allclose(percentages, counts * 100 / n, rtol=0, atol=1e-10):
        raise ValueError("Incorrect full-sample normalization")
    if not math.isclose(float(summary["variance_seconds_squared"]),
                        float(summary["stddev_population_seconds"]) ** 2, rel_tol=1e-12):
        raise ValueError("Variance does not equal population SD squared")
    if int(summary["end_height"]) - int(summary["start_height"]) + 1 != BLOCKS:
        raise ValueError("Not a 100,000-block window")
    if float(summary["buffer_hours_each_side"]) != 48:
        raise ValueError("Expected 48-hour buffer on each side")
    expected_exclusion = summary["event_id"] == "v12.0.0" and summary["side"] == "after"
    if (n != BLOCKS - 1 - int(expected_exclusion)
            or summary["excluded_interval_end_heights"] != ("6287088" if expected_exclusion else "")):
        raise ValueError("Unexpected retained intervals or exclusions")
    return expected_edges, percentages[:-1], percentages[-1]

def draw_panel(fig, rect, data, letter=None):
    left, bottom, width, height = rect
    ax = fig.add_axes([left, bottom, width * .76, height])
    tail = fig.add_axes([left + width * .85, bottom, width * .15, height * .52])
    ymax = max(float(data[s]["frequency"].max()) for s in SIDES)
    tailmax = max(data[s]["tail"] for s in SIDES)
    for i, side in enumerate(SIDES):
        item = data[side]
        # Common 0.25 s bins and zero baselines; no stacking or visible-range renormalization.
        ax.stairs(item["frequency"], item["edges"], color=COLORS[side],
                  linestyle=STYLES[side], linewidth=2.3, zorder=3 + i)
        tail.bar(i, item["tail"], width=.62, color="white", edgecolor=COLORS[side],
                 linewidth=1.5, hatch=None if side == "before" else "///")
        tail.text(i, item["tail"] + max(tailmax, .01)*.07, f"{item['tail']:.3f}",
                  ha="center", va="bottom", fontsize=16, rotation=90)
    ax.set(xlim=(0, 10), ylim=(0, max(1, ymax*1.12)),
           xlabel="Block-time interval [s]", ylabel="Frequency [%]")
    ax.set_xticks(np.arange(0, 11, 2))
    ax.yaxis.set_major_locator(MaxNLocator(nbins=4))
    tail.set(xlim=(-.65, 1.65), ylim=(0, max(tailmax, .01)*2.1))
    tail.set_xticks([0, 1], ["B", "A"], fontsize=18)
    tail.set_yticks([])
    tail.set_xlabel(r"$\geq 2\hat{\tau}$", fontsize=18, labelpad=8)
    tail.text(.5, 1.10, "Rate [%]", transform=tail.transAxes,
              ha="center", va="bottom", fontsize=18)
    for plot in (ax, tail):
        plot.grid(False)
        plot.spines[["right", "top"]].set_visible(False)
    if letter:
        fig.text(left, bottom+height+.025, f"({letter})", fontsize=22, fontweight="bold")
    for index, side in enumerate(SIDES):
        summary = data[side]["summary"]
        increased = float(data["after"]["summary"]["variance_seconds_squared"]) > float(data["before"]["summary"]["variance_seconds_squared"])
        marker = r"$\blacktriangle$ " if side == "after" and increased else ""
        text = (f"{side.capitalize()}: n={int(summary['interval_count']):,}; "
                + r"variance=" + marker + f"{float(summary['variance_seconds_squared']):.6f}" + r" s$^2$")
        fig.text(left, bottom-.10-index*.06, text, fontsize=17, color=COLORS[side])
        rate = data[side]["mode_rate"]
        text = f"    mode={float(rate['mode_seconds']):.3f} s; cutoff={float(rate['threshold_seconds']):.3f} s"
        fig.text(left, bottom-.127-index*.06, text, fontsize=17, color=COLORS[side])
