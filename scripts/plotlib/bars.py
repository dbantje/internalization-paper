"""
Grouped bar plots of several variables, their differences to reference scenarios, the
sector-wise difference small multiples, the scenario-by-sector final energy grids, the grid of
external-cost ramp variants, the grid of relative changes through internalization, and the grid
of cumulative differences to a reference scenario.
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch, Rectangle

import plot_specs as specs
from plotlib.cli import fit_top
from plotlib.var_colors import variable_cmap, variable_legend_handles
from utils import fainten, get_colormap_and_labels, two_dimensions_bar_chart

# room kept below the panels for a legend hung under a row of panels that carries no x tick labels
# of its own, which the other grids get from the labels drawn under their last panel
BAR_CLEARANCE = 0.15

# clearance kept between the numbers written under the bars of the cumulative change grid and the
# names of the bars hung under them, in points
NAME_GAP = 4.0


def barplots(data, variable_dict, scenarios, region="World", years=[2030, 2040, 2050, 2060]):
    """
    Plots the bar plots for different variables at the final year for different scenarios.

    Parameters:
    data (DataFrame): A DataFrame containing the scenario data with columns for Variable, Region, Year, and Scenario values.
    variable_dict (list, dict): A dictionary mapping variable names to their corresponding labels for plotting.
    scenarios (list): The scenarios to plot.
    region (str): The region to plot. Default is "World".
    years (list): The years to plot. Default is [2030, 2040, 2050, 2060].
    """
    variable_dict, vars, cmap, labels_dict = variable_cmap(variable_dict)

    # select data
    sel = data.loc[pd.IndexSlice[vars, region, :], :].copy()
    sel = sel.melt(ignore_index=False).reset_index().pivot(index=["Scenario", "Year"], columns="Variable", values="value")
    sel = sel.loc[pd.IndexSlice[scenarios, years], :].reset_index()

    # grouped barplots
    pdata = sel.reset_index().set_index(["Scenario", "Year"])
    fig = plt.figure(figsize=(12, 6))
    ax = fig.add_subplot(111)
    two_dimensions_bar_chart(
        ax,
        pdata,
        years,
        scenarios,
        cmap,
        ticklabelsB=scenarios,
        grouppad=1.0,
    )
    ax.tick_params(axis="x", rotation=90)

    handles = variable_legend_handles(vars, cmap, labels_dict)
    fig.legend(handles=handles, loc="upper center", ncols=3, bbox_to_anchor=(0.5, -0.1))

    return fig


def difference_barplots(data, variable_dict=None, refscen=None, scenarios=None, stacks=None,
                        region="World", years=[2030, 2040, 2050, 2060], inset_scen=None):
    """
    Plots the difference bar plots for different variables at the final year compared to a reference scenario.

    Parameters:
    data (DataFrame): A DataFrame containing the scenario data with columns for Variable, Region, Year, and Scenario values.
    variable_dict (list, dict): A dictionary mapping variable names to their corresponding labels for plotting, one bar per variable. Used when stacks is None.
    refscen (str): The reference scenario to compare against.
    scenarios (list): The scenarios to plot.
    stacks (dict): Mapping bar names to the lists of variables summed into them, e.g. the energy carriers summed over the industry subsectors. Used instead of variable_dict. Default None.
    region (str): The region to plot. Default "World".
    years (list): The years to plot. Default [2030, 2040, 2050, 2060].
    inset_scen (str): Scenario whose difference to refscen is additionally shown as a detailed inset, drawn above the bar chunk of that scenario and above all regular bars. Default None.
    """
    inset_h, inset_gap = 0.30, 0.05

    if stacks is None:
        variable_dict, vars, cmap, labels_dict = variable_cmap(variable_dict)
        segments = vars
        colmap = {v: v for v in vars}
    else:
        segments = list(stacks)
        vars = [v for name in segments for v in stacks[name]]
        colors, labels = get_colormap_and_labels(segments)
        cmap = dict(zip(segments, colors))
        labels_dict = dict(zip(segments, labels))
        colmap = {v: name for name in segments for v in stacks[name]}

    # calculate differences
    sel = data.loc[pd.IndexSlice[vars, region, :], :].copy()
    pivot = sel.melt(ignore_index=False).reset_index().pivot(
            index=["Scenario", "Year"], columns="Variable", values="value"
        )
    pivot.columns = [colmap[v] for v in pivot.columns]
    if stacks is not None:
        # variables of several subsectors share a carrier, which sums into one bar
        pivot = pivot.T.groupby(level=0).sum().T.reindex(columns=segments)
    baseline = pivot.loc[refscen, :].copy()
    sel_diff = pivot - baseline
    sel_diff = sel_diff.loc[pd.IndexSlice[scenarios, years], :].reset_index()

    # grouped barplots, in a taller figure when the inset needs space above the bars without
    # overlapping them, so that the regular bars keep their scale
    fig = plt.figure(figsize=(12, 6.0 / (1 - inset_h - 2 * inset_gap) if inset_scen else 6.0))
    ax = fig.add_subplot(111)
    pdata = sel_diff.reset_index().set_index(["Scenario", "Year"])
    two_dimensions_bar_chart(
        ax,
        pdata,
        years,
        scenarios,
        cmap,
        ticklabelsB=scenarios,
        grouppad=1.0,
    )
    ax.tick_params(axis="x", rotation=90)

    ax.axhline(0, color="black", linewidth=0.8, zorder=2)

    if inset_scen is not None:
        # raise the top of the y-axis to make room for the inset above the tallest bar and
        # center the inset over the x-range that the scenario's bars occupy
        idata = (pivot.loc[inset_scen, :] - pivot.loc[refscen, :]).loc[list(years), :].fillna(0)
        idata.index = pd.MultiIndex.from_product([[""], idata.index])
        lo, hi = ax.get_ylim()
        ax.set_ylim(lo, lo + (hi - lo) / (1 - inset_h - 2 * inset_gap))
        span = len(list(years)) + 1.0
        start = scenarios.index(inset_scen) * span
        xmin, xmax = ax.get_xlim()
        fx0 = (start - 0.6 - xmin) / (xmax - xmin)
        fx1 = (start + len(list(years)) - 1 + 0.6 - xmin) / (xmax - xmin)
        ax_inset = ax.inset_axes([fx0, 1 - inset_h - inset_gap, fx1 - fx0, inset_h])
        two_dimensions_bar_chart(ax_inset, idata, list(years), [""], cmap)
        ax_inset.axhline(0, color="black", linewidth=0.8, zorder=2)
        ax_inset.tick_params(axis="both", labelsize=6)
        ax_inset.set_title(f"{inset_scen} minus {refscen}", fontsize=7, pad=3)

    handles = variable_legend_handles(segments, cmap, labels_dict)
    fig.legend(handles=handles, loc="upper center", ncols=3, bbox_to_anchor=(0.5, -0.1))

    return fig


def difference_barplot_series(ctx, variable_dict=None, ylabel=None, title=None, filename_prefix=None,
                              stacks=None, data=None):
    """
    Saves one difference bar plot per reference scenario, as used by most of the energy
    carrier and technology plots.

    Parameters:
    ctx (PlotContext): The plotting context, providing the data and the output directory.
    variable_dict (dict): Mapping variable names to their legend labels, one bar per variable. Used when stacks is None.
    ylabel (str): The shared y-axis label.
    title (str): The shared figure title.
    filename_prefix (str): The plots are saved as <prefix>_relative_to_<refscen>_<version>.png.
    stacks (dict): Mapping bar names to their variables, summed into one bar each, plotted instead of one bar per variable. Default None.
    data (DataFrame): The scenario data to plot. Default None: the context's scenario data.
    """
    data = ctx.scenarios if data is None else data

    for refscen in specs.REF_SCENARIOS:
        scenarios = [s for s in ctx.barplot_scenarios if s != refscen]
        print(f"Generating {filename_prefix} difference barplots relative to {refscen}...")
        fig = difference_barplots(data, variable_dict=variable_dict, refscen=refscen,
                                  scenarios=scenarios, stacks=stacks)
        fig.supylabel(ylabel)
        fig.suptitle(title)
        ctx.save(fig, f"{filename_prefix}_relative_to_{refscen}_{ctx.version}.png")


def internalization_difference_barplots(data, variable_dict=None, stacks=None, region="World",
                                        years=[2030, 2040, 2050, 2060]):
    """
    Plots the grouped bar plots of the change introduced through internalization: one group of
    bars per climate action scenario (NPi, 2°C, 1.5°C), showing the internalized run, which has
    the interventions active just like its base scenario, minus that base scenario.

    Parameters:
    data (DataFrame): A DataFrame containing the scenario data with columns for Variable, Region, Year, and Scenario values.
    variable_dict (list, dict): A dictionary mapping variable names to their corresponding labels for plotting, one bar per variable. Used when stacks is None.
    stacks (dict): Mapping bar names to the lists of variables summed into them, e.g. the energy carriers summed over the industry subsectors. Used instead of variable_dict. Default None.
    region (str): The region to plot. Default "World".
    years (list): The years to plot. Default [2030, 2040, 2050, 2060].
    """
    if stacks is None:
        variable_dict, vars, cmap, labels_dict = variable_cmap(variable_dict)
        segments = vars
        colmap = {v: v for v in vars}
    else:
        segments = list(stacks)
        vars = [v for name in segments for v in stacks[name]]
        colors, labels = get_colormap_and_labels(segments)
        cmap = dict(zip(segments, colors))
        labels_dict = dict(zip(segments, labels))
        colmap = {v: name for name in segments for v in stacks[name]}

    # calculate differences
    sel = data.loc[pd.IndexSlice[vars, region, :], :].copy()
    pivot = sel.melt(ignore_index=False).reset_index().pivot(
            index=["Scenario", "Year"], columns="Variable", values="value"
        )
    pivot.columns = [colmap[v] for v in pivot.columns]
    if stacks is not None:
        # variables of several subsectors share a carrier, which sums into one bar
        pivot = pivot.T.groupby(level=0).sum().T.reindex(columns=segments)
    scenarios = pivot.index.get_level_values("Scenario").unique()
    pairs = specs.internalization_pairs(scenarios)
    diffs = []
    for base, internalized in pairs:
        d = (pivot.loc[internalized, :] - pivot.loc[base, :]).loc[list(years), :]
        d.index = pd.MultiIndex.from_product([[base], years], names=["Scenario", "Year"])
        diffs.append(d)
    pdata = pd.concat(diffs)
    groups = [base for base, _ in pairs]

    # grouped barplots
    fig = plt.figure(figsize=(12, 6))
    ax = fig.add_subplot(111)
    two_dimensions_bar_chart(
        ax,
        pdata,
        years,
        groups,
        cmap,
        ticklabelsB=groups,
        grouppad=1.0,
    )
    ax.tick_params(axis="x", rotation=90)

    ax.axhline(0, color="black", linewidth=0.8, zorder=2)

    handles = variable_legend_handles(segments, cmap, labels_dict)
    fig.legend(handles=handles, loc="upper center", ncols=3, bbox_to_anchor=(0.5, -0.1))

    return fig


def internalization_difference_barplot_series(ctx, variable_dict=None, ylabel=None, title=None,
                                              filename_prefix=None, stacks=None, data=None):
    """
    Saves the single internalization difference bar plot, with the changes under NPi, 2°C and
    1.5°C as the three scenario groups.

    Parameters:
    ctx (PlotContext): The plotting context, providing the data and the output directory.
    variable_dict (dict): Mapping variable names to their legend labels, one bar per variable. Used when stacks is None.
    ylabel (str): The shared y-axis label.
    title (str): The figure title.
    filename_prefix (str): The plot is saved as <prefix>_<version>.png.
    stacks (dict): Mapping bar names to their variables, summed into one bar each, plotted instead of one bar per variable. Default None.
    data (DataFrame): The scenario data to plot. Default None: the context's scenario data.
    """
    data = ctx.scenarios if data is None else data

    print(f"Generating {filename_prefix} internalization difference barplots...")
    fig = internalization_difference_barplots(data, variable_dict=variable_dict, stacks=stacks)
    fig.supylabel(ylabel)
    fig.suptitle(title)
    ctx.save(fig, f"{filename_prefix}_{ctx.version}.png")


def internalization_reduction_grid(data, groups, region="World", n_cols=4):
    """
    Plots the relative change every variable undergoes through internalization as a grid of
    grouped bar plots, one panel per variable. Each bar is the mean of the relative differences
    between the internalized run and its base scenario over the model years of one of the
    spans of specs.REDUCTION_SPANS, the bars within a group carry the colors of the climate
    action scenarios and the groups are the spans, and the panels of one block of variables
    share a background color.

    Parameters:
    data (DataFrame): A DataFrame containing the scenario data with columns for Variable, Region, Year, and Scenario values.
    groups (dict): Mapping block names to a "color" for the panel backgrounds and "vars" mapping variable names to panel titles, in panel order.
    region (str): The region to plot. Default "World".
    n_cols (int): Number of panel columns. Default 4.
    """
    pairs = specs.internalization_pairs(data.columns)
    ambitions = [base for base, _ in pairs]
    spans = list(specs.REDUCTION_SPANS)
    cmap = {amb: specs.SCEN_CMAP[amb] for amb in ambitions}

    panels = [(group["color"], label, var)
              for group in groups.values() for var, label in group["vars"].items()]
    vars = [var for _, _, var in panels]

    sel = data.loc[pd.IndexSlice[vars, region, :], :]
    pivot = sel.melt(ignore_index=False).reset_index().pivot(
            index=["Scenario", "Year"], columns="Variable", values="value"
        )

    n_rows = int(np.ceil(len(panels) / n_cols))
    fig, axes = plt.subplots(n_rows, n_cols, figsize=(3.4 * n_cols, 2.7 * n_rows),
                             sharey=True, squeeze=False)
    axes = axes.flatten()

    for i, (ax, (color, title, var)) in enumerate(zip(axes, panels)):
        series = pivot[var]
        rel = pd.DataFrame({base: (series[internalized] - series[base]) / series[base] * 100.0
                            for base, internalized in pairs})
        means = pd.DataFrame({span: rel.loc[list(years)].mean()
                              for span, years in specs.REDUCTION_SPANS.items()}).T
        idx = pd.MultiIndex.from_product([spans, ambitions])
        pdata = pd.DataFrame(index=idx)
        for amb in ambitions:
            # every bar holds its value only in the column that gives it its color, the rest
            # of the row stays empty and stacks as zero
            pdata[amb] = [means.loc[span, amb] if a == amb else np.nan for span, a in idx]

        last_row = i // n_cols == n_rows - 1
        two_dimensions_bar_chart(ax, pdata, ambitions, spans, cmap,
                                 ticklabelsB=spans if last_row else None, grouppad=1.0,
                                 b_label_offset=-0.28)
        ax.tick_params(axis="x", labelsize=6)
        if not last_row:
            ax.tick_params(axis="x", labelbottom=False)
        ax.set_facecolor(color)
        ax.axhline(0, color="black", linewidth=0.8, zorder=2)
        ax.set_title(title, fontsize=9)

    for ax in axes[len(panels):]:
        ax.axis("off")

    handles = [Patch(color=cmap[amb], label=amb) for amb in ambitions]
    fig.legend(handles=handles, loc="upper center", ncols=len(ambitions),
               bbox_to_anchor=(0.5, 0.0))

    return fig


def internalization_reduction_grid_plot(ctx, ylabel=None, title=None,
                                        filename_prefix="internalization_reduction_grid"):
    """
    Saves the grid of relative changes through internalization.

    Parameters:
    ctx (PlotContext): The plotting context, providing the data and the output directory.
    ylabel (str): The shared y-axis label.
    title (str): The figure title.
    filename_prefix (str): The plot is saved as <prefix>_<version>.png.
    """
    print(f"Generating {filename_prefix} internalization reduction grid...")
    fig = internalization_reduction_grid(ctx.scenarios, specs.INTERNALIZATION_REDUCTION_GROUPS)
    fig.supylabel(ylabel)
    fig.suptitle(title)
    ctx.save(fig, f"{filename_prefix}_{ctx.version}.png")


def cumulative_change_grid(data, groups, refscen="NPi", bars=None, bar_groups=None,
                           years=None, hatch=None, region="World", n_cols=4, legend_ncols=None,
                           deltas_below=False, label_panel=None):
    """
    Plots the cumulative difference of every variable to a reference scenario as a grid of
    grouped bar plots, one panel per variable, without a time dimension: the variable is first
    integrated over the given years with the trapezoidal rule, and the one bar of a scenario
    then shows how its sum deviates from the reference scenario's sum, in percent. The
    internalization variants are drawn in a fainter version of their sequence's color and
    hatched, the way the line plots draw them dashed, so that both share a color with their
    base scenario. The change through internalization within the sequence - the cumulative sum
    of the variant relative to that of its base scenario, the difference of the group's two
    bars rather than one bar of its own - is written as a plain number over its hatched bar,
    on the free side of the zero line.

    Parameters:
    data (DataFrame): A DataFrame containing the scenario data with columns for Variable, Region, Year, and Scenario values.
    groups (dict): Mapping block names to a "color" for the panel backgrounds and "vars" mapping variable names to panel titles, in panel order, as in internalization_reduction_grid.
    refscen (str): Scenario whose cumulative value every bar is divided by. Default "NPi".
    bars (list): The scenario columns plotted as bars. Default specs.CUMSUM_BARS.
    bar_groups (dict): Mapping group labels to the bars drawn next to each other under them; the group whose internalization variant the reported change belongs to must name its base scenario. Default specs.CUMSUM_BAR_GROUPS.
    years (tuple): The model years integrated over. Default specs.CUMSUM_YEARS.
    hatch (str): Hatch pattern of the internalization variants' bars. Default specs.CUMSUM_HATCH.
    region (str): The region to plot. Default "World".
    n_cols (int): Number of panel columns. Default 4.
    legend_ncols (int): Number of columns of the legend. Default None: one column per bar, which
    the narrow grids of a single block cannot fit under their panels.
    deltas_below (bool): Whether the change through internalization is written under its bar and
    the zero line becomes the top of every panel. Default False: on the free side of the zero line,
    which a grid whose bars rise above that line needs.
    label_panel (str): Title of the panel that carries the vertical names of the bars. Default
    None: the first panel, whose bars are the shortest in the whole grid.
    """
    bars = specs.CUMSUM_BARS if bars is None else list(bars)
    bar_groups = specs.CUMSUM_BAR_GROUPS if bar_groups is None else bar_groups
    years = specs.CUMSUM_YEARS if years is None else tuple(years)
    hatch = specs.CUMSUM_HATCH if hatch is None else hatch

    cmap, bar_kwargs = {}, {}
    for bar in bars:
        base = bar.removesuffix("+Internalization")
        color = specs.SCEN_CMAP[base]
        if bar == base:
            cmap[bar] = color
        else:
            cmap[bar] = fainten(color)
            bar_kwargs[bar] = {"hatch": hatch, "edgecolor": color}

    panels = [(group["color"], label, var)
              for group in groups.values() for var, label in group["vars"].items()]
    vars = [var for _, _, var in panels]

    # one cumulative value per variable and scenario: the trapezoidal sum over the model years
    sel = data.loc[pd.IndexSlice[vars, region, list(years)], [*bars, refscen]]
    grid = sel.melt(ignore_index=False).reset_index().pivot(
            index="Variable", columns=["Scenario", "Year"], values="value"
        )
    cum = pd.DataFrame({scen: np.trapz(grid[scen].to_numpy(), x=years, axis=1)
                        for scen in [*bars, refscen]}, index=grid.index)
    rel = (cum.divide(cum[refscen], axis=0) - 1.0) * 100.0
    delta = pd.DataFrame({group: cum[variant] / cum[group] * 100.0 - 100.0
                          for group, variant in
                          ((g, next(b for b in group_bars if b.endswith("+Internalization")))
                           for g, group_bars in bar_groups.items())})

    # one slot per bar, an empty slot between the groups, since the bars of a group differ from
    # each other only through the sequence they build on while the groups are the sequences
    slots, pos = {}, 0.0
    for group, group_bars in bar_groups.items():
        for j, bar in enumerate(group_bars):
            slots[bar] = pos + j
        pos += len(group_bars) + 1.0
    slot_list = sorted(slots.items(), key=lambda item: item[1])

    n_rows = int(np.ceil(len(panels) / n_cols))
    fig, axes = plt.subplots(n_rows, n_cols, figsize=(3.4 * n_cols, 2.7 * n_rows),
                             sharey=True, squeeze=False)
    axes = axes.flatten()
    renderer = fig.canvas.get_renderer()

    for i, (ax, (color, title, var)) in enumerate(zip(axes, panels)):
        for bar, x in slot_list:
            ax.bar(x, rel.loc[var, bar], width=0.8, color=cmap[bar], **bar_kwargs.get(bar, {}))

        ax.set_xlim(-0.7, pos - 1.0 + 0.7)
        ax.tick_params(axis="x", which="both", bottom=False, labelbottom=False)
        ax.set_facecolor(color)
        ax.axhline(0, color="black", linewidth=0.8, zorder=2)
        ax.set_title(title, fontsize=9)

        # the change through internalization within every sequence, as a plain number in the
        # sequence's color, centered on the hatched bar: either on the free side of the zero line,
        # so that it never sits inside the bar, or, for a grid read from that line downwards,
        # under the bar it belongs to
        for group, group_bars in bar_groups.items():
            variant = next(bar for bar in group_bars if bar.endswith("+Internalization"))
            value = rel.loc[var, variant]
            xy, dy, va = ((slots[variant], min(value, 0)), -3, "top") if deltas_below else \
                ((slots[variant], 0), (4 if value < 0 else -4),
                 "bottom" if value < 0 else "top")
            ax.annotate(f"{delta.loc[var, group]:+.1f}", xy=xy, xytext=(0, dy),
                        textcoords="offset points", ha="center", va=va,
                        fontsize=8, color=specs.SCEN_CMAP[group])

    # the panel that names the bars, which is the first one unless the grid says otherwise: the
    # shared axis leaves the space under its bars free for the vertical names, so a grid asks for
    # the panel whose bars stop high enough to leave room for what hangs under them
    index = 0 if label_panel is None else next(
        (i for i, (_, panel_title, _) in enumerate(panels) if panel_title == label_panel), -1)
    if index < 0:
        raise ValueError(f"No panel titled {label_panel!r} in the grid of "
                         f"{', '.join(f'{t!r}' for _, t, _ in panels)}.")
    label_ax, label_var = axes[index], panels[index][2]
    span = rel.max(axis=1).max() - rel.min(axis=1).min()

    if deltas_below:
        # the whole grid is read from the zero line down, so that line is the top of every panel -
        # unless a bar rises above it, which stays visible - and its bottom is grown until the
        # numbers under the bars and the names under those numbers all sit inside, the way
        # _fit_label_room does for the labels of the line plots: the room is measured in points
        # while the limit it needs is in data units
        lo, hi = rel.values.min(), rel.values.max()
        top = 0.0 if hi <= 0.01 * span else hi + 0.04 * span
        for ax in axes:
            ax.set_ylim(lo - 0.05 * span, top)

    def name_bars(under):
        """The vertical names of the bars, hung below the level `under` of the panel that carries
        them, which the numbers below the bars occupy once the grid writes them there."""
        for text in name_texts:
            text.remove()
        return [label_ax.annotate(bar.replace("+Internalization", "+I"), xy=(x, under),
                                  xytext=(0, -3), textcoords="offset points", rotation=90,
                                  ha="center", va="top", fontsize=8) for bar, x in slot_list]

    name_texts = []
    for _ in range(6 if deltas_below else 1):
        if deltas_below:
            # the level the names hang from, below the lowest number of their panel, measured on
            # the axis as it stands in this pass
            fig.canvas.draw()
            renderer = fig.canvas.get_renderer()
            lowest = min(text.get_window_extent(renderer).y0 for text in label_ax.texts
                         if text.get_text() and text not in name_texts)
            under = label_ax.transData.inverted().transform(
                (0, lowest - NAME_GAP * fig.dpi / 72))[1]
        else:
            under = rel.loc[label_var].min() - 0.04 * span
        name_texts = name_bars(under)
        if not deltas_below:
            break

        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        height = label_ax.get_window_extent(renderer).height
        # how far the lowest thing any panel writes reaches past the bottom of ITS OWN frame
        over = max(ax.get_window_extent(renderer).y0 - text.get_window_extent(renderer).y0
                   for ax in axes[:len(panels)] for text in ax.texts if text.get_text())
        if over <= -2 * fig.dpi / 72:  # everything sits at least two points above the frame
            break
        bottom, limit = axes[0].get_ylim()
        for ax in axes:
            ax.set_ylim(bottom - over * (limit - bottom) / height, limit)

    for ax in axes[len(panels):]:
        ax.axis("off")

    handles = [Patch(facecolor=cmap[bar], hatch=bar_kwargs.get(bar, {}).get("hatch"),
                     edgecolor=bar_kwargs.get(bar, {}).get("edgecolor", cmap[bar]), label=bar)
               for bar in bars]
    # hang the legend right below the lowest row of panels instead of the bottom of the figure
    # where the default margins leave a gap, with a clearance of its own since the panels of this
    # grid hide their x tick labels and would otherwise sit right on top of it
    bottom = axes[(n_rows - 1) * n_cols:]
    label_bottom = min(ax.get_window_extent(renderer).y0 for ax in bottom)
    positions = [ax.get_position() for ax in bottom]
    x_center = (min(p.x0 for p in positions) + max(p.x1 for p in positions)) / 2
    y_top = fig.transFigure.inverted().transform((0, label_bottom - BAR_CLEARANCE * fig.dpi))[1]
    fig.legend(handles=handles, loc="upper center", ncols=len(bars) if legend_ncols is None
               else legend_ncols, bbox_to_anchor=(x_center, y_top))

    return fig


def cumulative_change_grid_plot(ctx, groups=None, ylabel=None, title=None,
                                filename_prefix="cumulative_change_vs_NPi", n_cols=4,
                                legend_ncols=None, deltas_below=False, label_panel=None,
                                title_fontsize=None, align_left=False):
    """
    Saves the grid of cumulative differences to the reference scenario.

    Parameters:
    ctx (PlotContext): The plotting context, providing the data and the output directory.
    groups (dict): The blocks of panels. Default specs.INTERNALIZATION_REDUCTION_GROUPS.
    ylabel (str): The shared y-axis label.
    title (str): The figure title.
    filename_prefix (str): The plot is saved as <prefix>_<version>.png.
    n_cols (int): Number of panel columns. Default 4, the width of the whole grid.
    legend_ncols (int): Columns of the legend, which must not reach past the panels. Default None:
    one per bar, which only the whole grid is wide enough for.
    deltas_below (bool): Whether the numbers of the change through internalization stand under
    their bars and the zero line is the top of every panel. Default False, see
    cumulative_change_grid.
    label_panel (str): Title of the panel that carries the names of the bars. Default None: the
    first panel.
    title_fontsize (float): Font size of the title. Default None: the figure default, which the
    narrower grids of one block need to shrink to keep the title inside the panels.
    align_left (bool): Whether to start the contents at the pad of the crop, so that the legend is
    drawn where it was hung (see plotlib.cli.fit_left). Default False.
    """
    groups = specs.INTERNALIZATION_REDUCTION_GROUPS if groups is None else groups

    print(f"Generating {filename_prefix} cumulative change grid...")
    fig = cumulative_change_grid(ctx.scenarios, groups, n_cols=n_cols, legend_ncols=legend_ncols,
                                 deltas_below=deltas_below, label_panel=label_panel)
    label = fig.supylabel(ylabel)
    # Figure.suptitle reads an explicitly passed fontsize=None as "the body font", not as "the
    # title font", so the option may only be handed over when it was set
    fig.suptitle(title, **({} if title_fontsize is None else {"fontsize": title_fontsize}))
    # a block of the grid is much shorter than the whole of it, and Figure holds its title at a
    # fixed fraction of the canvas height, so the title of a narrow grid runs into the panels
    fit_top(fig)

    # center the label on the panels and pull it to just left of the y tick labels instead of
    # the far left margin the figure default would use
    renderer = fig.canvas.get_renderer()
    axes = fig.axes
    x_ticks = min(t.get_window_extent(renderer).x0 for ax in axes
                  for t in ax.get_yticklabels() if t.get_visible())
    y0 = min(ax.get_position().y0 for ax in axes)
    y1 = max(ax.get_position().y1 for ax in axes)
    label.set_position((label.get_position()[0], (y0 + y1) / 2))
    shift = (x_ticks - 4) - label.get_window_extent(renderer).x1
    label.set_position((label.get_position()[0] + shift / fig.bbox.width, (y0 + y1) / 2))

    ctx.save(fig, f"{filename_prefix}_{ctx.version}.png", align_left=align_left)


def _sector_difference_figure(data, sector_vars, pairs, title, region, years, n_cols=3):
    """
    Draws the small multiple figure of the sector-wise differences, averaged over the given
    (scenario, reference) pairs. Shared by the single-difference and the averaged-difference
    sector plots.
    """
    sectors = list(sector_vars.keys())
    n_rows = int(np.ceil(len(sectors) / n_cols))
    fig, axes = plt.subplots(n_rows, n_cols, figsize=(5 * n_cols, 4 * n_rows), squeeze=False)
    axes = axes.flatten()

    used_keys = {}
    cmap_all = {}
    for ax, sector in zip(axes, sectors):
        vars = sector_vars[sector]
        sel = data.loc[pd.IndexSlice[vars, region, :], :].copy()
        pivot = sel.melt(ignore_index=False).reset_index().pivot(
                index=["Scenario", "Year"], columns="Variable", values="value"
            )
        diff = None
        for scen, reference in pairs:
            d = pivot.loc[scen, :].loc[list(years), :] - pivot.loc[reference, :].loc[list(years), :]
            diff = d if diff is None else diff + d
        diff = diff / len(pairs)
        diff.columns = [specs.fe_carrier_key(v) for v in diff.columns]
        # combined sectors hold several variables per carrier, which stack into one segment
        diff = diff.T.groupby(level=0).sum().T
        keys = [k for k in specs.CARRIER_ORDER if k in diff.columns]
        diff = diff[keys].fillna(0)
        diff.index = pd.MultiIndex.from_product([[""], diff.index])

        colors, labels = get_colormap_and_labels(keys)
        cmap = dict(zip(keys, colors))
        used_keys.update(zip(keys, labels))
        cmap_all.update(cmap)

        two_dimensions_bar_chart(ax, diff, list(years), [""], cmap)
        ax.axhline(0, color="black", linewidth=0.8, zorder=2)
        ax.set_title(sector)

    for ax in axes[len(sectors):]:
        ax.axis("off")

    handles = [Patch(color=cmap_all[k], label=used_keys[k])
               for k in specs.CARRIER_ORDER if k in used_keys]
    fig.legend(handles=handles, loc="upper center", ncols=5, bbox_to_anchor=(0.5, 0.0))
    fig.supylabel("Difference in final energy consumption [EJ/yr]")
    fig.suptitle(title)

    return fig


def sector_difference_smallmultiples(data, sector_vars, clim_scen, comb_scen, region="World",
                                     years=(2030, 2035, 2040, 2045, 2050, 2055, 2060), n_cols=3):
    """
    Plots the difference between a combined scenario and a climate action scenario as a small
    multiple figure with one stacked bar plot panel per sector, broken down by energy carrier.

    Parameters:
    data (DataFrame): A DataFrame containing the scenario data with columns for Variable, Region, Year, and Scenario values.
    sector_vars (dict): Mapping sector names to lists of final energy variables, used in panel order.
    clim_scen (str): The climate action scenario (reference, subtracted).
    comb_scen (str): The combined scenario (difference computed relative to clim_scen).
    region (str): The region to plot. Default "World".
    years (tuple): The years to plot. Default (2030, 2040, 2050, 2060).
    n_cols (int): Number of panel columns. Default 3.
    """
    return _sector_difference_figure(
        data, sector_vars, [(comb_scen, clim_scen)],
        f"Difference in final energy demand by sector and energy carrier ({comb_scen} minus {clim_scen})",
        region, years, n_cols=n_cols,
    )


def internalization_average_smallmultiples(data, sector_vars, clim_scen, comb_scen,
        base_scen="NPi", internalized_scen="NPi+Internalization", region="World",
        years=(2030, 2035, 2040, 2045, 2050, 2055, 2060)):
    """
    Plots the average change in final energy demand due to internalization as a small multiple
    figure with one stacked bar plot panel per sector, broken down by energy carrier. The change
    is averaged over the two sequences that contain it: internalization applied after climate
    action (comb_scen minus clim_scen) and before climate action (internalized_scen minus
    base_scen).

    Parameters:
    data (DataFrame): A DataFrame containing the scenario data with columns for Variable, Region, Year, and Scenario values.
    sector_vars (dict): Mapping sector names to lists of final energy variables, used in panel order.
    clim_scen (str): The climate action scenario of the sequence with internalization last.
    comb_scen (str): The combined scenario built on clim_scen.
    base_scen (str): The reference scenario of the sequence with internalization first. Default "NPi".
    internalized_scen (str): The scenario internalizing the non-climate impacts without climate action. Default "NPi+Internalization".
    region (str): The region to plot. Default "World".
    years (tuple): The years to plot. Default (2030, 2040, 2050, 2060).
    """
    return _sector_difference_figure(
        data, sector_vars,
        [(comb_scen, clim_scen), (internalized_scen, base_scen)],
        "Average change in final energy demand by sector and energy carrier "
        f"(internalization averaged over the sequences through {clim_scen} and {base_scen})",
        region, years,
    )


def _sector_carrier_differences(data, vars, refscen, scenarios, region="World",
                                years=(2030, 2040, 2050, 2060)):
    """
    The difference of each scenario to a reference scenario, per year and energy carrier of one
    sector: several subsectors share a carrier, so their variables are summed into one stack
    segment per carrier.

    Parameters:
    data (DataFrame): Scenario data as collected by collect_data.py.
    vars (list): The final energy variables of the sector.
    refscen (str): The reference scenario to subtract.
    scenarios (list): The scenarios to keep, in bar group order.
    region (str): The region to plot. Default "World".
    years (list): The years to plot. Default (2030, 2040, 2050, 2060).

    Returns:
    tuple: The differences indexed by scenario and year, the carrier-to-colour mapping and the
    carrier-to-label mapping, both in the order of specs.CARRIER_ORDER.
    """
    sel = data.loc[pd.IndexSlice[vars, region, :], :].copy()
    pivot = sel.melt(ignore_index=False).reset_index().pivot(
            index=["Scenario", "Year"], columns="Variable", values="value"
        )
    pivot.columns = [specs.fe_carrier_key(v) for v in pivot.columns]
    diff = pivot.T.groupby(level=0).sum().T
    keys = [k for k in specs.CARRIER_ORDER if k in diff.columns]
    diff = diff[keys].fillna(0)
    diff = (diff - diff.loc[refscen, :]).loc[pd.IndexSlice[scenarios, years], :].fillna(0)
    colors, labels = get_colormap_and_labels(keys)

    return diff, dict(zip(keys, colors)), dict(zip(keys, labels))


def _difference_detail_bars(ax, diff, detail_scen, cmap, years):
    """
    The bars of the detail panel of difference_bar_grid: one stacked bar per year of one scenario's
    difference to the reference, with the zero line and the same room above and below the bars.
    """
    idata = diff.loc[detail_scen].reindex(list(years)).fillna(0)
    idata.index = pd.MultiIndex.from_product([[""], idata.index])
    two_dimensions_bar_chart(ax, idata, list(years), [""], cmap)
    ax.axhline(0, color="black", linewidth=0.8, zorder=2)
    lo, hi = ax.get_ylim()
    ax.set_ylim(lo - 0.08 * (hi - lo), hi + 0.08 * (hi - lo))


def difference_detail_plot(data, sector_vars, refscen, detail_scen, region="World",
                           years=(2030, 2040, 2050, 2060), ncols=None, title=None,
                           ylabel=None, figsize=None, legend_gap=0.12):
    """
    The detail panels of difference_bar_grid as a figure of their own: the difference of one
    scenario to the reference, one stacked bar per year, one panel per sector and a legend of just
    the carriers those sectors use, hung beside the panels instead of below everything.

    Parameters:
    data (DataFrame): Scenario data as collected by collect_data.py.
    sector_vars (dict): Mapping sector names to their final energy variables, one panel each, in
    row order.
    refscen (str): The reference scenario to compare against.
    detail_scen (str): The scenario whose difference to refscen is plotted.
    region (str): The region to plot. Default "World".
    years (list): The years to plot. Default (2030, 2040, 2050, 2060).
    ncols (int): Panels per row. Default None: all of them in one row.
    title (str): Title of the figure. Default None: none.
    ylabel (str): Label of the common y axis. Default None.
    figsize (tuple): Size of the figure. Default None: about 3.6 x 2.9 in per panel.
    legend_gap (float): Room kept between the panels and the legend, in inches. Default 0.12.

    Returns:
    Figure: The figure with the panels and their legend.
    """
    sectors = list(sector_vars)
    ncols = min(ncols or len(sectors), len(sectors))
    nrows = -(-len(sectors) // ncols)
    if figsize is None:
        figsize = (3.6 * ncols + 1.2, 2.9 * nrows + 0.7)
    fig, panel_grid = plt.subplots(nrows, ncols, figsize=figsize, squeeze=False)

    used_keys, cmap_all = {}, {}
    for i, (ax, sector) in enumerate(zip(panel_grid.ravel(), sectors)):
        diff, cmap, labels = _sector_carrier_differences(
            data, sector_vars[sector], refscen, [detail_scen], region, years)
        used_keys.update(labels)
        cmap_all.update(cmap)
        _difference_detail_bars(ax, diff, detail_scen, cmap, years)
        ax.set_title(sector, fontsize=10)
        # the year labels only under the bottom row, as in the grid, where they are also rotated
        if i // ncols < nrows - 1:
            ax.tick_params(axis="x", labelbottom=False)
        ax.tick_params(axis="x", rotation=90)

    handles = [Patch(color=cmap_all[k], label=used_keys[k])
               for k in specs.CARRIER_ORDER if k in used_keys]

    if title is not None:
        # the room the title needs above the panels, which a figure as short as one row of them
        # does not have by itself, the tight crop then adds the room it needs above the canvas
        fig.suptitle(title)
        fit_top(fig, gap=legend_gap)

    if ylabel is not None:
        # the common label of all panels, which hug_panels pulls to just left of their tick labels
        fig.supylabel(ylabel)

    # hung beside the right hand panels rather than at the figure margin, whose distance to them
    # grows with the width of the figure and left most of it empty. A cropped save draws past the
    # edge of the canvas, so the legend may hang over it, but the anchor of a legend beside the
    # panels does not follow the offset of the crop and would pull it back over the gap: the figure
    # has to be saved with PlotContext.save(..., align_left=True) (see plotlib.cli.fit_left)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    size = fig.get_size_inches() * fig.dpi
    right = max(ax.get_tightbbox(renderer).x1 for ax in panel_grid[:, -1])
    edges = [ax.get_window_extent(renderer).y0 for ax in panel_grid[:, -1]] \
        + [ax.get_window_extent(renderer).y1 for ax in panel_grid[:, -1]]
    fig.legend(handles=handles, loc="center left", ncols=1, prop={"size": 8}, borderaxespad=0,
               bbox_to_anchor=((right + legend_gap * fig.dpi) / size[0],
                               np.mean((min(edges), max(edges))) / size[1]))

    return fig


def difference_bar_grid(data, sector_vars, refscen, scenarios, region="World",
                        years=[2030, 2040, 2050, 2060], inset_scen=None, detail_scen=None,
                        ylabel=None, title=None):
    """
    Plots the difference of several scenarios to a reference scenario as a vertical grid of
    stacked bar plots, one panel per sector, broken down by energy carrier. The x-axis with the
    scenario groups of bars per year is shared by all panels, the y-axis is not, and the
    scenario labels are only written under the last panel.

    Parameters:
    data (DataFrame): A DataFrame containing the scenario data with columns for Variable, Region, Year, and Scenario values.
    sector_vars (dict): Mapping sector names to lists of final energy variables, used as the panels in row order.
    refscen (str): The reference scenario to compare against.
    scenarios (list): The scenarios to plot, used as the bar groups in the given order.
    region (str): The region to plot. Default "World".
    years (list): The years to plot. Default [2030, 2040, 2050, 2060].
    inset_scen (str): Scenario whose difference to refscen is additionally shown as a detailed
    inset above the bar chunk of that scenario, right above the values of that scenario rather
    than above the tallest bar of the panel. Default None.
    detail_scen (str): Scenario whose difference to refscen is additionally plotted as an extra
    panel in a second column on the right of the grid, one bar per year. Default None.
    ylabel (str): The shared y-axis label, centered on the panels. Default None.
    title (str): The figure title. Default None.
    """
    sectors = list(sector_vars)
    n_rows = len(sectors)
    inset_h, inset_gap = 0.30, 0.06
    if detail_scen is not None:
        fig, panel_grid = plt.subplots(n_rows, 2, figsize=(15.5, 3.1 * n_rows), sharex="col",
                                       squeeze=False,
                                       gridspec_kw={"width_ratios": [3.4, 1.0], "wspace": 0.12})
        axes = panel_grid[:, 0]
    else:
        fig, panel_grid = plt.subplots(n_rows, 1, figsize=(12, 3.1 * n_rows), sharex=True,
                                       squeeze=False)
        axes = panel_grid[:, 0]

    used_keys = {}
    cmap_all = {}
    for i, (ax, sector) in enumerate(zip(axes, sectors)):
        diff, cmap, labels = _sector_carrier_differences(
            data, sector_vars[sector], refscen, scenarios, region, years)
        used_keys.update(labels)
        cmap_all.update(cmap)

        last = i == n_rows - 1
        two_dimensions_bar_chart(ax, diff, list(years), scenarios, cmap,
                                 ticklabelsB=scenarios if last else None, grouppad=1.0,
                                 b_label_offset=-0.35)
        ax.tick_params(axis="x", rotation=90)
        if not last:
            ax.tick_params(axis="x", labelbottom=False)
        ax.axhline(0, color="black", linewidth=0.8, zorder=2)
        ax.set_title(sector, fontsize=11)
        # room above the tallest and below the lowest bar, which the tight autoscaled limit
        # does not reliably leave
        lo, hi = ax.get_ylim()
        ax.set_ylim(lo - 0.08 * (hi - lo), hi + 0.08 * (hi - lo))

        if inset_scen is not None:
            # center the inset over the bar chunk of that scenario and place it right above
            # the tallest bar of that chunk; since the chunks are horizontally disjoint,
            # taller bars of the other scenarios do not push it up, and the y-limit is only
            # raised if the chunk's own values leave no room for the inset
            lo, hi = ax.get_ylim()
            chunk = diff.loc[inset_scen].reindex(list(years)).fillna(0)
            top = max(chunk.clip(lower=0).sum(axis=1).max(), 0.0)
            y_b = (top - lo) / (hi - lo) + inset_gap
            if y_b + inset_h + inset_gap > 1.0:
                hi = lo + (top - lo) / (1.0 - inset_h - 2 * inset_gap)
                y_b = (top - lo) / (hi - lo) + inset_gap
                ax.set_ylim(lo, hi)
            idata = chunk.copy()
            idata.index = pd.MultiIndex.from_product([[""], idata.index])
            span = len(list(years)) + 1.0
            start = scenarios.index(inset_scen) * span
            xmin, xmax = ax.get_xlim()
            fx0 = (start - 0.45 - xmin) / (xmax - xmin)
            fx1 = (start + len(list(years)) - 1 + 0.45 - xmin) / (xmax - xmin)
            ax_inset = ax.inset_axes([fx0, y_b, fx1 - fx0, inset_h])
            two_dimensions_bar_chart(ax_inset, idata, list(years), [""], cmap)
            ax_inset.axhline(0, color="black", linewidth=0.8, zorder=2)
            # no year ticks or labels in the inset, and y tick labels inside it, so that
            # nothing reaches the chunk bars below it or the neighbouring chunks beside it
            ax_inset.tick_params(axis="x", bottom=False, top=False,
                                 labelbottom=False, labeltop=False)
            ax_inset.tick_params(axis="y", labelsize=6, pad=-16)
            ilo, ihi = ax_inset.get_ylim()
            ax_inset.set_ylim(ilo - 0.08 * (ihi - ilo), ihi + 0.08 * (ihi - ilo))
            ax_inset.set_title(f"{inset_scen} minus {refscen}", fontsize=7, pad=3)

        if detail_scen is not None:
            axr = panel_grid[i, 1]
            _difference_detail_bars(axr, diff, detail_scen, cmap, years)
            if last:
                axr.tick_params(axis="x", rotation=90)
            if i == 0:
                axr.set_title("Effect of internalization on 2°C scenario", fontsize=10)

            # box around the chunk of that scenario in the left panel, connected by dashed
            # lines from its top and bottom left corners to the top and bottom left corners
            # of the detail panel; the lines are drawn underneath all elements in the left
            # panel and pass outside both panels' axes only in the gap between them
            chunk = diff.loc[detail_scen]
            ctop = max(chunk.clip(lower=0).sum(axis=1).max(), 0.0)
            cbot = min(chunk.clip(upper=0).sum(axis=1).min(), 0.0)
            lo_b, hi_b = ax.get_ylim()
            pad = 0.03 * (hi_b - lo_b)
            box_left = scenarios.index(detail_scen) * (len(list(years)) + 1.0) - 0.5
            box = Rectangle((box_left, cbot - pad), len(list(years)),
                            ctop - cbot + 2 * pad, fill=False, edgecolor="0.2",
                            linewidth=1.0, zorder=4)
            ax.add_patch(box)
            # lock the x-limit (like the y-limit above) so that the connector lines below,
            # which reach far outside the bars, do not rescale the x-axis
            ax.set_xlim(ax.get_xlim())
            for y_box, y_corner in ((ctop + pad, 1.0), (cbot - pad, 0.0)):
                x_end, y_end = ax.transData.inverted().transform(
                    axr.transAxes.transform((0.0, y_corner)))
                ax.plot((box_left, x_end), (y_box, y_end), linestyle=(0, (4, 2)),
                        linewidth=0.8, color="0.4", zorder=0.6, clip_on=False)

    handles = [Patch(color=cmap_all[k], label=used_keys[k])
               for k in specs.CARRIER_ORDER if k in used_keys]

    def label_bottom():
        """Display coordinate of the lowest year or scenario label below the last panel."""
        renderer = fig.canvas.get_renderer()
        return min([t.get_window_extent(renderer).y0
                    for t in axes[-1].get_xticklabels() if t.get_visible()]
                   + [t.get_window_extent(renderer).y0 for t in axes[-1].texts])

    # the labels below the last panel reach past the bottom of the figure whenever they are long
    # enough, so the legend is hung below them without checking whether the canvas still holds it:
    # the empty canvas below the figure is trimmed, or the missing room added, when it is saved
    # (see plotlib.cli.fit_bottom)
    gap = 4.0
    legend = fig.legend(handles=handles, loc="upper center", ncols=5, bbox_to_anchor=(0.5, 0.5))
    fig.canvas.draw()

    # hang the legend right below the lowest of the year and scenario labels, wherever that
    # ends up below the last panel, instead of a fixed point that depends on the panel count
    renderer = fig.canvas.get_renderer()
    x_center = fig.transFigure.inverted().transform(axes[-1].transAxes.transform((0.5, 0)))[0]
    y_top = fig.transFigure.inverted().transform((0, label_bottom() - gap))[1]
    legend.set_bbox_to_anchor((x_center, y_top))

    if ylabel is not None:
        # center the label on the panels rather than the figure, whose extra space below the
        # panels is taken up by the labels and the legend, and pull it to just left of the
        # y-tick labels instead of the far left margin the figure default would use
        label = fig.supylabel(ylabel)
        y0 = min(ax.get_position().y0 for ax in axes)
        y1 = max(ax.get_position().y1 for ax in axes)
        x_ticks = min(t.get_window_extent(renderer).x0 for ax in axes
                      for t in ax.get_yticklabels() if t.get_visible())
        label.set_position((label.get_position()[0], (y0 + y1) / 2))
        shift = (x_ticks - 4) - label.get_window_extent(renderer).x1
        label.set_position((label.get_position()[0] + shift / fig.bbox.width, (y0 + y1) / 2))
    if title is not None:
        fig.suptitle(title)

    return fig


def sector_carrier_barplots(data, sector_vars, scenarios, region="World",
                            years=(2030, 2035, 2040, 2045, 2050, 2055, 2060)):
    """
    Plots the final energy demand of every scenario as a grid of stacked bar plots, one row per
    scenario and one column per sector, with each bar broken down by energy carrier. All panels
    share both axes, so the scenarios are compared at equal scale within a subsector and the
    subsectors at the same absolute scale.

    Parameters:
    data (DataFrame): A DataFrame containing the scenario data with columns for Variable, Region, Year, and Scenario values.
    sector_vars (dict): Mapping sector names to lists of final energy variables, used as columns.
    scenarios (list): The scenarios to plot, used as rows in the given order.
    region (str): The region to plot. Default "World".
    years (tuple): The years to plot. Default (2030, 2035, ..., 2060).
    """
    sectors = list(sector_vars.keys())
    n_rows, n_cols = len(scenarios), len(sectors)
    fig, axes = plt.subplots(n_rows, n_cols, figsize=(3.6 * n_cols, 2.0 * n_rows),
                             sharex=True, sharey=True, squeeze=False)

    # one color per carrier, identical in every panel, in the stacking order of CARRIER_ORDER
    carriers = {specs.fe_carrier_key(v) for vars in sector_vars.values() for v in vars}
    keys = [k for k in specs.CARRIER_ORDER if k in carriers]
    colors, labels = get_colormap_and_labels(keys)
    cmap = dict(zip(keys, colors))
    legend_labels = dict(zip(keys, labels))

    carrier_data = {}
    for sector, vars in sector_vars.items():
        sel = data.loc[pd.IndexSlice[vars, region, :], :].copy()
        pivot = sel.melt(ignore_index=False).reset_index().pivot(
                index=["Scenario", "Year"], columns="Variable", values="value"
            )
        pivot.columns = [specs.fe_carrier_key(v) for v in pivot.columns]
        carrier_data[sector] = pivot.T.groupby(level=0).sum().T.reindex(columns=keys).fillna(0.0)

    for row, scen in enumerate(scenarios):
        for col, sector in enumerate(sectors):
            ax = axes[row][col]
            pdata = carrier_data[sector].loc[scen].reindex(list(years), fill_value=0.0)
            pdata.index = pd.MultiIndex.from_product([[""], list(years)])
            two_dimensions_bar_chart(ax, pdata, list(years), [""], cmap)
            ax.tick_params(axis="both", labelsize=7)
            if row == 0:
                ax.set_title(sector)
            if col == 0:
                ax.set_ylabel(scen, fontsize=8)

    handles = [Patch(color=cmap[k], label=legend_labels[k]) for k in keys]
    fig.legend(handles=handles, loc="upper center", ncols=6, bbox_to_anchor=(0.5, 0.0))
    fig.supylabel("Final energy consumption [EJ/yr]")

    return fig


def ramp_variant_bars(data, variable_dict=None, stacks=None, refscen=None, region="World",
                      starts=specs.RAMP_STARTS, spans=specs.RAMP_SPANS,
                      years=(2030, 2035, 2040, 2045, 2050, 2055, 2060)):
    """
    Plots the runs that vary the temporal ramp of the external costs as a grid of stacked bar
    plots: one panel per variant, in rows by the length of the ramp-up and in columns by the
    year the ramp-up starts, with one bar per year stacked by energy carrier. All panels share
    both axes, so the variants are comparable at the same scale.

    Parameters:
    data (DataFrame): Ramp variant data, indexed by Variable, Region, Year with a column per
    ramp variant, as collected by collect_data.py.
    variable_dict (dict): Mapping variable names to their legend labels, one stacked segment
    per variable. Used when stacks is None.
    stacks (dict): Mapping segment names to the lists of variables summed into them, e.g.
    specs.FE_CARRIER_STACKS. The names are looked up in the plotting style file. Default None.
    refscen (str): Ramp variant the bars are differenced against. Default None: plot the
    absolute values instead of the differences, and only mark which panel is the default.
    region (str): The region to plot. Default "World".
    starts (iterable): Ramp-up start years, used as columns. Default specs.RAMP_STARTS.
    spans (iterable): Ramp-up lengths in years, used as rows. Default specs.RAMP_SPANS.
    years (tuple): The years of the bars in every panel. Default (2030, 2035, ..., 2060).
    """
    if stacks is None:
        stacks = {var: (label, [var]) for var, label in variable_dict.items()}
    else:
        stacks = {name: (name, vars) for name, vars in stacks.items()}

    segments = list(stacks)
    colors, labels = get_colormap_and_labels([stacks[name][0] for name in segments])
    cmap = dict(zip(segments, colors))
    legend_labels = dict(zip(segments, labels))

    # the value of every segment for every variant and year, so that one subtraction per
    # variant gives its difference to the reference run
    values = pd.concat(
        {name: data.loc[pd.IndexSlice[vars, region, :], :].groupby(level="Year").sum()
         for name, (_, vars) in stacks.items()},
        axis=1,
    )
    variants = values.columns.get_level_values("Scenario").unique()
    if refscen is None:
        marked = specs.RAMP_REFERENCE
        frames = {scen: values.xs(scen, level="Scenario", axis=1) for scen in variants}
    else:
        marked = refscen
        reference = values.xs(refscen, level="Scenario", axis=1)
        frames = {scen: values.xs(scen, level="Scenario", axis=1).sub(reference)
                  for scen in variants}

    wanted = [specs.ramp_label(start, span) for span in spans for start in starts] + [marked]
    missing = [variant for variant in wanted if variant not in frames]
    if missing:
        raise KeyError(f"No data for the ramp variants {', '.join(missing)}. "
                       "Re-run collect_data.py with --plotgroups ramp.")

    n_rows, n_cols = len(spans), len(starts)
    fig, axes = plt.subplots(n_rows, n_cols, figsize=(3.4 * n_cols, 2.6 * n_rows),
                             sharex=True, sharey=True, squeeze=False)

    for row, span in enumerate(spans):
        for col, start in enumerate(starts):
            ax = axes[row][col]
            variant = specs.ramp_label(start, span)
            pdata = frames[variant].reindex(columns=segments).reindex(list(years)).fillna(0.0)
            pdata.index = pd.MultiIndex.from_product([[""], list(years)])
            two_dimensions_bar_chart(ax, pdata, list(years), [""], cmap)
            ax.tick_params(axis="both", labelsize=7)
            if refscen is not None:
                ax.axhline(0, color="black", linewidth=0.8, zorder=2)
            if variant == marked:
                # the difference plot of the reference run is empty, so its label goes into
                # the middle, while the absolute plot names the panel it belongs to, above the
                # axes where the shared x-axis leaves the row free
                if refscen is None:
                    ax.set_title("default", fontsize=8, color="grey")
                else:
                    ax.text(0.5, 0.5, "default", transform=ax.transAxes, ha="center",
                            va="center", fontsize=8, color="grey")
            if row == 0:
                ax.set_title(f"start {start}", fontsize=9)
            if col == 0:
                ax.set_ylabel(f"{span} yr ramp-up", fontsize=8)

    handles = [Patch(color=cmap[name], label=legend_labels[name]) for name in segments]
    fig.legend(handles=handles, loc="upper center", ncols=min(len(segments), 6),
               bbox_to_anchor=(0.5, 0.0))

    return fig


def ramp_variant_bar_series(ctx, filename_prefix, ylabel, title, variable_dict=None,
                            stacks=None, data=None):
    """
    Saves the grid of ramp variant bar plots for one set of variables, once with the absolute
    values and once as differences to the default ramp, whose labels are the given ones with
    "Difference in " in front of them.

    Parameters:
    ctx (PlotContext): The plotting context, providing the ramp data and the output directory.
    filename_prefix (str): The plots are saved as <prefix>_<version>.png and
    <prefix>_relative_to_<refscen>_<version>.png.
    ylabel (str): The shared y-axis label of the absolute values.
    title (str): The shared figure title of the absolute values.
    variable_dict (dict): Mapping variable names to their legend labels. Default None.
    stacks (dict): Mapping segment names to their variables, plotted instead of one segment
    per variable. Default None.
    data (DataFrame): The ramp variant data to plot. Default None: the context's ramp data.
    """
    data = ctx.ramp if data is None else data
    refscen = specs.RAMP_REFERENCE

    print(f"Generating {filename_prefix} ramp variant barplots...")
    fig = ramp_variant_bars(data, variable_dict=variable_dict, stacks=stacks)
    fig.supylabel(ylabel)
    fig.suptitle(title)
    ctx.save(fig, f"{filename_prefix}_{ctx.version}.png")

    print(f"Generating {filename_prefix} ramp variant difference barplots...")
    fig = ramp_variant_bars(data, variable_dict=variable_dict, stacks=stacks, refscen=refscen)
    fig.supylabel(f"Difference in {ylabel}")
    fig.suptitle(f"Difference in {title}")
    ctx.save(fig, f"{filename_prefix}_relative_to_{refscen}_{ctx.version}.png")
