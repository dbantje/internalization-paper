"""LCA costs over the iterations of the runs that vary how often the coupling updates them."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.cli import main
from plotlib.lca import lca_cost_convergence_grid, lca_cost_deviations


def run(ctx):
    if "lca_costs" not in ctx.manifest.get("collected", []):
        print(f"No coupling frequency data collected for version {ctx.version}, skipping.")
        return

    deviations = lca_cost_deviations(ctx.lca_costs)
    fig = lca_cost_convergence_grid(deviations)
    fig.suptitle(
        "LCA costs over the iterations of the coupled runs, divided by the converged costs\n"
        f"lines: median of the parameter combinations of a panel, bands: "
        f"{specs.LCA_COST_INTERVAL}% interval of them",
        fontsize=9,
    )
    ctx.save(fig, f"lca_cost_convergence_relative_to_{specs.LCA_COST_REFERENCE}_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__)
