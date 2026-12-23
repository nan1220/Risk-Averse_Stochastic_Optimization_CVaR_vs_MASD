"""Supplementary figures for the presentation and paper (no optimisation).

Reads only the stored final dataset (results/results.csv, results/scenario_results.csv) and
writes four figures to <figures_dir>/supplementary/ as PNG (300 dpi) and PDF, plus
supplementary_values.csv with every plotted number. Every plotted value is checked against
the stored results and recomputed from the scenario rows (src/metrics.py) before plotting.

S1  Revenue-cost waterfalls: E[Pi] change of mean-CVaR (lambda = 3) and mean-MASD (lambda = 1)
    relative to the risk-neutral solution (instance 1, baseline).
S2  E[Pi] versus CVaR_0.90 of profit loss, all four models (instance 1, baseline).
S3  Shutdown bridge of mean-CVaR at lambda = 7.5: objective (27) of the last open solution
    (lambda = 5 optimum) versus the shutdown solution (instance 1, baseline, alpha = 0.90).
S4  MASD(Z) reduction and expected excess units across the three uncertainty levels
    (instance 1, lambda = 1 and 3).

Usage: python src/supplementary_figures.py
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

from metrics import cvar, masd
from visualization import ALPHA_STYLE, COLOR, LABEL

ROOT = Path(__file__).resolve().parents[1]
CFG = yaml.safe_load(open(ROOT / "config.yaml", encoding="utf-8"))
RES = ROOT / CFG["paths"]["results_dir"]
OUT = ROOT / CFG["paths"]["figures_dir"] / "supplementary"

M = 1e6                      # all money in millions of currency units
REL = 1e-9                   # relative tolerance for checks against stored values
TEXT, GRID, WHITE = "#000000", "#d9d9d9", "#ffffff"
GAIN, LOSS = "#4d4d4d", "#c0392b"   # waterfall steps (neutral, not model colours)
ALPHA_MARKER = {a: m for a, (m, _) in ALPHA_STYLE.items()}   # same markers and line styles
ALPHA_LINE = {a: ls for a, (_, ls) in ALPHA_STYLE.items()}     # as the main figures
LEVELS = ["low", "baseline", "high"]
COST_GROUPS = {              # scenario_results.csv columns -> waterfall step
    "Purchase": ["cost_purchase"],
    "Process-\ning*": ["cost_disassembly", "cost_repair",
                                                            "cost_remanufacturing", "cost_disposal"],
    "Trans-\nport": ["cost_transport"],
    "Short-\nage": ["cost_shortage"],
    "Holding": ["cost_holding"],
}
VALUES = []                  # rows for supplementary_values.csv


def style():
    plt.rcParams.update({
        "figure.facecolor": WHITE, "axes.facecolor": WHITE, "savefig.facecolor": WHITE,
        "text.color": TEXT, "axes.labelcolor": TEXT, "axes.edgecolor": TEXT,
        "xtick.color": TEXT, "ytick.color": TEXT, "axes.grid": True, "grid.color": GRID,
        "grid.linewidth": 0.6, "axes.axisbelow": True, "font.size": 10, "axes.titlesize": 11,
        "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
        "pdf.fonttype": 42, "ps.fonttype": 42,
    })


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.png", dpi=300, bbox_inches="tight")
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight", metadata={"CreationDate": None})
    plt.close(fig)


def close(a, b, what):
    scale = max(1.0, abs(a), abs(b))
    assert abs(a - b) <= REL * scale, f"{what}: {a} vs {b}"


def num(s):
    """Numeric label with a typographic minus, as on the axis ticks."""
    return s.replace("-", "\u2212")


def record(figure, item, value, unit, source):
    VALUES.append({"figure": figure, "item": item, "value": value, "unit": unit, "source": source})


# ---------------------------------------------------------------- data access and checks

def load():
    res = pd.read_csv(RES / "results.csv")
    scen = pd.read_csv(RES / "scenario_results.csv")
    return res, scen


def rid(level, model, lam, alpha=None):
    a = "na" if alpha is None else f"{alpha:.2f}"      # run_id format of src/run.py
    return f"inst1_{level}_{model}_a{a}_lam{lam:g}"


def run(res, scen, run_id):
    """Summary row and scenario rows of one run, cross-checked."""
    r = res[res.run_id == run_id]
    assert len(r) == 1, f"{run_id}: {len(r)} summary rows"
    r = r.iloc[0]
    s = scen[scen.run_id == run_id].sort_values("scenario")
    assert len(s) == 9, f"{run_id}: {len(s)} scenario rows"
    assert r.status == "OPTIMAL" and bool(r.checks_passed), run_id
    p = s.p.to_numpy()
    close(p.sum(), 1.0, f"{run_id} probabilities")
    cost_cols = [c for cols in COST_GROUPS.values() for c in cols]
    for _, row in s.iterrows():   # scenario identities (17), (19), (20)
        close(row.revenue_sales + row.revenue_recycling, row.R, f"{run_id} R_s")
        close(row[cost_cols].sum(), row.Z, f"{run_id} Z_s")
        close(row.R - r.fixed_cost - row.Z, row.Pi, f"{run_id} Pi_s")
    close(p @ s.R, r.E_revenue, f"{run_id} E[R]")
    close(p @ s.Z, r.E_operating_cost, f"{run_id} E[Z]")
    close(p @ s.Pi, r.E_profit, f"{run_id} E[Pi]")
    close(p @ s.excess, r.E_excess, f"{run_id} E[excess]")
    close(masd(s.Z.to_numpy(), p), r.MASD_Z, f"{run_id} MASD(Z)")
    close(cvar(s.Z.to_numpy(), p, 0.90), r["CVaR_Z_0.90"], f"{run_id} CVaR0.90(Z)")
    close(cvar(-s.Pi.to_numpy(), p, 0.90), r["CVaR_loss_0.90"], f"{run_id} CVaR0.90(loss)")
    return r, s


def expected(s, cols):
    return float(s.p @ s[cols].sum(axis=1))


# ---------------------------------------------------------------- S1 revenue-cost waterfalls

def waterfall(ax, start_label, start, steps, end_label, end, color_start, color_end, fmt, end_alpha=1.0):
    labels = [start_label] + [k for k, _ in steps] + [end_label]
    x = np.arange(len(labels))
    level = start
    ax.bar(0, start, color=color_start, width=0.6)
    tops = [start]
    for i, (_, d) in enumerate(steps, start=1):
        bottom = level if d >= 0 else level + d
        ax.bar(i, abs(d), bottom=bottom, color=GAIN if d >= 0 else LOSS, width=0.6)
        ax.plot([i - 1 + 0.3, i - 0.3], [level, level], color=TEXT, lw=0.7)
        level += d
        tops.append(level)
        up = d >= 0
        ax.annotate(num(fmt(d, True)), (i, level if up else level), xytext=(0, 3 if up else -3),
                    textcoords="offset points", ha="center", va="bottom" if up else "top", fontsize=8)
    close(level, end, f"waterfall end {end_label}")
    ax.plot([len(steps) - 0.7, len(steps) + 0.7], [level, level], color=TEXT, lw=0.7)
    ax.bar(len(labels) - 1, end, color=color_end, alpha=end_alpha, width=0.6)
    for i, v in ((0, start), (len(labels) - 1, end)):
        ax.annotate(num(fmt(v, False)), (i, v), xytext=(0, 3 if v >= 0 else -3), textcoords="offset points",
                    ha="center", va="bottom" if v >= 0 else "top", fontsize=8, fontweight="bold")
    ax.set_xticks(x, labels, fontsize=8)
    ax.grid(axis="x", visible=False)
    return tops


def fig_s1(res, scen):
    rn, s_rn = run(res, scen, rid("baseline", "risk_neutral", 0))
    cases = [("mean_cvar", 3, 0.90, "(a) Mean–CVaR, λ = 3, α = 0.90"),
             ("mean_masd", 1, None, "(b) Mean–MASD, λ = 1")]
    # alpha check: at lambda = 3 every alpha gives the same mean-CVaR scenario economics
    for a in (0.80, 0.95):
        _, s_a = run(res, scen, rid("baseline", "mean_cvar", 3, a))
        _, s_9 = run(res, scen, rid("baseline", "mean_cvar", 3, 0.90))
        assert np.allclose(s_a[["R", "Z"]].to_numpy(), s_9[["R", "Z"]].to_numpy(), rtol=REL)
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.8))
    for ax, (model, lam, alpha, title) in zip(axes, cases):
        r, s = run(res, scen, rid("baseline", model, lam, alpha))
        steps = [("Sales\nrevenue", (expected(s, ["revenue_sales"]) - expected(s_rn, ["revenue_sales"])) / M),
                 ("Recycl.\nrevenue", (expected(s, ["revenue_recycling"]) - expected(s_rn, ["revenue_recycling"])) / M),
                 ("Fixed\ncost", -(r.fixed_cost - rn.fixed_cost) / M)]
        steps += [(k, -(expected(s, cols) - expected(s_rn, cols)) / M) for k, cols in COST_GROUPS.items()]
        close(sum(d for _, d in steps), (r.E_profit - rn.E_profit) / M, f"S1 {model} sum of steps")
        fmt = (lambda v, d: (f"{v:+.2f}" if round(v, 2) != 0 else "0.00") if d else f"{v:,.2f}")
        waterfall(ax, "Risk-\nneutral\nE[Π]", rn.E_profit / M, steps, LABEL[model].replace("–", "–\n") + "\nE[Π]",
                  r.E_profit / M, COLOR["risk_neutral"], COLOR[model], fmt)
        lo = min(rn.E_profit, r.E_profit) / M + min(0, min(np.cumsum([d for _, d in steps])))
        hi = rn.E_profit / M + max(0, max(np.cumsum([d for _, d in steps])))
        pad = 0.18 * (hi - lo)
        ax.set_ylim(lo - pad, hi + pad)
        ax.set_title(title, loc="left")
        ax.set_ylabel("Expected profit E[Π] (million)")
        for k, d in steps:
            record("S1", f"{model} lam={lam:g}: {k.replace('-' + chr(10), '').replace(chr(10), ' ')}", d, "M", rid("baseline", model, lam, alpha))
        record("S1", f"{model} lam={lam:g}: E[Pi]", r.E_profit / M, "M", rid("baseline", model, lam, alpha))
    record("S1", "risk_neutral: E[Pi]", rn.E_profit / M, "M", rid("baseline", "risk_neutral", 0))
    fig.text(0.0, -0.06, "Instance 1, baseline uncertainty. Steps = change in the expected value of each "
             "revenue or cost term relative to the risk-neutral solution (cost increases shown as losses). "
             "y-axes are truncated and scaled per panel.\n*Processing = disassembly, repair, remanufacturing and disposal. Mean–CVaR at λ = 3 has the same scenario economics "
             "for α = 0.80, 0.90 and 0.95.", fontsize=8, ha="left", va="top")
    fig.tight_layout()
    save(fig, "S1_waterfall_profit_change_instance1_baseline")


# ---------------------------------------------------------------- S2 E[Pi] vs profit-loss CVaR

def fig_s2(res, scen):
    d = res[(res.instance == 1) & (res.level == "baseline")].copy()
    for run_id in d.run_id:
        run(res, scen, run_id)
    d["alpha_key"] = d.alpha.where(d.alpha.notna(), None)
    d["exploratory"] = d.model.isin(["mean_masd", "centered_cvar"]) & (d["lambda"] > 1)
    fig, axes = plt.subplots(1, 2, figsize=(14.0, 5.2), gridspec_kw={"width_ratios": [1, 1.6]})
    for k, ax in enumerate(axes):
        for model in ["mean_cvar", "mean_masd", "centered_cvar"]:
            for a, g in d[d.model == model].groupby(d.alpha.fillna(-1)):
                a = None if a == -1 else a
                g = g.sort_values("lambda")
                g_op = g[~g.network_closed.astype(bool)]     # no line to the shutdown points
                ax.plot(g_op["CVaR_loss_0.90"] / M, g_op.E_profit / M, color=COLOR[model], lw=0.9, alpha=0.6,
                        ls=ALPHA_LINE[a])
                for expl, gg in g.groupby("exploratory"):
                    ax.plot(gg["CVaR_loss_0.90"] / M, gg.E_profit / M, ls="none", marker=ALPHA_MARKER[a], ms=6,
                            mfc=WHITE if expl else COLOR[model], mec=COLOR[model], mew=1.3)
        rn = d[d.model == "risk_neutral"].iloc[0]
        ax.plot(rn["CVaR_loss_0.90"] / M, rn.E_profit / M, marker="*", ms=15, color=COLOR["risk_neutral"],
                mec=TEXT, mew=0.6, ls="none", zorder=5)
        ax.set_xlabel("CVaR$_{0.90}$ of profit loss (million)  ← better")
        ax.set_ylabel("Expected profit E[Π] (million)")
    ax_full, ax_zoom = axes
    ax_full.set_title("(a) All 50 configurations", loc="left")
    shut = d[d.network_closed.astype(bool)]
    assert set(shut.model) == {"mean_cvar"} and set(shut["lambda"]) == {7.5, 10}
    sv = shut.iloc[0]
    ax_full.annotate(f"Mean–CVaR shutdown\n(λ = 7.5, 10; all α)\nE[Π] = " + num(f"{sv.E_profit / M:.2f}"),
                     (sv["CVaR_loss_0.90"] / M, sv.E_profit / M), xytext=(-125, 40), textcoords="offset points",
                     fontsize=8, arrowprops=dict(arrowstyle="->", color=TEXT, lw=0.7))
    op = d[~d.network_closed.astype(bool)]
    x0, x1 = op["CVaR_loss_0.90"].min() / M, op["CVaR_loss_0.90"].max() / M
    y0, y1 = op.E_profit.min() / M, op.E_profit.max() / M
    ax_full.add_patch(plt.Rectangle((x0 - 2, y0 - 3), x1 - x0 + 4, y1 - y0 + 9, fill=False, ec=TEXT, lw=0.7, ls="--"))
    ax_full.annotate("zoom (b)", (x1 + 2, y0 - 3), xytext=(4, -12), textcoords="offset points", fontsize=8)
    ax_zoom.set_xlim(x0 - 2, x1 + 2)
    ax_zoom.set_ylim(y0 - 3, y1 + 6)   # headroom for the risk-neutral note
    ax_zoom.set_title("(b) Operating networks (zoom)", loc="left")
    # lambda labels for the alpha = 0.90 / MASD series; (model, label) -> (lambda used for position, offset)
    labels = {("mean_cvar", "λ = 2"): (2, (11, -4)), ("mean_cvar", "λ = 3, 5"): (3, (8, 2)),
              ("mean_masd", "λ = 1"): (1, (2, 7)), ("mean_masd", "λ = 2"): (2, (-6, 7)),
              ("mean_masd", "λ = 3"): (3, (-12, 7)), ("mean_masd", "λ = 5"): (5, (2, -13)),
              ("mean_masd", "λ = 7.5"): (7.5, (-8, 7)), ("mean_masd", "λ = 10"): (10, (-8, 7)),
              ("centered_cvar", "λ = 1"): (1, (8, -4)), ("centered_cvar", "λ = 2, 3"): (2, (8, 3)),
              ("centered_cvar", "λ = 5"): (5, (8, -9)), ("centered_cvar", "λ = 7.5"): (7.5, (6, 4)),
              ("centered_cvar", "λ = 10"): (10, (-38, 6))}
    for (model, text), (lam, off) in labels.items():
        r = op[(op.model == model) & (op["lambda"] == lam) & (op.alpha.isna() | (op.alpha == 0.90))].iloc[0]
        ax_zoom.annotate(text, (r["CVaR_loss_0.90"] / M, r.E_profit / M), xytext=off, textcoords="offset points",
                         fontsize=7, color=COLOR[model], fontweight="bold")
    same = op[np.isclose(op.E_profit, rn.E_profit, rtol=REL, atol=1e-3) &
              np.isclose(op["CVaR_loss_0.90"], rn["CVaR_loss_0.90"], rtol=REL, atol=1e-3)]
    expect = {("risk_neutral", 0)} | {(m, 0.5) for m in ["mean_cvar", "mean_masd", "centered_cvar"]} | {("mean_cvar", 1), ("mean_cvar", 2)}
    assert set(zip(same.model, same["lambda"])) == expect and len(same) == 12, "annotation text no longer matches"
    ax_zoom.annotate(f"Risk-neutral (λ = 0) and {len(same) - 1} risk-averse configurations with the same values:\n"
                     "all models at λ = 0.5; mean–CVaR at λ = 1, and λ = 2 for α = 0.80",
                     (rn["CVaR_loss_0.90"] / M, rn.E_profit / M), xytext=(16, 14), textcoords="offset points",
                     fontsize=8, va="bottom", arrowprops=dict(arrowstyle="->", color=TEXT, lw=0.7, relpos=(0, 0)))
    handles = [plt.Line2D([], [], marker="*", ms=12, color=COLOR["risk_neutral"], ls="none", mec=TEXT, mew=0.6,
                          label=LABEL["risk_neutral"])]
    handles += [plt.Line2D([], [], color=COLOR[m], marker="s", ls="-", label=LABEL[m]) for m in ["mean_cvar", "mean_masd", "centered_cvar"]]
    handles += [plt.Line2D([], [], color=TEXT, marker=ALPHA_MARKER[a], ls=ALPHA_LINE[a], lw=0.9, label=lab) for a, lab in ((0.80, "α = 0.80"), (0.90, "α = 0.90"), (0.95, "α = 0.95"))]
    handles += [plt.Line2D([], [], color=TEXT, marker="D", ls=ALPHA_LINE[None], lw=0.9, label="MASD (no α)"),
                plt.Line2D([], [], color=TEXT, marker="o", mfc=WHITE, ls="none", label="hollow = exploratory\n(λ > 1, MASD and\ncentered CVaR)")]
    ax_zoom.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=8)
    fig.text(0.0, -0.04, "Instance 1, baseline uncertainty. Profit loss ℓ = −Π; a negative CVaR means that even the "
             "worst 10 % of outcomes are profits. Lines connect λ values of one series; marker and line style by α as in the main figures "
             "(solid: α = 0.80 or MASD, dashed: 0.90, dotted: 0.95).\nProfit-loss CVaR is an evaluation metric only; no model optimises it.", fontsize=8, ha="left", va="top")
    for _, r in d.iterrows():
        record("S2", f"{r.run_id}: E[Pi]", r.E_profit / M, "M", r.run_id)
        record("S2", f"{r.run_id}: CVaR0.90(loss)", r["CVaR_loss_0.90"] / M, "M", r.run_id)
    fig.tight_layout()
    save(fig, "S2_profit_vs_loss_cvar_instance1_baseline")


# ---------------------------------------------------------------- S3 shutdown bridge

def objective_m1(r, lam):
    """Objective (27) from stored metrics: E[Pi] - lambda * (F + CVaR_0.90(Z))."""
    return r.E_profit - lam * (r.fixed_cost + r["CVaR_Z_0.90"])


def fig_s3(res, scen):
    lam = 7.5
    op, _ = run(res, scen, rid("baseline", "mean_cvar", 5, 0.90))      # last open lambda
    sh, s_sh = run(res, scen, rid("baseline", "mean_cvar", lam, 0.90))  # first closed lambda
    assert not bool(op.network_closed) and bool(sh.network_closed) and sh.fixed_cost == 0
    close(objective_m1(op, 5), op.objective, "S3 open objective at its own lambda")
    close(objective_m1(sh, lam), sh.objective, "S3 shutdown objective")
    assert np.allclose(s_sh.Z, s_sh.Z.iloc[0]) and np.allclose(s_sh.sold, 0), "shutdown: Z constant, nothing sold"
    obj_open, obj_shut = objective_m1(op, lam) / M, objective_m1(sh, lam) / M
    steps = [("Expected profit\nsacrifice\nΔE[Π]", (sh.E_profit - op.E_profit) / M),
             ("Fixed-cost\npenalty avoided\nλ·ΔF", lam * (op.fixed_cost - sh.fixed_cost) / M),
             ("Operating-cost\nCVaR penalty avoided\nλ·ΔCVaR$_{0.90}$(Z)", lam * (op["CVaR_Z_0.90"] - sh["CVaR_Z_0.90"]) / M)]
    close(obj_open + sum(d for _, d in steps), obj_shut, "S3 bridge")
    lam_star = (op.E_profit - sh.E_profit) / (op.fixed_cost + op["CVaR_Z_0.90"] - sh["CVaR_Z_0.90"])
    fig, ax = plt.subplots(figsize=(9.0, 5.0))
    fmt = (lambda v, d: f"{v:+,.2f}" if d else f"{v:,.2f}")
    waterfall(ax, "Open design\n(λ = 5 optimum)\nobjective at λ = 7.5", obj_open, steps,
              "Shutdown\nobjective\nat λ = 7.5", obj_shut, COLOR["mean_cvar"], COLOR["mean_cvar"], fmt,
              end_alpha=0.45)
    ax.axhline(0, color=TEXT, lw=0.8)
    ax.set_ylabel("Mean–CVaR objective (27) at λ = 7.5 (million)")
    ax.set_ylim(-1700, 900)
    ax.set_title("Why mean–CVaR closes the network (instance 1, baseline, α = 0.90)", loc="left")
    box = (f"Objective = E[Π] − λ·[F + CVaR$_{{0.90}}$(Z)]\n"
           f"Open:          E[Π] = {op.E_profit / M:,.2f},  F = {op.fixed_cost / M:.2f},  CVaR = {op['CVaR_Z_0.90'] / M:.2f}\n"
           "Shutdown: E[Π] = " + num(f"{sh.E_profit / M:,.2f}") + f",  F = 0,  CVaR = {sh['CVaR_Z_0.90'] / M:.2f} (all demand short)\n"
           f"Shutdown preferred for λ > {lam_star:.2f} (this pair of solutions)")
    ax.text(0.99, 0.97, box, transform=ax.transAxes, ha="right", va="top", fontsize=8, multialignment="left",
            bbox=dict(boxstyle="round,pad=0.4", fc=WHITE, ec=GRID))
    fig.text(0.0, -0.03, "Reference = stored λ = 5 optimum (last open design), evaluated with λ = 7.5 from its stored "
             "E[Π], F and CVaR. The best open design at λ = 7.5 is not stored; the solver's choice of shutdown\nshows "
             "that no open design beats it. The same thresholds hold for α = 0.80 and 0.95 on this environment.",
             fontsize=8, ha="left", va="top")
    for k, d in steps:
        record("S3", k.replace("\n", " "), d, "M", f"{op.run_id} / {sh.run_id}")
    record("S3", "open objective at lambda=7.5", obj_open, "M", op.run_id)
    record("S3", "shutdown objective at lambda=7.5 (= stored objective)", obj_shut, "M", sh.run_id)
    record("S3", "break-even lambda for this pair", lam_star, "-", f"{op.run_id} / {sh.run_id}")
    fig.tight_layout()
    save(fig, "S3_shutdown_bridge_instance1_baseline")


# ---------------------------------------------------------------- S4 MASD reduction and excess

def fig_s4(res, scen):
    series = [("mean_cvar", 1, 0.90), ("mean_cvar", 3, 0.90), ("mean_masd", 1, None), ("mean_masd", 3, None),
              ("centered_cvar", 1, 0.90), ("centered_cvar", 3, 0.90)]
    width = 0.13
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.0, 6.8), sharex=True)
    x = np.arange(len(LEVELS))
    for j, (model, lam, alpha) in enumerate(series):
        red, exc = [], []
        for level in LEVELS:
            rn, _ = run(res, scen, rid(level, "risk_neutral", 0))
            r, _ = run(res, scen, rid(level, model, lam, alpha))
            red.append(100 * (rn.MASD_Z - r.MASD_Z) / rn.MASD_Z)
            exc.append(max(r.E_excess, 0.0))   # stored values ~ -1e-12 are rounding
            record("S4", f"{level} {model} lam={lam:g}: MASD(Z) reduction", red[-1], "%", r.run_id)
            record("S4", f"{level} {model} lam={lam:g}: E[excess]", exc[-1], "units", r.run_id)
        expl = model != "mean_cvar" and lam > 1
        kw = dict(width=width, color=COLOR[model], alpha=1.0 if lam == 1 else 0.45,
                  hatch="///" if expl else None, edgecolor=COLOR[model] if not expl else TEXT, lw=0.6,
                  label=f"{LABEL[model]}, λ = {lam:g}" + ("" if alpha is None else f", α = {alpha:.2f}") +
                        (" (exploratory)" if expl else ""))
        pos = x + (j - (len(series) - 1) / 2) * width
        ax1.bar(pos, red, **kw)
        ax2.bar(pos, exc, **kw)
        for xi, v in zip(pos, red):
            ax1.annotate(num(f"{v:.1f}"), (xi, v), xytext=(0, 2 if v >= 0 else -9), textcoords="offset points",
                         ha="center", fontsize=6.5)
        for xi, v in zip(pos, exc):
            ax2.annotate(f"{v:.0f}", (xi, v), xytext=(0, 2), textcoords="offset points", ha="center", fontsize=6.5)
    ax1.axhline(0, color=TEXT, lw=0.8)
    for ax in (ax1, ax2):
        ax.grid(axis="x", visible=False)
    ax1.margins(y=0.12)
    ax1.set_ylabel("MASD(Z) reduction vs\nrisk-neutral (%)")
    ax1.set_title("(a) Dispersion of operating cost", loc="left")
    ax2.set_ylabel("Expected excess deliveries\nE[ex] (units)")
    ax2.set_title("(b) Units delivered beyond demand (held as excess)", loc="left")
    ax2.set_xticks(x, ["Low", "Baseline", "High"])
    ax2.set_xlabel("Uncertainty level (same scenario values, wider probability spread)")
    ax1.legend(fontsize=7.5, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.32))
    fig.text(0.0, -0.01, "Instance 1. Reduction = (MASD$_{RN}$ − MASD)/MASD$_{RN}$; negative = MASD higher than "
             "risk-neutral. Faded bars: λ = 3; hatched: exploratory (λ > 1 for MASD and centered CVaR).\n"
             "Mean–CVaR at λ = 1 has the same E[Π], F and MASD(Z) as risk-neutral on all three levels (0.0 %, 0 units).",
             fontsize=8, ha="left", va="top")
    fig.tight_layout()
    save(fig, "S4_masd_reduction_and_excess_instance1")


def main():
    style()
    res, scen = load()
    fig_s1(res, scen)
    fig_s2(res, scen)
    fig_s3(res, scen)
    fig_s4(res, scen)
    pd.DataFrame(VALUES).to_csv(OUT / "supplementary_values.csv", index=False)
    print(f"4 figures (PNG + PDF) and supplementary_values.csv written to {OUT}; all checks passed.")


if __name__ == "__main__":
    main()
