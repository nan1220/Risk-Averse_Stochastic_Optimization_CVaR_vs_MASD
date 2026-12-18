"""Figures from the results files (matplotlib only). Used by pilot_analysis.py; the Phase 5
outputs will reuse these functions.

Colours: one fixed colour per model (validated categorical slots 1-3), risk-neutral in neutral
grey; alpha is shown by marker and line style, never by colour.
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SURFACE, TEXT, TEXT2, GRID = "#ffffff", "#191919", "#666666", "#e6e6e6"
COLOR = {"risk_neutral": "#666666", "mean_cvar": "#257de0", "mean_masd": "#f47230",
         "centered_cvar": "#00b894"}
LABEL = {"risk_neutral": "Risk-neutral", "mean_cvar": "Mean–CVaR", "mean_masd": "Mean–MASD",
         "centered_cvar": "Centered CVaR"}
ALPHA_STYLE = {0.80: ("o", "-"), 0.90: ("s", "--"), 0.95: ("^", ":"), None: ("D", "-")}
M = 1e6


def _style():
    plt.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "axes.edgecolor": GRID, "axes.labelcolor": TEXT, "text.color": TEXT,
        "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.grid": True, "grid.color": GRID,
        "grid.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False,
        "font.size": 9, "axes.titlesize": 10, "legend.frameon": False, "lines.linewidth": 2,
    })


def _series(df):
    """(model, alpha, rows sorted by lambda) for every risk model and alpha."""
    out = []
    for model in ["mean_cvar", "mean_masd", "centered_cvar"]:
        g = df[df["model"] == model]
        alphas = [None] if model == "mean_masd" else sorted(g["alpha"].dropna().unique())
        for a in alphas:
            sub = g if a is None else g[np.isclose(g["alpha"], a)]
            out.append((model, None if a is None else round(float(a), 2), sub.sort_values("lambda")))
    return out


def _series_label(model, a):
    return LABEL[model] if a is None else f"{LABEL[model]}, α = {a:.2f}"


def risk_profit(df, path, title, risk_cols):
    """E[Pi] against several common risk metrics, one panel each; points in lambda order."""
    _style()
    closed = df[df["network_closed"]]
    df = df[~df["network_closed"]]
    fig, axes = plt.subplots(1, len(risk_cols), figsize=(4.2 * len(risk_cols), 4.4), squeeze=False)
    for ax, (col, xlabel) in zip(axes[0], risk_cols.items()):
        for model, a, g in _series(df):
            marker, ls = ALPHA_STYLE[a]
            ax.plot(g[col] / M, g["E_profit"] / M, ls=ls, marker=marker, ms=6, lw=1.5,
                    color=COLOR[model], mec=SURFACE, mew=1.2, label=_series_label(model, a), alpha=0.9)
        rn = df[df["model"] == "risk_neutral"]
        ax.plot(rn[col] / M, rn["E_profit"] / M, ls="none", marker="*", ms=13, color=COLOR["risk_neutral"],
                mec=SURFACE, mew=1.2, label=LABEL["risk_neutral"], zorder=5)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("E[Π] (million)")
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.02))
    note = ""
    if len(closed):
        runs = ", ".join(sorted({f"{LABEL[r.model]} λ = {r['lambda']:g}" for _, r in closed.iterrows()}))
        note = f"\nNot shown (network closed, E[Π] = {closed['E_profit'].iloc[0] / M:.1f} M): {runs}"
    fig.suptitle(title + note, fontsize=10, color=TEXT)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def metrics_vs_lambda(df, path, title, cols):
    """Small multiples: each metric against lambda, one line per model and alpha."""
    _style()
    closed = df[df["network_closed"]]
    df = df[~df["network_closed"]]
    if len(closed):
        runs = ", ".join(sorted({f"{LABEL[r.model]} λ = {r['lambda']:g}" for _, r in closed.iterrows()}))
        title += f"\nNot shown (network closed): {runs}"
    fig, axes = plt.subplots(1, len(cols), figsize=(3.6 * len(cols), 3.8), squeeze=False)
    rn = df[df["model"] == "risk_neutral"].iloc[0]
    for ax, (col, ylabel) in zip(axes[0], cols.items()):
        ax.axhline(rn[col] / M, color=COLOR["risk_neutral"], lw=1, ls="-", label="Risk-neutral (λ = 0)")
        for model, a, g in _series(df):
            marker, ls = ALPHA_STYLE[a]
            ax.plot(g["lambda"], g[col] / M, ls=ls, marker=marker, ms=5, lw=1.5, color=COLOR[model],
                    mec=SURFACE, mew=1, label=_series_label(model, a))
        ax.set_xlabel("λ")
        ax.set_ylabel(ylabel)
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.04))
    fig.suptitle(title, fontsize=10)
    fig.tight_layout(rect=(0, 0.12, 1, 1))
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def facility_openings(df, path, title):
    """Open sites (rows) for every setting (columns), grouped by model and alpha."""
    _style()
    cols, groups = [], []
    rn = df[df["model"] == "risk_neutral"]
    cols.append(rn.iloc[0])
    groups.append(("RN", 0, 0))
    for model, a, g in _series(df):
        start = len(cols)
        cols += [r for _, r in g.iterrows()]
        name = {"mean_cvar": "M1", "mean_masd": "M2", "centered_cvar": "M3"}[model]
        groups.append((name if a is None else f"{name} α={a:.2f}", start, len(cols) - 1))
    sites = [(t, j) for t in "AMR" for j in range(5)]
    mat = np.array([[int(r[f"y_{t}"][j]) for r in cols] for t, j in sites], dtype=float)

    fig, ax = plt.subplots(figsize=(13, 4.6))
    ax.grid(False)
    for i, (t, j) in enumerate(sites):
        for c in range(len(cols)):
            face = COLOR["mean_cvar"] if mat[i, c] else "#f2f2f2"
            ax.add_patch(plt.Rectangle((c + 0.06, i + 0.06), 0.88, 0.88, color=face, lw=0))
    ax.set_xlim(0, len(cols))
    ax.set_ylim(len(sites), -1.6)
    ax.set_yticks(np.arange(len(sites)) + 0.5, [f"{t}{j + 1}" for t, j in sites])
    ax.set_xticks(np.arange(len(cols)) + 0.5, [f"{r['lambda']:g}" for r in cols], fontsize=7)
    ax.set_xlabel("λ")
    for name, a, b in groups:
        ax.text((a + b + 1) / 2, -0.6, name, ha="center", va="center", fontsize=8, color=TEXT)
        if a > 0:
            ax.axvline(a, color=TEXT2, lw=0.8)
    for y in (5, 10):
        ax.axhline(y, color=TEXT2, lw=0.8)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(title + "   (filled = open; A collection, M manufacturer, R redistributor)", loc="left")
    fig.tight_layout()
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def scenario_costs(scen, picks, path, title):
    """Operating cost Z_s per scenario for selected runs: picks = [(run_id, label, model)]."""
    _style()
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    styles = ["-", "--", "-.", ":"]
    for i, (rid, label, model) in enumerate(picks):
        g = scen[scen["run_id"] == rid].sort_values("scenario")
        ax.plot(g["scenario"], g["Z"] / M, marker="o", ms=6, lw=1.5, ls=styles[i % 4],
                color=COLOR[model], mec=SURFACE, mew=1.2, label=label)
    g = scen[scen["run_id"] == picks[0][0]].sort_values("scenario")
    ax.set_xticks(g["scenario"], [f"{s}\n{r}/{p}\np={q:.2f}" for s, r, p, q in
                                  zip(g["scenario"], g["return_level"], g["price_level"], g["p"])], fontsize=7)
    ax.set_xlabel("scenario (returns / price level, probability)")
    ax.set_ylabel("operating cost Z_s (million)")
    ax.legend(loc="lower left")
    ax.set_title(title, loc="left")
    fig.tight_layout()
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def frontier_grid(df, path, title, risk_cols, panel_col, panels, panel_title, include_closed=False):
    """E[Pi] against common risk metrics (rows) for several data subsets (columns), points in
    lambda order. Hollow markers: lambda > 1 for mean-MASD and centered CVaR (exploratory).
    Shutdown solutions (nothing open) are left out of the zoomed axes and listed under each
    panel unless include_closed is True."""
    _style()
    nr, nc = len(risk_cols), len(panels)
    fig, axes = plt.subplots(nr, nc, figsize=(4.1 * nc, 3.5 * nr + 0.6), squeeze=False)
    for c, key in enumerate(panels):
        sub = df[df[panel_col] == key]
        closed = sub[sub["network_closed"]]
        shown = sub if include_closed else sub[~sub["network_closed"]]
        for r, (col, xlabel) in enumerate(risk_cols.items()):
            ax = axes[r][c]
            for model, a, g in _series(shown):
                marker, ls = ALPHA_STYLE[a]
                ax.plot(g[col] / M, g["E_profit"] / M, ls=ls, lw=1.3, color=COLOR[model], alpha=0.85,
                        label=_series_label(model, a))
                expl = (g["lambda"] > 1) & (model != "mean_cvar")
                for mask, face in ((~expl, COLOR[model]), (expl, SURFACE)):
                    ax.plot(g.loc[mask, col] / M, g.loc[mask, "E_profit"] / M, ls="none", marker=marker, ms=6,
                            mfc=face, mec=COLOR[model] if face == SURFACE else SURFACE, mew=1.3)
            rn = shown[shown["model"] == "risk_neutral"]
            ax.plot(rn[col] / M, rn["E_profit"] / M, ls="none", marker="*", ms=13, color=COLOR["risk_neutral"],
                    mec=SURFACE, mew=1.2, label=LABEL["risk_neutral"], zorder=5)
            ax.set_xlabel(xlabel)
            if c == 0:
                ax.set_ylabel("E[Π] (million)")
            if r == 0:
                ax.set_title(panel_title(key))
            if len(closed) and not include_closed and r == nr - 1:
                lams = sorted(closed["lambda"].unique())
                vals = ", ".join(f"{lab.split(' (')[0]} = {closed[k].iloc[0] / M:.1f}" for k, lab in risk_cols.items())
                ax.text(0.0, -0.32, f"Network closed, not shown: Mean–CVaR λ ∈ {{{', '.join(f'{l:g}' for l in lams)}}}\n"
                        f"(E[Π] = {closed['E_profit'].iloc[0] / M:.1f}, {vals}; million)",
                        transform=ax.transAxes, fontsize=7, color=TEXT2, va="top")
    handles, labels = axes[0][0].get_legend_handles_labels()
    handles.append(plt.Line2D([], [], ls="none", marker="o", mfc=SURFACE, mec=TEXT2, mew=1.3, ms=6))
    labels.append("hollow: λ > 1, exploratory (MASD, centered CVaR)")
    fig.legend(handles, labels, loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.06 if not include_closed else -0.03))
    fig.suptitle(title, fontsize=10)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
