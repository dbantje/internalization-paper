"""CO2 emissions and aggregated impacts over time, showing the interventions step (dotted to
solid) and the internalization step (solid to dashed) for every scenario family. The climate change
impacts of the endpoint panels are computed from the greenhouse gas emissions of the model runs
(specs.GHG_VAR) and the ReCiPe 2016 characterization factors of climate change
(specs.GHG_CLIMATE_CF) rather than read from the LCA output, which needs the emissions of the
without-interventions twin runs and so falls back to the LCA midpoint without them (see
plotlib.lca.policy_step_endpoint_totals)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.cli import main
from plotlib.lca import midpoint_category_totals, policy_step_endpoint_totals
from plotlib.lines import combined_policy_lines


def run(ctx):
    print("Generating combined emissions and impacts line plot...")

    fig = combined_policy_lines(
        specs.policy_step_panels(
            ctx.scenarios,
            policy_step_endpoint_totals(ctx),
            midpoint_category_totals(ctx.impacts, specs.MATERIAL_RESOURCES_MIDPOINT),
        ),
        specs.SCEN_CMAP, tmin=2025,
    )
    ctx.save(fig, f"emissions_impacts_policy_steps_lines_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__)
