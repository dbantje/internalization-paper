"""
Exploded scenario cube (3 x 2 x 2) for a paper figure.

Axes
  columns : climate ambition        (any number of levels)
  rows    : supply-chain measures   (any number of levels, bottom -> top)
  slabs   : internalization         (any number of levels, front -> back)

Edit the CONFIG block; everything else adapts. Run:  python scenario_cube.py
Outputs scenario_cube.pdf (vector) and scenario_cube.png.
"""
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

# ------------------------------------------------------------------ CONFIG
AMBITION = ["NPi", "2°C", "1.5°C"]   # e.g. ["NDC", "2 °C", "1.5 °C"]
SUPPLY_CHAIN = ["no", "yes"]                            # bottom row first
INTERNALIZATION = ["off", "on"]                         # front slab first

# levels matching the scenario naming of the other plots: supply-chain rows that
# carry the interventions get no suffix, the others are marked with "*";
# internalization slabs add "+I", e.g. "2°C+I*" or "NPi"
INTERVENING_ROWS = {"yes"}
INTERNALIZED_SLABS = {"on"}

# Cell labels. None -> derived from the axes (front slab first, bottom row first),
# e.g. "2°C+I*". Give a dict {(slab_idx, row_idx, col_idx): "label"} to override
# single cells, e.g. {(0, 0, 0): "Reference"}.
CUSTOM_LABELS = None

# Cell colors per supply-chain level: (face, edge, text)
CELL_COLORS = [
    ("#F1EFE8", "#5F5E5A", "#2C2C2A"),   # row 0 (e.g. no interventions)  - gray
    ("#E1F5EE", "#0F6E56", "#085041"),   # row 1 (e.g. interventions)     - teal
]
# Optionally color by slab instead of row: set to a list like CELL_COLORS, else None.
SLAB_COLORS = None

CELL_W, CELL_H = 1.0, 0.56        # cell size (data units)
OFFSET = (0.9, 1.3)               # shift of each further slab (dx, dy); dy > slab height leaves a gap
EDGE_LW = 0.8
EDGE_STYLE = dict(color="#888780", lw=0.7, ls=(0, (3, 3)))   # dashed cube edges
# dash the horizontal row borders of the front slab (cells stacked vertically
# come from the same REMIND run and only differ in the LCA post-processing)
DASH_FRONT_ROW_BORDERS = True

AXIS_LABELS = dict(
    ambition="Climate ambition",
    supply_chain="SCI",             # prefix of row labels: "SC: yes"
    internalization="Internalization",
)

FONT_FAMILY = "DejaVu Sans"       # e.g. "Arial", "Helvetica", "Times New Roman"
FONT_WEIGHT = "bold"              # "normal" or "bold"; "medium" only if your font ships it
FS_CELL, FS_LABEL, FS_AXIS = 11, 9, 10
FIGSIZE = (7.2, 4.4)
OUT_BASENAME = "scenario_cube"
FORMATS = ["pdf", "png"]
DPI = 300
# --------------------------------------------------------------- END CONFIG

def slab_origin(k):
    return k * ox, k * oy


def cell_colors(k, j):
    if SLAB_COLORS is not None:
        return SLAB_COLORS[k % len(SLAB_COLORS)]
    return CELL_COLORS[j % len(CELL_COLORS)]


def cell_label(k, j, i):
    if CUSTOM_LABELS and (k, j, i) in CUSTOM_LABELS:
        return CUSTOM_LABELS[(k, j, i)]
    label = AMBITION[i]
    if INTERNALIZATION[k] in INTERNALIZED_SLABS:
        label += "+I"
    if SUPPLY_CHAIN[j] not in INTERVENING_ROWS:
        label += "*"
    return label

if __name__ == "__main__":

    plt.rcParams["font.family"] = FONT_FAMILY
    plt.rcParams["pdf.fonttype"] = 42   # embed TrueType, editable text in Illustrator/Inkscape

    n_col, n_row, n_slab = len(AMBITION), len(SUPPLY_CHAIN), len(INTERNALIZATION)
    W, H = n_col * CELL_W, n_row * CELL_H
    ox, oy = OFFSET

    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.set_aspect("equal")
    ax.axis("off")

    # dashed cube edges (behind the slabs)
    for k in range(n_slab - 1):
        x0, y0 = slab_origin(k)
        x1, y1 = slab_origin(k + 1)
        for cx, cy in [(0, 0), (W, 0), (0, H), (W, H)]:
            ax.plot([x0 + cx, x1 + cx], [y0 + cy, y1 + cy], zorder=0, **EDGE_STYLE)

    # cells
    for k in range(n_slab):
        x0, y0 = slab_origin(k)
        for j in range(n_row):
            face, edge, txt = cell_colors(k, j)
            for i in range(n_col):
                x, y = x0 + i * CELL_W, y0 + j * CELL_H
                ax.add_patch(Rectangle((x, y), CELL_W, CELL_H, fc=face, ec=edge,
                                    lw=EDGE_LW, zorder=2 + k * 0.0))
                ax.text(x + CELL_W / 2, y + CELL_H / 2, cell_label(k, j, i),
                        ha="center", va="center", fontsize=FS_CELL, color=txt,
                        fontweight=FONT_WEIGHT, zorder=3)

    # dashed shared-run row borders on the front slab: mask the solid cell
    # edges with a white dash of the same geometry, then draw the dash on top
    if DASH_FRONT_ROW_BORDERS:
        dash_pt, gap_pt = (s * EDGE_STYLE["lw"] for s in EDGE_STYLE["ls"][1])
        mask_lw = 2.2 * EDGE_LW
        for j in range(1, n_row):
            y = j * CELL_H
            ax.plot([0, W], [y, y], color="white", lw=mask_lw, zorder=2.5,
                    ls=(0, (dash_pt / mask_lw, gap_pt / mask_lw)),
                    solid_capstyle="butt")
            ax.plot([0, W], [y, y], zorder=2.6, **EDGE_STYLE)

    # row labels (left of front slab)
    for j, lab in enumerate(SUPPLY_CHAIN):
        ax.text(-0.1, (j + 0.5) * CELL_H, f"{AXIS_LABELS['supply_chain']}: {lab}",
                ha="right", va="center", fontsize=FS_LABEL, color="#5F5E5A")

    # column labels: below front slab and above back slab
    for i, lab in enumerate(AMBITION):
        ax.text((i + 0.5) * CELL_W, -0.12, lab, ha="center", va="top",
                fontsize=FS_LABEL, color="#5F5E5A")
        bx, by = slab_origin(n_slab - 1)
        ax.text(bx + (i + 0.5) * CELL_W, by + H + 0.1, lab, ha="center", va="bottom",
                fontsize=FS_LABEL, color="#5F5E5A")

    # slab labels (right side)
    for k, lab in enumerate(INTERNALIZATION):
        x0, y0 = slab_origin(k)
        xl = x0 + W + (0.75 * ox if k < n_slab - 1 else 0.12)
        ax.text(xl, y0 + H / 2, f"{AXIS_LABELS['internalization']}: {lab}",
                ha="left", va="center", fontsize=FS_AXIS, fontweight=FONT_WEIGHT)

    # climate-ambition axis arrow under the front slab
    ya = -0.55
    ax.annotate("", xy=(W, ya), xytext=(0, ya),
                arrowprops=dict(arrowstyle="->", color="#888780", lw=0.9))
    ax.text(W / 2, ya - 0.1, AXIS_LABELS["ambition"], ha="center", va="top",
            fontsize=FS_AXIS, fontweight=FONT_WEIGHT)

    # limits
    ax.set_xlim(-1.3, W + (n_slab - 1) * ox + 2.3)
    ax.set_ylim(-1.0, H + (n_slab - 1) * oy + 0.45)

    fig.tight_layout()
    for fmt in FORMATS:
        fig.savefig(f"{OUT_BASENAME}.{fmt}", dpi=DPI, bbox_inches="tight")
    print("saved:", ", ".join(f"{OUT_BASENAME}.{f}" for f in FORMATS))
