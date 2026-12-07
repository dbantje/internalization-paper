"""Industrial production and value added per capita, indexed to the NPi value of 2025."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.cli import main
from plotlib.lines import indexed_smallmultiples


def run(ctx):
    print("Generating industrial production index plot...")
    indexed_smallmultiples(
        ctx, specs.INDUSTRY_PANELS,
        "Industrial production and value added, indexed to NPi 2025",
        f"industry_production_index_{ctx.version}.png",
    )


if __name__ == "__main__":
    main(run, __doc__)
