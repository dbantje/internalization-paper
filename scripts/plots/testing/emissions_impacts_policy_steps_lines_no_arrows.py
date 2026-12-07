"""The CO2 emissions and aggregated impacts policy step lines without the difference arrows to the
right of the panels: the same panels as plots/main/emissions_impacts_policy_steps_lines.py (see
specs.policy_step_panels), only the bar-ended arrows marking the change through internalization
left out, which gives the room they take back to the lines (see
plotlib.lines.combined_policy_lines)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.cli import main
from plotlib.lca import midpoint_category_totals, policy_step_endpoint_totals
from plotlib.lines import combined_policy_lines


def run(ctx):
    print("Generating combined emissions and impacts line plot without difference arrows...")

    fig = combined_policy_lines(
        specs.policy_step_panels(
            ctx.scenarios,
            policy_step_endpoint_totals(ctx),
            midpoint_category_totals(ctx.impacts, specs.MATERIAL_RESOURCES_MIDPOINT),
        ),
        specs.SCEN_CMAP, tmin=2025, show_delta_arrows=False,
    )
    ctx.save(fig, f"emissions_impacts_policy_steps_lines_no_arrows_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__)
