"""Primary and final energy for every external-cost ramp variant, absolute and as differences."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.bars import ramp_variant_bar_series
from plotlib.cli import main


def run(ctx):
    if "ramp" not in ctx.manifest.get("collected", []):
        print(f"No ramp variant data collected for version {ctx.version}, skipping.")
        return

    ramp_variant_bar_series(
        ctx, "primary_energy_ramp_bars",
        "Primary energy [EJ/yr]",
        "Primary energy by energy carrier for every external-cost ramp variant",
        variable_dict=specs.PE_VARS,
    )

    ramp_variant_bar_series(
        ctx, "fe_sector_carrier_ramp_bars",
        "Final energy consumption [EJ/yr]",
        "Final energy demand by sector and carrier for every external-cost ramp variant",
        variable_dict=specs.FE_VARS,
    )

    ramp_variant_bar_series(
        ctx, "fe_carrier_ramp_bars",
        "Final energy consumption [EJ/yr]",
        "Final energy demand by energy carrier for every external-cost ramp variant",
        stacks=specs.FE_CARRIER_STACKS,
    )


if __name__ == "__main__":
    main(run, __doc__)
