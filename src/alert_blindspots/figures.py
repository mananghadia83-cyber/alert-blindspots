import json

import matplotlib
from matplotlib.lines import Line2D

from alert_blindspots.cases import CONDITIONS, build_cases, filter_brightness
from alert_blindspots.pinned_filter import PROJECT_ROOT

matplotlib.use("Agg")
import matplotlib.pyplot as plt

FIGURES = PROJECT_ROOT / "docs" / "figures"
INK, MUTED, GRID, SURFACE = "#191919", "#666666", "#e6e6e6", "#ffffff"
GREEN_BAND, RED_BAND, SINGLE = "#00b894", "#f47230", "#257de0"
BANDS = {1.0: ("g band", GREEN_BAND, "o"), 2.0: ("r band", RED_BAND, "s")}
DAMAGE_NAMES = {
    "nights_lost_to_weather": "Nights lost to weather",
    "galaxy_within_5_arcsec_if_listed": "Galaxy within 5 arcsec, if listed",
    "readings_lost_to_camera_gaps": "Readings lost in camera gaps",
    "errors_of_a_poor_night": "Errors of a poor night",
    "normal_brightness_errors": "Normal brightness errors",
}


def style(axis):
    axis.spines[["top", "right"]].set_visible(False)
    axis.spines[["left", "bottom"]].set_color(GRID)
    axis.tick_params(colors=MUTED, length=0, labelsize=9)
    axis.set_axisbelow(True)


def draw_points(axis, observations, start, lost=False):
    for band, (_, color, marker) in BANDS.items():
        in_band = observations[observations["fid"] == band]
        if in_band.empty:
            continue
        points = filter_brightness(in_band)
        days = points["jd"] - start
        if lost:
            axis.scatter(days, points["filter_magnitude"], marker="x", s=60, color=MUTED, zorder=4)
            continue
        axis.errorbar(
            days, points["filter_magnitude"], points["filter_error"],
            fmt="none", ecolor=color, elinewidth=1.2, zorder=2,
        )
        faces = [color if sends else SURFACE for sends in points["sends_alert"]]
        axis.scatter(
            days, points["filter_magnitude"], marker=marker, s=60, c=faces,
            edgecolors=color, linewidths=1.6, zorder=3,
        )


def draw_side(axis, side, start, lost=None):
    style(axis)
    axis.grid(axis="y", color=GRID, linewidth=0.8)
    draw_points(axis, side.observations[side.observations["magpsf"].notna()], start)
    if lost is not None and lost["magpsf"].notna().any():
        draw_points(axis, lost[lost["magpsf"].notna()], start, lost=True)
    line = side.fitted_line()
    if line is not None:
        axis.plot(line["jd"] - start, line["magnitude"], color=BANDS[line["band"]][1], lw=2, zorder=1)
    axis.set_xlabel("Days since first detection shown", color=MUTED, fontsize=9)
    rate = "no fade could be measured" if line is None else f"line shown: {line['slope']:.2f} mag/day"
    return rate


def light_curve_legend(figure):
    handles = [
        Line2D([], [], marker=marker, color=color, lw=0, markersize=8, label=label)
        for label, color, marker in BANDS.values()
    ]
    handles += [
        Line2D([], [], marker="o", color=MUTED, markerfacecolor=SURFACE, lw=0, markersize=8,
               label="Too faint to send an alert"),
        Line2D([], [], marker="x", color=MUTED, lw=0, markersize=8, label="Lost"),
        Line2D([], [], color=MUTED, lw=2, label="Line fitted by the filter"),
    ]
    figure.legend(handles=handles, loc="lower center", ncols=5, frameon=False, fontsize=9,
                  labelcolor=INK)


def draw_case(case):
    figure, axes = plt.subplots(1, 2, figsize=(10, 5), sharey=True, sharex=True)
    detected = case.before.observations[case.before.observations["magpsf"].notna()]
    start = detected["jd"].iloc[0]
    before = draw_side(axes[0], case.before, start)
    after = draw_side(axes[1], case.after, start, case.lost)
    condition = CONDITIONS[case.after.closest_failure()]
    axes[0].set_title(f"Before: CAUGHT\n{case.before_label}\n{before}", loc="left", fontsize=10,
                      color=INK)
    axes[1].set_title(f"After: MISSED\n{case.after_label}\n{after}", loc="left", fontsize=10,
                      color=INK)
    axes[0].invert_yaxis()
    axes[0].set_ylabel("Magnitude used by the filter (up is brighter)", color=MUTED, fontsize=9)
    figure.suptitle(case.title, x=0.02, ha="left", fontsize=13, fontweight="bold", color=INK)
    figure.text(0.02, 0.1, f"Failed condition: {condition}.", fontsize=10, color=INK)
    light_curve_legend(figure)
    figure.tight_layout(rect=(0, 0.14, 1, 0.98))
    save(figure, case.name)


def draw_miss_fractions(population):
    figure, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True, sharex=True)
    for axis, cadence in zip(axes, (1, 2)):
        style(axis)
        axis.grid(axis="x", color=GRID, linewidth=0.8)
        group = population[f"every_{cadence}_nights"]
        results = [group["missed_after"][name] for name in DAMAGE_NAMES]
        values = [100 * item["missed"] / item["trials"] for item in results]
        axis.barh(list(DAMAGE_NAMES.values()), values, height=0.5, color=SINGLE)
        for row, (value, item) in enumerate(zip(values, results)):
            axis.text(value + 1, row, f"{value:.0f}%" if value >= 1 or value == 0 else "<1%",
                      va="center", fontsize=9, color=INK)
        visits = "every night" if cadence == 1 else "every two nights"
        axis.set_title(f"Visited {visits} ({group['caught_undamaged']} events)", loc="left",
                       fontsize=10, color=INK)
        axis.set_xlabel("Share of caught events that become missed (%)", color=MUTED, fontsize=9)
    axes[0].invert_yaxis()
    axes[0].tick_params(axis="y", labelcolor=INK)
    axes[0].set_xlim(0, 50)
    figure.suptitle("How often each problem hides a simulated kilonova", x=0.02, ha="left",
                    fontsize=13, fontweight="bold", color=INK)
    figure.tight_layout()
    save(figure, "miss_fractions")


def draw_neighbour_curve(population):
    figure, axis = plt.subplots(figsize=(7.5, 4.4))
    style(axis)
    axis.grid(axis="y", color=GRID, linewidth=0.8)
    lines = [("Every night", SINGLE, 1, "o"), ("Every two nights", RED_BAND, 2, "s")]
    for label, color, cadence, marker in lines:
        results = population[f"every_{cadence}_nights"]["missed_beside_neighbour_of_magnitude"]
        magnitudes = [int(m) for m in results]
        missed = [100 * item["missed"] / item["trials"] for item in results.values()]
        axis.plot(magnitudes, missed, color=color, lw=2, marker=marker, markersize=8,
                  markeredgecolor=SURFACE, markeredgewidth=1.5, label=label)
    axis.set_xticks(magnitudes)
    axis.set_ylim(-3, 105)
    axis.set_xlabel("Neighbour magnitude (right is fainter)", color=MUTED, fontsize=9)
    axis.set_ylabel("Caught events that become missed (%)", color=MUTED, fontsize=9)
    axis.legend(frameon=False, fontsize=9, labelcolor=INK)
    axis.set_title("A bright neighbour hides the fade of a simulated kilonova", loc="left",
                   fontsize=13, fontweight="bold", color=INK, pad=12)
    figure.tight_layout()
    save(figure, "neighbour_brightness")


def save(figure, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    figure.savefig(FIGURES / f"{name}.png", dpi=150, facecolor=SURFACE)
    plt.close(figure)


def draw_all_figures():
    for case in build_cases():
        draw_case(case)
    population = json.loads((PROJECT_ROOT / "results" / "population.json").read_text())
    draw_miss_fractions(population)
    draw_neighbour_curve(population)
    return {"figures": sorted(path.name for path in FIGURES.glob("*.png"))}
