"""Primary energy by energy carrier, stacked over time for every scenario."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.areas import area_plot
from plotlib.cli import main


def run(ctx):
    print("Generating primary energy area plots...")
    fig = area_plot(ctx.scenarios, specs.PE_VARS)
    fig.supylabel("Primary energy [EJ/yr]")
    fig.suptitle("Primary energy by energy carrier")
    ctx.save(fig, f"primary_energy_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__)
