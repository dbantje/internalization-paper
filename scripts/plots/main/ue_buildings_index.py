"""Useful energy of the buildings sector per capita, indexed to the NPi value of 2025."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.cli import main
from plotlib.lines import indexed_smallmultiples


def run(ctx):
    print("Generating buildings useful energy index plot...")
    indexed_smallmultiples(
        ctx, specs.UE_BUILDINGS_PANELS,
        "Buildings useful energy, indexed to NPi 2025",
        f"UE_buildings_index_{ctx.version}.png",
    )


if __name__ == "__main__":
    main(run, __doc__)
