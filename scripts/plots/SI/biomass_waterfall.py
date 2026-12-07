"""
Waterfall panels of the biomass feedstocks the biomass primary energy is produced from, with the
same steps and layout as the primary and final energy ones of plots/main/energy_waterfall.py (see
plotlib.waterfalls.waterfall_with_decomposition), so that the biomass bar of those figures can be
read one level further.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.cli import main
from plotlib.waterfalls import waterfall_with_decomposition


def run(ctx):
    # the feedstocks are only in a cache collected after they were added to ALL_PLOT_VARIABLES
    missing = [var for var in specs.BIOMASS_VARS_WATERFALL
               if var not in set(ctx.scenarios.index.get_level_values("Variable"))]
    if missing:
        print(f"No biomass feedstock data collected for version {ctx.version}, skipping. "
              f"Run collect_data.py {ctx.version} --plotgroups scenario --force to get "
              f"{len(missing)} variables.")
        return

    print("Generating biomass feedstock waterfall plots...")
    for clim, comb in specs.CLIMATE_COMBINATIONS:
        fig = waterfall_with_decomposition(
            ctx.scenarios, specs.BIOMASS_VARS_WATERFALL, "NPi", "NPi+Internalization", clim, comb,
            year=2060, lbl="Biomass primary energy [EJ/yr]",
        )
        ctx.save(fig, f"biomass_waterfall_{clim}_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__)
