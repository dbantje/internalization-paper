"""
Drawing routines shared by the plotting scripts in ../plots.

The modules hold only code that turns DataFrames into figures:

- lines.py:      line plots and indexed small multiples
- areas.py:      stacked area plots and their differences
- bars.py:       grouped bar plots, their differences, sector small multiples
- waterfalls.py: the waterfall engine and the decomposition waterfall
- lca.py:        helpers that reshape the aggregated impacts for plotting
- cli.py:        the command line interface and data access of every plot script

What is plotted, i.e. the variables, panels, scenario names and colors, is configured
in plot_specs.py; the scripts in ../plots combine the two.
"""
