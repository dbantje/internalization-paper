"""
Reshaping of the aggregated ReCiPe 2016 impacts for plotting, including the climate change
contributions derived from the model's greenhouse gas emissions for the impact waterfalls, the
midpoint index small multiples built on top of the line plotting routines, and the convergence of
the coupled LCA costs over the iterations of the runs that vary the coupling frequency.
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

import plot_specs as specs
from plotlib.lines import normalized_line_smallmultiples, policy_state_linestyles
from utils import get_colormap_and_labels, rename_scenarios


def midpoint_index_smallmultiples(impacts, cmap, exclude=("climate change",),
    preferred_endpoint={"photochemical oxidant formation": "human health", "water use": "human health"},
    scenario_order=None, base_year=2025, n_cols=3, tmax=2060, historical=False, policy_states=False):
    """
    Plots the midpoint contributions to the endpoint impacts as small multiples indexed to the
    reference scenario NPi in the base year. Midpoints contributing to more than one endpoint
    (e.g. photochemical oxidant formation) are taken from a single preferred endpoint, since the
    endpoint contributions are just the midpoints scaled by constant characterization factors.

    Parameters:
    impacts (DataFrame): Impact data from read_global_impact_data with collapse_levels=True.
    cmap (dict): A dictionary mapping scenario names to their corresponding colors for plotting.
    exclude (tuple): Midpoint indicators to omit. Default ("climate change",).
    preferred_endpoint (dict): Endpoint to use for midpoints that contribute to several.
    scenario_order (list): Scenario column order. Default None (pivot order).
    base_year (int): The year to index to. Default 2025.
    n_cols (int): The number of columns of subplots. Default 3.
    tmax (int): The maximum year to plot. Default 2060.
    historical (bool): Draw the shared model history as a single black line. Default False.
    policy_states (bool): Draw the policy states of the given scenarios in the line styles of
        plotlib.lines.POLICY_STATE_STYLES and legend those styles. Default False.
    """
    sel = impacts.loc[~impacts["midpoint"].isin(exclude), :].copy()

    endpoints_per_mp = sel.groupby("midpoint")["endpoint"].unique()
    chosen = {}
    for mp, eps in endpoints_per_mp.items():
        pref = preferred_endpoint.get(mp)
        chosen[mp] = pref if pref is not None and pref in eps else eps[0]
    sel = sel.loc[sel["endpoint"] == sel["midpoint"].map(chosen), :]

    pdata = sel.groupby(
        ["Scenario", "Region", "Year", "midpoint"]
    ).agg({"Value": "sum"}).reset_index().rename(columns={"midpoint": "Variable"})
    pdata = pdata.pivot(index=["Variable", "Region", "Year"], columns="Scenario", values="Value")
    if scenario_order is not None:
        pdata = pdata.reindex(columns=[scen for scen in scenario_order if scen in pdata.columns])

    vars = sorted(pdata.index.get_level_values("Variable").unique(),
                  key=lambda mp: (specs.ENDPOINTS.index(chosen[mp]), mp))
    panels = {mp: mp for mp in vars}

    linestyles = policy_state_linestyles(pdata.columns) if policy_states else None

    return normalized_line_smallmultiples(pdata, panels, cmap, base_year=base_year, n_cols=n_cols, tmax=tmax, sharey=False, linestyles=linestyles, historical=historical, style_legend=policy_states)


def endpoint_totals(impacts, exclude=()):
    """
    Endpoint impacts summed over the midpoint categories, in the wide Variable/Region/Year layout
    that the line plotting routines expect. The given midpoint categories, e.g. the climate change
    one whose impacts a plot takes from the model emissions instead (see
    endpoint_totals_with_climate), are left out of the sums.
    """
    if exclude:
        impacts = impacts.loc[~impacts["midpoint"].isin(exclude), :]

    pdata = impacts.groupby(
        ["Scenario", "Region", "Year", "endpoint"]
    ).agg({"Value": "sum"}).reset_index().rename(
        columns={"endpoint": "Variable"}
    )

    return pdata.pivot(index=["Variable", "Region", "Year"], columns="Scenario", values="Value")


def endpoint_totals_with_climate(impacts, scenarios, no_interventions, region="World"):
    """
    The endpoint impacts summed over the midpoint categories of the LCA output, but with the
    climate change contributions of the model emissions taking the place of the climate change
    midpoint of that output, in the wide Variable/Region/Year layout that the line plotting
    routines expect. The endpoints the characterization factors of climate change give no damage
    for keep the impacts of the LCA output alone.

    Parameters:
    impacts (DataFrame): Aggregated impacts of all runs, including the without-interventions twins.
    scenarios (DataFrame): Collected scenario data of the headline runs.
    no_interventions (DataFrame): Collected model output of the without-interventions twin runs.
    region (str): Region whose emissions are converted. Default "World".

    Returns:
    DataFrame: The endpoint impacts, named by endpoint as endpoint_totals names them.
    """
    totals = endpoint_totals(impacts, exclude=("climate change",))
    regions = totals.index.get_level_values("Region").unique()
    if region not in set(regions):
        raise ValueError(f"The aggregated impacts are given for {', '.join(regions)}, not for "
                         f"{region}, so their climate change contributions could not be added.")

    contributions = all_runs_climate_impacts(scenarios, no_interventions, region=region)

    climate = contributions.groupby(["endpoint", "Year", "Scenario"], observed=True)["Value"].sum()
    climate = climate.unstack("Scenario")
    climate.index = pd.MultiIndex.from_tuples(
        [(endpoint, region, year) for endpoint, year in climate.index],
        names=["Variable", "Region", "Year"],
    )

    return totals.add(climate.rename_axis(columns="Scenario"), fill_value=0.0)


def policy_step_endpoint_totals(ctx):
    """
    The endpoint impacts of the emissions and impacts policy step lines: those of
    endpoint_totals_with_climate, i.e. with the climate change impacts derived from the model
    emissions, or, for a version whose without-interventions twin runs were not collected, those
    of endpoint_totals, since the emissions of those runs are what the climate change impacts of
    the baselines would have to be derived from.

    Parameters:
    ctx (PlotContext): The plotting context, providing the version, the data and the manifest.

    Returns:
    DataFrame: The endpoint impacts, named by endpoint as endpoint_totals names them.
    """
    if "no_interventions" in ctx.manifest.get("collected", []):
        return endpoint_totals_with_climate(ctx.impacts, ctx.scenarios, ctx.no_interventions)

    print(f"No without-interventions model output collected for version {ctx.version}, "
          "taking climate change from the LCA output instead of the model emissions.")

    return endpoint_totals(ctx.impacts)


def midpoint_category_totals(impacts, midpoint):
    """
    One midpoint category's impacts, summed over the remaining index levels, in the wide
    Variable/Region/Year layout that the line plotting routines expect. The counterpart of
    midpoint_totals, which collects the categories within one endpoint instead.
    """
    pdata = impacts.loc[impacts["midpoint"] == midpoint, :].copy()
    pdata = pdata.groupby(["Scenario", "Region", "Year"]).agg({"Value": "sum"}).reset_index()
    pdata["Variable"] = midpoint

    return pdata.pivot(index=["Variable", "Region", "Year"], columns="Scenario", values="Value")


def midpoint_totals(impacts, endpoint):
    """
    Midpoint impacts within one endpoint, summed over the remaining index levels, in the wide
    Variable/Region/Year layout that the bar plotting routines expect.

    Returns:
    tuple: The pivoted data and the midpoint categories in data order.
    """
    pdata = impacts.loc[impacts["endpoint"] == endpoint, :].copy()
    pdata = pdata.groupby(
        ["Scenario", "Region", "Year", "midpoint"]
        ).agg({"Value": "sum"}).reset_index().rename(
        columns={"midpoint": "Variable"}
    )
    mp_vars = pdata["Variable"].unique().tolist()
    pdata = pdata.pivot(index=["Variable", "Region", "Year"], columns="Scenario", values="Value")

    return pdata, mp_vars


def aggregate_midpoints(impacts_year, exclude=("climate change",)):
    """
    Midpoint impacts per scenario and endpoint, leaving out the midpoint categories named in
    `exclude` - by default the climate change one of the LCA output, which the waterfalls that show
    climate change take from the model emissions instead (see climate_impact_midpoints) and which the
    endpoints are characterized from, so only the waterfalls of the non-climate impacts drop it.
    """
    pdata = impacts_year.groupby(
        ["Scenario", "endpoint", "midpoint"]
    )["Value"].sum().unstack("midpoint")

    return pdata.drop(columns=list(exclude))


def difference_impact_data(impacts, scenarios, refscen, year, base_year, extra_impacts=None):
    """
    The midpoint impacts of the scenarios the difference waterfalls compare, per endpoint, in the
    Scenario/endpoint layout those waterfalls select their panels from, with one row per bar: the
    reference scenario in the plot year, which every difference is measured from and which is not
    drawn, then that scenario in the base year and then each of `scenarios` in the plot year. The
    rows are named by `plot_specs.difference_bar_row`, so that the reference scenario can be given
    for two years.

    The endpoints are plotted as the aggregated impacts that characterize them, so the climate
    change one is not dropped as it is by the waterfalls that decompose the non-climate impacts
    alone. Where the model output of the compared runs was collected it comes from there, as it
    does for endpoint_totals_with_climate, whose composition this reproduces.

    Parameters:
    impacts (DataFrame): Impact data of all runs, including the without-interventions twins.
    scenarios (list): The scenarios to draw as bars after the reference one, in that order.
    refscen (str): The scenario every difference is measured from.
    year (int): The year of the reference row and of every bar but the first.
    base_year (int): The year of the first bar.
    extra_impacts (DataFrame): Climate change contributions of the compared scenarios as returned by
        all_runs_climate_impacts, in the names this plot uses for them. Default None: keep the
        climate change midpoint of the LCA output.

    Returns:
    tuple: The midpoint impacts with one row per bar and the reference row, a second index level
        naming the endpoint and one column per midpoint, and the name of the row the differences are
        measured from.
    """
    rows = [(refscen, year), (refscen, base_year), *[(scen, year) for scen in scenarios]]
    parts = []
    for scen, shown in rows:
        sel = impacts.loc[(impacts["Scenario"] == scen) & (impacts["Year"] == shown), :]
        if sel.empty:
            raise ValueError(f"No aggregated impacts found for {scen} in {shown}.")
        pdata = aggregate_midpoints(sel, exclude=("climate change",) if extra_impacts is not None
                                    else ())
        if extra_impacts is not None:
            pdata = add_midpoint_contributions(
                pdata, extra_impacts.loc[extra_impacts["Scenario"] == scen, :], shown)
        parts.append(pdata.rename(index={scen: specs.difference_bar_row(scen, shown)}))

    return pd.concat(parts), specs.difference_bar_row(refscen, year)


def waterfall_scenario_renames(climate_label, combined_scenario):
    """
    The names the impact waterfalls use for the runs whose impacts they decompose, mapping them
    to the scenario labels of the collected data: the reference and internalization runs keep
    their names, while the climate action scenario and the combined scenario built on it are
    named after the climate action that is plotted, and the without-interventions twins keep the
    star they get from the aggregation of the impacts without interventions.
    """
    return {
        "NPi": "NPi",
        "NPi+Internalization": "NPi+Internalization",
        "ClimAc": climate_label,
        "combined": combined_scenario,
        "NPi*": "NPi*",
        "NPi+Internalization*": "NPi+Internalization*",
        "ClimAc*": f"{climate_label}*",
        "combined*": f"{combined_scenario}*",
    }


def climate_impact_midpoints(emissions, variable=specs.GHG_VAR, cfs=specs.GHG_CLIMATE_CF,
                             region="World", mt_to_kg=specs.MT_TO_KG):
    """
    The climate change contributions to the endpoint impacts of the model runs, obtained by
    multiplying the greenhouse gas emissions of a model year by the ReCiPe 2016 characterization
    factors of climate change, which the plots that show climate change use instead of the climate
    change midpoint of the LCA output. The factors are given per kg CO2-equiv while the model
    reports its emissions per year in Mt CO2-equiv, and it reports the global total as a region of
    its own rather than as the sum of the others, so that region is read directly.

    Parameters:
    emissions (DataFrame): Collected scenario data holding the emissions variable.
    variable (str): Name of the emissions variable. Default specs.GHG_VAR.
    cfs (dict): Damage per kg CO2-equiv and endpoint. Default specs.GHG_CLIMATE_CF.
    region (str): Region whose emissions are converted. Default "World".
    mt_to_kg (float): Factor converting the unit of the emissions variable to kg.
        Default specs.MT_TO_KG.

    Returns:
    DataFrame: Tidy data with columns Scenario, Year, endpoint, midpoint and Value.
    """
    variables = set(emissions.index.get_level_values("Variable"))
    if variable not in variables:
        collected = sorted(variables)
        raise KeyError(f"No variable {variable} in the collected model output, which holds "
                       f"{len(collected)} variable(s). Is the version's cache from before the "
                       f"variable was added to plot_specs.ALL_PLOT_VARIABLES, or does the model "
                       f"name it differently?")

    ghg = emissions.loc[pd.IndexSlice[variable, region, :], :].copy()
    ghg.columns.name = "Scenario"
    tidy = ghg.stack().rename("Value").reset_index()
    tidy["midpoint"] = "climate change"

    contributions = [tidy.assign(endpoint=endpoint, Value=tidy["Value"] * mt_to_kg * factor)
                     for endpoint, factor in cfs.items()]

    return pd.concat(contributions, ignore_index=True)[
        ["Scenario", "Year", "endpoint", "midpoint", "Value"]]


def all_runs_climate_impacts(scenarios, no_interventions, variable=specs.GHG_VAR, region="World"):
    """
    The climate change contributions of the headline runs and of their without-interventions twins,
    under the scenario labels of the collected data. The model output of the two kinds of runs is
    collected as two separate datasets, so the emissions of both are converted here. The twins of
    the runs that have no interventions of their own share their run folder with their parent, so
    their emissions are the same numbers either way.

    Parameters:
    scenarios (DataFrame): Collected scenario data of the headline runs.
    no_interventions (DataFrame): Collected model output of the without-interventions twin runs.
    variable (str): Name of the emissions variable. Default specs.GHG_VAR.
    region (str): Region whose emissions are converted. Default "World".

    Returns:
    DataFrame: Tidy data as returned by climate_impact_midpoints.
    """
    return pd.concat([climate_impact_midpoints(data, variable=variable, region=region)
                      for data in (scenarios, no_interventions)], ignore_index=True)


def waterfall_climate_impacts(scenarios, no_interventions, climate_label, combined_scenario):
    """
    The climate change contributions of all the runs one impact waterfall compares, put under the
    names that plot gives its scenarios (see waterfall_scenario_renames).
    """
    return rename_scenarios(all_runs_climate_impacts(scenarios, no_interventions),
                            waterfall_scenario_renames(climate_label, combined_scenario))


def add_midpoint_contributions(pdata, extra, year):
    """
    Joins the midpoint contributions of one year into the midpoint impacts of the waterfall bars
    as extra columns, so that the bars of the extra midpoints add up with the ones of the LCA.

    Parameters:
    pdata (DataFrame): Midpoint impacts indexed by scenario and endpoint.
    extra (DataFrame): Tidy midpoint contributions as returned by climate_impact_midpoints.
    year (int): The year of the bars the contributions belong to.

    Returns:
    DataFrame: The midpoint impacts with one column per added midpoint category.
    """
    extra = extra.loc[extra["Year"] == year, :]
    if extra.empty:
        raise ValueError(f"No midpoint contributions found for the waterfall year {year}.")

    extra = extra.groupby(["Scenario", "endpoint", "midpoint"], observed=True)["Value"].sum()
    extra = extra.unstack("midpoint")
    extra.columns.name = None

    endpoints = extra.index.get_level_values("endpoint").unique()
    wanted = pdata.index[pdata.index.get_level_values("endpoint").isin(endpoints)]
    missing, unused = wanted.difference(extra.index), extra.index.difference(wanted)
    if len(missing) or len(unused):
        raise ValueError(
            "The added midpoint contributions do not describe the scenarios of the waterfall: "
            f"missing for {len(missing)} of its scenario and endpoint combinations"
            + (f" ({', '.join(map(str, missing[:6]))}{', ...' if len(missing) > 6 else ''})"
               if len(missing) else "")
            + (f", unused rows for {', '.join(map(str, unused[:6]))}" if len(unused) else "")
        )

    return pdata.join(extra, how="left")


def waterfall_data(impacts_all, climate_label, combined_scenario, year, start_year=2025,
                   extra_impacts=None):
    """
    Prepares the midpoint impacts of one climate action / combined scenario pair for the
    waterfall charts: the impacts of the plot year and of the base year, both in percentages of
    the without-interventions reference, with the base year values added as an extra scenario
    row under the label of the first waterfall bar.

    Parameters:
    impacts_all (DataFrame): Impact data of all runs, including the without-interventions twins.
    climate_label (str): Name the climate action scenario gets in the plot.
    combined_scenario (str): Name of the combined scenario built on that climate action.
    year (int): The year of the waterfall bars.
    start_year (int): The base year of the first bar. Default 2025.
    extra_impacts (DataFrame): Midpoint contributions of the runs as returned by
        climate_impact_midpoints, in the names of this plot, added as further columns to the
        midpoints of the LCA output. Default None: plot the LCA midpoints alone.

    Returns:
    tuple: The midpoint impacts, and the label of the base year bar.
    """
    # the impacts of the runs, under the scenario names used in this plot
    impacts = rename_scenarios(impacts_all, waterfall_scenario_renames(climate_label,
                                                                      combined_scenario))

    pdata = aggregate_midpoints(impacts.loc[impacts["Year"] == year])
    pdata_start = aggregate_midpoints(impacts.loc[impacts["Year"] == start_year])
    if pdata_start.empty:
        raise ValueError(f"No aggregated impacts found for base year {start_year}.")

    if extra_impacts is not None:
        pdata = add_midpoint_contributions(pdata, extra_impacts, year)
        pdata_start = add_midpoint_contributions(pdata_start, extra_impacts, start_year)

    start_label = f"NPi* ({start_year})"
    start_bar = pdata_start.loc[["NPi*"]].copy()
    start_bar.index = pd.MultiIndex.from_tuples(
        [(start_label, ep) for _, ep in start_bar.index], names=["Scenario", "endpoint"]
    )
    pdata = pd.concat([pdata, start_bar])

    return pdata, start_label


def averaged_waterfall_indices(start_label, ref_label):
    """
    Waterfall indices decomposing the difference between the reference and the combined
    scenario into trend, climate action, non-climate internalization and interventions, each
    averaged over the sequences that contain it.
    """
    return {
        "start": {"2025": start_label},
        "end": {"combined": "combined"},
        "steps": {
            "trend": [(start_label, "NPi*")],
            ref_label: [("NPi*", "NPi*")],
            "climate action": [
                ("NPi*", "ClimAc*"),
                ("NPi*", "ClimAc*"),
                ("NPi+Internalization*", "combined*"),
                ("NPi+Internalization", "combined"),
                ("NPi", "ClimAc"),
                ("NPi+Internalization", "combined"),
            ],
            "non-climate\ninternalization": [
                ("ClimAc*", "combined*"),
                ("ClimAc", "combined"),
                ("NPi*", "NPi+Internalization*"),
                ("NPi*", "NPi+Internalization*"),
                ("ClimAc", "combined"),
                ("NPi", "NPi+Internalization"),
            ],
            # broken by hand, the word being too wide for the bar it labels: a lower case label is
            # titled line by line by the drawer, but not the line that continues a hyphen break
            "inter-\nventions": [
                ("combined*", "combined"),
                ("ClimAc*", "ClimAc"),
                ("combined*", "combined"),
                ("NPi+Internalization*", "NPi+Internalization"),
                ("NPi*", "NPi"),
                ("NPi*", "NPi"),
            ]
        }
    }


def lca_cost_deviations(lca_costs, refscen=specs.LCA_COST_REFERENCE,
                        years=specs.LCA_COST_YEARS, min_reference=specs.LCA_COST_MIN_REFERENCE):
    """
    Divides the per-iteration LCA cost additions by the converged costs of the reference run, so
    that every parameter combination is measured by how far its cost still is from the fixed
    point the runs iterate towards, which is zero deviation. The iterations a run wrote no file
    for are taken from the point to their left, which also carries the first guess of the costs
    through the iterations before the coupling starts. Combinations the reference run prices at
    or below zero, or so close to zero that their ratios are rounding noise, are dropped.

    Parameters:
    lca_costs (DataFrame): Tidy cost data from utils.read_lca_costs.
    refscen (str): Coupling frequency run whose converged costs normalize the others.
    Default specs.LCA_COST_REFERENCE.
    years (iterable): Model years to keep. Default specs.LCA_COST_YEARS.
    min_reference (float): Smallest converged cost a combination may have to be kept.
    Default specs.LCA_COST_MIN_REFERENCE.

    Returns:
    DataFrame: Tidy data with columns Scenario, level, Region, Year, sector, entity, iteration
    and dev, the relative deviation of the cost from the converged one.
    """
    parameters = ["level", "Region", "Year", "sector", "entity"]
    selected = lca_costs.loc[lca_costs["Year"].isin(years), :]

    converged = selected.loc[selected["Scenario"].eq(refscen) & selected["iteration"].isna(), :]
    converged = converged.set_index(parameters)["Value"]
    usable = converged.loc[converged > min_reference]
    if len(usable) < len(converged):
        print(f"Not normalizing {int((converged <= 0).sum())} parameter combinations without "
              f"converged costs and {int(((converged > 0) & (converged <= min_reference)).sum())} "
              f"whose converged costs stay below {min_reference}.")

    costs = selected.loc[selected["iteration"].notna(), :]
    costs = costs.set_index(parameters + ["Scenario", "iteration"])["Value"]
    costs = costs.loc[costs.index.droplevel(["Scenario", "iteration"]).isin(usable.index)]

    # one column per iteration, filled from the left, and every run ends at the last iteration
    # it reached rather than at the last iteration of the run with the most of them
    iterations = list(range(0, int(costs.index.get_level_values("iteration").max()) + 1))
    reached = costs.reset_index().groupby("Scenario", observed=True)["iteration"].max()
    values = costs.unstack("iteration").reindex(columns=iterations).ffill(axis="columns")
    beyond = np.array([np.array(iterations) > reached[run]
                       for run in values.index.get_level_values("Scenario")])

    # the converged cost goes in as an array, since dividing through the Series would align the
    # two indexes and multiply the rows of combinations that appear in more than one run
    converged_of_run = usable.reindex(values.index.droplevel("Scenario")).to_numpy()
    deviations = pd.DataFrame(values.mask(beyond).to_numpy() / converged_of_run[:, None] - 1,
                              index=values.index, columns=values.columns)

    # melted rather than stacked because stacking rebuilds the index from the categories of the
    # levels, which fabricates combinations that were never run
    deviations = (deviations.reset_index()
                  .melt(id_vars=parameters + ["Scenario"], value_vars=iterations,
                        var_name="iteration", value_name="dev")
                  .dropna(subset=["dev"]).reset_index(drop=True))
    deviations["iteration"] = deviations["iteration"].astype("int16")
    for column in ("Scenario", "level", "Region", "sector", "entity"):
        deviations[column] = deviations[column].astype("category")

    return deviations[["Scenario", "level", "Region", "Year", "sector", "entity", "iteration",
                       "dev"]]


def lca_cost_convergence_grid(deviations, refscen=specs.LCA_COST_REFERENCE,
                              interval=specs.LCA_COST_INTERVAL):
    """
    Plots how the LCA costs of the coupling frequency runs approach the converged costs, in one
    row per run and one column per way of collecting the parameter combinations whose median is
    drawn: by aggregation level, by region and by model year. Rows therefore differ only in how
    often their run updated the costs while solving, and the band around a median line is the
    interval over the combinations a panel collects, not an uncertainty of the median itself.

    Parameters:
    deviations (DataFrame): Output of lca_cost_deviations.
    refscen (str): Coupling frequency run the costs are normalized by, named on the y axis.
    Default specs.LCA_COST_REFERENCE.
    interval (int): Percentile interval of the bands. Default specs.LCA_COST_INTERVAL.
    """
    runs = sorted(deviations["Scenario"].unique(), key=specs.coupling_frequency_every)
    n_rows, n_cols = len(runs), 3
    ticks = list(range(0, int(deviations["iteration"].max()) + 1, 5))

    levels = sorted(deviations["level"].unique())
    level_colors, level_labels = get_colormap_and_labels([f"LCA cost|{level}" for level in levels])
    regions = sorted(deviations["Region"].unique())
    region_colors, region_labels = get_colormap_and_labels(regions)
    years = sorted(deviations["Year"].unique())
    year_labels = [str(year) for year in years]

    # what each column groups the combinations by, and the names and colors it groups them under
    groups = (
        ("level", dict(zip(levels, level_labels)), level_labels,
         dict(zip(level_labels, level_colors)), "aggregation level"),
        ("Region", dict(zip(regions, region_labels)), region_labels,
         dict(zip(region_labels, region_colors)), "region"),
        ("Year", dict(zip(years, year_labels)), year_labels,
         dict(zip(year_labels, specs.LCA_COST_YEAR_COLORS)), "model year"),
    )

    fig, axes = plt.subplots(n_rows, n_cols, figsize=(3.6 * n_cols + 2.3, 2.4 * n_rows),
                             sharex=True, sharey=True, squeeze=False)
    # the row labels need room on the left, the legends get a column of their own on the right
    beside = 1 - 2.2 / fig.get_figwidth()
    fig.subplots_adjust(left=0.13, right=beside - 0.01, wspace=0.13, hspace=0.32)

    for row, run in enumerate(runs):
        data = deviations.loc[deviations["Scenario"] == run, :]
        for col, (column, names, order, palette, title) in enumerate(groups):
            ax = axes[row][col]
            sns.lineplot(data=data.assign(group=data[column].map(names)), x="iteration",
                         y="dev", hue="group", hue_order=order, palette=palette,
                         estimator="median", errorbar=("pi", interval), ax=ax, legend=False,
                         linewidth=1.2)
            ax.axhline(0, color="black", linewidth=0.8, zorder=2)
            ax.margins(x=0)
            ax.tick_params(labelsize=7)
            ax.set_xlabel("")
            ax.set_ylabel("")
            ax.set_xticks(ticks)
            if row == 0:
                ax.set_title(title, fontsize=9)
            if col == 0:
                ax.set_ylabel(specs.coupling_frequency_title(run), fontsize=8)
            if row == n_rows - 1:
                ax.set_xlabel("iteration", fontsize=8)

    fig.supylabel(f"cost / converged cost in {refscen} − 1", x=0.015)

    # one legend per column, in the free space beside the panels
    legends = (
        [plt.Line2D([], [], color=color, label=label)
         for label, color in zip(level_labels, level_colors)],
        [plt.Line2D([], [], color=color, label=label)
         for label, color in zip(region_labels, region_colors)],
        [plt.Line2D([], [], color=color, label=label)
         for label, color in zip(year_labels, specs.LCA_COST_YEAR_COLORS)],
    )

    for handles, top in zip(legends, (0.985, 0.93, 0.70)):
        fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(beside, top), fontsize=7)

    return fig
