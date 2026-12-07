"""
Final energy demand of the industry subsectors over time, as one stacked bar per year and
energy carrier: the scenarios are the rows, the subsectors the columns of the grid.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.bars import sector_carrier_barplots
from plotlib.cli import main


def run(ctx):
    print("Generating final energy by industry subsector and energy carrier plots...")
    fig = sector_carrier_barplots(ctx.scenarios, specs.INDUSTRY_SUBSECTOR_VARS, specs.SCEN_ORDER)
    ctx.save(fig, f"fe_industry_subsector_carriers_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__)
