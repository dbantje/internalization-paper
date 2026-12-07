"""Difference in primary energy by energy carrier over time, relative to NPi."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.areas import area_difference_plot
from plotlib.cli import main


def run(ctx):
    print("Generating primary energy difference plot...")
    fig = area_difference_plot(ctx.scenarios, specs.PE_VARS, refscen="NPi")
    fig.supylabel("Difference in primary energy [EJ/yr]")
    fig.suptitle("Difference in primary energy by energy carrier")
    ctx.save(fig, f"primary_energy_difference_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__)
