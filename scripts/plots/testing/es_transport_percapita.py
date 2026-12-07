"""Transport energy services per capita, absolute and relative to NPi, for every mode."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.cli import main
from plotlib.lines import percapita_series


def run(ctx):
    print("Generating transport energy service per capita plots...")
    percapita_series(ctx, specs.ES_PASS_PER_CAPITA_VARS + specs.ES_FREIGHT_PER_CAPITA_VARS)


if __name__ == "__main__":
    main(run, __doc__)
