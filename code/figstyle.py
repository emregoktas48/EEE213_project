"""Colours of the site for the matplotlib figures (used by numerical.py and model.py).

Only the look is set here: dark background, light text, and the site's colour for each
part of the project. No data and no numbers.
"""
import matplotlib

SCREEN, INK, MUTED, RULE = "#1d2124", "#e4e8ea", "#aeb7bd", "#444b51"
YELLOW, ORANGE = "#f2c230", "#f08a3c"                      # numerical problem: RK4, Euler
TURQUOISE, MAGENTA = "#2ec4b6", "#e45c9c"                  # model; reference values
TP_COLOURS = {2: "#3aa59b", 12: "#2ec4b6", 20: "#a8ece5"}  # transmit power (dBm in the data file)


def use():
    matplotlib.rcParams.update({
        "figure.facecolor": SCREEN, "savefig.facecolor": SCREEN, "axes.facecolor": SCREEN,
        "text.color": INK, "axes.labelcolor": INK, "axes.titlecolor": INK,
        "axes.edgecolor": RULE, "xtick.color": MUTED, "ytick.color": MUTED,
        "grid.color": MUTED, "grid.alpha": 0.2, "axes.axisbelow": True,
        "axes.spines.top": False, "axes.spines.right": False,
        "legend.facecolor": SCREEN, "legend.edgecolor": RULE, "lines.linewidth": 1.8,
    })
