"""Additional total energy system cost relative to the reference, for all scenarios."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.cli import main
from plotlib.lines import line_plot


def run(ctx):
    print("Generating additional energy system cost plot...")
    fig = line_plot(
        ctx.scenarios, specs.ADDITIONAL_ES_COST_VAR, specs.SCEN_CMAP,
        lbl="Additional Energy System Cost [US$2017 billion]",
    )
    ctx.save(fig, f"additional_EScost_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__)
