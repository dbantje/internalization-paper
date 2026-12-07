"""
Relative change through internalization, averaged over the model years of each decade, as a
grid of grouped bar plots with one panel per variable and one bar per climate action scenario.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from plotlib.bars import internalization_reduction_grid_plot
from plotlib.cli import main


def run(ctx):
    internalization_reduction_grid_plot(
        ctx,
        ylabel="Change through internalization [%]",
        title="Change through internalization relative to the respective base scenario, "
              "averaged over the model years of each decade",
        filename_prefix="internalization_reduction_grid",
    )


if __name__ == "__main__":
    main(run, __doc__)
