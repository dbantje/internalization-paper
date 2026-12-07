"""
Waterfall panels of primary and final energy that only mark the total difference between NPi
and the combined scenario with an arrow, and show the two possible sequences of climate action
and internalization in zoomed insets along that arrow.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.cli import main
from plotlib.waterfalls import waterfall_with_decomposition


def run(ctx):
    for variable_dict, name, lbl in [(specs.PE_VARS, "primary_energy", "Primary energy [EJ/yr]"),
                                     (specs.FE_VARS_WATERFALL, "final_energy", "Final energy [EJ/yr]")]:
        print(f"Generating {name} evolution plots with the two separate sequences...")
        for clim, comb in specs.CLIMATE_COMBINATIONS:
            fig = waterfall_with_decomposition(
                ctx.scenarios, variable_dict, "NPi", "NPi+Internalization", clim, comb,
                year=2060, lbl=lbl, two_sequences=True,
            )
            ctx.save(fig, f"{name}_waterfall_two_sequences_{clim}_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__)
