"""Validation of the four objectives (26)-(29) on validation data only (not the main grid).

Run from the repository root:  python src/validate_risk_averse.py
Writes results/validation/risk_averse_solves.csv and risk_averse_checks.csv.

Cases
  fixture         data/validation/fixture_validation.json, baseline probabilities, only the
                  lambdas below the D.3 item 7 bound of the fixture (1 + 80/22 = 4.64).
  instance_small  data/instance_small.json, all three uncertainty levels, full lambda grid
                  (bound 85.6).
All four formulations are solved at every lambda of the case, including lambda = 0 (only for
the lambda = 0 equivalence check; the experiments run only the risk-neutral model there).

Per solve: feasibility (1)-(16) from the variable values; Gurobi objective vs. objective
recomputed by metrics.py; for lambda > 0 the auxiliary-based risk term (eta, phi, delta) vs.
the independent CVaR / MASD; status and gap; padding test (see padding_check).
Across solves: equal objectives at lambda = 0; E[Pi] and the model's own penalty
non-increasing in lambda (tolerance derived from the reported gaps).
"""

import numpy as np
import pandas as pd
import gurobipy as gp
from gurobipy import GRB

from data import ROOT, exactness_bound, load_config, load_instance, scenario_probabilities
import metrics as mt
import model as md_
from validate_risk_neutral import TOL, feasibility_checks

REL = 1e-7


def scale(*vals):
    return max([1.0] + [float(np.max(np.abs(v))) for v in vals])


# ---------------------------------------------------------------------------
# Stand-alone check of the CVaR linearisation (27a) with a free eta
# ---------------------------------------------------------------------------

def lp_cvar(v, p, alpha):
    """min eta + 1/(1-alpha) sum p_s phi_s, phi_s >= v_s - eta, phi >= 0, eta free (Gurobi LP)."""
    m = gp.Model("cvar_lp")
    m.Params.OutputFlag = 0
    eta = m.addVar(lb=-GRB.INFINITY, name="eta")
    phi = m.addVars(len(v), lb=0.0)
    m.addConstrs(phi[s] >= v[s] - eta for s in range(len(v)))
    m.setObjective(eta + gp.quicksum(p[s] * phi[s] for s in range(len(v))) / (1 - alpha), GRB.MINIMIZE)
    m.optimize()
    return m.ObjVal


def test_cvar_lp():
    rng = np.random.default_rng(2026)
    worst = 0.0
    for trial in range(300):
        n = int(rng.integers(2, 10))
        p = rng.random(n)
        p /= p.sum()                                   # unequal probabilities
        v = rng.normal(0, 100, n)
        if trial % 3 == 0:
            v = -np.abs(v) - 50                        # all values negative: eta must be < 0
        for a in mt.ALPHAS:                            # tails cut through atoms in general
            worst = max(worst, abs(lp_cvar(v, p, a) - mt.cvar(v, p, a)) / scale(v))
    return [("lp_cvar", "LP (27a) with free eta = sorting CVaR (300 random, unequal p, negative values)",
             worst < 1e-9, f"max rel diff {worst:.1e}")]


# ---------------------------------------------------------------------------
# Padding test
# ---------------------------------------------------------------------------

def _recourse_lp(inst, p, sol, econ, hold):
    """LP over the recourse for the same A and M decisions as sol, with R closed (the direct
    arcs are never longer by the triangle inequality and have no capacity limit).
    hold = "revenue": keep R_s >= R_s(sol) and minimise each Z_s.
    hold = "sales":   keep sales revenue sum_k Pri w >= that of sol and maximise each R_s - Z_s.
    Scenarios are independent once y is fixed, so one LP over all scenarios optimises each."""
    chk = md_.build_network_model(inst, p, name=f"padding_{hold}")
    for t in ["A", "M"]:
        for j, var in chk["y"][t].items():
            var.LB = var.UB = round(sol["y"][t][j])
    for var in chk["y"]["R"].values():
        var.UB = 0.0
    price = inst["params"]["price"]
    for s in range(len(p)):
        if hold == "revenue":
            target, expr = econ["R"][s], chk["R"][s]
        else:
            target = econ["revenue"]["sales"][s]
            expr = gp.quicksum(price[k, u, s] * chk["w"][k, u, s]
                               for k in range(price.shape[0]) for u in range(price.shape[1]))
        chk["model"].addConstr(expr >= target - 1e-9 * scale(target))
    if hold == "revenue":
        chk["model"].setObjective(gp.quicksum(chk["Z"]), GRB.MINIMIZE)
    else:
        chk["model"].setObjective(gp.quicksum(chk["R"][s] - chk["Z"][s] for s in range(len(p))), GRB.MAXIMIZE)
    chk["model"].Params.OutputFlag = 0
    chk["model"].optimize()
    assert chk["model"].Status == GRB.OPTIMAL, f"padding check LP ({hold}) not optimal"
    return chk


def padding_check(inst, p, sol, econ):
    """Two measures of cost that serves no purpose, both with the same A and M design:
    - avoidable operating cost Z_s - Z_s^min at unchanged revenue R_s (pure waste, e.g. a
      longer route or a dearer collection centre);
    - avoidable profit loss Pi_s^max - Pi_s at unchanged sales to second customers (also
      catches loss-making extra collection that only adds recycling revenue and excess);
    - avoidable fixed cost: fixed cost of open redistributors."""
    chk = _recourse_lp(inst, p, sol, econ, "revenue")
    avoid_op = np.maximum(econ["Z"] - np.array([e.getValue() for e in chk["Z"]]), 0.0)
    chk = _recourse_lp(inst, p, sol, econ, "sales")
    profit_max = np.array([chk["R"][s].getValue() - chk["Z"][s].getValue() for s in range(len(p))])
    avoid_loss = np.maximum(profit_max - (econ["R"] - econ["Z"]), 0.0)
    avoid_fixed = float(inst["params"]["fixed_cost"]["R"] @ np.round(sol["y"]["R"]))
    return avoid_op, avoid_loss, avoid_fixed


def strict_coefficient(model, lam, p):
    """Lower bound on the objective gain per unit of expected cost removed (D.3 item 7 bounds):
    > 0 means the criterion is strictly monotone in every Z_s, so no avoidable cost can remain
    at an optimum. None means not guaranteed (centered CVaR at lambda >= 1, MASD at lambda > 1)."""
    if model in ("risk_neutral", "mean_cvar"):
        return 1.0
    if model == "mean_masd" and lam <= 1:
        return 1.0 - lam * (1.0 - float(np.min(p)))
    if model == "centered_cvar" and lam < 1:
        return 1.0 - lam
    return None


# ---------------------------------------------------------------------------
# One solve
# ---------------------------------------------------------------------------

def solve_one(case, level, inst, p, model, lam, alpha, solver_cfg):
    md = md_.build_model(inst, p, model, lam, alpha, name=f"{case}_{model}")
    info = md_.solve(md, solver_cfg)
    rec = {"case": case, "level": level, "model": model, "lambda": lam,
           "alpha": alpha if alpha is not None else np.nan}
    rec.update({k: info[k] for k in ["status", "has_solution", "runtime", "objective",
                                     "best_bound", "mip_gap"]})
    label = f"{case}/{level}/{model}/lam={lam}/alpha={alpha}"
    rows = [(label, "status OPTIMAL", info["status"] == "OPTIMAL", info["status"])]
    if not info["has_solution"]:                   # no incumbent: record and skip solution checks
        rows.append((label, "incumbent available", False, "no feasible solution returned"))
        return rec, rows

    sol = md_.extract_solution(md)
    econ = mt.scenario_economics(inst, sol)
    ev = mt.evaluate(econ, p)
    pen = mt.risk_penalty(econ, p, model, alpha)
    obj_ind = mt.objective_value(econ, p, model, lam, alpha)
    abs_gap = abs(info["best_bound"] - info["objective"])

    viol = max(feasibility_checks(inst, sol).values())
    rows.append((label, "feasibility (1)-(16) and sold = min(delivered, demand)", viol <= TOL,
                 f"max violation {viol:.1e}"))
    d = abs(info["objective"] - obj_ind)
    rows.append((label, "Gurobi objective = independent objective", d <= REL * scale(obj_ind, econ["Z"]),
                 f"diff {d:.1e}"))
    rows.append((label, "MIP gap <= MIPGap", info["mip_gap"] <= solver_cfg["MIPGap"], f"{info['mip_gap']:.1e}"))
    if "eta" in md:
        rows.append((label, "eta is free (lb = -inf)", md["eta"].LB <= -GRB.INFINITY, ""))

    if lam > 0 and model != "risk_neutral":
        d = abs(sol["penalty_from_model"] - pen)
        rows.append((label, "auxiliary risk term = independent risk term", d <= 1e-6 * scale(pen, econ["Z"]),
                     f"model {sol['penalty_from_model']:.6f}, independent {pen:.6f}"))
        if "phi" in sol:
            d = np.max(np.abs(sol["phi"] - np.maximum(econ["Z"] - sol["eta"], 0.0)))
            rows.append((label, "phi_s = (Z_s - eta)^+", d <= 1e-6 * scale(econ["Z"]), f"{d:.1e}"))
        if "delta" in sol:
            d = np.max(np.abs(sol["delta"] - np.maximum(econ["Z"] - p @ econ["Z"], 0.0)))
            rows.append((label, "delta_s = (Z_s - E[Z])^+", d <= 1e-6 * scale(econ["Z"]), f"{d:.1e}"))

    avoid_op, avoid_loss, avoid_fixed = padding_check(inst, p, sol, econ)
    exp_avoid = float(p @ avoid_op)
    exp_loss = float(p @ avoid_loss)
    num_tol = 1e-6 * scale(econ["Z"])
    if model == "risk_neutral":   # E[Pi] itself is maximised, so no profit can be avoidable
        rows.append((label, "no avoidable profit loss at equal sales (risk-neutral)",
                     exp_loss <= abs_gap + num_tol, f"E[avoidable loss] {exp_loss:.2e}"))
    coef = strict_coefficient(model, lam, p)
    if lam <= 1:      # all four criteria are monotone for lambda <= 1: R must stay closed
        rows.append((label, "R closed under a monotone criterion", avoid_fixed == 0.0,
                     f"y_R = {sol['y']['R'].round().astype(int).tolist()}"))
    if coef is not None:
        tol_pad = (abs_gap + num_tol) / coef
        rows.append((label, "no avoidable cost under a strictly monotone criterion", exp_avoid <= tol_pad,
                     f"E[avoidable] {exp_avoid:.2e} <= {tol_pad:.2e}"))

    rec.update({
        "objective_independent": obj_ind, "penalty_independent": pen,
        "penalty_model": sol.get("penalty_from_model", np.nan),
        "eta": sol.get("eta", np.nan),
        **{k: ev[k] for k in ["E_profit", "E_revenue", "fixed_cost", "E_operating_cost",
                              "CVaR_Z_0.80", "CVaR_Z_0.90", "CVaR_Z_0.95", "MASD_Z", "max_Z",
                              "CVaR_T_0.80", "CVaR_T_0.90", "CVaR_T_0.95", "max_T",
                              "CVaR_loss_0.80", "CVaR_loss_0.90", "CVaR_loss_0.95",
                              "MASD_loss", "min_profit"]},
        "y_A": "".join(str(int(round(v))) for v in sol["y"]["A"]),
        "y_M": "".join(str(int(round(v))) for v in sol["y"]["M"]),
        "y_R": "".join(str(int(round(v))) for v in sol["y"]["R"]),
        "E_collected": float(p @ econ["inflow"].sum(axis=(0, 1))),
        "E_sold": float(p @ sol["w"].sum(axis=(0, 1))),
        "E_shortage": float(p @ econ["shortage"].sum(axis=(0, 1))),
        "E_excess": float(p @ econ["excess"].sum(axis=(0, 1))),
        "E_flow_via_R": float(p @ (sol["x"]["AR"].sum(axis=(0, 1, 2)) + sol["x"]["MR"].sum(axis=(0, 1, 2)))),
        "E_avoidable_operating_cost": exp_avoid,
        "max_avoidable_operating_cost": float(avoid_op.max()),
        "scenarios_with_avoidable_cost": " ".join(str(s + 1) for s in np.where(avoid_op > num_tol)[0]),
        "E_avoidable_profit_loss": exp_loss,
        "scenarios_with_avoidable_loss": " ".join(str(s + 1) for s in np.where(avoid_loss > num_tol)[0]),
        "avoidable_fixed_cost_R": avoid_fixed,
        "padding": bool(exp_avoid > (abs_gap + num_tol) or avoid_fixed > 0),
        "wasteful_activity": bool(exp_loss > (abs_gap + num_tol)),
        "monotone_criterion": lam <= 1, "strictly_monotone": coef is not None,
    })
    return rec, rows


# ---------------------------------------------------------------------------
# Checks across solves
# ---------------------------------------------------------------------------

def eps(r):
    """Absolute optimality tolerance of one solve: reported gap plus numerical slack."""
    return abs(r["best_bound"] - r["objective"]) + 1e-7 * max(1.0, abs(r["objective"]))


def cross_checks(solves):
    rows = []
    ok_df = solves[solves["has_solution"]]
    # lambda = 0: all formulations reach the same optimal objective
    for (case, level), g in ok_df[ok_df["lambda"] == 0].groupby(["case", "level"]):
        ref = g[g["model"] == "risk_neutral"].iloc[0]
        worst, ok = 0.0, True
        for _, r in g.iterrows():
            d = abs(r["objective"] - ref["objective"])
            worst = max(worst, d)
            ok &= d <= eps(r) + eps(ref)
        designs = sorted(set(g["y_A"] + "|" + g["y_M"] + "|" + g["y_R"]))
        rows.append((f"{case}/{level}", f"lambda = 0: {len(g)} formulations, equal objective", ok,
                     f"max diff {worst:.1e}; designs {designs}"))
    # monotonicity in lambda for fixed data, model and alpha (derivation in the AI log)
    for (case, level, model, alpha), g in ok_df[ok_df["model"] != "risk_neutral"].groupby(
            ["case", "level", "model", ok_df["alpha"].fillna(-1)]):
        g = g.sort_values("lambda")
        ok_e, ok_p, worst_e, worst_p = True, True, 0.0, 0.0
        for (_, a), (_, b) in zip(g.iterrows(), g.iloc[1:].iterrows()):
            e1, e2, dl = eps(a), eps(b), b["lambda"] - a["lambda"]
            tol_pen = (e1 + e2) / dl
            tol_e = e1 + a["lambda"] * tol_pen
            inc_e = b["E_profit"] - a["E_profit"]
            inc_p = b["penalty_independent"] - a["penalty_independent"]
            worst_e, worst_p = max(worst_e, inc_e - tol_e), max(worst_p, inc_p - tol_pen)
            ok_e &= inc_e <= tol_e
            ok_p &= inc_p <= tol_pen
        a_txt = "" if alpha == -1 else f"/alpha={alpha}"
        rows.append((f"{case}/{level}/{model}{a_txt}", "E[Pi] non-increasing in lambda", bool(ok_e),
                     f"max excess over tolerance {worst_e:.1e}"))
        rows.append((f"{case}/{level}/{model}{a_txt}", "own risk penalty non-increasing in lambda", bool(ok_p),
                     f"max excess over tolerance {worst_p:.1e}"))
    return rows


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def settings(lambdas, alphas):
    out = [("risk_neutral", 0.0, None)]
    for lam in lambdas:
        out += [("mean_cvar", lam, a) for a in alphas]
        out += [("mean_masd", lam, None)]
        out += [("centered_cvar", lam, a) for a in alphas]
    return out


def main():
    cfg = load_config()
    scen = pd.read_csv(ROOT / cfg["paths"]["data_dir"] / "scenarios.csv")
    lambdas, alphas = cfg["experiment"]["lambdas"], cfg["experiment"]["alphas"]

    fixture = load_instance(ROOT / "data" / "validation" / "fixture_validation.json")
    small = load_instance(ROOT / "data" / "instance_small.json")
    cases = [("fixture", fixture, ["baseline"]), ("instance_small", small, list(cfg["uncertainty_levels"]))]

    rows, recs = test_cvar_lp(), []
    for case, inst, levels in cases:
        bound = exactness_bound(inst)
        lams = [l for l in lambdas if l < bound]          # D.3 item 7 condition
        rows.append((case, "lambdas used satisfy D.3 item 7", all(l < bound for l in lams),
                     f"bound {bound:.3f}; lambdas {lams}"))
        for level in levels:
            p = scenario_probabilities(scen, level)
            for model, lam, alpha in settings(lams, alphas):
                rec, r = solve_one(case, level, inst, p, model, lam, alpha, cfg["solver"])
                recs.append(rec)
                rows += r

    solves = pd.DataFrame(recs)
    rows += cross_checks(solves)
    checks = pd.DataFrame(rows, columns=["case", "check", "passed", "detail"])

    out = ROOT / cfg["paths"]["results_dir"] / "validation"
    out.mkdir(parents=True, exist_ok=True)
    solves.to_csv(out / "risk_averse_solves.csv", index=False)
    checks.to_csv(out / "risk_averse_checks.csv", index=False)

    print(f"{len(solves)} solves, {len(checks)} checks, {int((~checks['passed']).sum())} failed")
    print(checks.groupby("check")["passed"].agg(["count", "sum"]).to_string())
    if (~checks["passed"]).any():
        print(checks[~checks["passed"]].to_string(index=False))
    flagged = solves[solves["has_solution"] & ((solves["padding"] == True) | (solves["wasteful_activity"] == True))]
    cols = ["case", "level", "model", "lambda", "alpha", "y_R", "E_avoidable_operating_cost",
            "scenarios_with_avoidable_cost", "E_avoidable_profit_loss", "scenarios_with_avoidable_loss",
            "E_excess", "E_flow_via_R"]
    print(f"\nSolutions with avoidable cost or avoidable profit loss: {len(flagged)}")
    if len(flagged):
        print(flagged[cols].round(3).to_string(index=False))
    print(f"\nstatus counts: {solves['status'].value_counts().to_dict()}; "
          f"max runtime {solves['runtime'].max():.3f} s; max gap {solves['mip_gap'].max():.1e}")


if __name__ == "__main__":
    main()
