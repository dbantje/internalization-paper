"""CO2 emissions of all scenarios over time."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.cli import main
from plotlib.lines import line_plot


def run(ctx):
    print("Generating emissions plot...")
    conv_factor = 1e-3  # convert MtCO2 to GtCO2
    fig = line_plot(
        ctx.scenarios, specs.EMISSIONS_VAR, specs.SCEN_CMAP,
        lbl="CO2 Emissions [GtCO2/yr]", conv_factor=conv_factor, add_zero_line=True,
        bands=specs.internalization_pairs(ctx.scenarios.columns),
        delta_arrows=specs.internalization_pairs(ctx.scenarios.columns), delta_unit=" Gt",
    )
    ctx.save(fig, f"emissions_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__)
