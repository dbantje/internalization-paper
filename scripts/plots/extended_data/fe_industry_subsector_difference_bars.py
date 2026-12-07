"""
Difference in final energy demand relative to the climate action scenario for the four industry
subsectors, one stacked bar panel per subsector in a 4x2 grid, the right column showing the
difference of 2°C+Internalization to 2°C in more detail.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.bars import difference_bar_grid
from plotlib.cli import main


def run(ctx):
    refscen = "2°C"
    scenarios = [s for s in ctx.barplot_scenarios if s != refscen]

    print("Generating FE difference barplots for the industry subsectors...")
    fig = difference_bar_grid(ctx.scenarios, specs.INDUSTRY_SUBSECTOR_VARS, refscen, scenarios,
                              detail_scen="2°C+Internalization",
                              ylabel="Difference in final energy consumption [EJ/yr]",
                              title=f"Difference in final energy demand relative to {refscen}")
    ctx.save(fig, f"fe_difference_industry_subsectors_relative_to_{refscen}_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__)
