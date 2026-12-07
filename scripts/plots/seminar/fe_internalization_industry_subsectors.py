"""
The effect the internalization of the non-climate damages has on the final energy demand of the
four industry subsectors of the 2°C scenario: the detail panels of the industry subsector
difference plot (extended_data/fe_industry_subsector_difference_bars) as one figure of their own,
one panel per subsector with a legend of the carriers those subsectors use.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.bars import difference_detail_plot
from plotlib.cli import main

DETAIL_SCEN = "2°C+Internalization"
REFSCEN = "2°C"
TITLE = f"Effect of internalization on the {REFSCEN} scenario\n" \
        f"({DETAIL_SCEN} minus {REFSCEN})"
YLABEL = "Difference in final energy [EJ/yr]"


def run(ctx):
    if DETAIL_SCEN not in ctx.scenarios.columns:
        print(f"No data for {DETAIL_SCEN}, skipping.")
        return

    print("Generating industry subsector FE internalization detail plot...")
    fig = difference_detail_plot(ctx.scenarios, specs.INDUSTRY_SUBSECTOR_VARS, REFSCEN,
                                 DETAIL_SCEN, ncols=2, title=TITLE, ylabel=YLABEL)
    # align_left: the legend hangs beside the panels, so the crop has to start at its pad for
    # it to be drawn where the routine placed it (see plotlib.cli.fit_left)
    ctx.save(fig, f"fe_internalization_relative_to_{REFSCEN}_industry_subsectors"
                  f"_{ctx.version}.png", align_left=True)


if __name__ == "__main__":
    main(run, __doc__)
