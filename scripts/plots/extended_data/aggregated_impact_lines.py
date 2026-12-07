"""Aggregated endpoint impacts over time, summed over all midpoint categories."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.cli import main
from plotlib.lca import endpoint_totals
from plotlib.lines import line_plot


def run(ctx):
    print("Generating aggregated endpoint plots...")
    pdata = endpoint_totals(ctx.plotted_impacts)
    for endpoint in specs.ENDPOINTS:
        fig = line_plot(pdata, endpoint, specs.SCEN_CMAP, lbl=f"Aggregated {endpoint} impacts")
        endpoint_print = endpoint.replace(" ", "_")
        ctx.save(fig, f"aggregated_{endpoint_print}_impacts_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__)
