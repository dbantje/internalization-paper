"""
Difference in final energy demand relative to 2°C, broken down by energy carrier, with an inset
above the bars of 2°C+Internalization showing its difference to 2°C in more detail.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.bars import difference_barplots
from plotlib.cli import main


def run(ctx):
    refscen, inset_scen = "2°C", "2°C+Internalization"
    scenarios = [s for s in ctx.barplot_scenarios if s != refscen]

    for sector, sector_vars in specs.FE_SECTOR_VARS.items():
        sector_print = sector if sector == "CDR" else sector.lower()
        sector_file = sector.lower().replace(" ", "_")
        carrier_vars = {v: specs.fe_carrier_key(v) for v in sector_vars}
        carrier_vars = dict(sorted(carrier_vars.items(), key=lambda kv: specs.CARRIER_ORDER.index(kv[1])))

        print(f"Generating FE difference barplots in sector {sector_print} with internalization inset...")
        fig = difference_barplots(ctx.scenarios, carrier_vars, refscen=refscen,
                                  scenarios=scenarios, inset_scen=inset_scen)
        fig.supylabel("Difference in final energy consumption [EJ/yr]")
        fig.suptitle(f"Difference in final energy demand in {sector_print}")
        ctx.save(fig, f"fe_difference_{sector_file}_barplots_relative_to_2°C_inset_{ctx.version}.png")

    stacks = {}
    for var in specs.FE_SECTOR_VARS_COMBINED_INDUSTRY["Industry"]:
        stacks.setdefault(specs.fe_carrier_key(var), []).append(var)
    stacks = {carrier: stacks[carrier] for carrier in specs.CARRIER_ORDER if carrier in stacks}

    print("Generating FE difference barplots in sector industry with internalization inset...")
    fig = difference_barplots(ctx.scenarios, refscen=refscen, scenarios=scenarios,
                              stacks=stacks, inset_scen=inset_scen)
    fig.supylabel("Difference in final energy consumption [EJ/yr]")
    fig.suptitle("Difference in final energy demand in industry")
    ctx.save(fig, f"fe_difference_industry_barplots_relative_to_2°C_inset_{ctx.version}.png")


if __name__ == "__main__":
    main(run, __doc__)
