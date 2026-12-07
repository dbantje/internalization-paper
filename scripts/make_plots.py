"""
Runs the plotting scripts of one or more plot groups.

Usage:
    python make_plots.py main v0p8p8
    python make_plots.py main,SI v0p8p8 [--only emissions,fe_barplots]
    python make_plots.py all v0p8p8 [--list] [--all] [--year 2050] [--cachedir DIR] [--outdir DIR]

The plot groups are the subfolders of plots/: main, extended_data, SI, seminar and testing, or
"all" for every script. Each script is a standalone plot that can also be started on its own, e.g.
'python plots/main/emissions.py v0p8p8'.
"""

import argparse
import importlib.util
import os
import sys
import traceback

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_DIR)

import matplotlib

# the plots are only saved as files, so no display is needed
matplotlib.use("Agg")

from plotlib.cli import PlotContext
from utils import CACHE_DIR, OUTPUT_DIR

PLOTS_DIR = os.path.join(SCRIPTS_DIR, "plots")

ALL_GROUPS = "all"


def plot_groups():
    """The plot groups, i.e. the subfolders of plots/."""
    return sorted(
        folder for folder in os.listdir(PLOTS_DIR)
        if os.path.isdir(os.path.join(PLOTS_DIR, folder)) and not folder.startswith((".", "__"))
    )


def plot_scripts(group):
    """The names of the plot scripts of one group, in the order they are run."""
    groupdir = os.path.join(PLOTS_DIR, group)

    return sorted(
        name[:-3] for name in os.listdir(groupdir)
        if name.endswith(".py") and not name.startswith("_")
    )


def load_script(group, name):
    """Imports plots/<group>/<name>.py, whose own import of the shared modules works because the
    scripts directory is on sys.path."""
    path = os.path.join(PLOTS_DIR, group, f"{name}.py")
    module_name = f"plots_{group}_{name}"
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)

    return module


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)

    parser.add_argument('groups', type=str,
        help=f"Comma-separated plot groups to run, or '{ALL_GROUPS}'. "
             f"Options: {ALL_GROUPS}, {', '.join(plot_groups())}.")
    parser.add_argument('version', type=str, help="Version of the internalization scenarios to plot.")
    parser.add_argument('--only', type=str, default="",
        help="Comma-separated names of the scripts to run, instead of all of them.")
    parser.add_argument('--list', action='store_true',
        help="Only list the plots of the selected groups.")
    parser.add_argument('--all', action='store_true', dest='all_scenarios',
        help="Whether to plot all scenarios in bar plots.")
    parser.add_argument('--year', type=int, default=None, help="Year of the single-year plots.")
    parser.add_argument('--cachedir', type=str, default=CACHE_DIR,
        help="Directory of the data collected by collect_data.py.")
    parser.add_argument('--outdir', type=str, default=OUTPUT_DIR,
        help="Directory of the plots, which get their plot group's subfolder in it.")

    args = parser.parse_args()

    groups = plot_groups() if args.groups == ALL_GROUPS else [g.strip() for g in args.groups.split(",")]

    unknown_groups = [group for group in groups if group not in plot_groups()]
    if unknown_groups:
        raise SystemExit(
            f"Unknown plot group(s): {', '.join(unknown_groups)}. "
            f"Options: {ALL_GROUPS}, {', '.join(plot_groups())}."
        )

    if args.list:
        for group in groups:
            print(f"{group}:")
            for name in plot_scripts(group):
                print(f"\t{name}")
        raise SystemExit(0)

    only = [name.strip() for name in args.only.split(",") if name.strip()]
    selected = [(group, name) for group in groups for name in plot_scripts(group)]
    if only:
        missing = [name for name in only if name not in {name for _, name in selected}]
        if missing:
            raise SystemExit(f"No plot script named: {', '.join(missing)}.")
        selected = [(group, name) for group, name in selected if name in only]

    # figures are drawn in memory, so that the scripts also run without a display
    ctx = PlotContext(args.version, cachedir=args.cachedir, outdir=args.outdir,
                      all_scenarios=args.all_scenarios, args=args)
    print(f"Plotting {len(selected)} plot(s) of group(s) {', '.join(groups)} for version: {args.version}")
    _ = ctx.manifest  # fails early, pointing at collect_data.py, if the version was never collected

    failed = []
    for group, name in selected:
        print(f"\n{'-' * 70}\n{group}/{name}\n{'-' * 70}")
        ctx.group = group
        try:
            load_script(group, name).run(ctx)
        except Exception:
            traceback.print_exc()
            failed.append(f"{group}/{name}")

    if failed:
        raise SystemExit(f"Plots failed: {', '.join(failed)}")

    print(f"\nWrote {len(selected)} plot(s) to {ctx.outdir}, one subfolder per plot group.")
