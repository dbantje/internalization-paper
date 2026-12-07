"""
Change in final energy demand through internalization for all of industry, with the energy
carriers summed over the four subsectors.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.bars import internalization_difference_barplot_series
from plotlib.cli import main


def run(ctx):
    stacks = {}
    for var in specs.FE_SECTOR_VARS_COMBINED_INDUSTRY["Industry"]:
        stacks.setdefault(specs.fe_carrier_key(var), []).append(var)
    stacks = {carrier: stacks[carrier] for carrier in specs.CARRIER_ORDER if carrier in stacks}

    print("Generating FE internalization difference barplots in sector industry ...")
    internalization_difference_barplot_series(
        ctx, stacks=stacks,
        ylabel="Change through internalization of final energy consumption [EJ/yr]",
        title="Change in final energy demand in industry through internalization",
        filename_prefix="fe_internalization_difference_industry_barplots",
    )


if __name__ == "__main__":
    main(run, __doc__)
