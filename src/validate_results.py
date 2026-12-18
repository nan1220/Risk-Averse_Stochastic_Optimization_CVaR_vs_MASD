"""Validation of the complete results dataset (roadmap Phase 4).

Run from the repository root after `python src/run.py`:
    python src/validate_results.py
Writes results/dataset_checks.csv and stops with exit code 1 if any check fails.

Checks
  completeness   exactly the 750 grid settings, 15/315/105/315 per model, 9 scenario rows each,
                 one detail file and log per run, no unsuccessful attempt left open
  settings       seeds, lambda/alpha grid, scenario probabilities and labels, setup fingerprints
                 recomputed from config.yaml, instance files and the current code
  solver         status OPTIMAL, gap closed (up to rounding), per-run checks, residuals
  recomputation  (cost components relative to Z_s, excess relative to units sold)
                 every solution rebuilt from its detail file (design, flows, sales); feasibility
                 (1)-(7), (10)-(16) and sold = min(delivered, demand); scenario economics,
                 all metrics, the model's own penalty and objective recomputed with metrics.py
                 and compared with results.csv, scenario_results.csv and Gurobi's objective
  cross-run      E[Pi] and each model's own penalty non-increasing in lambda (tolerance from
                 the absolute gaps); CVaR translation equivariance F + Z; CVaR_alpha(Z) = max Z
                 exactly when the tied worst-cost scenarios carry probability >= 1 - alpha
"""

import json
import sys

import numpy as np
import pandas as pd

from data import ARC_TYPES, NODE_TYPES, SIZE_KEY, ROOT, load_config, load_instance, scenario_probabilities
import metrics as mt
import run as rn
from validate_risk_averse import cross_checks
from validate_risk_neutral import TOL, feasibility_checks

DESIGN = {"y_A": str, "y_M": str, "y_R": str}
REL = 1e-9               # relative tolerance for recomputed values (flows below 1e-9 are not stored)


def rel_diff(a, b, ref=None):
    """Max abs difference relative to max|b|, or to max|ref| (e.g. total cost for a cost
    component, which can be ~0 when the omitted flows below 1e-9 carry it)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ref = b if ref is None else np.asarray(ref, float)
    return float(np.max(np.abs(a - b)) / max(1.0, np.max(np.abs(ref))))


def solution_from_detail(inst, det):
    """Rebuild x, y, w from the detail file; sh, ex from (8)-(9)."""
    n = {t: inst["sizes"][SIZE_KEY[t]] for t in NODE_TYPES}
    nu, ns = inst["sizes"]["products"], len(det["probabilities"])
    x = {at: np.zeros((n[at[0]], n[at[1]], nu, ns)) for at in ARC_TYPES}
    for at, rows in det["flows_[i,j,u,s,value]"].items():
        for i, j, u, s, v in rows:
            x[at][i, j, u, s] = v
    w = np.array(det["sold_[k,u,s]"])
    delivered = x["AK"].sum(axis=0) + x["MK"].sum(axis=0) + x["RK"].sum(axis=0)
    return {"y": {t: np.array(v, float) for t, v in det["design"].items()}, "x": x, "w": w,
            "sh": inst["params"]["demand"][:, :, None] - w, "ex": delivered - w}


def main():
    cfg = load_config()
    out = ROOT / cfg["paths"]["results_dir"]
    data_dir = ROOT / cfg["paths"]["data_dir"]
    res = pd.read_csv(out / "results.csv", dtype=DESIGN)
    scen = pd.read_csv(out / "scenario_results.csv")
    scen_tab = pd.read_csv(data_dir / "scenarios.csv")
    rows = []

    def add(scope, check, ok, detail=""):
        rows.append((scope, check, bool(ok), str(detail)))

    # ---- completeness ----
    grid = rn.settings(cfg)
    n_inst, levels = len(cfg["instances"]["seeds"]), list(cfg["uncertainty_levels"])
    expected = {rn.run_id(i, lv, m, l, a) for i in range(1, n_inst + 1) for lv in levels for m, l, a in grid}
    add("dataset", "exactly the grid settings, each once", set(res["run_id"]) == expected and res["run_id"].is_unique,
        f"{len(res)} rows, {res['run_id'].nunique()} unique, expected {len(expected)}")
    counts = res["model"].value_counts().to_dict()
    add("dataset", "runs per model 15 / 315 / 105 / 315",
        counts == {"risk_neutral": 15, "mean_cvar": 315, "mean_masd": 105, "centered_cvar": 315}, counts)
    per_run = scen.groupby("run_id").size()
    add("dataset", "6,750 scenario rows, 9 per run, same runs as results.csv",
        len(scen) == 9 * len(res) == 6750 and (per_run == 9).all() and set(per_run.index) == set(res["run_id"]),
        f"{len(scen)} rows")
    add("dataset", "one detail file and one Gurobi log per run",
        all((out / "runs" / f"{r}.json").exists() and (out / "logs" / f"{r}.log").exists() for r in res["run_id"]))
    failed = out / "failed_runs.csv"
    open_fail = set(pd.read_csv(failed)["run_id"]) - set(res["run_id"]) if failed.exists() else set()
    add("dataset", "no unsuccessful attempt left without a complete run", not open_fail,
        f"failed_runs.csv {'exists' if failed.exists() else 'absent'}; open: {sorted(open_fail)}")

    # ---- settings ----
    seeds = cfg["instances"]["seeds"]
    add("settings", "seed matches config.yaml", (res["seed"] == res["instance"].map(lambda i: seeds[i - 1])).all())
    lam_ok = res.apply(lambda r: (r["model"], r["lambda"], None if pd.isna(r["alpha"]) else r["alpha"]) in set(grid), axis=1)
    add("settings", "(model, lambda, alpha) in the D.2 grid", lam_ok.all())
    prob_ok, label_ok, hash_ok = True, True, True
    for (i, lv), g in res.groupby(["instance", "level"]):
        p = scenario_probabilities(scen_tab, lv)
        sg = scen[scen["run_id"].isin(g["run_id"])]
        prob_ok &= bool(np.allclose(sg["p"].to_numpy(), p[sg["scenario"].to_numpy() - 1], rtol=0, atol=1e-15))
        lab = scen_tab[scen_tab["level"] == lv].set_index("scenario")
        label_ok &= bool((sg["return_level"].to_numpy() == lab.loc[sg["scenario"], "return_level"].to_numpy()).all()
                         and (sg["price_level"].to_numpy() == lab.loc[sg["scenario"], "price_level"].to_numpy()).all())
        h = rn.setup_hash(cfg, data_dir / f"instance_{i}.json", p)
        hash_ok &= bool((g["setup_hash"] == h).all())
    add("settings", "scenario probabilities equal scenarios.csv (25) for the run's level", prob_ok)
    add("settings", "scenario return/price labels match", label_ok)
    add("settings", "setup fingerprint = current config, instance files, probabilities and code", hash_ok)

    # ---- solver ----
    add("solver", "every run status OPTIMAL", (res["status"] == "OPTIMAL").all() and res["solver_optimal"].all(),
        res["status"].value_counts().to_dict())
    add("solver", "MIP gap closed (<= 1e-9, rounding)", (res["mip_gap"] <= rn.GAP_ROUNDING).all(),
        f"max mip_gap {res['mip_gap'].max():.1e}, max abs gap {res['abs_gap'].max():.1e}")
    add("solver", "every per-run check passed", res["checks_passed"].all(), f"{int(res['n_checks'].sum())} checks")
    add("solver", "independent residual of (1)-(16) <= 1e-6", (res["max_violation"] <= TOL).all(),
        f"max {res['max_violation'].max():.1e}; Gurobi MaxVio max {res['gurobi_max_vio'].max():.1e}, "
        f"IntVio max {res['gurobi_int_vio'].max():.1e}")

    # ---- recomputation from the detail files ----
    insts = {i: load_instance(data_dir / f"instance_{i}.json") for i in range(1, n_inst + 1)}
    ev_cols = list(mt.evaluate({"R": np.zeros(2), "Z": np.zeros(2), "F": 0.0, "Pi": np.zeros(2)},
                               np.array([0.5, 0.5])).keys())
    worst = {"feas": 0.0, "summary": 0.0, "scenario": 0.0, "objective": 0.0, "design": 0}
    scen_idx = scen.set_index(["run_id", "scenario"]).sort_index()
    for _, r in res.iterrows():
        inst = insts[r["instance"]]
        with open(out / "runs" / f"{r['run_id']}.json", encoding="utf-8") as f:
            det = json.load(f)
        p = np.array(det["probabilities"])
        sol = solution_from_detail(inst, det)
        worst["feas"] = max(worst["feas"], max(v for k, v in feasibility_checks(inst, sol).items()
                                               if not k.startswith(("(8)", "(9)"))))
        econ = mt.scenario_economics(inst, sol)
        ev = mt.evaluate(econ, p)
        alpha = None if pd.isna(r["alpha"]) else r["alpha"]
        pen = mt.risk_penalty(econ, p, r["model"], alpha)
        obj = mt.objective_value(econ, p, r["model"], r["lambda"], alpha)
        worst["summary"] = max(worst["summary"], max(rel_diff(ev[c], r[c]) for c in ev_cols),
                               rel_diff(pen, r["penalty_independent"]))
        worst["objective"] = max(worst["objective"], rel_diff(obj, r["objective"]))
        sr = scen_idx.loc[r["run_id"]]
        worst["scenario"] = max(worst["scenario"], rel_diff(econ["R"], sr["R"]), rel_diff(econ["Z"], sr["Z"]),
                                rel_diff(econ["Pi"], sr["Pi"]), rel_diff(econ["F"] + econ["Z"], sr["T"]),
                                max(rel_diff(v, sr[f"cost_{k}"], sr["Z"]) for k, v in econ["cost"].items()),
                                rel_diff(sol["w"].sum(axis=(0, 1)), sr["sold"]),
                                rel_diff(econ["excess"].sum(axis=(0, 1)), sr["excess"], sr["sold"]))
        bits = {t: "".join(str(int(v)) for v in det["design"][t]) for t in det["design"]}
        worst["design"] += (bits["A"], bits["M"], bits["R"]) != (r["y_A"], r["y_M"], r["y_R"])
    add("recompute", "rebuilt solutions satisfy (1)-(7), (10)-(16), sold = min(delivered, demand)",
        worst["feas"] <= TOL, f"max violation {worst['feas']:.1e}")
    add("recompute", "design in detail files = design in results.csv", worst["design"] == 0, f"{worst['design']} mismatches")
    add("recompute", "scenario economics from detail files = scenario_results.csv", worst["scenario"] <= REL,
        f"max rel diff {worst['scenario']:.1e}")
    add("recompute", "all metrics and own penalty from detail files = results.csv", worst["summary"] <= REL,
        f"max rel diff {worst['summary']:.1e}")
    add("recompute", "objective recomputed from detail files = Gurobi objective", worst["objective"] <= 1e-7,
        f"max rel diff {worst['objective']:.1e}")

    # ---- summary vs scenario rows; translation equivariance; CVaR = max Z rule ----
    w_cons = w_trans = 0.0
    rule_bad = 0
    for _, r in res.iterrows():
        sr = scen_idx.loc[r["run_id"]]
        p, Z, T, Pi = sr["p"].to_numpy(), sr["Z"].to_numpy(), sr["T"].to_numpy(), sr["Pi"].to_numpy()
        w_cons = max(w_cons, rel_diff(p @ Pi, r["E_profit"]), rel_diff(p @ Z, r["E_operating_cost"]),
                     rel_diff(mt.masd(Z, p), r["MASD_Z"]), rel_diff(Z.max(), r["max_Z"]),
                     rel_diff(Pi.min(), r["min_profit"]), rel_diff(p @ sr["sold"].to_numpy(), r["E_sold"]))
        scale = max(1.0, np.abs(T).max())
        tied = p[Z >= Z.max() - 1e-9 * max(1.0, abs(Z.max()))].sum()
        for a in mt.ALPHAS:
            cz, ct = mt.cvar(Z, p, a), mt.cvar(T, p, a)
            w_trans = max(w_trans, abs(ct - r["fixed_cost"] - cz) / scale,
                          abs((ct - p @ T) - (cz - p @ Z)) / scale,
                          rel_diff(cz, r[f"CVaR_Z_{a:.2f}"]))
            equal_max = abs(cz - Z.max()) <= 1e-9 * max(1.0, abs(Z.max()))
            rule_bad += equal_max != (tied >= 1 - a - 1e-12)
        w_trans = max(w_trans, abs(mt.masd(T, p) - mt.masd(Z, p)) / scale)
    add("cross-run", "summary metrics = values from scenario_results.csv", w_cons <= REL, f"max rel diff {w_cons:.1e}")
    add("cross-run", "translation: CVaR(F+Z) = F + CVaR(Z), centered and MASD invariant", w_trans <= REL,
        f"max rel diff {w_trans:.1e}")
    add("cross-run", "CVaR_alpha(Z) = max Z  <=>  P(tied worst-cost scenarios) >= 1 - alpha", rule_bad == 0,
        f"{rule_bad} violations in {3 * len(res)} (run, alpha) pairs")

    mono = cross_checks(res.assign(case="instance_" + res["instance"].astype(str)))
    mono = [m for m in mono if not m[1].startswith("lambda = 0")]       # only M0 runs at lambda = 0
    add("cross-run", "E[Pi] non-increasing in lambda (105 series)",
        all(m[2] for m in mono if m[1].startswith("E[Pi]")), f"{sum(m[1].startswith('E[Pi]') for m in mono)} series")
    add("cross-run", "own risk penalty non-increasing in lambda (105 series)",
        all(m[2] for m in mono if m[1].startswith("own")), f"{sum(m[1].startswith('own') for m in mono)} series")

    checks = pd.DataFrame(rows, columns=["scope", "check", "passed", "detail"])
    checks.to_csv(out / "dataset_checks.csv", index=False)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_colwidth", 120)
    print(checks.to_string(index=False))
    print(f"\n{len(checks)} checks, {int((~checks['passed']).sum())} failed")
    sys.exit(0 if checks["passed"].all() else 1)


if __name__ == "__main__":
    main()
