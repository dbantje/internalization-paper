"""
Waterfall charts of the aggregated impacts per endpoint, like the ones of impact_waterfall.py, but
with climate change included: the non-climate midpoints still come from the LCA output, while the
climate change contributions are computed from the greenhouse gas emissions of the model runs
(specs.GHG_VAR) and the ReCiPe 2016 characterization factors of climate change
(specs.GHG_CLIMATE_CF) instead of being read from that output.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.cli import add_year_option, main
from plotlib.lca import averaged_waterfall_indices, waterfall_climate_impacts, waterfall_data
from plotlib.waterfalls import midpoint2hex_reordered, reductions_waterfalls_new


def run(ctx):
    if "no_interventions" not in ctx.manifest.get("collected", []):
        print(f"No without-interventions model output collected for version {ctx.version}, "
              "skipping.")
        return

    year = ctx.year

    for climate_label, combined_scenario in specs.CLIMATE_COMBINATIONS:
        filename = f"waterfall_plot_with_climate_{specs.CLIMATE_FILE_TOKENS[climate_label]}"

        # the climate change impacts of all runs, taken from their emissions rather than the LCA
        extra = waterfall_climate_impacts(
            ctx.scenarios, ctx.no_interventions, climate_label, combined_scenario,
        )

        # impacts of all runs, including the without-interventions twins named "*":
        # collected and post-processed by collect_data.py
        pdata, start_label = waterfall_data(
            ctx.impacts, climate_label, combined_scenario, year, extra_impacts=extra,
        )

        ref_label = f"NPi ({year})"
        indices = averaged_waterfall_indices(start_label, ref_label)

        print(f"Creating waterfall plots with climate change for {filename}...")
        fig = reductions_waterfalls_new(
            pdata, indices, midpoint2hex_reordered, specs.WATERFALL_ENDPOINTS, year,
            refscen=start_label, legend_below=True,
            full_bars=["2025", ref_label, "combined"],
            end_label=f"{combined_scenario} ({year})",
        )
        ctx.save(fig, f"{filename}_{year}_{ctx.version}.png", tight=False)


if __name__ == "__main__":
    main(run, __doc__, extend=add_year_option)
