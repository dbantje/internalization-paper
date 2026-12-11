"""
The waterfall engine (bars of stacked deltas between scenarios), the decomposition waterfall that
splits the difference between a reference and a combined scenario into a climate action and an
internalization step, and the waterfalls that compare single scenarios to one reference run, one
bar of their absolute difference to it rather than one step of a chain.
"""

import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import matplotlib.transforms as mtransforms
import numpy as np
import pandas as pd
import textwrap
from matplotlib.patches import Patch
from matplotlib.ticker import NullLocator

from plotlib.var_colors import variable_cmap
import plot_specs as specs

# room left on both sides between the bars and the lines connecting them
CONN_GAP = 0.01

# size of the two-panel decomposition waterfall figure, whose bars need more height than the
# legends below them
WATERFALL_FIGSIZE = (11, 6.2)

# size of the figures that compare single scenarios to the reference run, whose panels are stacked
# vertically and each carry the y limits and label of their own unit
DIFFERENCE_FIGSIZE = (7.4, 7.6)

# room kept below a panel for the legend hung there, and between that legend and the panel below
DIFFERENCE_LEGEND_GAP = 0.14


class _BelowLevel(mtransforms.Transform):
    """Maps (x_data, ignored) to display points a fixed offset below data level y0."""

    input_dims = 2
    output_dims = 2
    is_separable = False
    has_inverse = False

    def __init__(self, ax, y0, dpts):
        super().__init__()
        self.ax = ax
        self.y0 = float(y0)
        self.dpts = float(dpts)

    def get_matrix(self):
        return np.identity(3)

    def transform_non_affine(self, values):
        values = np.asarray(values, dtype=float)
        x = values[:, 0]
        disp = self.ax.transData.transform(np.column_stack([x, np.full_like(x, self.y0)]))
        disp[:, 1] -= self.dpts * self.ax.figure.dpi / 72.0
        return disp


cmap_tab20 = plt.cm.tab20
cmap_set3 = plt.cm.Set3
colors_midpoints = {
    "acidification": cmap_tab20.colors[0],
    "climate change": cmap_tab20.colors[2],
    "ecotoxicity": cmap_tab20.colors[4],
    "eutrophication": cmap_tab20.colors[18],
    "energy resources": cmap_tab20.colors[6],
    "human toxicity": cmap_tab20.colors[8],
    "ionising radiation": cmap_tab20.colors[12],
    "land use": cmap_tab20.colors[16],
    "material resources": cmap_tab20.colors[14],
    "ozone depletion": cmap_set3.colors[11],
    "particulate matter formation": cmap_tab20.colors[10],
    "photochemical oxidant formation": cmap_tab20.colors[17],
    "water use": cmap_tab20.colors[1]
}
midpoint2hex = {mp: mcolors.to_hex(c) for mp, c in colors_midpoints.items()}

# adapt midpoint color map, and create reordered version
midpoint2hex['climate change'] = mcolors.to_rgba(
    midpoint2hex['climate change'], alpha=0.3
)
midpoint2hex_reordered = {}
for k, v in midpoint2hex.items():
    if k != "climate change":
        midpoint2hex_reordered[k] = v
midpoint2hex_reordered["climate change"] = midpoint2hex["climate change"]


def build_waterfall_steps_from_sequence(
    scenario_sequence,
):
    n = len(scenario_sequence) - 1
    steps = []
    for i in range(n):
        forward = (scenario_sequence[i], scenario_sequence[i+1])
        steps.append([forward])

    return steps


def prepare_waterfall_data(df, index_dict):
    wdata = {}
    for lbl, scen in index_dict.get("start", {}).items():
        wdata[lbl] = df.loc[scen].to_numpy()
    for lbl, slist in index_dict.get("steps", {}).items():
        n = len(slist)
        changes = 0
        for scenA, scenB in slist:
            changes += (df.loc[scenB] - df.loc[scenA]).to_numpy()
        wdata[lbl] = changes / n
    for lbl, scen in index_dict.get("end", {}).items():
        wdata[lbl] = df.loc[scen].to_numpy()

    return pd.DataFrame(wdata, index=df.columns).T


def waterfall_barplot_helper(wdata, ax, cmap, barwidth, include_start_and_end=True, bottoms=None):
    sorted_columns = [c for c in cmap.keys() if c in wdata.columns]
    n = len(wdata)

    if bottoms is None:
        totals = wdata.cumsum().sum(axis=1).to_numpy()
        bottoms = np.concatenate([[0.0], totals[:-1]])

    if not include_start_and_end:
        wdata = wdata.iloc[1:-1]
        bottoms = bottoms[1:-1]

    pos = wdata.where(wdata >= 0, 0).reindex(columns=sorted_columns)
    neg = wdata.where(wdata < 0, 0).reindex(columns=sorted_columns[::-1])

    pos.plot.bar(stacked=True, ax=ax, color=cmap, bottom=bottoms,
                             legend=False, width=barwidth)
    neg.plot.bar(stacked=True, ax=ax, color=cmap, bottom=bottoms,
                             legend=False, width=barwidth)

    ax.grid(axis="y")


def make_waterfall_chart_new(
    df, ax, cmap, indices, barwidth=0.8, arrowwidth=1.0,
    include_start_and_end=True, full_bars=None, end_label=None,
    split_steps=True, right_align_falls=False,
):
    """
    Draws one waterfall panel: absolute bars for the rows named in full_bars, delta bars for the
    steps, each step with a label under its bar.

    Parameters:
    df (DataFrame): Rows are the waterfall rows (start, steps, end), columns the stack segments.
    ax (Axes): The axes to draw into.
    cmap (dict): Colour of each stack segment.
    indices (dict): The start, end and step rows, see build_waterfall_steps_from_sequence.
    barwidth (float): Width of a bar in row units. Default 0.8.
    arrowwidth (float): Width of the connector arrows. Default 1.0.
    include_start_and_end (bool): Whether the start and end rows are drawn. Default True.
    full_bars (list): Rows to draw as absolute bars instead of deltas. Default None: first and last.
    end_label (str): Label of the last bar. Default None: its row name.
    split_steps (bool): Whether a step with changes of both signs is split into a positive and a
    negative sub-bar under one bracket. Default True.
    right_align_falls (bool): Whether the label of a step that only lowers the level ends at the
    right end of its bar instead of being centered on it. The impact waterfalls need that, their
    two line step names being much wider than the bar they belong to (see reductions_waterfalls_new).
    Default False.
    """
    wdata = prepare_waterfall_data(df, indices)
    n_orig = len(wdata)

    if full_bars is None:
        full_mask_orig = np.zeros(n_orig, dtype=bool)
        full_mask_orig[0] = True
        full_mask_orig[-1] = True
    else:
        unknown = [bar for bar in full_bars if bar not in wdata.index]
        if unknown:
            raise ValueError(
                f"Bars in full_bars not present in waterfall data: {unknown}. "
                f"Available: {list(wdata.index)}"
            )
        full_mask_orig = np.asarray(wdata.index.isin(full_bars))

    # start and end rows carry absolute levels, step rows carry deltas
    n_start = len(indices.get("start", {}))
    n_steps = len(indices.get("steps", {}))
    is_step_orig = np.zeros(n_orig, dtype=bool)
    is_step_orig[n_start:n_start + n_steps] = True

    # the level after each row does not depend on the split, so the scale of the y axis
    # (which starts at zero) is already known from the unsplit data
    levels = np.concatenate([[0.0], wdata.cumsum().sum(axis=1).to_numpy()])
    min_sum = 1e-3 * float(np.nanmax(np.abs(levels)))

    # every delta step with changes of both signs is split into a positive and a negative
    # sub-bar (positive first); steps that change in only one direction stay a single bar.
    # step_meta collects (first row, last row, original label) for each split step
    rows, fulls, is_steps, step_meta, single_steps = [], [], [], [], []
    for j in range(n_orig):
        lbl = str(wdata.index[j])
        if split_steps and is_step_orig[j] and not full_mask_orig[j]:
            row = wdata.iloc[j].to_numpy(dtype=float)
            pos_sum = float(np.nansum(np.clip(row, 0, None)))
            neg_sum = float(np.nansum(np.clip(row, None, 0)))
            if pos_sum > min_sum and neg_sum < -min_sum:
                a = len(rows)
                rows.append(pd.Series(np.clip(row, 0, None), index=wdata.columns, name=lbl + " (+)"))
                is_steps.append(True)
                fulls.append(False)
                rows.append(pd.Series(np.clip(row, None, 0), index=wdata.columns, name=lbl + " (-)"))
                is_steps.append(True)
                fulls.append(False)
                step_meta.append((a, a + 1, lbl))
            else:
                # vanishing bar of the other sign: keep one bar and skip the bracket
                rows.append(wdata.iloc[j].rename(lbl))
                is_steps.append(True)
                fulls.append(False)
                single_steps.append(len(rows) - 1)
        else:
            rows.append(wdata.iloc[j].rename(lbl))
            is_steps.append(is_step_orig[j])
            fulls.append(bool(full_mask_orig[j]))
    wdata = pd.concat(rows, axis=1).T
    n = len(wdata)
    full_mask = np.asarray(fulls, dtype=bool)
    is_step = np.asarray(is_steps, dtype=bool)

    cumsum = wdata.cumsum()
    totals = cumsum.sum(axis=1).to_numpy()

    # step bars shown as full bars display the accumulated level instead of the delta
    display = wdata.copy()
    for j in range(n):
        if full_mask[j] and is_step[j]:
            display.iloc[j, :] = cumsum.iloc[j, :].to_numpy()

    bottoms = np.where(full_mask, 0.0, np.concatenate([[0.0], totals[:-1]]))

    # get order of bars
    sorted_columns = [c for c in cmap.keys() if c in wdata.columns][::-1]
    display = display[sorted_columns]

    waterfall_barplot_helper(
        display, ax, cmap, barwidth,
        include_start_and_end=include_start_and_end, bottoms=bottoms,
    )

    # scenario bars keep ordinary vertical tick labels
    offset = 0 if include_start_and_end else -1
    rows_drawn = range(n) if include_start_and_end else range(1, n - 1)
    bar_labels = [str(l) for l in wdata.index]
    if end_label is not None:
        bar_labels[-1] = end_label
    full_rows = [j for j in rows_drawn if full_mask[j]]
    ax.set_xticks([j + offset for j in full_rows], [bar_labels[j] for j in full_rows], rotation=0)
    # pandas leaves visible minor x ticks at every bar on shared axes (sharex=True)
    ax.xaxis.set_minor_locator(NullLocator())

    bar_tops = bottoms + display.sum(axis=1).to_numpy()

    def step_label(lbl):
        if lbl.islower():
            # every line of a lower case label starts a word of its own and is titled, except one
            # that continues a word broken at a hyphen
            lines = lbl.split("\n")
            lbl = "\n".join(line if previous.endswith("-") else line.title()
                            for line, previous in zip(lines, ["", *lines[:-1]]))
        return lbl

    if split_steps:
        # value labels for the sub-steps: positive ones above their bar, negative ones below
        for j in range(n):
            if not is_step[j] or full_mask[j]:
                continue
            v = float(np.nansum(display.iloc[j].to_numpy(dtype=float)))
            if abs(v) <= min_sum:
                continue
            if v > 0:
                ax.annotate(f"{v:+.1f}", xy=(j + offset, bar_tops[j]), xytext=(0, 2),
                            textcoords="offset points", ha="center", va="bottom", fontsize=7)
            else:
                ax.annotate(f"{v:+.1f}", xy=(j + offset, bar_tops[j]), xytext=(0, -2),
                            textcoords="offset points", ha="center", va="top", fontsize=7)
        # split steps: horizontal bracket spanning both sub-bars, made by the end of a
        # downward-pointing arrow of zero length, with the step label underneath
        brace_pts = 11.0
        pair_pts = None
        for a, b, lbl in step_meta:
            xa = a + offset - barwidth / 2
            xb = b + offset + barwidth / 2
            xm = (xa + xb) / 2
            y0 = min(float(bottoms[a]), float(bar_tops[b]))
            if pair_pts is None:
                xa_px, xb_px = ax.transData.transform([(xa, 0.0), (xb, 0.0)])[:, 0]
                pair_pts = abs(xb_px - xa_px) * 72.0 / ax.figure.dpi
            # the bracket stroke is 20 * widthA points long, independent of the arrow length
            head = _BelowLevel(ax, y0, brace_pts)
            tail = _BelowLevel(ax, y0, brace_pts - 1e-3)
            ax.annotate("", xy=(xm, 0.0), xytext=(xm, 0.0),
                        xycoords=head, textcoords=tail,
                        arrowprops=dict(arrowstyle=f"]-, lengthA=0, widthA={pair_pts / 20:.4f}",
                                        lw=0.8, color="black", shrinkA=0, shrinkB=0),
                        clip_on=False, zorder=3)
            ax.annotate(step_label(lbl), xy=(xm, 0.0), xycoords=_BelowLevel(ax, y0, brace_pts + 3),
                        ha="center", va="top", fontsize=8)
        # single-bar steps: same label position as the split ones, but without a bracket. With
        # right_align_falls, a step that only lowers the level gets its label ending at the right
        # end of its bar: centered, the two line labels of the impact waterfalls reach into the
        # room their neighbours need - the value label below the previous bar or the next label
        for j in single_steps:
            y0 = min(float(bottoms[j]), float(bar_tops[j]))
            net = float(np.nansum(display.iloc[j].to_numpy(dtype=float)))
            falls = right_align_falls and net < 0
            x_label, align = ((j + offset + barwidth / 2, "right") if falls
                              else (j + offset, "center"))
            ax.annotate(step_label(str(wdata.index[j])), xy=(x_label, 0.0),
                        xycoords=_BelowLevel(ax, y0, brace_pts + 3),
                        ha=align, va="top", fontsize=8)
    else:
        # delta steps get no ticks, but a vertical label just below their bottom end
        neg_sums = display.clip(upper=0).sum(axis=1).to_numpy()
        for j in rows_drawn:
            if is_step[j] and not full_mask[j]:
                bottom = bottoms[j] + min(0.0, float(neg_sums[j]))
                ax.annotate(step_label(str(wdata.index[j])), xy=(j + offset, bottom),
                            xytext=(0, -4), textcoords="offset points", rotation=90,
                            ha="center", va="top", fontsize=8)

    # thin lines connecting the right end of each bar with the left end of the next one,
    # leaving a little room on both sides; that level is the top of positive steps and
    # absolute bars, the bottom of negative ones
    drawn = list(rows_drawn)
    for j in drawn[:-1]:
        y = float(totals[j])
        ax.plot([j + offset + barwidth / 2 + CONN_GAP, j + 1 + offset - barwidth / 2 - CONN_GAP],
                [y, y], color="black", linewidth=1, zorder=3)

    # extend xlim
    if not include_start_and_end:
        left, right = ax.get_xlim()
        ax.set_xlim(right=right+0.2)

    if include_start_and_end:
        drawn_bottoms, drawn = bottoms, display
    else:
        drawn_bottoms, drawn = bottoms[1:-1], display.iloc[1:-1]
    drawn_top = float(np.max(drawn_bottoms + drawn.sum(axis=1).to_numpy()))

    return wdata.cumsum().iloc[:-1], drawn_top


def reductions_waterfalls_new(
    rdata,
    indices_steps,
    cmap,
    idx,
    year,
    refscen="NPi*",
    legend_below=False,
    full_bars=None,
    end_label=None,
):
    # data in percentages of reference scenario
    totals = rdata.loc[refscen].sum(axis=1)
    rdata = rdata.div(totals, axis=0) * 100

    fig, axs = plt.subplots(1, len(idx), sharey=True, figsize=WATERFALL_FIGSIZE, squeeze=False)
    axs = axs[0]
    fig.supylabel("change relative to NPi 2025 [%]")

    # plot waterfall charts for each endpoint for broad categories
    dflist = []
    drawn_tops = []
    for id, ax in zip(idx, axs):
        ax.set_axisbelow(True)
        sel = rdata.xs(id, level=1).dropna(axis="columns", how="all")
        wdata, drawn_top = make_waterfall_chart_new(
            sel, ax, cmap, indices_steps, arrowwidth=0.8, full_bars=full_bars,
            end_label=end_label or f"combined ({year})", right_align_falls=True,
        )
        drawn_tops.append(drawn_top)
        wdata["endpoint"] = id
        wdata["scenario"] = [f"After {i} broad steps" for i in range(len(wdata))]
        dflist.append(wdata.set_index(["scenario", "endpoint"]))
        ax.set_title(id)
        h, l = [], []
        for mp, c in cmap.items():
            if mp in sel.columns:
                h.append(Patch(color=c))
                l.append(textwrap.fill(mp, width=18 if legend_below else 20))
        if legend_below:
            ax.legend(h, l, loc="upper center", bbox_to_anchor=(0.5, -0.06),
                      ncols=3, prop={"size": 8})
        else:
            ax.legend(h, l, loc="upper right", prop={"size": 9}, ncol=1, bbox_to_anchor=(1.05, 1.0))
    for ax in axs:
        ax.set_ylim(0, max(120, 1.12 * max(drawn_tops)))

    # # updates left and right bars for bundles
    # for i, group in enumerate(intervention_bundles.keys()):
    #     start = f"After {i} broad steps"
    #     end = f"After {i+1} broad steps"
    #     intervention_bundles[group]["start"] = {start: start}
    #     intervention_bundles[group]["end"] = {end: end}

    # # add intermediate steps to data
    # intermediates = pd.concat(dflist)
    # rdata = pd.concat([rdata, intermediates])

    # axsRight = sfigRight.subplots(len(idx), len(intervention_bundles), sharex="col", sharey=False)

    # for i, id in enumerate(idx):
    #     for j, group in enumerate(intervention_bundles.keys()):
    #         ax = axsRight[i][j]
    #         indices = intervention_bundles[group]
    #         sel = rdata.xs(id, level=1).dropna(axis="columns", how="all")
    #         make_waterfall_chart_new(sel, ax, cmap, indices, arrowwidth=0.5, include_start_and_end=False)
    #         if i == 0:
    #             ax.set_title(group)
    #         if j == 0:
    #             ax.set_ylabel(id)

    #         # scale y limits
    #         low, high = ax.get_ybound()
    #         if j == 0:
    #             high = 100
    #         extend = 0.05 * (high - low)
    #         ax.set_ylim(low, high+extend)

    # tight_layout already reserves room for the legends anchored below the axes
    fig.tight_layout()

    return fig


def short_variable_label(label):
    for prefix in ("PE|", "FE|"):
        if label.startswith(prefix):
            return label[len(prefix):]
    return label


def waterfall_with_decomposition(
    data, variable_dict, left_scen, noncc_scen, clim_scen, comb_scen,
    year=2060, region="World", tmin=2025, gap=3.0,
    lbl=None, conv_factor=1.0, two_sequences=False,
    fig=None, axR=None, add_legend=True,
):
    """
    Plots a single bar panel with the absolute values of the base year, the reference scenario in the
    plot year, and the combined scenario, with the trend shown as a delta step.

    The total difference between reference and combined is decomposed in the panel itself: a
    climate action delta and an internalization delta, each averaged over the two possible
    sequences (climate action then internalization, and internalization then climate action).
    With two_sequences=True, the panel instead shows only the absolute bars, the total difference
    is marked with a vertical double arrow, and two equally sized zoomed insets with the same
    y limits, one directly above and one directly below that arrow, show the two individual
    sequences, climate action then internalization above and internalization then climate action
    below.

    Parameters:
    data (DataFrame): A DataFrame containing the scenario data with columns for Variable, Region, Year, and Scenario values.
    variable_dict (dict): Mapping variable names to labels; the variables are stacked into one total.
    left_scen (str): The reference scenario, shown as the middle full bar.
    noncc_scen (str): The scenario internalizing only non-climate impacts.
    clim_scen (str): The climate action scenario.
    comb_scen (str): The combined scenario.
    year (int): The year of the bars and insets. Default 2060.
    region (str): The region to plot. Default "World".
    tmin (int): The year of the first full bar. Default 2025.
    gap (float): Extra space between the reference and the combined bar. Default 3.0.
    lbl (str): The y-axis label. If None, the variable labels will be used. Default None.
    conv_factor (float): Factor to convert units. Default 1.0.
    two_sequences (bool): Show the two individual sequences in two insets instead of the
        averaged decomposition in a single inset. Default False.
    fig (Figure): Existing figure to draw into. Default None: create a new one.
    axR (Axes): Existing axes to draw the panel into. Default None: a single axes on the figure.
    add_legend (bool): Add the variable legend to the right of the panel. Default True.
    """
    variable_dict, vars, var_cmap, _ = variable_cmap(variable_dict)

    # per-variable values per scenario and year
    sel = data.loc[pd.IndexSlice[vars, region, :], :].copy()
    # an empty selection would only surface later as a KeyError for the plot year, which says
    # nothing about the variable that is missing from the cache
    missing = [var for var in vars if var not in set(sel.index.get_level_values("Variable"))]
    if missing:
        raise KeyError(
            "these variables are not in the collected data, add them to"
            f" plot_specs.ALL_PLOT_VARIABLES and re-run collect_data.py --force: {missing}")
    pivot = sel.melt(ignore_index=False).reset_index().pivot(
            index=["Scenario", "Year"], columns="Variable", values="value"
        ).reindex(columns=vars) * conv_factor

    if fig is None:
        fig = plt.figure(figsize=(6, 7))
    if axR is None:
        axR = fig.add_subplot(111)
    axR.set_axisbelow(True)

    start_label = str(tmin)
    ref_label = f"{left_scen} ({year})"
    df_year = pivot.xs(year, level="Year").copy()
    extra = pd.DataFrame(
        {start_label: pivot.loc[left_scen, :].loc[tmin], "zero": pd.Series(0.0, index=vars)}
    ).T
    df_w = pd.concat([df_year, extra])

    # the delta of each policy averaged over the two sequences that contain it
    avg_steps = {
        "climate action": [(left_scen, clim_scen), (noncc_scen, comb_scen)],
        "internalization": [(left_scen, noncc_scen), (clim_scen, comb_scen)],
    }

    indices = {
        "start": {start_label: start_label},
        "end": {comb_scen: comb_scen},
        "steps": {
            "trend": [(start_label, left_scen)],
            ref_label: [(left_scen, left_scen)],
        },
    }
    if two_sequences:
        # absolute bars for the base year, the reference year, and the combined scenario only.
        # The total difference between reference and combined is only marked with a vertical
        # arrow, while the two possible sequences of deltas are shown in zoomed insets along it.
        _, drawn_top = make_waterfall_chart_new(
            df_w, axR, var_cmap, indices, arrowwidth=0.8,
            full_bars=[start_label, ref_label, comb_scen],
            end_label=f"{comb_scen} ({year})", split_steps=False,
        )
    else:
        # an ordinary waterfall, with the averaged climate action and internalization deltas
        # bridging from the reference bar to the combined bar
        indices["steps"].update(avg_steps)
        _, drawn_top = make_waterfall_chart_new(
            df_w, axR, var_cmap, indices, arrowwidth=0.8,
            full_bars=[start_label, ref_label, comb_scen],
            end_label=f"{comb_scen} ({year})",
        )
        axR.set_ylim(0, 1.12 * drawn_top)
    axR.set_ylabel(lbl if lbl is not None else ", ".join(variable_dict.values()))

    if two_sequences:
        N = float(df_year.loc[left_scen].sum())
        K = float(df_year.loc[comb_scen].sum())

        # widen the gap between the reference and the combined bar to give the zoomed insets more space
        for p in axR.patches:
            if p.get_x() >= 2.5:
                p.set_x(p.get_x() + gap)
        axR.set_xticks([x + gap if x >= 2.5 else x for x in axR.get_xticks()],
                       [t.get_text() for t in axR.get_xticklabels()])
        # stretch the connector between reference and combined bar across the widened gap
        barw = 0.8
        for ln in axR.get_lines():
            xd = list(ln.get_xdata())
            if (len(xd) == 2 and xd[0] == 2 + barw / 2 + CONN_GAP
                    and xd[1] == 3 - barw / 2 - CONN_GAP):
                ln.set_xdata([2 + barw / 2 + CONN_GAP, 3 + gap - barw / 2 - CONN_GAP])
        left, right = axR.get_xlim()
        comb_x = 3 + gap
        axR.set_xlim(left, comb_x + 0.5)

        x_arrow = 2.5 + gap / 2

        # vertical arrow marking the total difference between reference and combined
        axR.annotate("", xy=(x_arrow, K), xytext=(x_arrow, N),
                     arrowprops=dict(arrowstyle="->", color="black", shrinkA=0, shrinkB=0))

        # each inset shows one sequence of deltas as a pair of single-pair steps
        inset_steps = [
            {"climate action": [(left_scen, clim_scen)], "internalization": [(clim_scen, comb_scen)]},
            {"internalization": [(left_scen, noncc_scen)], "climate action": [(noncc_scen, comb_scen)]},
        ]
        ylim_top = drawn_top * 1.45
        axR.set_ylim(0, ylim_top)

        # one inset directly above and one directly below the arrow, same size and same y limits,
        # as large as the free space around the arrow allows
        xl0, xl1 = axR.get_xlim()
        arrow_frac = (x_arrow - xl0) / (xl1 - xl0)
        low_frac = min(N, K) / ylim_top
        high_frac = max(N, K) / ylim_top
        height = max(0.15, min(0.97 - high_frac - 0.02, low_frac - 0.02 - 0.03))
        inset_rects = [
            [arrow_frac - 0.17, high_frac + 0.02, 0.34, height],
            [arrow_frac - 0.17, 0.03, 0.34, height],
        ]
        # step bars stack positive components up and negative components down from the previous
        # level, so the drawn bars reach beyond the aggregate levels N, K and the intermediate
        # scenario totals; the shared inset limits must cover the extremes of the drawn bars
        lo_all, hi_all = min(N, K), max(N, K)
        for steps in inset_steps:
            bottom = N
            for scenA, scenB in [p for pairs in steps.values() for p in pairs]:
                delta = df_year.loc[scenB] - df_year.loc[scenA]
                hi_all = max(hi_all, bottom + float(delta[delta > 0].sum()))
                lo_all = min(lo_all, bottom + float(delta[delta < 0].sum()))
                bottom += float(delta.sum())
        pad = 0.06 * (hi_all - lo_all)

        insets = []
        for rect, steps in zip(inset_rects, inset_steps):
            axI = axR.inset_axes(rect)
            idx = {
                "start": {left_scen: left_scen},
                "end": {comb_scen: comb_scen},
                "steps": steps,
            }
            make_waterfall_chart_new(df_year, axI, var_cmap, idx, barwidth=0.65,
                                     include_start_and_end=False, split_steps=False)
            axI.set_ylim(lo_all - pad, hi_all + pad)
            axI.axhline(N, color="gray", linewidth=0.6, linestyle=":")
            axI.axhline(K, color="gray", linewidth=0.6, linestyle=":")
            axI.set_zorder(4)
            insets.append(axI)

        # dotted connectors from the arrow ends straight into the insets above and below
        fig.canvas.draw()
        axRbb = axR.get_position()
        for y_start, axI in ((max(N, K), insets[0]), (min(N, K), insets[1])):
            bb = axI.get_position()
            edge = bb.y0 if axI is insets[0] else bb.y1
            y_edge = ylim_top * (edge - axRbb.y0) / axRbb.height
            axR.plot([x_arrow, x_arrow], [y_start, y_edge], color="gray",
                     linewidth=0.6, linestyle=":", zorder=3)

    handles = [Patch(color=var_cmap[v], label=short_variable_label(variable_dict[v])) for v in vars]
    if add_legend:
        fig.legend(handles=handles, loc="center left", ncols=1, bbox_to_anchor=(1.02, 0.5))

    return fig


def scenario_difference_data(data, variable_dict, scenarios, refscen, year, base_year,
                             region="World"):
    """
    The values of the variables the difference waterfalls stack, in one row per bar: the reference
    scenario in the plot year, which every difference is measured from and which is not drawn, then
    that scenario in the base year and then each of `scenarios` in the plot year. The rows are named
    by `plot_specs.difference_bar_row`, so that the reference scenario can be given for two years.

    Parameters:
    data (DataFrame, list): The collected scenario data, or the several datasets the compared
        scenarios are collected in, e.g. the headline runs together with their without-interventions
        twins (see collect_data.py).
    variable_dict (list, dict): The variables stacked into one bar, as the waterfall plots name
        them.
    scenarios (list): The scenarios to draw as bars after the reference one, in that order.
    refscen (str): The scenario every difference is measured from.
    year (int): The year of the reference row and of every bar but the first.
    base_year (int): The year of the first bar.
    region (str): The region to plot. Default "World".

    Returns:
    tuple: The per-variable values with one row per bar and the reference row, and the name of the
        row the differences are measured from.
    """
    frames = data if isinstance(data, (list, tuple)) else [data]
    data = frames[0] if len(frames) == 1 else pd.concat(frames, axis=1)

    variable_dict, vars, _, _ = variable_cmap(variable_dict)
    sel = data.loc[pd.IndexSlice[vars, region, :], :]
    # a missing variable would only surface later as a KeyError for one of the scenarios, which
    # says nothing about the variable that is missing from the cache
    missing = [var for var in vars if var not in set(sel.index.get_level_values("Variable"))]
    if missing:
        raise KeyError(
            "these variables are not in the collected data, add them to"
            f" plot_specs.ALL_PLOT_VARIABLES and re-run collect_data.py --force: {missing}")

    pivot = sel.melt(ignore_index=False).reset_index().pivot(
        index=["Scenario", "Year"], columns="Variable", values="value"
    ).reindex(columns=vars)

    rows = [(refscen, year), (refscen, base_year), *[(scen, year) for scen in scenarios]]

    return (pivot.loc[rows, :].set_axis([specs.difference_bar_row(*row) for row in rows]),
            specs.difference_bar_row(refscen, year))


def difference_bar_label(row):
    """
    The x tick label of a difference bar: the scenario named by the row and the year it is drawn for
    on separate lines, since one column of bars is narrower than the names of two bars side by side.
    A name as long as NPi+Internalization is broken after its "+", being wider than its own bar.
    """
    name, year = row.rsplit(" (", 1)
    label = name.replace("+Internalization", "+\nInternalization")

    return f"{label}\n({year.rstrip(')')})"


def _hang_panel_legends(fig, axes, handles, labels, ncols, gap=DIFFERENCE_LEGEND_GAP, size=8):
    """
    Hangs one legend below each of the vertically stacked panels, `gap` inches below the lowest ink
    of the panel it belongs to, and grows the space between the panels until every legend clears the
    panel below it.

    The legends are anchored in figure coordinates rather than to their own axes: an axes legend
    hangs at a fraction of the panel's height, so growing the space between two panels carries its
    legend back into the x tick labels it was placed below.
    """
    pad = gap * fig.dpi
    for _ in range(10):
        for leg in list(fig.legends):
            leg.remove()
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        canvas = fig.get_size_inches() * fig.dpi
        for ax, h, l in zip(axes, handles, labels):
            box = ax.get_tightbbox(renderer)
            fig.legend(h, l, loc="upper center", ncols=ncols, prop={"size": size},
                       bbox_to_anchor=((box.x0 + box.x1) / 2 / canvas[0],
                                       (box.y0 - pad) / canvas[1]))
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        # the legend of a panel has to clear the title of the panel below it, which its tight
        # bounding box reaches
        below = [ax.get_tightbbox(renderer) for ax in axes[1:]]
        over = [leg.get_window_extent(renderer) for leg in fig.legends[:len(below)]]
        need = max([b.y1 + pad - a.y0 for a, b in zip(over, below)] + [0.0])
        if need <= 0.5:
            return
        panel_height = np.mean([ax.get_window_extent(renderer).height for ax in axes])
        fig.subplots_adjust(hspace=fig.subplotpars.hspace + need / panel_height)


def reference_difference_bars(
    panels, cmap, reference, labels=None, figsize=DIFFERENCE_FIGSIZE, legend_ncols=3,
    barwidth=0.7, wrap=20,
):
    """
    Draws the waterfalls that compare single scenarios to one reference run rather than chaining the
    differences between them: one panel per entry of `panels`, stacked vertically, each with one bar
    per row of its data after the reference row, of the difference of that row to the reference in
    the units the panel is given in. The bars stand on zero, which is where the reference is, and
    are stacked by segment, so a segment larger than the reference's rises above that line and a
    smaller one falls below it, and the bar as a whole is the difference rather than one step of a
    chain - which is what lets the scenarios be shown in any order. The reference row is not drawn:
    it is the zero the bars are measured from.

    Parameters:
    panels (list): One dict per panel, with its "title", its "ylabel" and its "data", whose rows are
        the reference row followed by the bars in the order they are drawn; "conv_factor" converts
        the values to the unit of the label. Default 1.0.
    cmap (dict): Colour of each stack segment. A segment a panel does not carry is left out of that
        panel and of the legend hung below it.
    reference (str): The row every difference is measured from, given by the name its panel's data
        has for it.
    labels (dict): Legend label of each stack segment. Default None: the name it has in cmap.
    figsize (tuple): Size of the figure in inches. Default DIFFERENCE_FIGSIZE.
    legend_ncols (int): Columns of the legends hung below the panels. Default 3.
    barwidth (float): Width of a bar in row units. Default 0.7.
    wrap (int): Width a legend label is wrapped at. Default 20.

    Returns:
    Figure: The figure with one panel per entry of `panels`.
    """
    fig, axes = plt.subplots(len(panels), 1, figsize=figsize, squeeze=False)
    axes = axes[:, 0]
    fig.subplots_adjust(left=0.13, right=0.98, top=0.96, bottom=0.04, hspace=0.2)

    handles, legend_labels = [], []
    for ax, panel in zip(axes, panels):
        ax.set_axisbelow(True)
        title, data = panel["title"], panel["data"]
        if reference not in set(data.index):
            raise KeyError(
                f"No row {reference} in the panel {title}. Are all scenarios of the waterfall in"
                " the dataset it is drawn from?")
        bars = [row for row in data.index if row != reference]
        sel = data.loc[[reference, *bars], :].dropna(axis="columns", how="all")

        # of every bar the difference of each segment from the reference, so that the segments of a
        # bar add up to the difference its label gives. The reference has to be taken as a row, not
        # as a one-row frame: as a frame it would be aligned on the row labels, which the bars do
        # not carry, and the differences would all come out empty. A midpoint the LCA reports for
        # one of the runs but not the other counts for nothing on the missing side, as it does in
        # the endpoint totals, which likewise add up the midpoints skipping the ones that are absent
        display = ((sel.iloc[1:, :] - sel.iloc[0, :]) * panel.get("conv_factor", 1.0)).fillna(0.0)
        display = display[[c for c in cmap if c in display.columns]]
        waterfall_barplot_helper(display, ax, cmap, barwidth, bottoms=np.zeros(len(display)))
        # the level every difference bar is drawn from, which its own segments cross on both sides
        ax.axhline(0, color="black", linewidth=1.2, zorder=2)

        tops = display.clip(lower=0).sum(axis=1).to_numpy()
        unders = display.clip(upper=0).sum(axis=1).to_numpy()
        for j, net in enumerate(display.sum(axis=1).to_numpy()):
            # the label goes beyond the end the bar reaches in the direction of its net change,
            # which a bar of segments of both signs overhangs on both sides
            y, va, dy = ((float(unders[j]), "top", -2) if net < 0
                         else (float(tops[j]), "bottom", 2))
            ax.annotate(f"{net:+.1f}", xy=(j, y), xytext=(0, dy), textcoords="offset points",
                        ha="center", va=va, fontsize=8)

        ax.set_xticks(range(len(bars)), [difference_bar_label(row) for row in bars], rotation=0)
        ax.tick_params(axis="x", labelsize=8)
        ax.set_title(title)
        ax.set_ylabel(panel["ylabel"])

        low, high = min(0.0, float(unders.min())), max(0.0, float(tops.max()))
        # a panel whose bars all stand exactly on the reference has no span of its own, which no
        # axis can be scaled to; give it the zero line and some room around it
        span = high - low or max(abs(high), 1.0)
        ax.set_ylim(low - 0.06 * span, high + 0.10 * span)

        h, l = [], []
        for seg, color in cmap.items():
            if seg in sel.columns:
                h.append(Patch(color=color))
                # only labels that do carry spaces are broken, the sector-carrier labels of the
                # energy panels would be cut apart at the "|" otherwise
                l.append(textwrap.fill(labels.get(seg, seg) if labels else seg, width=wrap,
                                       break_long_words=False, break_on_hyphens=False))
        handles.append(h)
        legend_labels.append(l)

    _hang_panel_legends(fig, axes, handles, legend_labels, legend_ncols)

    return fig
