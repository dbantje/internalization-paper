"""
Average change in final energy demand due to internalization, as one stacked bar panel per
sector, broken down by energy carrier, averaged over the two sequences that contain it.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.bars import internalization_average_smallmultiples
from plotlib.cli import main


def run(ctx):
    print("Generating averaged FE sector internalization small-multiple plots...")
    for clim, comb in specs.CLIMATE_COMBINATIONS:
        fig = internalization_average_smallmultiples(ctx.scenarios, specs.FE_SECTOR_VARS, clim, comb)
        ctx.save(fig, f"fe_sector_internalization_average_{clim}_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__)
