"""Style commun des figures (matplotlib -> SVG vectoriel).

Palette categorielle validee (scripts/validate_palette.js, mode clair, paires adjacentes) :
bleu #0072BD, vermillon #D95319, violet #7E2F8E, vert #2E7D32. Les courbes de reference
sont en gris, en pointilles. Les figures restent sur fond blanc (y compris en mode sombre
du site), comme des tirages papier.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = ROOT / "assets" / "figures"
DATA_DIR = ROOT / "tools" / "data"

C1, C2, C3, C4 = "#0072BD", "#D95319", "#7E2F8E", "#2E7D32"
SERIES = [C1, C2, C3, C4]
REF = "#8A8F98"      # courbe de reference (continu, theorie)
INK = "#191919"      # encre principale
INK2 = "#666666"     # encre secondaire (axes, legendes)
GRID = "#E7E7E7"
AXIS = "#C2C2C2"
# couleurs MATLAB courtes -> palette
MC = {"b": C1, "r": C2, "m": C3, "g": C4, "k": INK}

for ttf in (ROOT / "tools" / "fonts").glob("*.ttf"):
    font_manager.fontManager.addfont(str(ttf))

plt.rcParams.update({
    "font.family": "Barlow Semi Condensed",
    "font.size": 10,
    "axes.titlesize": 10.5,
    "axes.titleweight": "medium",
    "axes.titlepad": 6,
    "axes.labelsize": 9.5,
    "axes.labelcolor": INK2,
    "axes.edgecolor": AXIS,
    "axes.linewidth": 0.8,
    "axes.grid": True,
    "axes.axisbelow": True,
    "axes.prop_cycle": matplotlib.cycler(color=SERIES),
    "axes.formatter.use_mathtext": True,
    "grid.color": GRID,
    "grid.linewidth": 0.7,
    "xtick.color": INK2,
    "ytick.color": INK2,
    "xtick.labelsize": 8.8,
    "ytick.labelsize": 8.8,
    "xtick.major.size": 3,
    "ytick.major.size": 3,
    "legend.fontsize": 8.6,
    "legend.frameon": True,
    "legend.framealpha": 0.92,
    "legend.edgecolor": GRID,
    "legend.borderpad": 0.4,
    "lines.linewidth": 1.5,
    "lines.markersize": 4,
    "text.color": INK,
    "mathtext.fontset": "custom",
    "mathtext.rm": "Barlow Semi Condensed",
    "mathtext.it": "Barlow Semi Condensed:italic",
    "mathtext.bf": "Barlow Semi Condensed:medium",
    "mathtext.fallback": "stixsans",
    "figure.facecolor": "white",
    "savefig.facecolor": "white",
    "svg.fonttype": "path",
    "svg.hashsalt": "tp-signal-automatique",
    "figure.constrained_layout.use": True,
})


def fig(rows: int = 1, cols: int = 1, h: float | None = None, w: float = 7.4, **kw):
    """Cree une figure ; hauteur par defaut adaptee au nombre de lignes."""
    if h is None:
        h = 2.75 if rows == 1 else 1.95 * rows + 0.35
    f, ax = plt.subplots(rows, cols, figsize=(w, h), **kw)
    return f, ax


def stem(ax, x, y, color=C1, marker="o", filled=True, ms=3.6, lw=1.0, label=None,
         linestyle="-", zorder=3, baseline=True):
    """Equivalent sobre de stem() de MATLAB : tiges fines, marqueurs discrets."""
    import numpy as np
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    ax.vlines(x, 0, y, colors=color, linewidth=lw, linestyles=linestyle, zorder=zorder)
    ax.plot(x, y, linestyle="none", marker=marker, ms=ms, color=color,
            markerfacecolor=color if filled else "white", markeredgewidth=1.0,
            label=label, zorder=zorder + 1)
    if baseline:
        ax.axhline(0, color=AXIS, linewidth=0.8, zorder=1)


def unit_circle(ax, lim=1.25):
    import numpy as np
    th = np.linspace(0, 2 * np.pi, 400)
    ax.plot(np.cos(th), np.sin(th), color=INK2, lw=0.8, ls=(0, (2, 2)), zorder=1)
    ax.axhline(0, color=AXIS, lw=0.8, zorder=1)
    ax.axvline(0, color=AXIS, lw=0.8, zorder=1)
    ax.set_aspect("equal")
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_xlabel("Partie réelle")
    ax.set_ylabel("Partie imaginaire")


def zplane(ax, zeros, poles, lim=None, title=None):
    """Equivalent de zplane : zeros 'o', poles 'x', multiplicites annotees."""
    import numpy as np
    zeros = np.atleast_1d(np.asarray(zeros, complex))
    poles = np.atleast_1d(np.asarray(poles, complex))
    m = max([1.0] + [abs(v) for v in np.concatenate([zeros, poles])])
    unit_circle(ax, lim or max(1.25, 1.15 * m))
    if zeros.size:
        ax.plot(zeros.real, zeros.imag, "o", ms=8, mfc="none", mec=C1, mew=1.4, label="zéros", zorder=4)
    if poles.size:
        ax.plot(poles.real, poles.imag, "x", ms=8, color=C2, mew=1.6, label="pôles", zorder=4)
    for arr in (zeros, poles):
        vals = [complex(round(v.real, 6), round(v.imag, 6)) for v in arr]
        for v in set(vals):
            k = vals.count(v)
            if k > 1:
                ax.annotate(str(k), (v.real, v.imag), xytext=(7, 6), textcoords="offset points",
                            fontsize=9, color=INK)
    ax.legend(loc="upper left")
    if title:
        ax.set_title(title)


def save(f, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    f.savefig(path, format="svg", metadata={"Date": None, "Creator": None})
    plt.close(f)


def dump(name: str, data: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    (DATA_DIR / f"{name}.json").write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
