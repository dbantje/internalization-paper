"""
Difference in final energy demand between the combined and the climate action scenarios, as one
stacked bar panel per sector, broken down by energy carrier.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.bars import sector_difference_smallmultiples
from plotlib.cli import main


def run(ctx):
    print("Generating FE sector difference small-multiple plots...")
    for clim, comb in specs.CLIMATE_COMBINATIONS:
        fig = sector_difference_smallmultiples(ctx.scenarios, specs.FE_SECTOR_VARS, clim, comb)
        ctx.save(fig, f"fe_sector_differences_relative_to_{clim}_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__)
