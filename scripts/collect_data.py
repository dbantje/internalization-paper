"""
Collects and post-processes the scenario data and the environmental impacts of the runs.

The raw run output is large (about 27 MB per .mif file, about 113 MB per
aggregated_impacts.csv file), so it is read here once, post-processed in the way the
plotting scripts need it, and stored in the cache directory. The plotting scripts then
load those DataFrames through utils.load_prepared instead of touching the raw files,
which makes re-running the plots independent of the expensive data collection.

The .mif files are read from the run folders, the aggregated impacts from the central
LCA output directory (specs.LCA_OUTPUT_DIR), which holds a {version} and a
{version}_noIntervs subfolder with one subfolder per run folder. Runs collected before
the LCA outputs were moved out of the run folders still have them in
lca_reporting[/noIntervs] inside the run folder; use --non-central for those.

The without-interventions twins are only needed for their aggregated impacts, so their model
output stays out of the scenario data, which the plots of the headline scenarios draw in full.
The plots that need a model variable of those runs collect them separately as the "noIntervs"
group, which reads the .mif files of the twin runs into a dataset of their own. Three of the six
twins share their run folder with their parent and are read again here, so that the dataset
carries all six labels without having to know which ones share a run.

The SI sensitivity runs are collected separately, into datasets of their own that the
plots of the headline scenarios never load: "ramp" reads the .mif files of the runs that
vary the temporal ramp of the external costs, "freq" reads the lca_costs_{level}_{iteration}
files of the runs that vary the coupling frequency, which the LCA loop writes into the lca
subfolder of the run folder. These runs have no aggregated impacts, so they are never
looked up in the central LCA output directory.

Usage:
    python collect_data.py v0p8p8 [--plotgroups scenario,LCA,noIntervs,ramp,freq] [--force] [--non-central]
"""

import argparse
import os
import time

import pandas as pd

from utils import *

import plot_specs as specs

# plot group -> cached dataset it writes (see utils.cache_paths)
DATASETS = {"scenario": "scenarios", "LCA": "impacts", "noIntervs": "no_interventions",
            "ramp": "ramp", "freq": "lca_costs"}

# plot group -> scenario labels and run folder patterns of the sensitivity series
SENSITIVITY_PATTERNS = {"ramp": specs.EXTERNAL_COST_RAMP_RUNS, "freq": specs.COUPLING_FREQUENCY_RUNS}


def build_runpaths(version, output_dir=specs.REMIND_OUTPUT_DIR):
    """
    Finds the most recent run folder of every scenario, and of the without-interventions
    twins whose impacts are read from the {version}_noIntervs subfolder of the LCA output.

    Parameters:
    version (str): Version token of the internalization runs.
    output_dir (str): Directory containing the REMIND run folders.

    Returns:
    tuple: runpaths and runpaths_no_interventions, both mapping scenario names to run paths.
    """
    runpaths = {
        scen: find_most_recent_run(output_dir, pattern.format(version=version))
        for scen, pattern in specs.RUN_PATTERNS.items()
    }
    runpaths_no_interventions = {
        scen: find_most_recent_run(output_dir, pattern.format(version=version))
        for scen, pattern in specs.NO_INTERVENTIONS_PATTERNS.items()
    }

    return runpaths, runpaths_no_interventions


def build_sensitivity_runpaths(group, version, output_dir=specs.REMIND_OUTPUT_DIR):
    """
    Finds the run folder of every scenario of one sensitivity series. Missing runs are
    reported together, since a version usually has one series, both, or neither.

    Parameters:
    group (str): Name of the sensitivity plot group, "ramp" or "freq".
    version (str): Version token of the internalization runs.
    output_dir (str): Directory containing the REMIND run folders.

    Returns:
    dict: Mapping scenario labels to run paths. Empty if the version has none of the runs.
    """
    runpaths, missing = {}, []
    for scen, pattern in SENSITIVITY_PATTERNS[group].items():
        try:
            runpaths[scen] = find_most_recent_run(output_dir, pattern.format(version=version))
        except ValueError:
            missing.append(scen)

    if missing:
        print(f"Warning: no {group} runs found for version {version}: {', '.join(missing)}")

    return runpaths


def impact_filepath(scen, runpath, version, lca_dir=specs.LCA_OUTPUT_DIR, non_central=False):
    """
    Path of the aggregated impacts file that belongs to a scenario and run path.

    Parameters:
    scen (str): Scenario label; the without-interventions twins end in "*".
    runpath (str): Path of the REMIND run folder of that scenario.
    version (str): Version token of the internalization runs.
    lca_dir (str): Directory of the central LCA outputs.
    non_central (bool): Read the impacts from the run folder instead of the central
    directory, as it was done before the LCA outputs were collected centrally.

    Returns:
    str: Path of the aggregated_impacts.csv file.
    """
    if non_central:
        lca_folder = "lca_reporting_noIntervs" if scen.endswith("*") else "lca_reporting"
        return os.path.join(runpath, lca_folder, "aggregated_impacts.csv")

    version_folder = f"{version}_noIntervs" if scen.endswith("*") else version
    run_name = os.path.basename(runpath.rstrip(os.sep))
    return os.path.join(lca_dir, version_folder, run_name, "aggregated_impacts.csv")


def check_impact_paths(impact_paths, non_central=False):
    """
    Reports every missing aggregated impacts file at once, so that a run whose LCA output
    is missing is noticed before the expensive reading of the other files starts.
    """
    missing = {scen: fp for scen, fp in impact_paths.items() if not os.path.isfile(fp)}
    if not missing:
        return

    print("Error: no aggregated impacts file found for these scenarios:")
    for scen, fp in missing.items():
        print(f"\t{scen}: {fp}")

    if not non_central:
        for folder in sorted({os.path.dirname(os.path.dirname(fp)) for fp in missing.values()}):
            if not os.path.isdir(folder):
                print(f"\t{folder} does not exist. Use --non-central if the LCA outputs of "
                      "this version are still inside the run folders.")
                break

    raise FileNotFoundError(f"{len(missing)} aggregated impacts files are missing.")


def collect_scenarios(filepaths, variables=None):
    """Reads the model output of all runs, builds the combined variables and derives the per-capita variables."""
    print(f"Reading scenario data of {len(filepaths)} runs"
          f"{' (' + str(len(variables)) + ' variables selected)' if variables is not None else ' (all variables)'}...")
    data = read_scenariodata(filepaths, variables=variables)

    print("Adding combined variables...")
    data = add_combined(data, specs.ES_COMBINATIONS)

    print("Adding per capita variables...")
    return add_per_capita(data, specs.ABS_VARIABLES + list(specs.ES_COMBINATIONS))


def collect_impacts(impact_paths):
    """
    Reads the aggregated impacts of all runs. Every impacts file is read exactly once, also
    for the scenarios that are only needed as without-interventions twins of another run.
    """
    print(f"Reading aggregated impacts of {len(impact_paths)} runs...")
    return read_global_impact_data(impact_paths, collapse_levels=True)


def collect_lca_costs(lcafolders):
    """
    Reads the LCA cost additions of all coupling iterations of the sensitivity runs, for both
    aggregation levels.
    """
    print(f"Reading LCA costs of {len(lcafolders)} runs "
          f"({' and '.join(specs.LCA_COST_LEVELS)} levels, every iteration)...")
    return read_lca_costs(lcafolders, specs.LCA_COST_LEVELS)


def run_source_files(runs):
    """
    Every raw input file recorded for the runs, so that the cache notices when one of them
    changed. The lca_costs entry lists the per-iteration files of a run instead of one path.
    """
    files = []
    for entry in runs.values():
        for key in ("mif", "impacts", "lca_costs"):
            value = entry.get(key)
            if value is not None:
                files.extend(value if isinstance(value, list) else [value])

    return files


def build_manifest(version, runs, sensitivity_runs, plotting_groups, variables, datasets, lca_source):
    """
    Describes the collected data and the raw files it was derived from. The sensitivity runs
    are recorded with the other runs, but only the runs of the headline scenarios are listed
    as scenarios, since only those are plotted with their own color. Metadata describing the
    model output and the aggregated impacts is left out when neither of the two groups that
    read them was collected.
    """
    all_runs = {**runs, **sensitivity_runs}
    manifest = {
        "version": version,
        "created": time.strftime("%Y-%m-%d %H:%M:%S"),
        "plotgroups": plotting_groups,
        "collected": sorted(datasets.keys()),
        "scenarios": list(specs.RUN_PATTERNS.keys()),
        "runs": all_runs,
        "lca_source": lca_source,
        "sources": collect_source_stamps(run_source_files(all_runs)),
    }
    if runs:
        manifest["scenarios_with_no_interventions"] = list(runs.keys())
    if {"scenario", "noIntervs", "ramp"} & set(plotting_groups):
        manifest["n_variables"] = len(variables) if variables is not None else "all"

    return manifest


def merge_manifest(previous, current):
    """
    Combines a freshly written manifest with the one of an earlier, partial collection of the
    same version, so that the runs and input files of the groups that were not collected again
    are still recorded and still noticed when they change.

    Parameters:
    previous (dict): Manifest of the cache as it is, or None if the version is new.
    current (dict): Manifest describing the data collected just now.

    Returns:
    dict: The manifest to write.
    """
    if not previous:
        return current

    merged = {**previous, **current}
    # the group and dataset lists accumulate, in the order the plot groups are known
    merged["plotgroups"] = [group for group in DATASETS if group in
                            set(previous.get("plotgroups", [])) | set(current["plotgroups"])]
    merged["collected"] = sorted(set(previous.get("collected", [])) | set(current["collected"]))
    merged["runs"] = {**previous.get("runs", {}), **current["runs"]}
    merged["sources"] = {**previous.get("sources", {}), **current["sources"]}

    return merged


def verify_against_cache(version, datasets, cachedir):
    """Compares freshly collected data with the cached data, without writing anything."""
    paths = cache_paths(version, cachedir)
    all_equal = True
    for kind, data in datasets.items():
        if not os.path.isfile(paths[kind]):
            print(f"{kind}: nothing cached, cannot verify.")
            all_equal = False
        else:
            equal = pd.read_pickle(paths[kind]).equals(data)
            print(f"{kind}: cached data is {'identical' if equal else 'DIFFERENT'}")
            all_equal = all_equal and equal

    return all_equal


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Collect and post-process data of the internalization scenarios.")

    parser.add_argument('version', type=str, help="Version of the internalization scenarios to collect.")
    parser.add_argument('--plotgroups', type=str,
        help=f"Which datasets to collect. Options: {', '.join(DATASETS)}",
        default="scenario,LCA,noIntervs")
    parser.add_argument('--cachedir', type=str, default=CACHE_DIR, help="Directory of the cache.")
    parser.add_argument('--force', action='store_true', help="Collect again even if an up-to-date cache exists.")
    parser.add_argument('--all-variables', action='store_true',
        help="Store every variable of the model output instead of only the ones the plots use.")
    parser.add_argument('--verify', action='store_true',
        help="Compare the freshly collected data with the cached data instead of writing it.")
    parser.add_argument('--non-central', action='store_true',
        help=f"Read the aggregated impacts from lca_reporting[/noIntervs] inside the run "
             f"folders instead of the central LCA outputs in {specs.LCA_OUTPUT_DIR}.")

    args = parser.parse_args()

    print(f"Collecting data of internalization scenarios for version: {args.version}")

    plotting_groups = [group.strip() for group in args.plotgroups.split(",")]

    unknown_groups = [group for group in plotting_groups if group not in DATASETS]
    if unknown_groups:
        raise SystemExit(f"Unknown plot group(s): {', '.join(unknown_groups)}. "
                         f"Options: {', '.join(DATASETS)}.")

    manifest = load_manifest(args.version, args.cachedir)
    if manifest is not None and not (args.force or args.verify):
        cached_groups = set(manifest.get("plotgroups", []))
        if set(plotting_groups) <= cached_groups and check_cache(args.version, args.cachedir):
            print(f"Cache of version {args.version} is up to date. Use --force to collect again.")
            raise SystemExit(0)

    # the scenario, impact and without-interventions datasets are built from the same run
    # folders, so those are looked up whenever one of the three groups is collected
    if {"scenario", "LCA", "noIntervs"} & set(plotting_groups):
        runpaths, runpaths_no_interventions = build_runpaths(args.version)
        runpaths_all = {**runpaths, **runpaths_no_interventions}
    else:
        runpaths, runpaths_no_interventions, runpaths_all = {}, {}, {}

    filepaths = {scen: get_mifpath(runpath) for scen, runpath in runpaths.items()}
    # the model output of the twins is only read for the noIntervs dataset, and three of the six
    # twins share their run folder with their parent, whose .mif file is then read twice
    filepaths_no_interventions = {
        scen: get_mifpath(runpath) for scen, runpath in runpaths_no_interventions.items()
    } if "noIntervs" in plotting_groups else {}
    model_filepaths = {**filepaths, **filepaths_no_interventions}

    lca_source = "run folders (lca_reporting)" if args.non_central else specs.LCA_OUTPUT_DIR

    if runpaths_all:
        print("Found run folders:")
        for scen, runpath in runpaths_all.items():
            print(f"\t{scen}: {runpath}")
    if "LCA" in plotting_groups:
        print(f"Reading aggregated impacts from: {lca_source}")

    impact_paths = {
        scen: impact_filepath(scen, runpath, args.version, non_central=args.non_central)
        for scen, runpath in runpaths_all.items()
    }
    # only needed if the impacts are collected, but the paths are recorded in the manifest
    # either way, so that later cache checks notice a replaced or deleted LCA output.
    if "LCA" in plotting_groups:
        check_impact_paths(impact_paths, non_central=args.non_central)

    runs = {}
    for scen, runpath in runpaths_all.items():
        runs[scen] = {"runpath": runpath, "impacts": impact_paths[scen]}
        if scen in model_filepaths:
            runs[scen]["mif"] = model_filepaths[scen]

    sensitivity_runs = {}
    sensitivity_filepaths = {}      # ramp series: the .mif files of the runs
    sensitivity_lcafolders = {}     # frequency series: the lca subfolder of the runs
    for group in (group for group in plotting_groups if group in SENSITIVITY_PATTERNS):
        runpaths_group = build_sensitivity_runpaths(group, args.version)
        if not runpaths_group:
            raise SystemExit(f"Version {args.version} has no {group} runs to collect.")

        print(f"Found {group} run folders:")
        for scen, runpath in runpaths_group.items():
            print(f"\t{scen}: {runpath}")

        if group == "ramp":
            sensitivity_filepaths = {scen: get_mifpath(runpath) for scen, runpath in runpaths_group.items()}
            for scen, runpath in runpaths_group.items():
                sensitivity_runs[scen] = {"runpath": runpath, "mif": sensitivity_filepaths[scen]}
        else:
            sensitivity_lcafolders = {scen: os.path.join(runpath, "lca")
                                      for scen, runpath in runpaths_group.items()}
            for scen, lcafolder in sensitivity_lcafolders.items():
                sensitivity_runs[scen] = {
                    "runpath": runpaths_group[scen],
                    "lca_costs": [path for level in specs.LCA_COST_LEVELS
                                  for _, path in lca_cost_files(lcafolder, level)],
                }

    variables = None if args.all_variables else specs.ALL_PLOT_VARIABLES

    datasets = {}
    start = time.time()

    if "scenario" in plotting_groups:
        datasets[DATASETS["scenario"]] = collect_scenarios(filepaths, variables=variables)

    if "LCA" in plotting_groups:
        datasets[DATASETS["LCA"]] = collect_impacts(impact_paths)

    if "noIntervs" in plotting_groups:
        datasets[DATASETS["noIntervs"]] = collect_scenarios(filepaths_no_interventions,
                                                            variables=variables)

    if "ramp" in plotting_groups:
        datasets[DATASETS["ramp"]] = collect_scenarios(sensitivity_filepaths, variables=variables)

    if "freq" in plotting_groups:
        datasets[DATASETS["freq"]] = collect_lca_costs(sensitivity_lcafolders)

    if args.verify:
        raise SystemExit(0 if verify_against_cache(args.version, datasets, args.cachedir) else 1)

    manifest = merge_manifest(manifest, build_manifest(
        args.version, runs, sensitivity_runs, plotting_groups, variables, datasets, lca_source))
    write_cache(args.version, datasets, manifest, args.cachedir)

    print(f"Collected {', '.join(datasets.keys())} data in {time.time() - start:.0f} s.")
