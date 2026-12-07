"""Non-motorized passenger transport energy service per capita, absolute and relative to NPi."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.cli import main
from plotlib.lines import percapita_series


def run(ctx):
    print("Generating non-motorized passenger transport per capita plots...")
    percapita_series(ctx, ["ES|Transport|Pass|Non-motorized|per capita"])


if __name__ == "__main__":
    main(run, __doc__)
