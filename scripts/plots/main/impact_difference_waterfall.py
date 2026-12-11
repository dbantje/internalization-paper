"""
Waterfall charts of the aggregated impacts per endpoint, comparing single scenarios to one reference
run rather than chaining the differences between them: the first bar is NPi* in the base year, every
other bar a scenario of the plot year, and each bar shows the absolute difference of its midpoint
categories to the impacts NPi* causes in the plot year. That reference is the zero the bars stand
on, so it has no bar of its own and the categories of a bar can rise above and fall below it.

Like the impact waterfalls that decompose the difference to a combined scenario into steps, these
take the climate change impacts of the compared runs from their greenhouse gas emissions
(specs.GHG_VAR) and the characterization factors of climate change (specs.GHG_CLIMATE_CF), so that
the endpoints are shown with climate change included.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.cli import add_year_option, main
from plotlib.lca import all_runs_climate_impacts, difference_impact_data
from plotlib.waterfalls import midpoint2hex_reordered, reference_difference_bars


def run(ctx):
    year = ctx.year
    base_year = specs.HIST_END
    refscen = specs.DIFFERENCE_WATERFALL_REFERENCE

    # the climate change impacts are derived from the emissions of the runs, which the twins are
    # only collected for in a dataset of their own
    if "no_interventions" in ctx.manifest.get("collected", []):
        extra = all_runs_climate_impacts(ctx.scenarios, ctx.no_interventions)
    else:
        extra = None
        print(f"No without-interventions model output collected for version {ctx.version}, "
              "taking climate change from the LCA output instead of the model emissions.")

    for climate_label, combined_scenario in specs.CLIMATE_COMBINATIONS:
        bars = specs.DIFFERENCE_WATERFALL_BARS[climate_label]["impacts"]
        impacts, reference = difference_impact_data(
            ctx.impacts, bars, refscen, year, base_year, extra_impacts=extra)
        # one panel per endpoint, whose bars are the difference of that endpoint's midpoint
        # categories, in the unit it is shown in
        panels = []
        for endpoint in specs.WATERFALL_ENDPOINTS:
            units = specs.DIFFERENCE_WATERFALL_UNITS[endpoint]
            panels.append({
                "title": f"{endpoint.capitalize()} impacts",
                "ylabel": f"difference to {refscen} {year} [{units['unit']}]",
                "conv_factor": units["conv_factor"],
                "data": impacts.xs(endpoint, level="endpoint"),
            })

        print(f"Creating impact difference waterfall plots for {climate_label}...")
        fig = reference_difference_bars(panels, midpoint2hex_reordered, reference)
        ctx.save(fig, f"impact_difference_waterfall_{specs.CLIMATE_FILE_TOKENS[climate_label]}"
                      f"_{year}_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__, extend=add_year_option)
