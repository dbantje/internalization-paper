"""Change in final energy demand by sector and carrier through internalization, under NPi, 2°C and 1.5°C."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.bars import internalization_difference_barplot_series
from plotlib.cli import main


def run(ctx):
    internalization_difference_barplot_series(
        ctx, specs.FE_VARS,
        "Change through internalization of final energy consumption [EJ/yr]",
        "Change in final energy demand by sector and carrier through internalization",
        "fe_internalization_difference_barplots",
    )


if __name__ == "__main__":
    main(run, __doc__)
