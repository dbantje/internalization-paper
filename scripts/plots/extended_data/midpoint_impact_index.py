"""Midpoint impacts over time, indexed to NPi 2025, one color per climate ambition and one line
style per policy state."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.cli import main
from plotlib.lca import midpoint_index_smallmultiples


def run(ctx):
    print("Generating midpoint index small-multiple plot...")
    # small multiples of midpoint impacts over time, indexed to NPi 2025, one color per climate
    # ambition and one line style per policy state (solid baseline, dashed with interventions,
    # loosely dashed with full internalization), over one black line for the shared model history
    fig = midpoint_index_smallmultiples(
        ctx.impacts, {**specs.SCEN_CMAP, **specs.SCEN_CMAP_NO_INTERVENTIONS},
        scenario_order=specs.POLICY_STATE_SCENARIOS,
        historical=True, policy_states=True,
    )
    fig.suptitle("Midpoint impacts, indexed to NPi 2025")
    ctx.save(fig, f"midpoint_impacts_index_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__)
