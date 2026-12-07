"""Decomposition of the primary and final energy differences between NPi and the combined
scenarios, shown side by side with a shared variable legend below the panels."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import matplotlib.pyplot as plt
from matplotlib.patches import Patch

import plot_specs as specs
from plotlib.cli import main
from plotlib.var_colors import variable_cmap
from plotlib.waterfalls import short_variable_label, waterfall_with_decomposition


def legend_handles(variable_dict):
    _, vars, var_cmap, _ = variable_cmap(variable_dict)
    return [Patch(color=var_cmap[v], label=short_variable_label(variable_dict[v])) for v in vars]


def run(ctx):
    print("Generating primary and final energy waterfall plots...")
    for clim, comb in specs.CLIMATE_COMBINATIONS:
        fig, (axPE, axFE) = plt.subplots(1, 2, figsize=(11, 6.5))
        waterfall_with_decomposition(
            ctx.scenarios, specs.PE_VARS, "NPi", "NPi+Internalization", clim, comb,
            year=2060, lbl="Primary energy [EJ/yr]", fig=fig, axR=axPE, add_legend=False,
        )
        waterfall_with_decomposition(
            ctx.scenarios, specs.FE_VARS_WATERFALL, "NPi", "NPi+Internalization", clim, comb,
            year=2060, lbl="Final energy [EJ/yr]", fig=fig, axR=axFE, add_legend=False,
        )
        axPE.set_title("Primary Energy")
        axFE.set_title("Final Energy")
        for ax_, handles in ((axPE, legend_handles(specs.PE_VARS)),
                             (axFE, legend_handles(specs.FE_VARS_WATERFALL))):
            ax_.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.10),
                       ncols=3, prop={"size": 8})
        fig.tight_layout()
        ctx.save(fig, f"energy_waterfall_{clim}_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__)
