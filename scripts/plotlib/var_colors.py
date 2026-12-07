"""
Colors and legend labels of the plotted variables, taken from data/plotstyles.csv.
"""

from matplotlib.patches import Patch

from utils import get_colormap_and_labels


def variable_cmap(variable_dict):
    """
    Expands the variables of a plot into colors and legend labels.

    Parameters:
    variable_dict (list, dict): The variables to plot, either as a list or as a mapping of
    variable names to their legend labels.

    Returns:
    tuple: The variable dictionary (lists are expanded to identity mappings), the list of
    variables, the variable-to-color mapping and the variable-to-label mapping.
    """
    if isinstance(variable_dict, list):
        variable_dict = {var: var for var in variable_dict}

    vars = list(variable_dict.keys())
    colors, labels = get_colormap_and_labels(variable_dict.values())

    return variable_dict, vars, dict(zip(vars, colors)), dict(zip(vars, labels))


def variable_legend_handles(vars, cmap, labels_dict):
    """Legend patches for the plotted variables, in plot order."""
    return [Patch(color=cmap[var], label=labels_dict[var]) for var in vars]
