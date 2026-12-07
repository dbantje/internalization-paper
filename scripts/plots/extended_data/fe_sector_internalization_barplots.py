"""Change in final energy demand through internalization per sector, broken down by energy carrier."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.bars import internalization_difference_barplot_series
from plotlib.cli import main


def run(ctx):
    for sector, sector_vars in specs.FE_SECTOR_VARS.items():
        sector_print = sector if sector == "CDR" else sector.lower()
        sector_file = sector.lower().replace(" ", "_")
        carrier_vars = {v: specs.fe_carrier_key(v) for v in sector_vars}
        carrier_vars = dict(sorted(carrier_vars.items(), key=lambda kv: specs.CARRIER_ORDER.index(kv[1])))

        print(f"Generating FE internalization difference barplots in sector {sector_print} ...")
        internalization_difference_barplot_series(
            ctx, carrier_vars,
            "Change through internalization of final energy consumption [EJ/yr]",
            f"Change in final energy demand in {sector_print} through internalization",
            f"fe_internalization_difference_{sector_file}_barplots",
        )


if __name__ == "__main__":
    main(run, __doc__)
