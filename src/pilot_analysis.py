"""Pilot analysis (roadmap Phase 3): main instance, baseline uncertainty, all 50 settings.

Run from the repository root after the pilot runs:
    python src/run.py --instances 1 --levels baseline
    python src/pilot_analysis.py                  # add --skip-resolve to skip the MIPGap = 0 re-solve

Reads results/results.csv and results/scenario_results.csv (pilot rows only) and writes
results/pilot/ (tables) and figures/pilot/ (preliminary figures):
    checks.csv              completeness, per-run checks, monotonicity in lambda (cross-run)
    facility_summary.csv    design per setting, first lambda at which each design appears
    padding_summary.csv     avoidable cost, avoidable profit loss, over-collection, R openings
    alpha_equivalence.csv   same lambda, different alpha: same design and scenario economics?
                            identical flows? mutually optimal (alternative optima)?
    cvar_tail.csv           per run: CVaR_Z at each alpha vs. worst-case cost, worst scenario
    solutions.csv           distinct outcomes (design + scenario economics), common metrics,
                            flags for outcomes nondominated among the tested configurations
    solver_summary.csv      runtime, gap, nodes, memory; projection to the full grid
    solver_resolve.csv      the same 50 settings re-solved with MIPGap = 0 (diagnostic for the archived
                            MIPGap = 1e-4 pilot; redundant since config.yaml uses MIPGap = 0;
                            not part of the results dataset)
"""

import argparse
import json

import numpy as np
import pandas as pd

from data import ROOT, exactness_bound, load_config, load_instance, scenario_probabilities
import metrics as mt
import run as rn
import visualization as vz
from validate_risk_averse import cross_checks

LEVEL = "baseline"
DESIGN_COLS = {"y_A": str, "y_M": str, "y_R": str}
REL_SAME = 1e-6          # same scenario economics: every Z_s and R_s agrees to this relative tolerance
FLOW_SAME = 1e-6         # identical flows: every individual flow agrees to this absolute tolerance


def load(cfg):
    out = ROOT / cfg["paths"]["results_dir"]
    inst_no = cfg["instances"]["main_instance"]
    res = pd.read_csv(out / "results.csv", dtype=DESIGN_COLS)
    res = res[(res["instance"] == inst_no) & (res["level"] == LEVEL)].reset_index(drop=True)
    scen = pd.read_csv(out / "scenario_results.csv")
    scen = scen[scen["run_id"].isin(res["run_id"])]
    return inst_no, res, scen


def flows(rid, runs_dir):
    with open(runs_dir / f"{rid}.json", encoding="utf-8") as f:
        det = json.load(f)
    return {(at, i, j, u, s): v for at, rows in det["flows_[i,j,u,s,value]"].items() for i, j, u, s, v in rows}


def max_flow_diff(rid_a, rid_b, runs_dir):
    """Largest absolute difference of any individual flow between two runs (detail files)."""
    fa, fb = flows(rid_a, runs_dir), flows(rid_b, runs_dir)
    return max([abs(fa.get(k, 0.0) - fb.get(k, 0.0)) for k in set(fa) | set(fb)], default=0.0)


def zr(scen, rid):
    g = scen[scen["run_id"] == rid].sort_values("scenario")
    return g["Z"].to_numpy(), g["R"].to_numpy(), g["Pi"].to_numpy()


def same_solution(a, b, scen):
    """Economic equivalence: same facility design and the same scenario costs Z_s and revenues R_s
    (relative tolerance REL_SAME). Individual transportation flows may still differ (alternative
    optimal flow patterns with the same economics); see identical_flows()."""
    if (a["y_A"], a["y_M"], a["y_R"]) != (b["y_A"], b["y_M"], b["y_R"]):
        return False
    za, ra, _ = zr(scen, a["run_id"])
    zb, rb, _ = zr(scen, b["run_id"])
    tol = REL_SAME * max(np.abs(za).max(), np.abs(ra).max(), 1.0)
    return bool(np.abs(za - zb).max() <= tol and np.abs(ra - rb).max() <= tol)


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------

def checks(cfg, inst_no, res, scen):
    out = ROOT / cfg["paths"]["results_dir"]
    expected = {rn.run_id(inst_no, LEVEL, m, l, a) for m, l, a in rn.settings(cfg)}
    rows = [
        ("pilot", "exactly the 50 grid settings, each once", set(res["run_id"]) == expected
         and res["run_id"].is_unique and len(res) == 50, f"{len(res)} rows, {res['run_id'].nunique()} unique"),
        ("pilot", "one setup fingerprint for all runs", res["setup_hash"].nunique() == 1,
         ", ".join(res["setup_hash"].unique())),
        ("pilot", "every run OPTIMAL", (res["status"] == "OPTIMAL").all(), res["status"].value_counts().to_dict()),
        ("pilot", "every per-run check passed", res["checks_passed"].all(),
         f"{int(res['n_checks'].sum())} checks in {len(res)} runs; failed: "
         + "; ".join(res.loc[~res["checks_passed"], "run_id"])),
        ("pilot", "9 scenario rows per run, probabilities sum to 1",
         bool((scen.groupby("run_id").size() == 9).all() and np.allclose(scen.groupby("run_id")["p"].sum(), 1)
              and scen["run_id"].nunique() == len(res)), ""),
        ("pilot", "detail file and Gurobi log for every run",
         all((out / "runs" / f"{r}.json").exists() and (out / "logs" / f"{r}.log").exists()
             for r in res["run_id"]), ""),
    ]
    cc = res.assign(case=f"instance_{inst_no}")
    rows += [r for r in cross_checks(cc) if not r[1].startswith("lambda = 0")]   # only M0 runs at lambda = 0
    return pd.DataFrame(rows, columns=["scope", "check", "passed", "detail"])


# ---------------------------------------------------------------------------
# Facility decisions, padding, alpha equivalence, distinct solutions
# ---------------------------------------------------------------------------

def facility_summary(res):
    cols = ["model", "alpha", "lambda", "y_A", "y_M", "y_R", "n_open_A", "n_open_M", "n_open_R",
            "fixed_cost", "network_closed", "E_flow_via_R", "E_sold", "E_profit"]
    fs = res[cols].sort_values(["model", "alpha", "lambda"]).copy()
    fs["design"] = "A" + fs["y_A"] + " M" + fs["y_M"] + " R" + fs["y_R"]
    rn_design = fs.loc[fs["model"] == "risk_neutral", "design"].iloc[0]
    fs["differs_from_risk_neutral"] = fs["design"] != rn_design
    return fs


def padding_summary(res):
    base = res[res["model"] == "risk_neutral"].iloc[0]
    ps = res[["model", "alpha", "lambda", "monotone_criterion", "y_A", "y_R", "abs_gap",
              "E_avoidable_operating_cost", "max_avoidable_operating_cost", "scenarios_with_avoidable_cost",
              "E_avoidable_profit_loss", "scenarios_with_avoidable_loss", "avoidable_fixed_cost_R",
              "E_collected", "E_sold", "E_excess", "E_flow_via_R", "E_operating_cost", "E_profit",
              "padding", "wasteful_activity"]].copy()
    ps["extra_fixed_cost_vs_RN"] = res["fixed_cost"] - base["fixed_cost"]
    ps["extra_collected_vs_RN"] = res["E_collected"] - base["E_collected"]
    # avoidable profit loss (measure 2, same design and sales) is only part of the total
    # reduction in E[Pi] relative to the risk-neutral solution; the two are reported separately
    ps["avoidable_profit_loss_pct_of_E_profit"] = 100 * ps["E_avoidable_profit_loss"] / base["E_profit"]
    ps["E_profit_reduction_vs_RN"] = base["E_profit"] - res["E_profit"]
    ps["E_profit_reduction_vs_RN_pct"] = 100 * ps["E_profit_reduction_vs_RN"] / base["E_profit"]
    ps["beyond_abs_gap"] = ps["E_avoidable_profit_loss"] > ps["abs_gap"]

    def mechanism(r):
        num_tol = 1e-6 * r["E_operating_cost"]          # same order as the per-run tolerance in run.py
        if "1" not in r["y_A"]:
            return "network closed"
        m = []
        if r["avoidable_fixed_cost_R"] > 0:
            m.append("R opened, flow routed via R")
        if any(a == "1" and b == "0" for a, b in zip(r["y_A"], base["y_A"])):
            m.append("extra collection centre (associated with padding; necessity not tested)")
        if r["E_excess"] > 1e-6 and r["wasteful_activity"]:
            m.append("over-collection held as excess")
        if r["padding"] and not m:
            m.append("costlier routing")
        if r["wasteful_activity"] and r["E_sold"] < base["E_sold"] - 1e-6 and r["E_excess"] <= 1e-6:
            m.append("lower sales: risk trade-off, not waste")
        if not (r["padding"] or r["wasteful_activity"]) and max(
                r["E_avoidable_operating_cost"], r["E_avoidable_profit_loss"]) > num_tol:
            m.append("small waste within the MIP gap")
        return "; ".join(m)
    ps["mechanism"] = ps.apply(mechanism, axis=1)
    return ps.sort_values(["model", "alpha", "lambda"])


def alpha_equivalence(res, scen, runs_dir=None):
    """Pairs of alpha at the same model and lambda. same_design_and_scenario_economics is the
    economic equivalence of same_solution(); identical_flows compares every individual flow
    (needs runs_dir); mutually_optimal: each solution is optimal (within the gaps) for the other
    alpha as well (alternative optima)."""
    rows = []
    for model in ["mean_cvar", "centered_cvar"]:
        g = res[res["model"] == model]
        for lam in sorted(g["lambda"].unique()):
            gl = g[g["lambda"] == lam].sort_values("alpha")
            recs = [r for _, r in gl.iterrows()]
            for i in range(len(recs)):
                for j in range(i + 1, len(recs)):
                    a, b = recs[i], recs[j]
                    za, _, pa = zr(scen, a["run_id"])
                    zb, _, pb = zr(scen, b["run_id"])
                    p = scen.loc[scen["run_id"] == a["run_id"]].sort_values("scenario")["p"].to_numpy()
                    # cross-evaluation: is a's solution also optimal (within the gap) for b's alpha?
                    econ_a = {"Z": za, "F": a["fixed_cost"], "Pi": pa}
                    econ_b = {"Z": zb, "F": b["fixed_cost"], "Pi": pb}
                    loss_ab = mt.objective_value(econ_b, p, model, lam, b["alpha"]) - \
                        mt.objective_value(econ_a, p, model, lam, b["alpha"])
                    loss_ba = mt.objective_value(econ_a, p, model, lam, a["alpha"]) - \
                        mt.objective_value(econ_b, p, model, lam, a["alpha"])
                    tol_b, tol_a = b["abs_gap"] + a["abs_gap"] + 1.0, a["abs_gap"] + b["abs_gap"] + 1.0
                    rows.append({"model": model, "lambda": lam, "alpha_1": a["alpha"], "alpha_2": b["alpha"],
                                 "same_design": (a["y_A"], a["y_M"], a["y_R"]) == (b["y_A"], b["y_M"], b["y_R"]),
                                 "same_design_and_scenario_economics": same_solution(a, b, scen),
                                 "max_abs_flow_diff": (max_flow_diff(a["run_id"], b["run_id"], runs_dir)
                                                       if runs_dir is not None else np.nan),
                                 "max_abs_diff_Z_s": float(np.abs(za - zb).max()),
                                 "diff_E_profit": float(b["E_profit"] - a["E_profit"]),
                                 "sol1_loss_under_alpha2": loss_ab, "sol2_loss_under_alpha1": loss_ba,
                                 "mutually_optimal_within_gap": bool(loss_ab <= tol_b and loss_ba <= tol_a)})
    out = pd.DataFrame(rows)
    out["identical_flows"] = out["same_design_and_scenario_economics"] & (out["max_abs_flow_diff"] <= FLOW_SAME)
    return out


def cvar_tail(res, scen):
    """Whether CVaR_alpha(Z) equals the worst-case cost: true for every alpha whose tail mass
    1 - alpha fits inside the costliest scenario(s) (ties included)."""
    worst = scen.loc[scen.groupby("run_id")["Z"].idxmax(), ["run_id", "scenario", "p"]]
    t = res[["run_id", "model", "alpha", "lambda", "max_Z", "CVaR_Z_0.80", "CVaR_Z_0.90", "CVaR_Z_0.95"]].merge(
        worst.rename(columns={"scenario": "worst_scenario", "p": "p_worst"}), on="run_id")
    for a in ["0.80", "0.90", "0.95"]:
        t[f"CVaR_Z_{a}_equals_max_Z"] = np.isclose(t[f"CVaR_Z_{a}"], t["max_Z"], rtol=1e-9)
    return t


def distinct_solutions(res, scen, risk_cols):
    """Group runs with the same outcome (design and scenario economics, see same_solution) and flag
    outcomes that are nondominated in (E[Pi], risk) among the tested configurations of this data
    set. This is not the complete mathematical Pareto frontier of the model."""
    groups = []
    for _, r in res.sort_values(["model", "alpha", "lambda"]).iterrows():
        for g in groups:
            if same_solution(g[0], r, scen):
                g.append(r)
                break
        else:
            groups.append([r])
    rows = []
    for k, g in enumerate(groups):
        r0 = g[0]
        settings = [f"{r['model']}" + ("" if pd.isna(r["alpha"]) else f"/a={r['alpha']:.2f}") + f"/lam={r['lambda']:g}"
                    for r in g]
        rows.append({"solution": k + 1, "n_runs": len(g), "settings": " | ".join(settings),
                     "models": " ".join(sorted({r["model"] for r in g})),
                     "y_A": r0["y_A"], "y_M": r0["y_M"], "y_R": r0["y_R"],
                     **{c: r0[c] for c in ["E_profit", "fixed_cost", "E_operating_cost", "E_sold", "E_excess",
                                           "max_Z", "min_profit", "MASD_Z", "MASD_loss"] + list(risk_cols)}})
    sol = pd.DataFrame(rows)
    tol = 1e-6 * sol["E_profit"].abs().max()
    for col in list(risk_cols) + ["MASD_loss", "max_Z"]:
        eff = []
        for _, a in sol.iterrows():
            dominated = ((sol["E_profit"] >= a["E_profit"] - tol) & (sol[col] <= a[col] + tol)
                         & ((sol["E_profit"] > a["E_profit"] + tol) | (sol[col] < a[col] - tol))).any()
            eff.append(not dominated)
        sol[f"nondominated_{col}"] = eff
    return sol


# ---------------------------------------------------------------------------
# Solver performance
# ---------------------------------------------------------------------------

def solver_summary(cfg, res):
    n_full = len(rn.settings(cfg)) * len(cfg["instances"]["seeds"]) * len(cfg["uncertainty_levels"])
    rows = {
        "runs": len(res), "status": str(res["status"].value_counts().to_dict()),
        "runtime_total_s": res["runtime"].sum(), "runtime_mean_s": res["runtime"].mean(),
        "runtime_max_s": res["runtime"].max(), "time_limit_s": cfg["solver"]["TimeLimit"],
        "mip_gap_setting": cfg["solver"]["MIPGap"], "mip_gap_max": res["mip_gap"].max(),
        "abs_gap_max": res["abs_gap"].max(), "runs_with_gap_above_1e-9": int((res["mip_gap"] > 1e-9).sum()),
        "nodes_max": res["node_count"].max(), "max_mem_gb_max": res["max_mem_gb"].max(),
        "gurobi_version": res["gurobi_version"].iloc[0], "num_vars": int(res["num_vars"].max()),
        "num_bin_vars": int(res["num_bin_vars"].max()), "num_constrs_max": int(res["num_constrs"].max()),
        "full_grid_runs": n_full,
        "projected_full_grid_solver_time_s": res["runtime"].mean() * n_full,
    }
    return pd.DataFrame([rows]).T.rename(columns={0: "value"})


def resolve_exact(cfg, inst_no, res):
    """Diagnostic: re-solve the same 50 settings with MIPGap = 0 (nothing is written to the
    results dataset) and compare design, E[Pi], objective and the padding measures."""
    cfg0 = {**cfg, "solver": {**cfg["solver"], "MIPGap": 0.0}}
    scen_tab = pd.read_csv(ROOT / cfg["paths"]["data_dir"] / "scenarios.csv")
    inst_path = ROOT / cfg["paths"]["data_dir"] / f"instance_{inst_no}.json"
    inst = load_instance(inst_path)
    p = scenario_probabilities(scen_tab, LEVEL)
    bound = exactness_bound(inst)
    rows = []
    for _, r in res.iterrows():
        alpha = None if pd.isna(r["alpha"]) else float(r["alpha"])
        row, _, _ = rn.run_one(cfg0, inst_no, LEVEL, inst, p, r["model"], float(r["lambda"]), alpha,
                               r["run_id"], "diagnostic", bound, None)
        rows.append({"run_id": r["run_id"], "model": r["model"], "alpha": r["alpha"], "lambda": r["lambda"],
                     "status_gap0": row["status"], "checks_passed_gap0": row["checks_passed"],
                     "runtime_gap1e-4": r["runtime"], "runtime_gap0": row["runtime"],
                     "mip_gap_gap1e-4": r["mip_gap"], "mip_gap_gap0": row["mip_gap"],
                     "objective_gain_gap0": row["objective"] - r["objective"],
                     "E_profit_gap1e-4": r["E_profit"], "E_profit_gap0": row["E_profit"],
                     "design_gap1e-4": f"A{r['y_A']} M{r['y_M']} R{r['y_R']}",
                     "design_gap0": f"A{row['y_A']} M{row['y_M']} R{row['y_R']}",
                     "same_design": (r["y_A"], r["y_M"], r["y_R"]) == (row["y_A"], row["y_M"], row["y_R"]),
                     "E_avoidable_operating_cost_gap1e-4": r["E_avoidable_operating_cost"],
                     "E_avoidable_operating_cost_gap0": row["E_avoidable_operating_cost"],
                     "E_avoidable_profit_loss_gap1e-4": r["E_avoidable_profit_loss"],
                     "E_avoidable_profit_loss_gap0": row["E_avoidable_profit_loss"],
                     "CVaR_Z_0.90_gap1e-4": r["CVaR_Z_0.90"], "CVaR_Z_0.90_gap0": row["CVaR_Z_0.90"],
                     "MASD_Z_gap1e-4": r["MASD_Z"], "MASD_Z_gap0": row["MASD_Z"],
                     "failed_checks_gap0": row["failed_checks"]})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-resolve", action="store_true", help="skip the MIPGap = 0 diagnostic")
    args = ap.parse_args()
    cfg = load_config()
    inst_no, res, scen = load(cfg)
    tab = ROOT / cfg["paths"]["results_dir"] / "pilot"
    fig = ROOT / cfg["paths"]["figures_dir"] / "pilot"
    tab.mkdir(parents=True, exist_ok=True)
    fig.mkdir(parents=True, exist_ok=True)
    risk_cols = {"CVaR_Z_0.90": "CVaR_0.90(Z) (million)", "MASD_Z": "MASD(Z) (million)",
                 "CVaR_T_0.90": "CVaR_0.90(F + Z) (million)", "CVaR_loss_0.90": "CVaR_0.90(profit loss) (million)"}

    ck = checks(cfg, inst_no, res, scen)
    fs = facility_summary(res)
    ps = padding_summary(res)
    ae = alpha_equivalence(res, scen, ROOT / cfg["paths"]["results_dir"] / "runs")
    sol = distinct_solutions(res, scen, risk_cols)
    ss = solver_summary(cfg, res)
    ck.to_csv(tab / "checks.csv", index=False)
    fs.to_csv(tab / "facility_summary.csv", index=False)
    ps.to_csv(tab / "padding_summary.csv", index=False)
    ae.to_csv(tab / "alpha_equivalence.csv", index=False)
    ct = cvar_tail(res, scen)
    ct.to_csv(tab / "cvar_tail.csv", index=False)
    sol.to_csv(tab / "solutions.csv", index=False)
    ss.to_csv(tab / "solver_summary.csv")

    title = f"Pilot: instance {inst_no}, {LEVEL} uncertainty (preliminary)"
    vz.risk_profit(res, fig / "risk_profit.png", title, risk_cols)
    vz.metrics_vs_lambda(res, fig / "metrics_vs_lambda.png", title,
                         {"E_profit": "E[Π] (million)", "E_operating_cost": "E[Z] (million)",
                          "CVaR_Z_0.90": "CVaR_0.90(Z) (million)", "MASD_Z": "MASD(Z) (million)"})
    vz.facility_openings(res, fig / "facility_openings.png", title)
    pick = lambda m, a, l: rn.run_id(inst_no, LEVEL, m, l, a)
    vz.scenario_costs(scen, [(pick("risk_neutral", None, 0.0), "Risk-neutral", "risk_neutral"),
                             (pick("mean_cvar", 0.90, 3.0), "Mean–CVaR, α = 0.90, λ = 3", "mean_cvar"),
                             (pick("mean_masd", None, 5.0), "Mean–MASD, λ = 5", "mean_masd"),
                             (pick("centered_cvar", 0.90, 3.0), "Centered CVaR, α = 0.90, λ = 3", "centered_cvar")],
                      fig / "scenario_costs.png", title)

    pd.set_option("display.width", 220)
    print(f"checks: {len(ck)}, failed: {int((~ck['passed']).sum())}")
    if (~ck["passed"]).any():
        print(ck[~ck["passed"]].to_string(index=False))
    print("\n" + ss.to_string())
    print(f"\ndistinct solutions: {len(sol)}")
    print(sol[["solution", "n_runs", "models", "y_A", "y_M", "y_R", "E_profit", "CVaR_Z_0.90", "MASD_Z",
               "CVaR_T_0.90", "CVaR_loss_0.90"] + [c for c in sol if c.startswith("nondominated_")]].to_string(index=False))
    print("\nalpha pairs: same design and scenario economics", int(ae["same_design_and_scenario_economics"].sum()),
          "/", len(ae), "; identical flows", int(ae["identical_flows"].sum()),
          "; mutually optimal within gap", int(ae["mutually_optimal_within_gap"].sum()), "/", len(ae))
    print("CVaR_Z = max Z in", {a: int(ct[f"CVaR_Z_{a}_equals_max_Z"].sum()) for a in ["0.80", "0.90", "0.95"]},
          "of", len(ct), "runs")
    print("\n" + ps[["model", "alpha", "lambda", "E_avoidable_operating_cost", "E_avoidable_profit_loss",
                     "avoidable_profit_loss_pct_of_E_profit", "extra_collected_vs_RN", "E_excess",
                     "extra_fixed_cost_vs_RN", "mechanism"]].round(2).to_string(index=False))

    if not args.skip_resolve:
        rs = resolve_exact(cfg, inst_no, res)
        rs.to_csv(tab / "solver_resolve.csv", index=False)
        print(f"\nMIPGap = 0 re-solve: {int((rs['status_gap0'] == 'OPTIMAL').sum())}/{len(rs)} OPTIMAL, "
              f"checks passed {int(rs['checks_passed_gap0'].sum())}, designs changed "
              f"{int((~rs['same_design']).sum())}, max runtime {rs['runtime_gap0'].max():.3f} s, "
              f"max objective gain {rs['objective_gain_gap0'].max():.1f}")


if __name__ == "__main__":
    main()
