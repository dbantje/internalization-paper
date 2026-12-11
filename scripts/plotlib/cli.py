"""
The command line interface and the data access shared by every plot script.

A script defines `run(ctx)`, where ctx is a PlotContext carrying the version, the cache and
the output directory and loading the collected data once per process, and calls
`main(run)` at the bottom so that it can also be started on its own.
"""

import argparse
import os

import matplotlib.pyplot as plt

import plot_specs as specs
from utils import CACHE_DIR, OUTPUT_DIR, load_manifest, load_prepared

# datasets loaded by this process, so that running a whole folder reads each cache once
_LOADED = {}


def version_last(filename, version):
    """
    Plot file name with the version token as its last element, so that the plots of one
    figure sort together by variant and the version is always in the same place, i.e.
    "energy_waterfall_v0p8p8_2°C.png" becomes "energy_waterfall_2°C_v0p8p8.png".

    Parameters:
    filename (str): Name of the plot file, with the version token anywhere in it, or absent.
    version (str): Version token of the plotting run.

    Returns:
    str: Name of the form <plot>_<version>.<extension>.
    """
    stem, extension = os.path.splitext(filename)
    token = f"_{version}"
    parts = (part.strip("_") for part in stem.split(token))
    stem = "_".join(part for part in parts if part)

    return f"{stem}{token}{extension}"


# gap kept between the panels and the figure legends and common y label that are pulled to them
HUG_GAP = 0.05

# room kept below the lowest thing a figure draws, i.e. the pad Figure.savefig adds around the
# contents of a cropped plot, so that those contents end up exactly inside the cropped area
BOTTOM_GAP = 0.1


def fit_bottom(fig, gap=BOTTOM_GAP):
    """
    Moves the bottom edge of the canvas to just below the lowest thing the figure draws, which is
    the legend whenever one hangs below the panels.

    A cropped save is rendered by translating the canvas by the offset of the tight bounding box,
    and the anchors of the figure legends do not follow that translation: whatever empty canvas
    hangs below the figure, its legends are drawn that far above the place the layout measured
    them, i.e. onto the panels, while the room kept for them stays blank. Trimming the empty
    canvas away takes the offset out of the crop and with it the displacement - and where panels
    or labels reach past the bottom of the figure, the same shift gives them the room they need.

    Everything keeps its place on the page: the panels keep their size in inches and the figure
    title its distance to them, only the canvas changes height at the bottom.

    Parameters:
    fig (Figure): The figure to fit.
    gap (float): Room kept below the lowest thing drawn, in inches. Default BOTTOM_GAP.
    """
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    lowest = [leg.get_window_extent(renderer).y0 for leg in fig.legends]
    lowest += [b.y0 for b in (ax.get_tightbbox(renderer) for ax in fig.axes if ax.get_visible())
               if b is not None and b.width > 0 and b.height > 0]
    if not lowest:
        return
    # shift of the canvas bottom, in inches, negative when something hangs over it
    shift = min(lowest) / fig.dpi - gap
    if abs(shift) < 0.5 / fig.dpi:
        return

    height = fig.get_figheight()
    width = fig.get_figwidth()
    panels = [(ax, ax.get_position().bounds) for ax in fig.axes]
    labels = [(text, text.get_position()) for text in fig.texts]
    anchors = []
    for leg in fig.legends:
        anchor = leg.get_bbox_to_anchor()
        if anchor is not None:
            (x0, y0), (x1, y1) = anchor.get_points() / fig.dpi
            anchors.append((leg, (x0, y0, x1 - x0, y1 - y0)))

    # every inch above the old canvas bottom keeps its height, so positions read as fractions of
    # the new canvas have to be lowered by the shift and divided by the new height
    fig.set_size_inches(width, height - shift, forward=True)
    fit = height - shift
    for ax, (left, bottom, panel_width, panel_height) in panels:
        ax.set_position([left, (bottom * height - shift) / fit,
                         panel_width, panel_height * height / fit])
    for text, (x, y) in labels:
        text.set_position((x, (y * height - shift) / fit))
    for leg, (left, bottom, anchor_width, anchor_height) in anchors:
        leg.set_bbox_to_anchor((left / width, (bottom - shift) / fit,
                                anchor_width / width, anchor_height / fit))
    fig.canvas.draw()


def fit_top(fig, gap=HUG_GAP):
    """
    Grows the canvas at the top until the figure's suptitle stands `gap` above the panels, which
    the short figures of a single row or two need: Figure keeps the title at a fixed fraction of
    the canvas height, so a low figure runs its title into the panels it names.

    The panels, the y label and the legends keep their height above the bottom of the canvas, only
    the title rises with the canvas it sits in, so nothing that was hung on the panels has to be
    placed again. Its own position being fractional, the title rises by a hundredth less than the
    canvas grows, which is well below the rounding of the gap it is placed by.

    Parameters:
    fig (Figure): The figure to lay out.
    gap (float): Room kept between the title and the panels, in inches. Default HUG_GAP.
    """
    title = fig._suptitle
    if title is None or not title.get_visible():
        return
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    tops = [b.y1 for b in (ax.get_tightbbox(renderer) for ax in fig.axes if ax.get_visible())
            if b is not None and b.width > 0 and b.height > 0]
    if not tops:
        return
    deficit = (max(tops) + gap * fig.dpi - title.get_window_extent(renderer).y0) / fig.dpi
    if deficit <= 0.5 / fig.dpi:
        return

    old = fig.get_figheight()
    new = old + deficit
    panels = [(ax, ax.get_position().bounds) for ax in fig.axes]
    labels = [(text, text.get_position()) for text in fig.texts if text is not title]
    anchors = []
    for leg in fig.legends:
        anchor = leg.get_bbox_to_anchor()
        if anchor is not None:
            (x0, y0), (x1, y1) = anchor.get_points() / fig.dpi
            anchors.append((leg, (x0, y0, x1 - x0, y1 - y0)))

    fig.set_size_inches(fig.get_figwidth(), new, forward=True)
    for ax, (left, bottom, panel_width, panel_height) in panels:
        ax.set_position([left, bottom * old / new, panel_width, panel_height * old / new])
    for text, (x, y) in labels:
        text.set_position((x, y * old / new))
    for leg, (left, bottom, anchor_width, anchor_height) in anchors:
        leg.set_bbox_to_anchor((left / fig.get_figwidth(), bottom / new,
                                anchor_width / fig.get_figwidth(), anchor_height / new))
    fig.canvas.draw()


def fit_left(fig, gap=BOTTOM_GAP):
    """
    Moves everything the figure draws to the right until its leftmost ink sits `gap` from the left
    edge of the canvas, which is where the cropped save starts rendering.

    A `bbox_inches="tight"` save is rendered by translating the canvas by the offset of the tight
    bounding box, and the anchors of the figure legends do not follow that translation (see
    fit_bottom). That is invisible for a legend centred below the panels, whose horizontal position
    nobody compares to anything, but a legend hung beside the panels is drawn that far away from
    the gap the layout measured for it - and if the offset eats up the pad of the crop, the legend
    is drawn past its edge. Starting the contents at exactly the pad takes the offset out of the
    crop, so the anchors land where they were placed.

    Parameters:
    fig (Figure): The figure to lay out.
    gap (float): Room kept left of the leftmost thing drawn, in inches. Default BOTTOM_GAP, i.e.
    the pad Figure.savefig adds around a cropped plot.
    """
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    leftmost = [leg.get_window_extent(renderer).x0 for leg in fig.legends]
    leftmost += [b.x0 for b in (ax.get_tightbbox(renderer) for ax in fig.axes if ax.get_visible())
                 if b is not None and b.width > 0 and b.height > 0]
    leftmost += [text.get_window_extent(renderer).x0 for text in fig.texts if text.get_visible()]
    if not leftmost:
        return
    # everything moves right by this, in inches; negative when the canvas has room to spare
    shift = gap - min(leftmost) / fig.dpi
    if abs(shift) < 0.5 / fig.dpi:
        return

    width = fig.get_figwidth()
    height = fig.get_figheight()
    for ax in fig.axes:
        position = ax.get_position()
        ax.set_position([position.x0 + shift / width, position.y0,
                         position.width, position.height])
    for text in fig.texts:
        x, y = text.get_position()
        text.set_position((x + shift / width, y))
    for leg in fig.legends:
        anchor = leg.get_bbox_to_anchor()
        if anchor is not None:
            (x0, y0), (x1, y1) = anchor.get_points() / fig.dpi
            leg.set_bbox_to_anchor(((x0 + shift) / width, y0 / height,
                                    (x1 - x0) / width, (y1 - y0) / height))
    fig.canvas.draw()


def hug_panels(fig, gap=HUG_GAP):
    """
    Takes the figure legends and the common y label in close to the panels and fits the canvas to
    what is left, so that the cropped plots do not carry the empty space between them and the
    fixed figure margins: the legend boxes hanging below the panels are lifted to just under their
    tick labels, keeping the distances within a stack of boxes, and the common y label is moved to
    just left of their y tick labels. Legends beside the panels, the legends drawn inside an axes,
    and the axis labels of the panels themselves are left where they are.

    Parameters:
    fig (Figure): The figure to lay out.
    gap (float): Space kept to the panels, in inches. Default HUG_GAP.
    """
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    size = fig.get_size_inches() * fig.dpi
    pad = gap * fig.dpi
    # the tight bounding boxes reach into the tick labels of the panels, which is how close the
    # figures around them may come
    drawn = [b for b in (ax.get_tightbbox(renderer) for ax in fig.axes if ax.get_visible())
             if b is not None and b.width > 0 and b.height > 0]
    if not drawn:
        return
    below_px, left_px = min(b.y0 for b in drawn), min(b.x0 for b in drawn)

    # every legend box below the panels is lifted by the same amount, so that the boxes of a split
    # legend keep their distance to each other; the anchor is read in display coordinates but has
    # to be given back as a fraction of the figure
    under = [leg for leg in fig.legends if leg.get_window_extent().y1 <= below_px]
    if under:
        lift = below_px - pad - max(leg.get_window_extent().y1 for leg in under)
        if lift > 0:
            for leg in under:
                anchor = leg.get_bbox_to_anchor()
                leg.set_bbox_to_anchor(
                    [anchor.x0 / size[0], (anchor.y0 + lift) / size[1],
                     anchor.width / size[0], anchor.height / size[1]])

    for label in fig.texts:
        if abs(label.get_rotation()) == 90:
            move = left_px - pad - label.get_window_extent().x1
            label.set_x(label.get_position()[0] + move / size[0])

    fit_bottom(fig)


def build_parser(description):
    """The command line every plot script understands."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('version', type=str, help="Version of the internalization scenarios to plot.")
    parser.add_argument('--cachedir', type=str, default=CACHE_DIR,
        help="Directory of the data collected by collect_data.py.")
    parser.add_argument('--outdir', type=str, default=OUTPUT_DIR,
        help="Directory of the plots, which get their plot group's subfolder in it.")
    parser.add_argument('--all', action='store_true', dest='all_scenarios',
        help="Whether to plot all scenarios in bar plots.")

    return parser


def load(kind, version, cachedir=CACHE_DIR):
    """Returns a collected dataset, reading it from the cache at most once per process."""
    key = (kind, version, os.path.abspath(cachedir))
    if key not in _LOADED:
        _LOADED[key] = load_prepared(kind, version, cachedir)

    return _LOADED[key]


class PlotContext:
    """Version, data and output directory of one plotting run."""

    def __init__(self, version, cachedir=CACHE_DIR, outdir=OUTPUT_DIR, all_scenarios=False,
                 group=None, args=None):
        self.version = version
        self.cachedir = cachedir
        self.outdir = outdir
        self.all_scenarios = all_scenarios
        self.group = group
        self.args = args
        self._manifest = None

    @classmethod
    def from_args(cls, args):
        return cls(args.version, cachedir=args.cachedir, outdir=args.outdir,
                   all_scenarios=args.all_scenarios, args=args)

    @property
    def year(self):
        """The year the single-year plots show, taken from --year if that option has one."""
        return getattr(self.args, "year", None) or specs.PLOT_YEAR

    @property
    def manifest(self):
        """The metadata of the collected version."""
        if self._manifest is None:
            self._manifest = load_manifest(self.version, self.cachedir)
            if self._manifest is None:
                raise FileNotFoundError(
                    f"No data collected for version {self.version}. "
                    f"Run 'python collect_data.py {self.version}' first."
                )

        return self._manifest

    @property
    def scenarios(self):
        """Scenario data, collected and post-processed by collect_data.py."""
        return load("scenarios", self.version, self.cachedir)

    @property
    def impacts(self):
        """Aggregated impacts of all runs, including the without-interventions twins named "*". """
        return load("impacts", self.version, self.cachedir)

    @property
    def no_interventions(self):
        """Model output of the without-interventions twin runs, in the layout of the scenarios."""
        return load("no_interventions", self.version, self.cachedir)

    @property
    def ramp(self):
        """Model output of the runs that vary the temporal ramp of the external costs."""
        return load("ramp", self.version, self.cachedir)

    @property
    def lca_costs(self):
        """Per-iteration LCA cost additions of the runs that vary the coupling frequency."""
        return load("lca_costs", self.version, self.cachedir)

    @property
    def plotted_impacts(self):
        """The aggregated impacts of the scenarios that are plotted with their own color."""
        impacts = self.impacts

        return impacts.loc[impacts["Scenario"].isin(specs.SCEN_CMAP), :].copy()

    @property
    def barplot_scenarios(self):
        """The scenarios shown in the bar plots, all collected ones with --all."""
        if self.all_scenarios:
            return self.manifest["scenarios"]

        return specs.SCENARIOS_BARPLOT

    def path(self, filename):
        """
        Full path of a plot, in the output folder of its plot group, with the version token
        moved to the end of the file name.
        """
        folder = os.path.join(self.outdir, self.group) if self.group else self.outdir

        return os.path.join(folder, version_last(filename, self.version))

    def save(self, fig, filename, tight=True, align_left=False, **kwargs):
        """
        Saves a figure into the output directory and closes it, after taking its legends and its
        common y label in to the panels (see hug_panels).

        Parameters:
        fig (Figure): The figure to save.
        filename (str): Name of the file, including the version token, which is moved to
        the end of the name (see version_last).
        tight (bool): Whether to crop to the figure contents. Default True.
        align_left (bool): Whether to start the contents at the pad of the crop, so that a legend
        hung beside the panels is drawn where it was placed (see plotlib.cli.fit_left). Default
        False, which is right for every figure whose legends are centred below the panels.
        **kwargs: Passed on to Figure.savefig, dpi=300 by default.
        """
        hug_panels(fig)
        if align_left:
            fit_left(fig, gap=kwargs.get("pad_inches", BOTTOM_GAP))
        if tight:
            kwargs.setdefault("bbox_inches", "tight")
        kwargs.setdefault("dpi", 300)
        path = self.path(filename)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        fig.savefig(path, **kwargs)
        plt.close(fig)


def group_of(func):
    """
    The plot group a script's run() belongs to, i.e. the name of its folder under plots/.

    Parameters:
    func (callable): The run() function of a plot script.

    Returns:
    str: The folder name, or None for a function that is not a plot script.
    """
    path = func.__globals__.get("__file__", "")

    return os.path.basename(os.path.dirname(path)) if path else None


def main(run, description=None, extend=None):
    """
    Parses the command line and runs one plot script with the resulting context.

    Parameters:
    run (callable): Called with the PlotContext of the run.
    description (str): Description of this plot, usually its docstring.
    extend (callable): Adds the options particular to this plot to the parser.
    """
    parser = build_parser(description)
    if extend is not None:
        extend(parser)
    args = parser.parse_args()

    ctx = PlotContext.from_args(args)
    ctx.group = group_of(run)

    run(ctx)


def add_year_option(parser):
    """The --year option of the plots that show a single year."""
    parser.add_argument('--year', type=int, default=None,
        help=f"Year to plot. Default {specs.PLOT_YEAR}.")
