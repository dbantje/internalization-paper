"""
The effect the internalization of the non-climate damages has on the final energy demand of the
2°C scenario, one figure per sector: the detail panels of the combined FE difference plot
(main/fe_difference_combined) broken out into focussed figures, each with a legend of only the
energy carriers that sector uses.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.bars import difference_detail_plot
from plotlib.cli import main

SECTORS = ["Buildings", "Industry", "Transport"]
DETAIL_SCEN = "2°C+Internalization"
REFSCEN = "2°C"
TITLE = f"Effect of internalization on the {REFSCEN} scenario\n" \
        f"({DETAIL_SCEN} minus {REFSCEN})"
YLABEL = "Difference in final energy [EJ/yr]"


def run(ctx):
    if DETAIL_SCEN not in ctx.scenarios.columns:
        print(f"No data for {DETAIL_SCEN}, skipping.")
        return

    print("Generating per-sector FE internalization detail plots...")
    for sector in SECTORS:
        fig = difference_detail_plot(
            ctx.scenarios, {sector: specs.FE_SECTOR_VARS_COMBINED_INDUSTRY[sector]},
            REFSCEN, DETAIL_SCEN, title=TITLE, ylabel=YLABEL,
            figsize=(5.2, 3.6), legend_gap=0.06,
        )
        # align_left: the legend hangs beside the panels, so the crop has to start at its pad for
        # it to be drawn where the routine placed it (see plotlib.cli.fit_left)
        ctx.save(fig, f"fe_internalization_relative_to_{REFSCEN}_{sector}_{ctx.version}.png",
                 align_left=True)


if __name__ == "__main__":
    main(run, __doc__)
