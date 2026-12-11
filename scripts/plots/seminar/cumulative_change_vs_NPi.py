"""
The blocks of the cumulative change grid (main/cumulative_change_vs_NPi) as individual figures:
the same panels, the same bars and the same numbers over the hatched ones, but two panel columns
instead of the four of the whole grid, so that each block - the macroeconomic variables and the
three sectors - stands on its own.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.bars import cumulative_change_grid_plot
from plotlib.cli import main

# name of the figure and the block of specs.INTERNALIZATION_REDUCTION_GROUPS it shows, of which
# the "Policy cost" one holds the macroeconomic variables
BLOCKS = {"Macro": "Policy cost", "Transport": "Transport", "Buildings": "Buildings",
          "Industry": "Industry"}
# every bar of these blocks lies at or below zero, so their figures are read from the zero line at
# the top down and carry the change through internalization under the hatched bar it reports on;
# the rail panels of Transport rise above that line, where a number under the bar would sit inside
# it, so that figure keeps the numbers on the free side of the line as the whole grid does
BELOW = BLOCKS.keys() - {"Transport"}
# the panel of a figure whose bars leave room below them for the names of the bars, which the
# numbers under the bars of the first panel now take up
LABEL_PANELS = {"Buildings": "Appliances and Lighting"}
# the two column figure is half as wide as the grid, so its title needs a smaller font to stay
# within the panels and its legend, one entry per bar in a single row, two columns to fit at all
TITLE = "Numbers over the hatched bars: change through internalization within the sequence"
LEGEND_NCOLS = 2
YLABEL = "Cumulative 2030-2060 difference to NPi [%]"


def run(ctx):
    for name, block in BLOCKS.items():
        cumulative_change_grid_plot(
            ctx, groups={block: specs.INTERNALIZATION_REDUCTION_GROUPS[block]},
            ylabel=YLABEL, title=f"{name}\n{TITLE}", title_fontsize=10, n_cols=2,
            legend_ncols=LEGEND_NCOLS, align_left=True, deltas_below=name in BELOW,
            label_panel=LABEL_PANELS.get(name),
            filename_prefix=f"cumulative_change_vs_NPi_{name}")


if __name__ == "__main__":
    main(run, __doc__)
