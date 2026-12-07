import argparse
import os
import subprocess
import tempfile

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Patch

from utils import *

from internalizer.utils import inflate_dollars

OUTPUT_DIR = "../output/"
RUNS_DIR = "/p/tmp/davidba/internalization_develop/remind/output"

NONCO2_COMPONENTS = [
    "Investment Cost w/ Adj Cost",
    "Fuel Cost",
    "Second Fuel Cost",
    "OMF Cost",
    "OMV Cost",
    "Storage Cost w/ Adj Cost",
    "Grid Cost w/ Adj Cost",
    "CCS Cost w/ Adj Cost",
    "Curtailment Cost",
    "Other Fuel Cost",
]

ELEC_CARRIERS = {"elec", "electricity", "seel"}

AGGREGATE_REGIONS = ["GLO"]

COST_COLORS = {"LCOE": "#4C72B0", "EEC": "#DD8452", "CO2 Cost": "#4F4F4F"}


def load_costs(runpath, scen):
    """Loads LCOE and EEC cost data, returning one tidy table with a cost component column."""
    lcoes = pd.read_csv(os.path.join(runpath, f"REMIND_LCOE_{scen}.csv"), sep=";")
    lcoes = lcoes[lcoes["type"] == "average"].copy()
    lcoes["value"] = lcoes["value"] * inflate_dollars(2015, 2017)

    nonCO2 = lcoes[lcoes["cost"].isin(NONCO2_COMPONENTS)]
    nonCO2 = nonCO2.groupby(["region", "period", "tech"])["value"].sum().reset_index()
    nonCO2["cost"] = "LCOE"

    CO2costs = lcoes[lcoes["cost"] == "CO2 Cost"][["region", "period", "tech", "value"]].copy()
    CO2costs["cost"] = "CO2 Cost"

    eecs = pd.read_csv(os.path.join(runpath, "lca", "lca_costs_SE.csv"))
    eecs = eecs.rename(columns={"all_regi": "region", "ttot": "period", "all_te": "tech", "cost": "value"})
    eecs["value"] = eecs["value"] * 3.6
    eecs["cost"] = "EEC"

    return pd.concat([nonCO2, CO2costs, eecs], ignore_index=True)


def load_prodvolumes(runpath):
    """Reads secondary energy production volumes (vm_prodSE) from fulldata.gdx as region weights."""
    gdxpath = os.path.join(runpath, "fulldata.gdx")
    fd, tmpcsv = tempfile.mkstemp(suffix=".csv")
    os.close(fd)
    try:
        subprocess.run(
            ["gdxdump", gdxpath, f"output={tmpcsv}", "symb=vm_prodSE", "format=csv"],
            check=True,
        )
        prod = pd.read_csv(tmpcsv)
    finally:
        os.unlink(tmpcsv)

    # vm_prodSE has two all_enty index columns (input, output carrier);
    # pandas disambiguates the duplicate as all_enty / all_enty.1
    entycols = [c for c in prod.columns if c == "all_enty" or c.startswith("all_enty.")]
    prod = prod.rename(columns={entycols[-1]: "carrier"})
    prod = prod.rename(columns={"all_regi": "region", "all_te": "tech", "tall": "period", "Val": "value"})
    prod["period"] = pd.to_numeric(prod["period"]).astype(int)

    selected = prod[prod["carrier"].isin(ELEC_CARRIERS)]
    if selected.empty:
        print(f"Warning: no electricity carrier rows found in vm_prodSE, found: {sorted(prod['carrier'].unique())}")
        print("Using production of all carriers as weights.")
        selected = prod

    weights = selected.groupby(["region", "period", "tech"])["value"].sum().reset_index(name="weight")
    return weights


def weighted_region_average(costs, weights, techs):
    """Averages costs over regions, weighted by production volumes of each technology."""
    sel = costs[costs["tech"].isin(techs) & ~costs["region"].isin(AGGREGATE_REGIONS)]
    sel = sel.merge(weights, on=["region", "period", "tech"])
    sel["wv"] = sel["value"] * sel["weight"]
    agg = sel.groupby(["tech", "period", "cost"]).agg(wvsum=("wv", "sum"), wsum=("weight", "sum")).reset_index()
    agg["value"] = agg["wvsum"] / agg["wsum"]
    return agg[["tech", "period", "cost", "value"]]


def make_plot(averaged, techs, outpath):
    """Creates a 2 x M grid of stacked cost-over-time plots, one per technology."""
    ncols = max(1, (len(techs) + 1) // 2)
    nrows = 2 if len(techs) > 1 else 1
    fig, axes = plt.subplots(nrows, ncols, figsize=(3.5 * ncols, 2.5 * nrows), squeeze=False, sharey=True)
    axes = axes.flatten()

    for ax, tech in zip(axes, techs):
        sub = averaged[averaged["tech"] == tech]
        sub = sub.pivot(index="period", columns="cost", values="value")
        sub.index = sub.index.astype(int)
        sub = sub.reindex(columns=list(COST_COLORS)).fillna(0).sort_index()
        sub.plot.bar(ax=ax, stacked=True, color=[COST_COLORS[c] for c in sub.columns], legend=False, rot=90)

        ax.set_title(tech)
        ax.tick_params(axis="x", labelrotation=90, labelsize=8)
        ax.set_xlabel(None)

    for ax in axes[len(techs):]:
        ax.axis("off")

    handles = [Patch(facecolor=color) for color in COST_COLORS.values()]
    fig.legend(handles, COST_COLORS.keys(), loc="upper center", ncol=len(COST_COLORS), bbox_to_anchor=(0.5, -0.02))
    fig.supylabel("USD per MWh (2017)")
    fig.supxlabel("Year")
    fig.tight_layout()
    fig.savefig(outpath, dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Plot technology costs stacked by component over time, averaged over regions by production volume.")
    parser.add_argument("version", type=str, help="Version of the combined scenario run to process.")
    parser.add_argument("--techs", nargs="+", default=["spv", "windon", "ngcc", "igcc"],
                        help="Technologies to plot.")
    parser.add_argument("--yearrange", type=int, nargs=2, default=None, metavar=("START", "END"),
                        help="Restrict plotted years to this inclusive range.")
    args = parser.parse_args()

    runpath = find_most_recent_run(RUNS_DIR, f"combined-{args.version}")
    scen = runpath.split("/")[-1].split("_")[0]
    print(f"Using run: {runpath}")

    costs = load_costs(runpath, scen)
    weights = load_prodvolumes(runpath)

    averaged = weighted_region_average(costs, weights, args.techs)
    if args.yearrange:
        averaged = averaged[(averaged["period"] >= args.yearrange[0]) & (averaged["period"] <= args.yearrange[1])]

    make_plot(averaged, args.techs, OUTPUT_DIR + f"tech_costs_{args.version}.png")
    print(f"Saved plot to {OUTPUT_DIR}tech_costs_{args.version}.png")
