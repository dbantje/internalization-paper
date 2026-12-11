"""
Stacked area plots of several variables and their differences to a reference scenario.
"""

import matplotlib.pyplot as plt
import pandas as pd

from plotlib.var_colors import variable_cmap, variable_legend_handles


def area_plot(data, variable_dict, region="World", tmax=2060, col_wrap=2, figsize=None):
    """
    Plots the area plots for different variables over time.

    Parameters:
    data (DataFrame): A DataFrame containing the scenario data with columns for Variable, Region, Year, and Scenario values.
    variable_dict (list, dict): A dictionary mapping variable names to their corresponding labels for plotting.
    region (str): The region to plot. Default is "World".
    tmax (int): The maximum year to plot. Default is 2060.
    col_wrap (int): The number of columns to wrap the subplots. Default is 2.
    figsize (tuple): Size of the figure in inches. Default (12, 4 * rows), which suits the whole
    grid of scenarios; a single panel of a talk takes a smaller one.
    """
    # Filter data for the specified year range
    data_filtered = data[data.index.get_level_values("Year") <= tmax]

    variable_dict, vars, cmap, labels_dict = variable_cmap(variable_dict)

    # Create subplots
    scenarios = data_filtered.columns.tolist()
    n_rows = len(scenarios) // col_wrap
    if len(scenarios) % col_wrap != 0:
        n_rows += 1
    # squeeze=False keeps a single panel an array, which the flatten below and axes[i] need
    fig, axes = plt.subplots(n_rows, col_wrap, figsize=figsize or (12, 4 * n_rows),
                             sharex=True, sharey=True, squeeze=False)
    axes = axes.flatten()

    for i, scen in enumerate(scenarios):
        sel = data_filtered.loc[pd.IndexSlice[:, region, :], :].copy()
        sel = sel.reset_index().pivot(index="Year", columns="Variable", values=scen)[vars]
        sel.plot.area(ax=axes[i], stacked=True, color=cmap, legend=False)
        axes[i].set_title(scen)
        axes[i].grid()

    handles = variable_legend_handles(vars, cmap, labels_dict)
    fig.legend(handles=handles, loc="upper center", ncols=3, bbox_to_anchor=(0.5, 0.0))

    return fig


def area_difference_plot(data, variable_dict, refscen, region="World", tmax=2060):
    """
    Plots the area difference plots for different variables over time compared to a reference scenario.

    Parameters:
    data (DataFrame): A DataFrame containing the scenario data with columns for Variable, Region, Year, and Scenario values.
    variable_dict (list, dict): A dictionary mapping variable names to their corresponding labels for plotting.
    refscen (str): The reference scenario to compare against.
    region (str): The region to plot. Default is "World".
    tmax (int): The maximum year to plot. Default is 2100.
    """
    # Filter data for the specified year range
    data_filtered = data[data.index.get_level_values("Year") <= tmax]

    variable_dict, vars, cmap, labels_dict = variable_cmap(variable_dict)

    # Create subplots
    scenarios = [scen for scen in data_filtered.columns if scen != refscen]
    n_rows = len(scenarios)
    fig, axes = plt.subplots(n_rows, 1, figsize=(12, 4 * n_rows), sharex=True, sharey=True)

    sel = data_filtered.loc[pd.IndexSlice[vars, region, :], :].copy()
    pdata = sel.melt(ignore_index=False).reset_index().pivot(
            index=["Scenario", "Year"], columns="Variable", values="value"
        )
    baseline = pdata.loc[refscen, :].copy()

    for i, scen in enumerate(scenarios):
        sel_diff = pdata.loc[scen, :].copy() - baseline
        df_neg, df_pos = sel_diff.clip(upper=0), sel_diff.clip(lower=0)
        df_neg.plot.area(ax=axes[i], stacked=True, color=cmap, legend=False)
        df_pos.plot.area(ax=axes[i], stacked=True, color=cmap, legend=False)
        axes[i].set_title(f"{scen} - {refscen}")
        axes[i].grid()

    handles = variable_legend_handles(vars, cmap, labels_dict)
    fig.legend(handles=handles, loc="upper center", ncols=3, bbox_to_anchor=(0.5, 0.0))

    return fig
