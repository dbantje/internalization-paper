"""
Waterfall charts of the aggregated non-climate midpoint impacts for every possible sequence of
climate action, non-climate internalization and the interventions, one figure per sequence.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import matplotlib.pyplot as plt

import plot_specs as specs
from plotlib.cli import add_year_option, main
from plotlib.lca import waterfall_data
from plotlib.waterfalls import (
    build_waterfall_steps_from_sequence,
    midpoint2hex_reordered,
    reductions_waterfalls_new,
)

# the orders in which the three policies can be applied, and the names their steps get
SEQUENCES = [
    ["NPi*", "ClimAc*", "combined*", "combined"],
    ["NPi*", "ClimAc*", "ClimAc", "combined"],
    ["NPi*", "NPi+Internalization*", "combined*", "combined"],
    ["NPi*", "NPi+Internalization*", "NPi+Internalization", "combined"],
    ["NPi*", "NPi", "ClimAc", "combined"],
    ["NPi*", "NPi", "NPi+Internalization", "combined"],
]
STEP_NAMES = [
    ["CC", "Internalization", "SCI"],
    ["CC", "SCI", "Internalization"],
    ["Internalization", "CC", "SCI"],
    ["Internalization", "SCI", "CC"],
    ["SCI", "CC", "Internalization"],
    ["SCI", "Internalization", "CC"]
]


def run(ctx):
    year = ctx.year

    for climate_label, combined_scenario in specs.CLIMATE_COMBINATIONS:
        filename = f"waterfall_plot_{specs.CLIMATE_FILE_TOKENS[climate_label]}"

        pdata, _ = waterfall_data(
            ctx.impacts, climate_label, combined_scenario, year,
        )

        print(f"Single sequence waterfall plots for {filename}...")
        for i, sequence in enumerate(SEQUENCES):
            steplist = build_waterfall_steps_from_sequence(sequence)
            steps = {name: step for name, step in zip(STEP_NAMES[i], steplist)}
            indices_single = {
                "start": {sequence[0]: sequence[0]},
                "end": {sequence[-1]: sequence[-1]},
                "steps": steps,
            }
            fig = reductions_waterfalls_new(
                pdata, indices_single, midpoint2hex_reordered, specs.WATERFALL_ENDPOINTS, year,
                legend_below=False,
                end_label=f"{combined_scenario} ({year})",
            )
            plt.tight_layout()
            ctx.save(fig, f"{filename}_singleseq{i}_{year}_{ctx.version}.png", tight=False)


if __name__ == "__main__":
    main(run, __doc__, extend=add_year_option)
