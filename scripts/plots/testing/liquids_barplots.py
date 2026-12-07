"""Difference in liquid fuel production by technology, relative to NPi and to 2°C."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.bars import difference_barplot_series
from plotlib.cli import main


def run(ctx):
    difference_barplot_series(
        ctx, specs.LIQUIDS_VARS,
        "Difference in liquid fuel production [EJ/yr]",
        "Difference in liquid fuel production by technology",
        "liquids_difference_barplots",
    )


if __name__ == "__main__":
    main(run, __doc__)
