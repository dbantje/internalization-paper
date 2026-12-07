"""
Waterfall charts of the aggregated non-climate midpoint impacts per endpoint, decomposing the
change from NPi 2025 to the combined scenario into trend, climate action, non-climate
internalization and interventions, each averaged over the sequences that contain it.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.cli import add_year_option, main
from plotlib.lca import averaged_waterfall_indices, waterfall_data
from plotlib.waterfalls import midpoint2hex_reordered, reductions_waterfalls_new


def run(ctx):
    year = ctx.year

    for climate_label, combined_scenario in specs.CLIMATE_COMBINATIONS:
        filename = f"waterfall_plot_{specs.CLIMATE_FILE_TOKENS[climate_label]}"

        # impacts of all runs, including the without-interventions twins named "*":
        # collected and post-processed by collect_data.py
        pdata, start_label = waterfall_data(
            ctx.impacts, climate_label, combined_scenario, year,
        )

        ref_label = f"NPi ({year})"
        indices = averaged_waterfall_indices(start_label, ref_label)

        print(f"Creating waterfall plots for {filename}...")
        fig = reductions_waterfalls_new(
            pdata, indices, midpoint2hex_reordered, specs.WATERFALL_ENDPOINTS, year,
            refscen=start_label, legend_below=True,
            full_bars=["2025", ref_label, "combined"],
            end_label=f"{combined_scenario} ({year})",
        )
        ctx.save(fig, f"{filename}_{year}_{ctx.version}.png", tight=False)


if __name__ == "__main__":
    main(run, __doc__, extend=add_year_option)
