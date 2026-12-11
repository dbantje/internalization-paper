"""
The primary energy of the PkBudg750 run by energy carrier: the panel of the SI area plot
(SI/primary_energy_area) for that one scenario, drawn to the end of the century instead of the
whole grid of scenarios to 2060, and sized for a slide.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.areas import area_plot
from plotlib.cli import main

# the run this figure shows, which plot_specs.RUN_PATTERNS registers under the scenario label
# below; the combined750 run that internalizes the non-climate impacts would be
# "1.5°C+Internalization"
RUN = "PkBudg750"
SCENARIO = "1.5°C"
# the last year the figure shows, i.e. the end of the century rather than the 2060 the plots that
# compare all scenarios stop at
TMAX = 2100
# one wide panel with the legend of the nine carriers below it
FIGSIZE = (7.0, 3.8)
YLABEL = "Primary energy [EJ/yr]"


def run(ctx):
    if SCENARIO not in ctx.scenarios.columns:
        print(f"No data for {SCENARIO}, skipping.")
        return

    print(f"Generating primary energy area plot of {SCENARIO} ({RUN})...")
    fig = area_plot(ctx.scenarios[[SCENARIO]], specs.PE_VARS, tmax=TMAX, col_wrap=1,
                    figsize=FIGSIZE)
    # the routine titles every panel after its scenario, which for the single panel of this figure
    # is worth adding the run it comes from to
    fig.axes[0].set_title(f"{SCENARIO} ({RUN})")
    fig.supylabel(YLABEL)
    ctx.save(fig, f"primary_energy_{RUN}_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__)
