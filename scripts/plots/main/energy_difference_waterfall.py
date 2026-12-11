"""
Waterfall charts of primary and final energy, comparing single scenarios to one reference run rather
than chaining the differences between them: the first bar is NPi* in the base year, the others
scenarios of the plot year, and every bar shows the absolute difference of its energy carriers to
the energy NPi* uses in that year. That reference is the zero the bars stand on, so it has no bar of
its own and the carriers of a bar can rise above and fall below it at once.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.cli import add_year_option, main
from plotlib.var_colors import variable_cmap
from plotlib.waterfalls import (
    reference_difference_bars, scenario_difference_data, short_variable_label,
)


def run(ctx):
    year = ctx.year
    base_year = specs.HIST_END
    refscen = specs.DIFFERENCE_WATERFALL_REFERENCE
    # NPi* is the without-interventions state of NPi and shares its run folder, so its model output
    # is only collected as a scenario of its own where those twins were run; the values of the
    # reference are then found under the name of its twin, which is the same model output
    datasets, known = [ctx.scenarios], set(ctx.scenarios.columns)
    if "no_interventions" in ctx.manifest.get("collected", []):
        datasets.append(ctx.no_interventions)
        known |= set(ctx.no_interventions.columns)
    reference = refscen if refscen in known else refscen.rstrip("*")
    if reference != refscen:
        print(f"No {refscen} in the model output collected for version {ctx.version}, measuring the"
              f" differences from {reference}, whose run is the same model output.")

    variable_sets = {"Primary energy": specs.PE_VARS, "Final energy": specs.FE_VARS_WATERFALL}
    # the two panels stack different carriers, so the legend of one figure has to carry both sets,
    # whose variables are named apart and can therefore share one colour mapping
    var_cmap, var_labels = {}, {}
    for variables in variable_sets.values():
        _, vars, colors, labels = variable_cmap(variables)
        var_cmap.update(colors)
        var_labels.update({var: short_variable_label(labels[var]) for var in vars})

    # every difference is measured from the reference run of the plot year, in the unit the energy
    # is collected in, so the zero the bars stand on is that run and the panels can be labelled by
    # the unit the energy is plotted in
    ylabel = f"difference to {reference} {year} [EJ/yr]"

    for climate_label, combined_scenario in specs.CLIMATE_COMBINATIONS:
        bars = specs.DIFFERENCE_WATERFALL_BARS[climate_label]["energy"]
        panels = []
        for title, variables in variable_sets.items():
            levels, ref_row = scenario_difference_data(
                datasets, variables, bars, reference, year, base_year)
            panels.append({"title": title, "ylabel": ylabel, "data": levels})

        print(f"Creating energy difference waterfall plots for {climate_label}...")
        fig = reference_difference_bars(panels, var_cmap, ref_row, labels=var_labels)
        ctx.save(fig, f"energy_difference_waterfall_{specs.CLIMATE_FILE_TOKENS[climate_label]}"
                      f"_{year}_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__, extend=add_year_option)
