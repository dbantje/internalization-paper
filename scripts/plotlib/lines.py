"""
Line plots of single variables and small multiples of indexed line plots.
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import plot_specs as specs
from matplotlib.lines import Line2D
from matplotlib.transforms import Bbox
from utils import get_linestyles

# wide dash pattern used for the full internalization lines
LOOSELY_DASHED = (0, (3, 10, 1, 10))

# the places a difference arrow label can go, see _delta_arrows; "auto" is the side the change
# points to, the other ones name a place beside the arrow
LABEL_PLACES = ("right", "above", "below", "below-left", "auto")

# the white box every difference arrow label sits in, so that neither the lines nor the grid show
# through the digits: no edge, and padding of a tenth of the font size, which is enough to keep the
# digits off the things behind them without the boxes of neighbouring labels touching
LABEL_BOX = dict(boxstyle="square,pad=0.1", facecolor="white", edgecolor="none")


def _split_legend_active(scenarios):
    """True if the scenarios are an internalization comparison, i.e. they contain
    +Internalization variants but no without-interventions twins."""
    return any("+Internalization" in s for s in scenarios) and not any(
        s.endswith("*") for s in scenarios
    )


def _split_legend_handles(columns, cmap):
    """
    Legend handles that split the encoding: one colored solid handle per scenario family,
    and two black handles explaining that solid lines have internalization inactive and
    dashed lines have it active.
    """
    color_handles = [
        Line2D([], [], color=cmap[base], linewidth=1.5, label=base)
        for base in specs.SCEN_ORDER
        if "+Internalization" not in base and (base in columns or f"{base}+Internalization" in columns)
    ]
    style_handles = [
        Line2D([], [], color="black", linewidth=1.5, linestyle="solid",
               label="w/o Internalization"),
        Line2D([], [], color="black", linewidth=1.5, linestyle="dashed",
               label="w Internalization"),
    ]
    return color_handles, style_handles


def _split_legends(fig, columns, cmap, y_first=-0.08, style_handles=None):
    """
    Draws the split legend as two separate boxes, stacked below the plot: the first with the
    scenario colors, anchored at y_first in figure coordinates, the second explaining the
    line styles, directly below the first one.

    Parameters:
    fig (Figure): The figure to add the legends to.
    columns (list): The plotted scenario names, which decide the scenario colors shown.
    cmap (dict): A dictionary mapping scenario names to their corresponding colors.
    y_first (float): Vertical figure coordinate the color legend hangs from. Default -0.08.
    style_handles (list): Black handles explaining the line styles. Default None: the handles of
        the internalization comparison.
    """
    color_handles, default_style_handles = _split_legend_handles(columns, cmap)
    style_handles = default_style_handles if style_handles is None else style_handles
    leg_color = fig.legend(handles=color_handles, loc="upper center", ncols=len(color_handles),
                           bbox_to_anchor=(0.5, y_first))
    fig.canvas.draw()
    height = leg_color.get_window_extent().height / (fig.get_size_inches()[1] * fig.dpi)
    fig.legend(handles=style_handles, loc="upper center", ncols=len(style_handles),
               bbox_to_anchor=(0.5, y_first - height - 0.015))


# the policy states a scenario family is run in, with the line style each of them is drawn in:
# the without-interventions twin, the run with interventions, the run with full internalization,
# which is the encoding the policy step plots of the main figures use as well
POLICY_STATE_STYLES = (("baseline", "solid"), ("w interventions", "dashed"),
                       ("full internalization", LOOSELY_DASHED))


def policy_state_linestyles(scenarios):
    """
    Line styles that encode the policy state of each scenario rather than the scenario itself.

    Parameters:
    scenarios (list): Scenario names to style.

    Returns:
    dict: A dictionary mapping scenario names to linestyles.
    """
    states = dict(POLICY_STATE_STYLES)

    return {
        scen: (states["full internalization"] if "+Internalization" in scen
               else states["baseline"] if scen.endswith("*")
               else states["w interventions"])
        for scen in scenarios
    }


def policy_state_style_handles(linestyles):
    """
    Black legend handles explaining which line style stands for which policy state, listing only
    the states the plotted scenarios are actually drawn in.
    """
    drawn = set(linestyles.values())

    return [Line2D([], [], color="black", linewidth=1.5, linestyle=style, label=label)
            for label, style in POLICY_STATE_STYLES if style in drawn]


def _sig2(x):
    """Formats a number with two significant digits, in plain decimal notation with sign."""
    if not np.isfinite(x):
        return f"{x:+.1f}"
    if x == 0:
        return "+0"
    precision = max(0, int(1 - np.floor(np.log10(abs(x)))))
    rounded = round(x, precision)
    if abs(rounded) >= 10 ** (np.floor(np.log10(abs(x))) + 1):
        precision = max(0, precision - 1)
        rounded = round(x, precision)
    return f"{rounded:+.{precision}f}"


def _delta_arrows(ax, sel, cmap, pairs, unit="", x_positions=None, arrowstyle="-|>",
                  placements=None, relative=True):
    """Thick arrows at the end year marking the change from the first to the second
    scenario of each pair, labeled with the absolute difference and, unless relative is False,
    with the relative one as well.
    x_positions places the arrows at the given x coordinates instead of the end year, where the
    label goes to the place placements names for the scenario family: "right" beside its own
    arrow, level with its middle, "above" and "below" centered on the arrow's far end, "below-left"
    below that end with the label's left end at the arrow. Without a place the label goes to the
    side the change points to. The arrows of one panel stand much closer together than their
    labels are wide; a label beside its arrow only stays clear of the neighbouring shafts because
    those arrows end at different values and their labels thus sit at different heights.

    Returns:
    list: The Text objects of the labels, so that the caller can measure the room they need.
    """
    x_end = sel.index.max()
    placements = placements or {}
    labels = []
    for i, (scenA, scenB) in enumerate(pairs):
        color = cmap[scenA.rstrip("*")]
        y_from = float(sel[scenA].loc[x_end])
        y_to = float(sel[scenB].loc[x_end])
        delta = y_to - y_from
        placement = placements.get(scenA.rstrip("*"), "auto")
        if placement not in LABEL_PLACES:
            raise ValueError(f"Unknown place for the label of {scenA}: {placement}")
        x = x_end if x_positions is None else x_positions[i]
        if arrowstyle == "-|":
            # thin shaft ending in a bar at a right angle to it, at the target value,
            # which stays legible even for tiny differences
            ax.plot([x, x], [y_from, y_to], color=color, linewidth=1.5, solid_capstyle="butt")
            ax.plot([x], [y_to], color=color, linestyle="none", marker="_",
                    markersize=8, markeredgewidth=1.5)
        else:
            ax.annotate("", xy=(x, y_to), xytext=(x, y_from),
                        arrowprops=dict(arrowstyle=arrowstyle, color=color, linewidth=3,
                                        mutation_scale=18, shrinkA=0, shrinkB=0))
        label = f"{_sig2(delta)}{unit}"
        if relative:
            rel = delta / abs(y_from) * 100 if y_from != 0 else np.nan
            label = f"{label}\n({_sig2(rel)}%)"
        # every label sits in a white box of its own, so that neither the lines nor the grid of the
        # panel it belongs to shows through the digits
        style = dict(fontsize=8, fontweight="bold", color=color, bbox=LABEL_BOX)
        if x_positions is None:
            labels.append(ax.annotate(label, xy=(x, (y_from + y_to) / 2), xytext=(8, 0),
                                      textcoords="offset points", ha="left", va="center", **style))
        elif placement == "right":
            # close beside its own arrow, the offset being just enough to clear the half of the
            # bar at its far end that reaches this way
            labels.append(ax.annotate(label, xy=(x, (y_from + y_to) / 2), xytext=(6, 0),
                                      textcoords="offset points", ha="left", va="center",
                                      annotation_clip=False, **style))
        elif placement == "below-left":
            # runs to the right from the arrow instead of being centered on it, which is how the
            # labels of arrows standing at very different heights stay clear of each other
            labels.append(ax.annotate(label, xy=(x, min(y_from, y_to)), xytext=(0, -3),
                                      textcoords="offset points", ha="left", va="top",
                                      annotation_clip=False, **style))
        elif placement == "below" or (placement == "auto" and delta <= 0):
            labels.append(ax.annotate(label, xy=(x, min(y_from, y_to)), xytext=(0, -3),
                                      textcoords="offset points", ha="center", va="top",
                                      annotation_clip=False, **style))
        else:
            labels.append(ax.annotate(label, xy=(x, max(y_from, y_to)), xytext=(0, 3),
                                      textcoords="offset points", ha="center", va="bottom",
                                      annotation_clip=False, **style))

    return labels


def label_extent(text, renderer):
    """
    The room a label takes on the canvas, the white box around it included: a Text measures only
    its digits, so the box drawn behind them has to be added by hand.

    Parameters:
    text (Text): The label to measure.
    renderer (RendererBase): The renderer the figure was last drawn with.

    Returns:
    Bbox: The extent of the label in display coordinates.
    """
    extent = text.get_window_extent(renderer)
    box = text.get_bbox_patch()

    return extent if box is None else Bbox.union([extent, box.get_window_extent(renderer)])


def _fit_label_room(fig, labels, tmin, room=2.0, tries=6):
    """
    Grows the axes of the panels until every label fits inside them: the shared x axis to the right
    and the y axis of each panel downwards. Both have to settle over a few passes, since a wider
    axis also moves the labels it holds to the left and shortens their span in its own units.

    Parameters:
    fig (Figure): The figure to adjust.
    labels (dict): The axes of a panel to the Text objects of its labels. The white box a label
        carries is measured along with its digits, since that is what the eye sees as the label.
    tmin (float): The left limit of the panels' shared x axis.
    room (float): Clearance kept around the labels, in points. Default 2.0.
    tries (int): How often to grow the limits at most. Default 6.
    """
    axes = list(labels)
    right = max(ax.get_xlim()[1] for ax in axes)
    room_px = room * fig.dpi / 72

    for _ in range(tries):
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        extra_years = 0.0
        for ax in axes:
            frame = ax.get_window_extent(renderer)
            bottom, top = ax.get_ylim()
            over_right = over_bottom = 0.0
            for text in labels[ax]:
                extent = label_extent(text, renderer)
                over_right = max(over_right, extent.x1 + room_px - frame.x1)
                over_bottom = max(over_bottom, frame.y0 + room_px - extent.y0)
            if over_bottom > 0:
                ax.set_ylim(bottom=bottom - over_bottom * (top - bottom) / frame.height)
            if over_right > 0:
                extra_years = max(extra_years, over_right * (right - tmin) / frame.width)
        if extra_years <= 0:
            break
        right += extra_years
        for ax in axes:
            ax.set_xlim(right=right)


def _historical_line(sel, ax):
    """
    Plots the historical period (up to HIST_END, inclusive) as a single black line, drawn
    through the mean over the scenarios, which share the same fixed model history. Returns
    True if a historical segment was drawn.
    """
    hist = sel.loc[sel.index <= specs.HIST_END]
    if hist.empty:
        return False
    ax.plot(hist.index, hist.mean(axis=1), color="black", linewidth=1.5)
    return True


def line_plot(data, variable, cmap, lbl=None, region="World", conv_factor=1.0, tmax=2060, add_zero_line=False, bands=None, delta_arrows=None, delta_unit=""):
    """
    Plots a single variable for different scenarios over time.

    Parameters:
    data (DataFrame): A DataFrame containing the scenario data with columns for Variable, Region, Year, and Scenario values.
    variable (str): The variable to plot.
    cmap (dict): A dictionary mapping variable names to their corresponding colors for plotting.
    lbl (str): The label for the y-axis. If None, the variable name will be used. Default is None.
    region (str): The region to plot. Default is "World".
    tmax (int): The maximum year to plot. Default is 2100.
    bands (list): Pairs of scenario names whose difference is shaded with the transparent
        color of the pair's first scenario. Default None: no shaded areas.
    delta_arrows (list): Pairs of scenario names; a thick arrow in the pair's color marks the
        change from the first to the second scenario in the final year, labeled with the
        absolute and relative difference. Default None: no arrows.
    delta_unit (str): Unit appended to the absolute difference in the arrow labels. Default "".
    """
    # Filter data for the specified year range
    data_filtered = data[data.index.get_level_values("Year") <= tmax]

    # select variable and region
    sel = data_filtered.loc[pd.IndexSlice[variable, region, :], :].copy() * conv_factor
    sel = sel.reset_index().drop(columns=["Variable", "Region"])
    sel = sel.set_index("Year")
    sel = sel[specs.order_scenarios(sel.columns)]

    # Plotting
    fig = plt.figure()
    ax = fig.add_subplot(111)
    linestyles = get_linestyles(sel.columns)
    if _historical_line(sel, ax):
        sel = sel.loc[sel.index >= specs.HIST_END]
    for scenA, scenB in bands or []:
        ax.fill_between(sel.index, sel[scenA], sel[scenB], color=cmap[scenA], alpha=0.2, lw=0)
    for scen in sel.columns:
        ax.plot(sel.index, sel[scen], label=scen, color=cmap[scen], linestyle=linestyles[scen])
    if delta_arrows:
        labels = _delta_arrows(ax, sel, cmap, delta_arrows, delta_unit)
        if labels:
            # the labels reach past the last year by far more than the arrows do, so the axis is
            # grown around them before the legends are anchored, which do not follow such a change
            _fit_label_room(fig, {ax: labels}, ax.get_xlim()[0])
    ylbl = lbl if lbl is not None else variable
    plt.ylabel(ylbl)
    plt.grid()
    if _split_legend_active(sel.columns):
        _split_legends(fig, sel.columns, cmap)
    else:
        plt.legend()
    if add_zero_line:
        ax.axhline(0, color="black", linewidth=0.8, zorder=2)

    return fig


def line_difference_plot(data, variable, refscen, cmap, lbl=None, region="World", conv_factor=1.0, tmax=2060, relative=False, add_zero_line=False):
    """
    Plots the difference in a single variable between scenarios and a reference scenario over time.

    Parameters:
    data (DataFrame): A DataFrame containing the scenario data with columns for Variable, Region, Year, and Scenario values.
    variable (str): The variable to plot.
    refscen (str): The reference scenario to compare against.
    cmap (dict): A dictionary mapping variable names to their corresponding colors for plotting.
    lbl (str): The label for the y-axis. If None, the variable name will be used. Default is None.
    region (str): The region to plot. Default is "World".
    tmax (int): The maximum year to plot. Default is 2100.
    relative (bool): Whether to plot relative differences. Default is False.
    """
    # Filter data for the specified year range
    data_filtered = data[data.index.get_level_values("Year") <= tmax]

    # select variable and region
    sel = data_filtered.loc[pd.IndexSlice[variable, region, :], :].copy() * conv_factor
    sel = sel.reset_index().set_index("Year")
    sel = sel.drop(columns=["Variable", "Region"])

    # calculate differences
    baseline = sel[refscen].copy()
    diff = sel.subtract(baseline, axis=0)
    diff = diff.drop(columns=[refscen])
    diff = diff[specs.order_scenarios(diff.columns)]

    if relative:
        diff = diff.divide(baseline, axis=0) * 100.0  # convert to percentage

    # Plotting
    fig = plt.figure()
    ax = fig.add_subplot(111)
    linestyles = get_linestyles(diff.columns)
    if _historical_line(diff, ax):
        diff = diff.loc[diff.index >= specs.HIST_END]
    for scen in diff.columns:
        ax.plot(diff.index, diff[scen], label=scen, color=cmap[scen], linestyle=linestyles[scen])
    ylbl = lbl if lbl is not None else variable
    plt.ylabel(ylbl)
    plt.grid()
    if _split_legend_active(diff.columns):
        _split_legends(fig, diff.columns, cmap)
    else:
        plt.legend()
    if add_zero_line:
        ax.axhline(0, color="black", linewidth=0.8, zorder=2)

    return fig


def normalized_line_smallmultiples(data, panels, cmap, refscen="NPi", base_year=2025, n_cols=2, region="World", tmax=2060, sharey=True, linestyles=None, historical=False, style_legend=False):
    """
    Plots a variable per panel as small multiples, with the absolute data of all scenarios scaled
    to the value of the reference scenario in the base year (index: reference scenario = 1 in the
    base year).

    Parameters:
    data (DataFrame): A DataFrame containing the scenario data with columns for Variable, Region, Year, and Scenario values.
    panels (dict): Mapping variable names to panel titles.
    cmap (dict): A dictionary mapping scenario names to their corresponding colors for plotting.
    refscen (str): The reference scenario whose base-year value is used for scaling. Default "NPi".
    base_year (int): The year to scale to. Default 2025.
    n_cols (int): The number of columns of subplots. Default 2.
    region (str): The region to plot. Default "World".
    tmax (int): The maximum year to plot. Default 2060.
    sharey (bool): Whether the subplots share the y axis. Default True.
    linestyles (dict): Line style per scenario, e.g. from policy_state_linestyles. Default None:
        utils.get_linestyles, which marks the without-interventions and internalization variants.
    historical (bool): Draw the shared model history up to specs.HIST_END once, as a single black
        line, and start the scenario lines at its end. Default False: every scenario is drawn over
        the whole period.
    style_legend (bool): Explain the line styles with black handles naming the policy state of
        each one, in a second legend box below the scenario colors. Default False.
    """
    data_filtered = data[data.index.get_level_values("Year") <= tmax]

    vars = list(panels.keys())
    data_filtered = data_filtered[specs.order_scenarios(data_filtered.columns)]
    scenarios = data_filtered.columns.tolist()
    if linestyles is None:
        linestyles = get_linestyles(scenarios)

    n_rows = int(np.ceil(len(vars) / n_cols))
    fig, axes = plt.subplots(n_rows, n_cols, figsize=(5 * n_cols, 3.5 * n_rows), sharex=True, sharey=sharey, squeeze=False)
    axes = axes.flatten()

    lines = {}
    for ax, var in zip(axes, vars):
        panel = data_filtered.loc[pd.IndexSlice[var, region, :], :].copy()
        panel = panel.reset_index().drop(columns=["Variable", "Region"]).set_index("Year")
        panel = panel.divide(panel.loc[base_year, refscen])
        if historical and _historical_line(panel, ax):
            panel = panel.loc[panel.index >= specs.HIST_END]
        for scen in panel.columns:
            line, = ax.plot(panel.index, panel[scen], label=scen, color=cmap[scen], linestyle=linestyles[scen])
            lines.setdefault(scen, line)
        ax.set_title(panels[var])
        ax.grid()
        ax.axhline(1.0, color="black", linewidth=0.8, zorder=2)

    for ax in axes[len(vars):]:
        ax.axis("off")

    if style_legend:
        _split_legends(fig, scenarios, cmap, y_first=0.0,
                       style_handles=policy_state_style_handles(linestyles))
    elif _split_legend_active(scenarios):
        _split_legends(fig, scenarios, cmap, y_first=0.0)
    else:
        fig.legend(handles=[lines[scen] for scen in scenarios], loc="upper center",
                   ncols=len(scenarios), bbox_to_anchor=(0.5, 0.0))
    fig.supylabel(f"Index ({refscen} {base_year} = 1)")

    return fig


def percapita_series(ctx, variables):
    """
    Saves the absolute plot and the relative difference to NPi of every per-capita variable.

    Parameters:
    ctx (PlotContext): The plotting context, providing the data and the output directory.
    variables (list): The per-capita variables to plot.
    """
    for var in variables:
        stem = var.replace("|", "_")
        fig = line_difference_plot(ctx.scenarios, var, "NPi", specs.SCEN_CMAP, lbl=var + " [%]", relative=True)
        ctx.save(fig, f"{stem}_difference_{ctx.version}.png")
        fig = line_plot(ctx.scenarios, var, specs.SCEN_CMAP, lbl=var)
        ctx.save(fig, f"{stem}_{ctx.version}.png")


def combined_policy_lines(panels, cmap, tmin=2005, tmax=2060, n_cols=2, xticks=None,
                          show_delta_arrows=True):
    """
    Line panels in a grid showing the interventions and internalization steps, one color per
    scenario family and one line style per policy state: solid is the baseline run (for the
    emissions, which the interventions do not change, the run with interventions), dashed the
    run with interventions, loosely dashed the run with full internalization. A panel of kind
    "emissions" additionally draws the transparent band between the interventions and the
    internalization lines and a black line at zero. Panels of kind "policy steps" also
    shade the interventions step, between baseline and interventions, very lightly, and the y
    axis ends at zero at the bottom. In every panel, bar-ended arrows placed to the right of
    the end year, one per scenario family, mark the change from the solid line to the
    dash-dotted full-internalization line with a label giving the absolute difference to two
    significant digits, in the place the panel asks for per scenario family, unless the plot asks
    for none of them: beside the arrows for the family whose label would otherwise cover the
    neighbouring ones, above and below for the others, or below every arrow for a panel whose
    arrows stand at very different values. Those labels then decide how much room the panels keep
    around them, growing the shared x axis to the right and a panel's y axis down until no label
    reaches over a frame (see _fit_label_room).

    Parameters:
    panels (list): One dict per panel with the keys
        data (DataFrame): Wide data indexed by Variable, Region, Year with scenario columns.
        variable (str): The variable to plot.
        title (str): The panel title.
        ylabel (str): The y-axis label, the unit only.
        kind (str): Either "emissions" or "policy steps".
        conv_factor (float): Unit conversion. Default 1.0.
        delta_unit (str): Unit for the arrow labels. Default "".
        delta_labels (dict): Scenario family -> place of that family's arrow label, one of
            "right", "above", "below" and "below-left". Default None: above or below the arrow,
            whichever way the change points.
    cmap (dict): A dictionary mapping scenario names to their corresponding colors.
    tmin (int): The first year to plot. Default 2005.
    tmax (int): The maximum year to plot. Default 2060.
    n_cols (int): The number of panel columns. Default 2.
    xticks (list): Years to mark on the shared x axis. Default None: every decade.
    show_delta_arrows (bool): Whether to draw the difference arrows described above, which also
        decide whether the panels keep the room to the right of tmax that they need. Default True.
    """
    n_rows = int(np.ceil(len(panels) / n_cols))
    fig, axes = plt.subplots(n_rows, n_cols, figsize=(5.5 * n_cols, 3.4 * n_rows), sharex=True, squeeze=False)
    axes = axes.flatten()
    arrow_labels = {}

    for ax, panel in zip(axes, panels):
        data = panel["data"]
        years = data.index.get_level_values("Year")
        data = data[(years >= tmin) & (years <= tmax)]
        sel = data.loc[pd.IndexSlice[panel["variable"], "World", :], :].copy() * panel.get("conv_factor", 1.0)
        sel = sel.reset_index().drop(columns=["Variable", "Region"]).set_index("Year")
        bases = [b for b in specs.SCEN_ORDER if "+Internalization" not in b and b in sel.columns]

        if _historical_line(sel[[*bases, *(f"{b}+Internalization" for b in bases)]], ax):
            sel = sel.loc[sel.index >= specs.HIST_END]

        if panel["kind"] == "emissions":
            # below the label boxes of the difference arrows, which share a text's zorder: the line
            # makes way for a label it runs into rather than striking it through
            ax.axhline(0, color="black", linewidth=0.8, zorder=2)
            # emissions are unaffected by the interventions, so the w-interventions line is solid
            pairs = specs.internalization_pairs(sel.columns)
            for scenA, scenB in pairs:
                ax.fill_between(sel.index, sel[scenA], sel[scenB], color=cmap[scenA], alpha=0.25, lw=0)
            for base in bases:
                ax.plot(sel.index, sel[base], color=cmap[base], linestyle="solid")
                ax.plot(sel.index, sel[f"{base}+Internalization"], color=cmap[base], linestyle=LOOSELY_DASHED)
        else:
            pairs = [(f"{base}*", f"{base}+Internalization") for base in bases
                     if f"{base}*" in sel.columns and f"{base}+Internalization" in sel.columns]
            for base in bases:
                baseline, internalized = f"{base}*", f"{base}+Internalization"
                if baseline in sel.columns:
                    ax.fill_between(sel.index, sel[baseline], sel[base], color=cmap[base], alpha=0.12, lw=0)
                    ax.plot(sel.index, sel[baseline], color=cmap[base], linestyle="solid")
                ax.plot(sel.index, sel[base], color=cmap[base], linestyle="dashed")
                if internalized in sel.columns:
                    ax.fill_between(sel.index, sel[base], sel[internalized], color=cmap[base], alpha=0.25, lw=0)
                    ax.plot(sel.index, sel[internalized], color=cmap[base], linestyle=LOOSELY_DASHED)
            ax.set_ylim(bottom=0)

        if show_delta_arrows:
            arrow_labels[ax] = _delta_arrows(
                ax, sel, cmap, pairs, panel.get("delta_unit", ""),
                x_positions=[tmax + 2 + 3 * k for k in range(len(pairs))],
                arrowstyle="-|", placements=panel.get("delta_labels"), relative=False)
        # only the arrows need the room to the right of the last year
        ax.set_xlim(left=tmin, right=tmax + (12 if show_delta_arrows else 0))
        ax.set_title(panel["title"])
        ax.set_ylabel(panel["ylabel"])

    if arrow_labels:
        _fit_label_room(fig, arrow_labels, tmin)

    if xticks is None:
        xticks = [y for y in range(tmin, tmax + 1) if y % 10 == 0]
    for ax in axes[-n_cols:]:
        ax.set_xticks(xticks)

    color_handles = [
        Line2D([], [], color=cmap[base], linewidth=1.5, label=base)
        for base in specs.SCEN_ORDER if "+Internalization" not in base
    ]
    style_handles = [
        Line2D([], [], color="black", linewidth=1.5, linestyle="solid", label="baseline"),
        Line2D([], [], color="black", linewidth=1.5, linestyle="dashed", label="w interventions"),
        Line2D([], [], color="black", linewidth=1.5, linestyle=LOOSELY_DASHED, label="full internalization"),
    ]
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    fig_height_px = fig.get_size_inches()[1] * fig.dpi
    y_first = min(ax.get_tightbbox(renderer).y0 for ax in axes[-n_cols:]) / fig_height_px - 0.005
    leg_color = fig.legend(handles=color_handles, loc="upper center", ncols=len(color_handles),
                           bbox_to_anchor=(0.5, y_first))
    fig.canvas.draw()
    height = leg_color.get_window_extent().height / fig_height_px
    fig.legend(handles=style_handles, loc="upper center", ncols=len(style_handles),
               bbox_to_anchor=(0.5, y_first - height - 0.005))

    return fig


def indexed_smallmultiples(ctx, panels, title, filename):
    """
    Saves one figure of indexed small multiples of the given panels.

    Parameters:
    ctx (PlotContext): The plotting context, providing the data and the output directory.
    panels (dict): Mapping variable names to panel titles.
    title (str): The figure title.
    filename (str): Name of the file to save the figure as.
    """
    fig = normalized_line_smallmultiples(ctx.scenarios, panels, specs.SCEN_CMAP)
    fig.suptitle(title)
    ctx.save(fig, filename)
