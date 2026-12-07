"""Consumption loss relative to the reference consumption, for all scenarios."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.cli import main
from plotlib.lines import line_plot


def run(ctx):
    print("Generating consumption loss plot...")
    fig = line_plot(
        ctx.scenarios, specs.CONSUMPTION_LOSS_VAR, specs.SCEN_CMAP,
        lbl="Consumption Loss rel. to NPi [%]",
    )
    ctx.save(fig, f"consumption_loss_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__)
