"""
Cumulative difference to NPi over 2030-2060, as a grid of grouped bar plots with one panel per
variable: the trapezoidal sums over the model years are compared, so the time dimension drops
out, and every sequence appears as one bar per group next to its internalization variant, at
which a number says how much internalization itself changed the cumulative sum within the
sequence.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from plotlib.bars import cumulative_change_grid_plot
from plotlib.cli import main


def run(ctx):
    cumulative_change_grid_plot(
        ctx,
        ylabel="Cumulative 2030-2060 difference to NPi [%]",
        title="Cumulative 2030-2060 difference to NPi, trapezoidal sums over the model years; "
              "numbers over the hatched bars: change through internalization within the sequence",
        filename_prefix="cumulative_change_vs_NPi",
    )


if __name__ == "__main__":
    main(run, __doc__)
