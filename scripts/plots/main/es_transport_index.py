"""Transport energy services per capita, indexed to their NPi value of 2025."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plot_specs as specs
from plotlib.cli import main
from plotlib.lines import indexed_smallmultiples


def run(ctx):
    print("Generating transport energy service index plot...")
    indexed_smallmultiples(
        ctx, specs.ES_TRANSPORT_PANELS,
        "Transport energy services, indexed to NPi 2025",
        f"ES_transport_index_{ctx.version}.png",
    )


if __name__ == "__main__":
    main(run, __doc__)
