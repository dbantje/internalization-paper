"""
Variant of the FE sector difference small multiples with the four industry subsectors combined
into a single Industry panel, leaving a 2x2 grid of stacked bar panels broken down by energy
carrier.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.bars import sector_difference_smallmultiples
from plotlib.cli import main


def run(ctx):
    print("Generating FE sector difference small-multiple plots with combined industry...")
    for clim, comb in specs.CLIMATE_COMBINATIONS:
        fig = sector_difference_smallmultiples(
            ctx.scenarios, specs.FE_SECTOR_VARS_COMBINED_INDUSTRY, clim, comb, n_cols=2,
        )
        ctx.save(fig, f"fe_sector_differences_industry_combined_relative_to_{clim}_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__)
