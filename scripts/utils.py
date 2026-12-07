import glob
import json
import textwrap

import numpy as np
import pandas as pd
import os

import matplotlib as mpl


# repository root, derived from this file so the scripts do not depend on the
# directory they are started from
REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATA_DIR = os.path.join(REPO_DIR, "data") + os.sep
CACHE_DIR = os.path.join(REPO_DIR, "cache") + os.sep
OUTPUT_DIR = os.path.join(REPO_DIR, "output") + os.sep

# columns of the aggregated_impacts.csv files that are actually needed
IMPACT_COLUMNS = ["level", "REMIND index", "year", "LCIA method", "impact"]

# the index columns of the lca_costs_{level}[_{iteration}].csv files and the value column,
# renamed to the names the collected frame uses: SE prices technologies (all_te), FE prices
# sector-carrier combinations (emi_sectors and all_enty), both into "entity"
LCA_COST_RENAMES = {"ttot": "Year", "all_regi": "Region", "all_te": "entity",
                    "emi_sectors": "sector", "all_enty": "entity", "cost": "Value"}


def read_scenariodata(filepaths, variables=None):
    """
    Reads scenario data from a list of file paths and returns a dictionary of DataFrames.
    
    Parameters:
    filepaths (dict): Dictionary of scenario names and their corresponding file paths
    variables (list): If given, only these variables are kept, which makes reading the
    large .mif files and reshaping the result considerably cheaper.
    
    Returns:
    DataFrame: A DataFrame containing the combined scenario data with
    columns for Variable, Region, Year, and Scenario values.
    """
    dflist = []
    missing = {}
    for k, fp in filepaths.items():
        df = pd.read_csv(fp, sep=";").iloc[:, :-1].drop(columns=["Model", "Unit"])
        if variables is not None:
            wanted = set(variables)
            absent = sorted(wanted.difference(df["Variable"].unique()))
            if absent:
                missing[k] = absent
            df = df[df["Variable"].isin(wanted)]
        df["Scenario"] = k
        dflist.append(df)

    if missing:
        print("Warning: the following variables are missing from the model output:")
        for k, absent in missing.items():
            print(f"\t{k}: {', '.join(absent)}")

    data = pd.concat(dflist, ignore_index=True)
    data = data.melt(id_vars=["Variable", "Region", "Scenario"], var_name="Year", value_name="Value")
    data["Year"] = data["Year"].astype(int)
    data = data.set_index(["Variable", "Region", "Year", "Scenario"])

    return data


def add_combined(data, combinations):
    """
    Adds combined variants of the given variable groups, obtained by summing the components
    of each group.

    Parameters:
    data (DataFrame): Scenario data from read_scenariodata, indexed by Variable, Region,
    Year, Scenario.
    combinations (dict): Mapping the combined variable name to the list of variable names
    to sum into it.

    Returns:
    DataFrame: The data with one additional set of rows per combination.
    """
    combined = []
    for name, components in combinations.items():
        sel = data.loc[pd.IndexSlice[components, :, :, :]]
        sel = sel.groupby(level=["Region", "Year", "Scenario"]).sum().reset_index()
        sel.insert(0, "Variable", name)
        combined.append(sel.set_index(["Variable", "Region", "Year", "Scenario"]))

    return pd.concat([data, *combined])


def add_per_capita(data, variables, population_var="Population"):
    """
    Adds |per capita variants of the given absolute variables, obtained by dividing them
    by population of the same region.

    Parameters:
    data (DataFrame): Scenario data from read_scenariodata, indexed by Variable, Region,
    Year, Scenario.
    variables (list): The absolute variables to divide by population.
    population_var (str): Name of the population variable. Default "Population".

    Returns:
    DataFrame: Wide DataFrame indexed by Variable, Region, Year with one column per scenario.
    """
    sel = data.loc[pd.IndexSlice[variables, :, :, :]].copy().reset_index().pivot(
        index=["Region", "Year", "Scenario"], columns="Variable", values="Value"
    )
    pop_data = data.loc[population_var].copy()["Value"]
    sel = sel.div(pop_data, axis=0).melt(
        ignore_index=False, value_name="Value", var_name="Variable"
    ).reset_index()
    sel["Variable"] = sel["Variable"] + "|per capita"
    sel = sel.set_index(["Variable", "Region", "Year", "Scenario"])
    data = pd.concat([data, sel], axis=0).reset_index()
    data = data.pivot(
        index=["Variable", "Region", "Year"], columns="Scenario", values="Value"
    )

    return data


def method2endpoint(method):
    """
    Converts a ReCiPe 2016 method name to its corresponding endpoint.
    
    Parameters:
    method (str): The ReCiPe 2016 method name
    
    Returns:
    str: The corresponding endpoint
    """
    return method.split(" - ")[1].replace(" only LT", "").replace(" no LT", "")


def method2midpoint(method):
    """
    Converts a ReCiPe 2016 method name to its corresponding midpoint.
    
    Parameters:
    method (str): The ReCiPe 2016 method name
    
    Returns:
    str: The corresponding midpoint
    """
    return method.split(" - ")[2].replace(" only LT", "").replace(" no LT", "").split(":")[0]


def method_timeframe(method):
    """
    Extracts the timeframe from a ReCiPe 2016 method name.
    
    Parameters:
    method (str): The ReCiPe 2016 method name
    
    Returns:
    str: The corresponding timeframe
    """
    if "no LT" in method:
        return "no LT"
    elif "only LT" in method:
        return "only LT"
    else:
        return "unspecified"


def read_global_impact_data(filepaths, add_columns=True, collapse_levels=False):
    """
    Reads impact data from a mapping of scenarios to their aggregated impacts files and
    returns a combined DataFrame.
    
    Parameters:
    filepaths (dict): Dictionary of scenario names and their corresponding
    aggregated_impacts.csv paths
    
    Returns:
    DataFrame: A DataFrame containing the combined impact data with
    columns for Impact Category, Region, Year, and Scenario values.
    """
    dflist = []
    for k, fp in filepaths.items():
        if not os.path.isfile(fp):
            raise FileNotFoundError(f"Aggregated impacts file not found for scenario '{k}' at path: {fp}")
        df = pd.read_csv(fp, usecols=IMPACT_COLUMNS)
        df = df.groupby(["level", "REMIND index", "year", "LCIA method"])["impact"].sum().reset_index()
        df["Scenario"] = k
        df["Region"] = "World"
        dflist.append(df)

    data = pd.concat(dflist, ignore_index=True)
    data = data.rename(columns={"year": "Year", "impact": "Value"})
    
    # add extra columns (assumes ReCiPe 2016 method is used)
    if add_columns:
        data["endpoint"] = data["LCIA method"].apply(method2endpoint)
        data["midpoint"] = data["LCIA method"].apply(method2midpoint)
        data["timeframe"] = data["LCIA method"].apply(method_timeframe)

    if collapse_levels:
        idx_cols = ["Scenario", "Year", "Region"]
        if add_columns:
            idx_cols.extend(["endpoint", "midpoint", "timeframe"])

        data = data.groupby(idx_cols)["Value"].sum().reset_index()

    return data


def lca_cost_files(lcafolder, level):
    """
    The LCA cost files of one aggregation level inside the lca folder of a run, together with
    the coupling iteration they were written for. The file without an iteration number holds
    the costs of the converged solution, which are repeated under the last iteration number.

    Parameters:
    lcafolder (str): Path of the run's lca folder.
    level (str): Aggregation level, "SE" or "FE".

    Returns:
    list: (iteration, path) tuples ordered by iteration, the converged file last.
    """
    prefix = f"lca_costs_{level}"
    found = []
    for path in glob.glob(os.path.join(lcafolder, f"{prefix}*.csv")):
        suffix = os.path.basename(path)[len(prefix):-4]
        if suffix and not (suffix.startswith("_") and suffix[1:].isdigit()):
            continue
        found.append((int(suffix[1:]) if suffix else pd.NA, path))

    return sorted(found, key=lambda entry: (pd.isna(entry[0]), entry[0]))


def read_lca_costs(lcafolders, levels):
    """
    Reads the per-iteration LCA cost additions of the sensitivity runs into one tidy DataFrame.
    The SE files price technologies, the FE files sector-carrier combinations, which end up in
    the same "entity" column while the SE rows leave the "sector" column empty. Runs without
    any cost file of a level are all reported together before the reading aborts.

    Parameters:
    lcafolders (dict): Dictionary of scenario names and the paths of their run's lca folder.
    levels (iterable): Aggregation levels to read, e.g. ("SE", "FE").

    Returns:
    DataFrame: Tidy data with columns Scenario, level, iteration, Year, Region, sector,
    entity and Value.
    """
    dflist = []
    missing = []
    for k, lcafolder in lcafolders.items():
        for level in levels:
            files = lca_cost_files(lcafolder, level)
            if not files:
                missing.append((k, level, os.path.join(lcafolder, f"lca_costs_{level}*.csv")))
                continue
            for iteration, path in files:
                df = pd.read_csv(path).rename(columns=LCA_COST_RENAMES)
                if "sector" not in df:
                    df["sector"] = pd.NA
                df["Scenario"] = k
                df["level"] = level
                df["iteration"] = iteration
                dflist.append(df[["Scenario", "level", "iteration", "Year", "Region",
                                  "sector", "entity", "Value"]])

    if missing:
        # report every one of them at once, as check_impact_paths does for the impacts
        for k, level, pattern in missing:
            print(f"Error: no LCA cost file of level {level} for scenario {k} at {pattern}")
        raise FileNotFoundError(f"{len(missing)} LCA cost files are missing.")

    data = pd.concat(dflist, ignore_index=True)
    for column in ("Scenario", "level", "Region", "sector", "entity"):
        data[column] = data[column].astype("category")
    # the frames are read many times over, so keep them small: the iterations are counted
    # in single digits and the model years fit into 16 bits
    data["iteration"] = data["iteration"].astype("Int16")
    data["Year"] = data["Year"].astype("int16")

    return data


def rename_scenarios(data, renames, column="Scenario"):
    """
    Renames scenario labels in a DataFrame, e.g. to use the same cached impacts under
    a different name in another plot script.

    Parameters:
    data (DataFrame): Data with a scenario column.
    renames (dict): Mapping new names to the names used in the data.
    column (str): Name of the scenario column. Default "Scenario".

    Returns:
    DataFrame: Copy of the data restricted to the renamed scenarios.
    """
    sel = data.loc[data[column].isin(renames.values()), :].copy()
    inverse = {v: k for k, v in renames.items()}
    sel[column] = sel[column].replace(inverse)
    return sel


def _source_stamp(path):
    """Returns the modification time and size of a file, or None if it does not exist."""
    if not os.path.exists(path):
        return None
    stat = os.stat(path)
    return {"mtime": stat.st_mtime, "size": stat.st_size}


def collect_source_stamps(paths):
    """
    Records the modification time and size of each input file, so that a cache entry can
    later be recognized as outdated when one of its sources changed.

    Parameters:
    paths (list): Paths of the input files.

    Returns:
    dict: Mapping each path to its stamp (see _source_stamp).
    """
    return {p: _source_stamp(p) for p in sorted(set(paths))}


def cache_paths(version, cachedir=CACHE_DIR):
    """Returns the paths of the cached datasets and the manifest of a given version."""
    return {
        "scenarios": os.path.join(cachedir, f"scenario_data_{version}.pkl"),
        "impacts": os.path.join(cachedir, f"impacts_{version}.pkl"),
        "no_interventions": os.path.join(cachedir, f"no_interventions_data_{version}.pkl"),
        "ramp": os.path.join(cachedir, f"ramp_data_{version}.pkl"),
        "lca_costs": os.path.join(cachedir, f"lca_costs_{version}.pkl"),
        "manifest": os.path.join(cachedir, f"manifest_{version}.json"),
    }


def write_cache(version, datasets, manifest, cachedir=CACHE_DIR):
    """
    Writes the collected datasets and the manifest to the cache directory.

    Parameters:
    version (str): Version token of the runs.
    datasets (dict): Mapping dataset kind ("scenarios", "impacts", "no_interventions", "ramp",
    "lca_costs") to DataFrames.
    manifest (dict): Metadata describing the provenance of the datasets.
    cachedir (str): Directory of the cache. Default CACHE_DIR.

    Returns:
    dict: The paths written (see cache_paths).
    """
    os.makedirs(cachedir, exist_ok=True)
    paths = cache_paths(version, cachedir)
    for kind, df in datasets.items():
        df.to_pickle(paths[kind])
        print(f"Wrote {paths[kind]} ({len(df)} rows, {os.path.getsize(paths[kind]) / 1e6:.1f} MB)")
    with open(paths["manifest"], "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"Wrote {paths['manifest']}")

    return paths


def load_manifest(version, cachedir=CACHE_DIR):
    """Reads the manifest of a cached version, or None if the version was not collected."""
    path = cache_paths(version, cachedir)["manifest"]
    if not os.path.isfile(path):
        return None
    with open(path) as f:
        return json.load(f)


def check_cache(version, cachedir=CACHE_DIR):
    """
    Warns if any input file of a cached version changed, was removed, or if the cached
    data was created without recording its sources.

    Returns:
    bool: True if the cache is up to date.
    """
    manifest = load_manifest(version, cachedir)
    if manifest is None:
        return False

    outdated = []
    for path, stamp in manifest.get("sources", {}).items():
        if _source_stamp(path) != stamp:
            outdated.append(path)

    if outdated:
        print(f"Warning: cached data for version {version} is outdated, the following input files changed:")
        for path in outdated:
            print(f"\t{path}")
        print(f"Re-run collect_data.py {version} to update the cache.")

    return not outdated


def load_prepared(kind, version, cachedir=CACHE_DIR, check=True):
    """
    Loads a dataset collected earlier by collect_data.py.

    Parameters:
    kind (str): One of the dataset kinds listed in cache_paths.
    version (str): Version token of the runs.
    cachedir (str): Directory of the cache. Default CACHE_DIR.
    check (bool): Whether to warn when the raw input files are newer than the cache.

    Returns:
    DataFrame: The cached dataset.
    """
    path = cache_paths(version, cachedir)[kind]
    if not os.path.isfile(path):
        raise FileNotFoundError(
            f"No cached {kind} data for version {version} at {path}. "
            f"Run 'python collect_data.py {version}' first."
        )
    if check:
        check_cache(version, cachedir)

    data = pd.read_pickle(path)
    print(f"Loaded {path} ({len(data)} rows)")

    return data


def get_colormap_and_labels(names):
    """
    Generates a colormap and labels for a list of names.
    
    Parameters:
    names (list): List of names in the plotting style file.
    
    Returns:
    tuple: A tuple containing the colormap and labels
    """
    mapping = pd.read_csv(DATA_DIR + "plotstyles.csv", sep=";", index_col=0)
    missing = [name for name in names if name not in mapping.index]
    if missing:
        print(f"Some names are not present in the plotting style file. \
              Defaulting to tab20 colormap.")
        tab20_colors = mpl.colormaps["tab20"].colors
        colors = [tab20_colors[i % len(tab20_colors)] for i in range(len(names))]
        labels = names
    else:
        colors = [mapping.loc[name, "color"] for name in names]
        labels = [mapping.loc[name, "legend"] for name in names]

    return colors, labels


def find_most_recent_run(directory, search_pattern):
    """
    Finds the most recent run in a given directory based on the latest timestamp.
    
    Parameters:
    directory (str): The directory to search for runs.
    
    Returns:
    str: The path to the most recent run directory.
    """
    matches = []
    for fp in os.listdir(directory):
        if search_pattern in fp:
            scen = fp.split("_")[0]
            runpath = os.path.join(directory, fp)
            mifpath = os.path.join(runpath, f"REMIND_generic_{scen}.mif")
            if os.path.exists(mifpath):
                matches.append(runpath)

    if len(matches) == 0:
        raise ValueError(f"No runs found in {directory} with pattern {search_pattern}.")

    most_recent = sorted(matches)[-1]
    return os.path.join(directory, most_recent)


def get_mifpath(runfolder):
    """
    Returns the path to the .mif file in a given run folder.
    
    Parameters:
    runfolder (str): The path to the run folder.
    
    Returns:
    str: The path to the .mif file.
    """
    scen = runfolder.split("/")[-1].split("_")[0]
    mifpath = os.path.join(runfolder, f"REMIND_generic_{scen}.mif")
    if not os.path.exists(mifpath):
        raise ValueError(f"No .mif file found in {runfolder}.")
    return mifpath


def fainten(color, fraction=0.6):
    """
    Mixes a color towards white, used to fill the hatched bars of the internalization variants
    while their base scenario keeps the full color.

    Parameters:
    color: Any color matplotlib understands.
    fraction (float): Share of white mixed in. Default 0.6.

    Returns:
    tuple: The fainter color as an RGB tuple.
    """
    r, g, b = mpl.colors.to_rgb(color)

    return tuple(c + (1 - c) * fraction for c in (r, g, b))


def two_dimensions_bar_chart(ax, df, coordsA, coordsB, cmap, grouppad=0.8, ticklabelsB=None, hide_ticks=False,
                             b_label_offset=-0.15):
    xA = np.arange(len(coordsA))
    xB = np.arange(len(coordsB))
    xA, xB = np.meshgrid(xA, xB)
    xA = xA.flatten()
    xB = xB.flatten()
    x = xA + (len(coordsA) + grouppad) * xB

    idx = pd.MultiIndex.from_product([coordsB, coordsA])
    df = df.reindex(idx).copy()

    ticklabels = df.index.get_level_values(1)

    # clip cmap
    cmap = {k: v for k, v in cmap.items() if k in df.columns}

    positive = df.where(df >= 0, 0)
    negative = df.where(df < 0, 0)
    bottom_pos = np.zeros(len(x))
    bottom_neg = np.zeros(len(x))
    for c, color in cmap.items():
        sel = positive[c]
        ax.bar(x, sel, color=color, label=c, width=0.8, bottom=bottom_pos)
        bottom_pos += sel

        sel = negative[c]
        ax.bar(x, sel, color=color, width=0.8, bottom=bottom_neg)
        bottom_neg += sel
    
    if not hide_ticks:
        ax.set_xticks(x, ticklabels)
        ypos = b_label_offset
    else:
        ax.set_xticks([])
        ypos = -0.05
    if ticklabelsB is not None:
        for i, lbl in enumerate(ticklabelsB):
            xpos = x[i*len(coordsA):(i+1)*len(coordsA)].mean()
            ax.text(xpos, ypos, textwrap.fill(lbl, 15), va="top", ha="center", transform=ax.get_xaxis_transform())


def get_linestyles(scenarios):
    """
    Generates a dictionary of linestyles for a list of scenarios.
    
    Parameters:
    scenarios (list): List of scenario names.
    
    Returns:
    dict: A dictionary mapping scenario names to linestyles.
    """
    linestyles = {}
    for scenario in scenarios:
        if "low" in scenario:
            linestyles[scenario] = "dashed"
        elif "high" in scenario:
            linestyles[scenario] = "dotted"
        elif scenario.endswith("*") or "+Internalization" in scenario:
            linestyles[scenario] = "dashed"
        else:
            linestyles[scenario] = "solid"

    return linestyles
