"""Endpoint impacts by midpoint category, as bar plots and as differences to NPi and 2°C."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.bars import barplots, difference_barplots
from plotlib.cli import main
from plotlib.lca import midpoint_totals


def run(ctx):
    print("Generating stacked endpoint plots...")
    for endpoint in specs.ENDPOINTS:
        pdata, mp_vars = midpoint_totals(ctx.plotted_impacts, endpoint)
        endpoint_print = endpoint.replace(" ", "_")

        fig = barplots(pdata, mp_vars, ctx.barplot_scenarios)
        fig.supylabel(f"{endpoint} impacts")
        fig.suptitle(f"{endpoint} impacts by midpoint category")
        ctx.save(fig, f"stacked_{endpoint_print}_impacts_{ctx.version}.png")

        for refscen in specs.REF_SCENARIOS:
            scenarios = [s for s in ctx.barplot_scenarios if s != refscen]
            fig = difference_barplots(pdata, dict(zip(mp_vars, mp_vars)), refscen=refscen, scenarios=scenarios)
            fig.supylabel(f"Difference in {endpoint} impacts")
            fig.suptitle(f"Difference in {endpoint} impacts by midpoint category")
            ctx.save(fig, f"stacked_{endpoint_print}_impacts_difference_barplots_relative_to_{refscen}_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__)
