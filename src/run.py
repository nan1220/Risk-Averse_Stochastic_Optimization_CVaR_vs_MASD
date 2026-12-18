"""Experiment runner (roadmap Phases 3-4), following docs/formulation.md v1.0.

Run from the repository root:
    python src/run.py --instances 1 --levels baseline     # pilot: main instance, 50 settings
    python src/run.py                                     # full grid: 750 runs

Grid (D.2): risk_neutral at lambda = 0; mean_cvar and centered_cvar at every lambda > 0 and
every alpha; mean_masd at every lambda > 0. All values come from config.yaml.

Each run builds a fresh model (model.build_model), solves it with the config.yaml solver
settings, evaluates the solution independently (metrics.py), checks it, and saves at once:
    results/runs/<run_id>.json      detail: design, flows, utilisation, sold/shortage/excess,
                                    uncollected returns, risk auxiliaries, solver record
    results/logs/<run_id>.log       Gurobi log
    results/scenario_results.csv    9 rows per run: probability, revenue, cost parts, Z, T, profit
    results/results.csv             1 summary row per complete run, written last
    results/failed_runs.csv         every unsuccessful attempt (fixed columns), never in the dataset

A run is complete only if it has an incumbent, status OPTIMAL and every check passed. Anything
else (no incumbent, time limit, failed check, exception) is appended to failed_runs.csv and
retried on the next start.

Resume: a run whose run_id is already in results.csv with the same setup fingerprint is
skipped. The fingerprint covers the formulation version, solver settings, Gurobi version,
instance file, scenario probabilities and the source code in CODE_FILES. If any of them
changed, the script stops instead of mixing results from different settings or code.

Optimality vs. numerical tolerance: `status` is Gurobi's verdict (OPTIMAL = gap closed to
MIPGap = 0 within Gurobi's tolerances; the reported mip_gap can be ~1e-16 from rounding).
`gurobi_max_vio` / `gurobi_int_vio` are Gurobi's residuals; `max_violation` is the independent
residual of (1)-(16) from metrics/validation code, checked against tol_feasibility.
"""

import argparse
import hashlib
import json
import os
import platform
import sys
from datetime import datetime

import numpy as np
import pandas as pd
import gurobipy as gp
from gurobipy import GRB

from data import (ROOT, FORMULATION_VERSION, LEVEL_NAMES, G_OF_S, H_OF_S, exactness_bound,
                  load_config, load_instance, scenario_probabilities)
import metrics as mt
import model as md_
from validate_risk_neutral import TOL, feasibility_checks
from validate_risk_averse import REL, padding_check, scale

FLOW_TOL = 1e-9          # flows below this are not written to the detail file
GAP_ROUNDING = 1e-9      # reported MIP gaps up to this count as closed (floating-point rounding)
CODE_FILES = ["data.py", "model.py", "metrics.py", "run.py", "validate_risk_neutral.py",
              "validate_risk_averse.py"]
FAILED_COLUMNS = ["run_id", "instance", "seed", "level", "model", "lambda", "alpha", "setup_hash",
                  "finished", "status", "has_solution", "solver_optimal", "runtime", "objective",
                  "best_bound", "mip_gap", "abs_gap", "max_violation", "failed_checks"]


# ---------------------------------------------------------------------------
# Grid and identifiers
# ---------------------------------------------------------------------------

def settings(cfg):
    """The 50 (model, lambda, alpha) settings of D.2, in a fixed order."""
    lams = [float(l) for l in cfg["experiment"]["lambdas"] if l > 0]
    alphas = [float(a) for a in cfg["experiment"]["alphas"]]
    out = [("risk_neutral", 0.0, None)]
    out += [("mean_cvar", l, a) for a in alphas for l in lams]
    out += [("mean_masd", l, None) for l in lams]
    out += [("centered_cvar", l, a) for a in alphas for l in lams]
    assert len(out) == len(set(out)) == 1 + 2 * len(lams) * len(alphas) + len(lams)
    return out


def run_id(instance, level, model, lam, alpha):
    a = "na" if alpha is None else f"{alpha:.2f}"
    return f"inst{instance}_{level}_{model}_a{a}_lam{lam:g}"


def file_sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def code_sha():
    """One hash over the source files that build, solve, evaluate and check a run."""
    h = hashlib.sha256()
    for name in CODE_FILES:
        with open(ROOT / "src" / name, "rb") as f:
            h.update(name.encode() + f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def setup_hash(cfg, inst_path, p):
    """Fingerprint of everything that determines a run's result besides its own setting."""
    key = {"formulation": FORMULATION_VERSION, "solver": cfg["solver"],
           "gurobi": ".".join(map(str, gp.gurobi.version())),
           "instance_sha256": file_sha(inst_path), "p": [repr(float(v)) for v in p],
           "code_sha256": code_sha()}
    return hashlib.sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()[:16]


# ---------------------------------------------------------------------------
# One run
# ---------------------------------------------------------------------------

def _bits(v):
    return "".join(str(int(round(x))) for x in v)


def scenario_rows(rid, inst, p, econ, sol, avoid_op, avoid_loss):
    P = inst["params"]
    collected = econ["inflow"].sum(axis=(0, 1))
    rows = []
    for s in range(len(p)):
        r = {"run_id": rid, "scenario": s + 1, "return_level": LEVEL_NAMES[G_OF_S[s]],
             "price_level": LEVEL_NAMES[H_OF_S[s]], "p": p[s],
             "revenue_sales": econ["revenue"]["sales"][s],
             "revenue_recycling": econ["revenue"]["recycling"][s], "R": econ["R"][s]}
        r.update({f"cost_{k}": v[s] for k, v in econ["cost"].items()})
        r.update({"Z": econ["Z"][s], "T": econ["F"] + econ["Z"][s], "Pi": econ["Pi"][s],
                  "returns_available": P["returns"][:, :, s].sum(), "collected": collected[s],
                  "uncollected": P["returns"][:, :, s].sum() - collected[s],
                  "sold": sol["w"][:, :, s].sum(), "shortage": econ["shortage"][:, :, s].sum(),
                  "excess": econ["excess"][:, :, s].sum(),
                  "flow_via_R": sol["x"]["AR"][..., s].sum() + sol["x"]["MR"][..., s].sum(),
                  "avoidable_operating_cost": avoid_op[s], "avoidable_profit_loss": avoid_loss[s]})
        rows.append(r)
    return rows


def detail_record(rid, setting, inst, p, info, sol, econ):
    P, x, cap = inst["params"], sol["x"], inst["params"]["capacity"]
    loads = {"A": econ["inflow"], "M": x["AM"].sum(axis=0), "R": x["AR"].sum(axis=0) + x["MR"].sum(axis=0),
             "L": x["AL"].sum(axis=0), "P": x["AP"].sum(axis=0)}
    flows = {at: [[int(i), int(j), int(u), int(s), float(x[at][i, j, u, s])]
                  for i, j, u, s in zip(*np.nonzero(x[at] > FLOW_TOL))] for at in x}
    return {
        "run_id": rid, "setting": setting, "probabilities": list(map(float, p)),
        "solver": info, "python": sys.version.split()[0], "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "design": {t: sol["y"][t].round().astype(int).tolist() for t in sol["y"]},
        "flows_[i,j,u,s,value]": flows,
        "utilisation_[site,u,s]": {t: (loads[t] / cap[t][:, :, None]).tolist() for t in loads},
        "sold_[k,u,s]": sol["w"].tolist(),
        "shortage_[k,u,s]": econ["shortage"].tolist(),
        "excess_[k,u,s]": econ["excess"].tolist(),
        "uncollected_[c,u,s]": (P["returns"] - x["CA"].sum(axis=1)).tolist(),
        "risk_auxiliaries": {k: (sol[k].tolist() if isinstance(sol[k], np.ndarray) else sol[k])
                             for k in ["eta", "phi", "delta", "penalty_from_model"] if k in sol},
    }


def run_one(cfg, instance, level, inst, p, model, lam, alpha, rid, h, bound, log_file, seed=None):
    solver_cfg = cfg["solver"]
    md = md_.build_model(inst, p, model, lam, alpha, name=rid)
    info = md_.solve(md, solver_cfg, log_file=log_file)
    row = {"run_id": rid, "instance": instance, "seed": seed, "level": level, "model": model,
           "lambda": lam, "alpha": np.nan if alpha is None else alpha, "setup_hash": h,
           "finished": datetime.now().isoformat(timespec="seconds")}
    row.update({k: info[k] for k in ["status", "has_solution", "runtime", "objective", "best_bound",
                                     "mip_gap", "node_count", "iter_count", "work", "max_mem_gb",
                                     "gurobi_max_vio", "gurobi_int_vio",
                                     "num_vars", "num_bin_vars", "num_constrs", "gurobi_version"]})
    row["solver_optimal"] = info["status"] == "OPTIMAL"          # Gurobi's verdict
    row["abs_gap"] = abs(info["best_bound"] - info["objective"])
    setting = {"instance": instance, "seed": seed, "level": level, "model": model, "lambda": lam,
               "alpha": alpha}
    if not info["has_solution"]:
        row.update({"checks_passed": False, "failed_checks": "no incumbent"})
        md["model"].dispose()
        return row, [], {"run_id": rid, "setting": setting, "solver": info}

    sol = md_.extract_solution(md)
    eta_lb = md["eta"].LB if "eta" in md else None
    md["model"].dispose()

    econ = mt.scenario_economics(inst, sol)
    ev = mt.evaluate(econ, p)
    pen = mt.risk_penalty(econ, p, model, alpha)
    obj_ind = mt.objective_value(econ, p, model, lam, alpha)
    avoid_op, avoid_loss, avoid_fixed = padding_check(inst, p, sol, econ)
    num_tol = 1e-6 * scale(econ["Z"])
    monotone = model in ("risk_neutral", "mean_cvar") or lam <= 1        # D.3 item 4

    # ---- independent checks ----
    viol = max(feasibility_checks(inst, sol).values())
    obj_diff = abs(info["objective"] - obj_ind)
    obj_tol = REL * scale(obj_ind, econ["Z"])
    checks = {
        "status OPTIMAL": info["status"] == "OPTIMAL",
        # with MIPGap = 0, OPTIMAL runs report gaps of ~1e-16 from floating-point rounding
        "MIP gap <= MIPGap (+ rounding)": info["mip_gap"] <= solver_cfg["MIPGap"] + GAP_ROUNDING,
        "lambda < D.3 item 7 bound": lam < bound,
        "feasibility (1)-(16), sold = min(delivered, demand)": viol <= TOL,
        "Gurobi objective = independent objective": obj_diff <= obj_tol,
        "CVaR_T = F + CVaR_Z (D.5)": all(abs(ev[f"CVaR_T_{a:.2f}"] - econ["F"] - ev[f"CVaR_Z_{a:.2f}"])
                                         <= 1e-9 * scale(ev["max_T"]) for a in mt.ALPHAS),
    }
    pen_diff = np.nan
    if eta_lb is not None:
        checks["eta free"] = eta_lb <= -GRB.INFINITY
    if model != "risk_neutral":
        pen_diff = abs(sol["penalty_from_model"] - pen)
        checks["auxiliary risk term = independent risk term"] = pen_diff <= 1e-6 * scale(pen, econ["Z"])
        if "phi" in sol:
            checks["phi_s = (Z_s - eta)^+"] = np.max(np.abs(
                sol["phi"] - np.maximum(econ["Z"] - sol["eta"], 0.0))) <= num_tol
        if "delta" in sol:
            checks["delta_s = (Z_s - E[Z])^+"] = np.max(np.abs(
                sol["delta"] - np.maximum(econ["Z"] - p @ econ["Z"], 0.0))) <= num_tol
    else:
        checks["no avoidable profit loss (risk-neutral)"] = p @ avoid_loss <= row["abs_gap"] + num_tol
    if monotone:
        checks["R closed under a monotone criterion (L1)"] = avoid_fixed == 0.0

    exp_avoid, exp_loss = float(p @ avoid_op), float(p @ avoid_loss)
    total_demand = inst["params"]["demand"].sum()
    row.update({
        "objective_independent": obj_ind, "objective_diff": obj_diff,
        "penalty_model": sol.get("penalty_from_model", np.nan), "penalty_independent": pen,
        "penalty_diff": pen_diff, "eta": sol.get("eta", np.nan), "max_violation": viol,
        "tol_feasibility": TOL, "tol_objective": obj_tol,
        **ev,
        "y_A": _bits(sol["y"]["A"]), "y_M": _bits(sol["y"]["M"]), "y_R": _bits(sol["y"]["R"]),
        **{f"n_open_{t}": int(round(sol["y"][t].sum())) for t in ["A", "M", "R"]},
        **{f"fixed_cost_{t}": float(inst["params"]["fixed_cost"][t] @ sol["y"][t].round()) for t in ["A", "M", "R"]},
        "network_closed": all(sol["y"][t].sum() < 0.5 for t in sol["y"]),
        "E_revenue_sales": float(p @ econ["revenue"]["sales"]),
        "E_revenue_recycling": float(p @ econ["revenue"]["recycling"]),
        "E_collected": float(p @ econ["inflow"].sum(axis=(0, 1))),
        "E_uncollected": float(p @ (inst["params"]["returns"] - sol["x"]["CA"].sum(axis=1)).sum(axis=(0, 1))),
        "E_sold": float(p @ sol["w"].sum(axis=(0, 1))),
        "E_shortage": float(p @ econ["shortage"].sum(axis=(0, 1))),
        "E_excess": float(p @ econ["excess"].sum(axis=(0, 1))),
        "E_fill_rate": float(p @ sol["w"].sum(axis=(0, 1))) / total_demand,
        "E_flow_via_R": float(p @ (sol["x"]["AR"].sum(axis=(0, 1, 2)) + sol["x"]["MR"].sum(axis=(0, 1, 2)))),
        "E_avoidable_operating_cost": exp_avoid,
        "max_avoidable_operating_cost": float(avoid_op.max()),
        "scenarios_with_avoidable_cost": " ".join(str(s + 1) for s in np.where(avoid_op > num_tol)[0]),
        "E_avoidable_profit_loss": exp_loss,
        "scenarios_with_avoidable_loss": " ".join(str(s + 1) for s in np.where(avoid_loss > num_tol)[0]),
        "avoidable_fixed_cost_R": avoid_fixed,
        "padding": bool(exp_avoid > row["abs_gap"] + num_tol or avoid_fixed > 0),
        "wasteful_activity": bool(exp_loss > row["abs_gap"] + num_tol),
        "monotone_criterion": monotone,
        "checks_passed": all(checks.values()),
        "failed_checks": "; ".join(k for k, ok in checks.items() if not ok),
        "n_checks": len(checks),
    })
    detail = detail_record(rid, setting, inst, p, info, sol, econ)
    detail["checks"] = {k: bool(v) for k, v in checks.items()}
    return row, scenario_rows(rid, inst, p, econ, sol, avoid_op, avoid_loss), detail


# ---------------------------------------------------------------------------
# Incremental saving
# ---------------------------------------------------------------------------

def append_csv(path, rows):
    """Append rows; the column set must match the existing file."""
    df = pd.DataFrame(rows)
    if path.exists():
        cols = list(pd.read_csv(path, nrows=0).columns)
        if cols != list(df.columns):
            raise SystemExit(f"{path.name}: columns differ from the existing file; "
                             "move the old file away before running with changed code")
    df.to_csv(path, mode="a", header=not path.exists(), index=False)


def write_json(path, obj):
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, default=float)
    os.replace(tmp, path)


def completed_runs(summary_path, scen_path):
    """run_id -> setup_hash of completed runs; drops scenario rows of interrupted runs."""
    if not summary_path.exists():
        if scen_path.exists():
            scen_path.unlink()
        return {}
    done = pd.read_csv(summary_path, usecols=["run_id", "setup_hash"], dtype=str)
    assert done["run_id"].is_unique, "duplicate run_id in results.csv"
    if scen_path.exists():
        scen = pd.read_csv(scen_path)
        keep = scen["run_id"].isin(done["run_id"])
        if not keep.all():
            scen[keep].to_csv(scen_path, index=False)
            print(f"removed {int((~keep).sum())} scenario rows of interrupted runs")
    return dict(zip(done["run_id"], done["setup_hash"]))


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run_grid(cfg, instances, levels, out):
    """Solve every missing run of the grid for the given instances and levels, in order."""
    data_dir = ROOT / cfg["paths"]["data_dir"]
    (out / "runs").mkdir(parents=True, exist_ok=True)
    (out / "logs").mkdir(parents=True, exist_ok=True)
    summary_path, scen_path, failed_path = out / "results.csv", out / "scenario_results.csv", out / "failed_runs.csv"
    done = completed_runs(summary_path, scen_path)
    scen_tab = pd.read_csv(data_dir / "scenarios.csv")
    grid = settings(cfg)

    n_new = n_skip = n_fail = 0
    for i in instances:
        inst_path = data_dir / f"instance_{i}.json"
        inst = load_instance(inst_path)
        seed = cfg["instances"]["seeds"][i - 1]
        assert inst["meta"]["seed"] == seed, f"instance {i}: seed in file differs from config.yaml"
        bound = exactness_bound(inst)
        assert max(l for _, l, _ in grid) < bound, f"instance {i}: lambda grid violates D.3 item 7"
        for level in levels:
            p = scenario_probabilities(scen_tab, level)
            h = setup_hash(cfg, inst_path, p)
            for model, lam, alpha in grid:
                rid = run_id(i, level, model, lam, alpha)
                if rid in done:
                    if done[rid] != h:
                        raise SystemExit(f"{rid} exists with a different setup fingerprint "
                                         f"({done[rid]} vs {h}); settings or code changed since it was run")
                    n_skip += 1
                    continue
                try:
                    row, srows, detail = run_one(cfg, i, level, inst, p, model, lam, alpha, rid, h,
                                                 bound, out / "logs" / f"{rid}.log", seed)
                except Exception as e:          # record and continue; the run is retried next time
                    row = {"run_id": rid, "instance": i, "seed": seed, "level": level, "model": model,
                           "lambda": lam, "alpha": np.nan if alpha is None else alpha, "setup_hash": h,
                           "finished": datetime.now().isoformat(timespec="seconds"), "status": "EXCEPTION",
                           "has_solution": False, "checks_passed": False,
                           "failed_checks": f"exception: {type(e).__name__}: {e}"}
                    srows, detail = [], None
                complete = bool(row.get("has_solution")) and row.get("status") == "OPTIMAL" \
                    and bool(row.get("checks_passed"))
                if detail is not None:
                    write_json(out / "runs" / f"{rid}.json", detail)
                if complete:
                    append_csv(scen_path, srows)
                    append_csv(summary_path, [row])          # last: marks the run as complete
                    done[rid] = h
                    n_new += 1
                else:
                    append_csv(failed_path, [{c: row.get(c, np.nan) for c in FAILED_COLUMNS}])
                    n_fail += 1
                print(f"{rid:<48} {row['status']:<10} {row.get('runtime', np.nan):7.3f}s  "
                      f"E[Pi] {row.get('E_profit', np.nan):14.1f}  "
                      f"{'ok' if complete else 'FAILED: ' + str(row.get('failed_checks'))}", flush=True)

    print(f"\n{n_new} runs completed, {n_skip} skipped (already complete), "
          f"{n_fail} unsuccessful (recorded in {failed_path.name}, retried on the next start)")
    return n_new, n_skip, n_fail


def main():
    cfg = load_config()
    n_inst = len(cfg["instances"]["seeds"])
    ap = argparse.ArgumentParser(description="Run the experiment grid (sequentially).")
    ap.add_argument("--instances", type=int, nargs="+", default=list(range(1, n_inst + 1)))
    ap.add_argument("--levels", nargs="+", default=list(cfg["uncertainty_levels"]),
                    choices=list(cfg["uncertainty_levels"]))
    args = ap.parse_args()
    run_grid(cfg, args.instances, args.levels, ROOT / cfg["paths"]["results_dir"])


if __name__ == "__main__":
    main()
