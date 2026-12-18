"""Validation of the risk-neutral model (M0, eq. 26) and of src/metrics.py.

Run from the repository root:  python src/validate_risk_neutral.py
Writes results/validation/risk_neutral_checks.csv and risk_neutral_solves.csv.

Parts
  1. metrics.py on hand-made and random distributions (no solver involved).
  2. Deterministic fixture (data/validation/fixture_validation.json), baseline probabilities,
     compared with the hand-derived REFERENCE below.
  3. Fixture with the direct arcs A->K and M->K closed (validation-only variant, NOT part of
     the formulation), so that all deliveries must pass through the redistributor and
     constraints (7) and (12) are exercised with non-zero flows.
  4. Existing small random instance (data/instance_small.json) at all three uncertainty levels.
For every solve: feasibility of (1)-(16) recomputed from the variable values, model
expressions vs. independent metrics, objective vs. independent E[Pi], solver status and gap.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from data import ROOT, load_config, load_instance, scenario_probabilities
import metrics as mt
import model as md_

TOL = 1e-6          # absolute tolerance for constraint residuals (Gurobi FeasibilityTol = 1e-6)
REL = 1e-7          # relative tolerance for comparing totals

# ---------------------------------------------------------------------------
# Hand-derived reference for the fixture (baseline probabilities)
# ---------------------------------------------------------------------------
# Data: returns 150/100/50, prices 120/100/80, Pur = 6/5/4, Pri^L = 12/10/8, demand 63,
# shares 0.2/0.5/0.2/0.1, c_dis 2, c_rep 5, c_rem 10, c_dsp 3, c_sh 20, c_ex 2, c_tr 1.
# Positions: P 1, A1 2, L 3, M 4, A2 6, K 8, R 12, C 0.
#
# Cost per collected unit besides purchase (repair, remanufacturing and disposal apply to
# the shares 0.2, 0.5, 0.1):
#   via A1: dis 2 + rep 0.2*5 + rem 0.5*10 + dsp 0.1*3 = 8.3; transport
#           C-A1 2 + 0.2*A1-L 1 + 0.1*A1-P 1 + 0.5*(A1-M 2 + M-K 4) + 0.2*A1-K 6 = 6.5
#   via A2: same 8.3; transport 6 + 0.2*3 + 0.1*5 + 0.5*(2 + 4) + 0.2*2 = 10.5
# Routes via R are longer (A1-R-K 14 > 6, A2-R-K 10 > 2, M-R-K 12 > 4), so R stays closed.
# Value of one more collected unit while deliveries < demand (0.7 units sold):
#   0.7P + 0.02P - 0.05P - (8.3 + transport) + 0.7*20 (shortage avoided) > 0 for P >= 80.
# Beyond demand: 0.02P - 0.05P - cost - 0.7*2 (holding) < 0. Hence collect
#   min(returns, 63 / 0.7 = 90): 90 in hi/mid-return scenarios, 50 in lo-return scenarios.
# A1 (cheaper) is filled to its capacity 60 first; A2 takes 30 units in hi/mid scenarios.
# Opening A2 is worth it: 0.85 * 30 * (0.67 * E[P] - 18.8 + 14) = 0.85*30*62.2 = 1586 > 500.
# F = 100 + 500 + 1000 = 1600.
# Scenario order: (hi,hi) (hi,mid) (hi,lo) (mid,hi) (mid,mid) (mid,lo) (lo,hi) (lo,mid) (lo,lo)
A1 = np.array([60, 60, 60, 60, 60, 60, 50, 50, 50], dtype=float)
A2 = np.array([30, 30, 30, 30, 30, 30, 0, 0, 0], dtype=float)
Q = A1 + A2
REFERENCE = {
    "y": {"A": [1, 1], "M": [1], "R": [0]},
    "w": [63] * 6 + [35] * 3, "sh": [0] * 6 + [28] * 3, "ex": [0] * 9,
    "R": [7776, 6480, 5184, 7776, 6480, 5184, 4320, 3600, 2880],
    "cost": {"purchase": [540, 450, 360, 540, 450, 360, 300, 250, 200],
             "disassembly": [180] * 6 + [100] * 3, "repair": [90] * 6 + [50] * 3,
             "remanufacturing": [450] * 6 + [250] * 3, "disposal": [27] * 6 + [15] * 3,
             "transport": [705] * 6 + [325] * 3, "shortage": [0] * 6 + [560] * 3,
             "holding": [0] * 9},
    "Z": [1992, 1902, 1812, 1992, 1902, 1812, 1600, 1550, 1500],
    "F": 1600,
    "Pi": [4184, 2978, 1772, 4184, 2978, 1772, 1120, 450, -220],
    "metrics": {"E_profit": 2598.8, "E_revenue": 6048.0, "fixed_cost": 1600.0,
                "E_operating_cost": 1849.2,
                # Z distribution: 1992 (0.17), 1902 (0.51), 1812 (0.17), 1600 (0.03), 1550 (0.09), 1500 (0.03)
                "CVaR_Z_0.80": 1978.5,      # (0.17*1992 + 0.03*1902) / 0.20: fractional atom
                "CVaR_Z_0.90": 1992.0, "CVaR_Z_0.95": 1992.0,
                "centered_CVaR_Z_0.80": 129.3, "centered_CVaR_Z_0.90": 142.8,
                "centered_CVaR_Z_0.95": 142.8,
                "CVaR_T_0.80": 3578.5, "CVaR_T_0.90": 3592.0, "CVaR_T_0.95": 3592.0,
                # loss = -Pi: 220 (0.03), -450 (0.09), -1120 (0.03), -1772 (0.17), ...
                "CVaR_loss_0.80": -780.5,   # (6.6 - 40.5 - 33.6 - 0.05*1772) / 0.20
                "CVaR_loss_0.90": -249.0,   # (6.6 - 0.07*450) / 0.10
                "CVaR_loss_0.95": -48.0,    # (6.6 - 0.02*450) / 0.05
                "MASD_Z": 51.204,           # 0.17*142.8 + 0.51*52.8
                "max_Z": 1992.0, "max_T": 3592.0,
                "MASD_loss": 462.876,       # 0.17*826.8 + 0.03*1478.8 + 0.09*2148.8 + 0.03*2818.8
                "min_profit": -220.0},
}


def reference_flows(forced_via_R=False):
    """Hand-derived flows (i, j, u, s) of the fixture."""
    S = 9
    f = {at: np.zeros(shape + (1, S)) for at, shape in
         {"CA": (1, 2), "AL": (2, 1), "AP": (2, 1), "AM": (2, 1), "AR": (2, 1), "AK": (2, 1),
          "MR": (1, 1), "MK": (1, 1), "RK": (1, 1)}.items()}
    for a, qa in enumerate([A1, A2]):
        f["CA"][0, a, 0] = qa
        f["AL"][a, 0, 0] = 0.2 * qa
        f["AP"][a, 0, 0] = 0.1 * qa
        f["AM"][a, 0, 0] = 0.5 * qa
        f["AR" if forced_via_R else "AK"][a, 0, 0] = 0.2 * qa
    if forced_via_R:
        f["MR"][0, 0, 0] = 0.5 * Q
        f["RK"][0, 0, 0] = 0.7 * Q
    else:
        f["MK"][0, 0, 0] = 0.5 * Q
    return f


# Forced-via-R variant: every repaired unit travels +8 (A-R-K vs A-K) and every remanufactured
# unit +8 (M-R-K vs M-K): +0.2*8 + 0.5*8 = +5.6 per collected unit. Decisions are unchanged
# (margins stay positive; A2 still worth 0.85*30*56.6 = 1443 > 500); R must open (+300).
# Transport 705 + 5.6*90 = 1209 (hi/mid), 325 + 5.6*50 = 605 (lo).
# E[Pi] = 2598.8 - 300 - (0.85*504 + 0.15*280) = 1828.4.
REFERENCE_FORCED = {"y": {"A": [1, 1], "M": [1], "R": [1]},
                    "transport": [1209] * 6 + [605] * 3, "F": 1900, "E_profit": 1828.4}


# ---------------------------------------------------------------------------
# Generic checks
# ---------------------------------------------------------------------------

def feasibility_checks(inst, sol):
    """Residuals of (1)-(16), recomputed from the solution values. Returns {check: max violation}."""
    P, x, y = inst["params"], sol["x"], sol["y"]
    w, sh, ex = sol["w"], sol["sh"], sol["ex"]
    g_rec, g_rem, g_rep, g_dsp = P["quality_shares"]
    inflow = x["CA"].sum(axis=0)
    delivered = x["AK"].sum(axis=0) + x["MK"].sum(axis=0) + x["RK"].sum(axis=0)
    out_A = (x["AL"].sum(axis=1) + x["AM"].sum(axis=1) + x["AR"].sum(axis=1)
             + x["AP"].sum(axis=1) + x["AK"].sum(axis=1))
    in_M, out_M = x["AM"].sum(axis=0), x["MR"].sum(axis=1) + x["MK"].sum(axis=1)
    in_R, out_R = x["AR"].sum(axis=0) + x["MR"].sum(axis=0), x["RK"].sum(axis=1)
    cap = P["capacity"]

    def pos(a):
        return float(np.max(a, initial=0.0))

    def absmax(a):
        return float(np.max(np.abs(a), initial=0.0))

    closed = {t: y[t] < 0.5 for t in y}
    res = {
        "(1) return availability": pos(x["CA"].sum(axis=1) - P["returns"]),
        "(2) recycling share": absmax(x["AL"].sum(axis=1) - g_rec * inflow),
        "(3) remanufacturing share": absmax(x["AM"].sum(axis=1) - g_rem * inflow),
        "(4) repair share": absmax(x["AR"].sum(axis=1) + x["AK"].sum(axis=1) - g_rep * inflow),
        "(5) disposal share": absmax(x["AP"].sum(axis=1) - g_dsp * inflow),
        "(4.15) conservation at A (implied)": absmax(out_A - inflow),
        "(6) balance at M": absmax(in_M - out_M),
        "(7) balance at R": absmax(in_R - out_R),
        "(8) delivered = sold + excess": absmax(w + ex - delivered),
        "(9) demand = sold + shortage": absmax(w + sh - P["demand"][:, :, None]),
        "D.3-7 sold = min(delivered, demand)": absmax(w - np.minimum(delivered, P["demand"][:, :, None])),
        "(10) capacity A": pos(inflow - cap["A"][:, :, None] * y["A"][:, None, None]),
        "(11) capacity M": pos(in_M - cap["M"][:, :, None] * y["M"][:, None, None]),
        "(12) capacity R": pos(in_R - cap["R"][:, :, None] * y["R"][:, None, None]),
        "(13) capacity L": pos(x["AL"].sum(axis=0) - cap["L"][:, :, None]),
        "(14) capacity P": pos(x["AP"].sum(axis=0) - cap["P"][:, :, None]),
        "(15) site limits": pos(np.array([y[t].sum() for t in ["A", "M", "R"]]) - P["site_limits"]),
        "(16) non-negativity": pos(-np.concatenate([a.ravel() for a in list(x.values()) + [w, sh, ex]])),
        "(16) binary y": max(absmax(y[t] - np.round(y[t])) for t in y),
        "closed sites carry no flow": max(
            absmax(inflow[closed["A"]]) + absmax(out_A[closed["A"]]),
            absmax(in_M[closed["M"]]) + absmax(out_M[closed["M"]]),
            absmax(in_R[closed["R"]]) + absmax(out_R[closed["R"]])),
    }
    return res


def standard_checks(label, inst, md, info, solver_cfg):
    """Feasibility, model-vs-metrics agreement, objective, status and gap for one solve."""
    sol = md_.extract_solution(md)
    p = md["p"]
    econ = mt.scenario_economics(inst, sol)
    ev = mt.evaluate(econ, p)
    rows = [(label, f"feasibility {k}", v <= TOL, f"max violation {v:.2e}")
            for k, v in feasibility_checks(inst, sol).items()]

    # Model expressions (17)-(19) vs. independent numpy computation
    R_model = np.array([e.getValue() for e in md["R"]])
    Z_model = np.array([e.getValue() for e in md["Z"]])
    for name, a, b in [("R_s (17)", R_model, econ["R"]), ("Z_s (19)", Z_model, econ["Z"]),
                       ("F (18)", md["F"].getValue(), econ["F"])]:
        d = float(np.max(np.abs(np.asarray(a) - np.asarray(b))))
        rows.append((label, f"model {name} = independent", d <= REL * max(1.0, np.max(np.abs(b))),
                     f"max abs diff {d:.2e}"))
    for part, vals in md["Z_parts"].items():
        d = float(np.max(np.abs(np.array([e.getValue() for e in vals]) - econ["cost"][part])))
        rows.append((label, f"model cost component {part} = independent", d <= REL * max(1.0, np.max(econ["cost"][part])),
                     f"max abs diff {d:.2e}"))
    # shortage and excess from the solver vs. recomputed from (8)-(9)
    d = max(np.max(np.abs(sol["sh"] - econ["shortage"])), np.max(np.abs(sol["ex"] - econ["excess"])))
    rows.append((label, "solver sh, ex = recomputed from (8)-(9)", d <= TOL, f"max abs diff {d:.2e}"))

    # Objective (26) vs. independently computed E[Pi]
    d = abs(info["objective"] - ev["E_profit"])
    rows.append((label, "Gurobi objective = independent E[Pi]", d <= REL * max(1.0, abs(ev["E_profit"])),
                 f"obj {info['objective']:.6f}, E[Pi] {ev['E_profit']:.6f}"))
    rows.append((label, "status OPTIMAL", info["status"] == "OPTIMAL", info["status"]))
    rows.append((label, "MIP gap <= MIPGap setting", info["mip_gap"] <= solver_cfg["MIPGap"],
                 f"gap {info['mip_gap']:.2e}, bound {info['best_bound']:.6f}"))
    rel_gap = abs(info["best_bound"] - info["objective"]) / max(1e-10, abs(info["objective"]))
    rows.append((label, "best bound consistent with gap", abs(rel_gap - info["mip_gap"]) <= 1e-9,
                 f"|bound - obj| / |obj| = {rel_gap:.2e}"))
    return rows, sol, econ, ev


def compare(label, name, got, ref, tol_rel=1e-6):
    got, ref = np.asarray(got, dtype=float), np.asarray(ref, dtype=float)
    d = float(np.max(np.abs(got - ref)))
    ok = d <= tol_rel * max(1.0, float(np.max(np.abs(ref))))
    return (label, f"reference: {name}", ok, f"max abs diff {d:.2e}")


# ---------------------------------------------------------------------------
# Parts 1-4
# ---------------------------------------------------------------------------

def test_metrics():
    rows = []
    lab = "metrics"
    # Hand examples: equal probabilities, tail on an atom boundary and inside an atom
    v, p = np.arange(1.0, 11.0), np.full(10, 0.1)
    rows.append((lab, "CVaR 0.80 of 1..10 equal prob = 9.5", abs(mt.cvar(v, p, 0.80) - 9.5) < 1e-12, ""))
    rows.append((lab, "CVaR 0.85 of 1..10 = (10*0.1 + 9*0.05)/0.15", abs(mt.cvar(v, p, 0.85) - 1.45 / 0.15) < 1e-12, ""))
    # Unequal probabilities, negative values, fractional atom
    v, p = np.array([-5.0, 3.0, -1.0, 10.0]), np.array([0.5, 0.2, 0.25, 0.05])
    ref = (0.05 * 10 + 0.15 * 3) / 0.20
    rows.append((lab, "CVaR 0.80, unequal p, negative values, fractional atom", abs(mt.cvar(v, p, 0.80) - ref) < 1e-12,
                 f"{mt.cvar(v, p, 0.80):.6f} vs {ref:.6f}"))
    # mean = -2.5 + 0.6 - 0.25 + 0.5 = -1.65; values above it: 3, -1, 10
    ref_masd = 0.2 * (3 + 1.65) + 0.25 * (-1 + 1.65) + 0.05 * (10 + 1.65)      # = 1.675
    rows.append((lab, "MASD hand example (= 1.675)", abs(mt.masd(v, p) - ref_masd) < 1e-12,
                 f"{mt.masd(v, p):.6f}"))

    # Random distributions: sorting formula vs. Rockafellar-Uryasev minimisation, and identities
    rng = np.random.default_rng(12345)
    worst = {"cvar_vs_ru": 0.0, "masd_identity": 0.0, "translation": 0.0, "bounds_violation": 0.0}
    for _ in range(5000):
        n = int(rng.integers(1, 13))
        p = rng.random(n) * (rng.random(n) > 0.2)          # some zero probabilities
        if p.sum() == 0:
            p[0] = 1.0
        p = p / p.sum()
        v = np.round(rng.normal(0, 100, n), int(rng.integers(0, 3)))   # ties and negative values
        shift = rng.normal(0, 1000)
        for a in mt.ALPHAS:
            c = mt.cvar(v, p, a)
            worst["cvar_vs_ru"] = max(worst["cvar_vs_ru"], abs(c - mt.cvar_rockafellar_uryasev(v, p, a)))
            worst["translation"] = max(worst["translation"], abs(mt.cvar(v + shift, p, a) - shift - c))
            ms, cc = mt.masd(v, p), mt.centered_cvar(v, p, a)
            worst["bounds_violation"] = max(worst["bounds_violation"], ms - cc, cc - ms / (1 - a))
        mean = p @ v
        worst["masd_identity"] = max(worst["masd_identity"], abs(mt.masd(v, p) - 0.5 * p @ np.abs(v - mean)))
    rows += [(lab, "random: CVaR sorting = Rockafellar-Uryasev (22)", worst["cvar_vs_ru"] < 1e-9, f"{worst['cvar_vs_ru']:.1e}"),
             (lab, "random: CVaR(F + Z) = F + CVaR(Z)", worst["translation"] < 1e-9, f"{worst['translation']:.1e}"),
             (lab, "random: MASD = half the mean absolute deviation", worst["masd_identity"] < 1e-9, f"{worst['masd_identity']:.1e}"),
             (lab, "random: MASD <= CVaR - E <= MASD/(1-alpha) (D.3 item 3)", worst["bounds_violation"] < 1e-9,
              f"{worst['bounds_violation']:.1e}")]
    return rows


def run_fixture(cfg, p, forced_via_R=False):
    label = "fixture_forced_R" if forced_via_R else "fixture"
    inst = load_instance(ROOT / "data" / "validation" / "fixture_validation.json")
    md = md_.build_network_model(inst, p, name=label)
    md_.set_risk_neutral(md)
    if forced_via_R:                      # validation-only variant: close the direct arcs
        for at in ["AK", "MK"]:
            for var in md["x"][at].values():
                var.UB = 0.0
    info = md_.solve(md, cfg["solver"])
    rows, sol, econ, ev = standard_checks(label, inst, md, info, cfg["solver"])

    flows = reference_flows(forced_via_R)
    ref = REFERENCE_FORCED if forced_via_R else REFERENCE
    for t in ["A", "M", "R"]:
        rows.append(compare(label, f"y_{t}", sol["y"][t], ref["y"][t]))
    for at, arr in flows.items():
        rows.append(compare(label, f"flows x_{at} (all scenarios)", sol["x"][at], arr))
    rows.append(compare(label, "sales w", sol["w"].ravel(), REFERENCE["w"]))
    rows.append(compare(label, "shortage sh", sol["sh"].ravel(), REFERENCE["sh"]))
    rows.append(compare(label, "excess ex", sol["ex"].ravel(), REFERENCE["ex"]))
    if forced_via_R:
        rows.append(compare(label, "transport cost per scenario", econ["cost"]["transport"], ref["transport"]))
        rows.append(compare(label, "fixed cost F", econ["F"], ref["F"]))
        rows.append(compare(label, "E[Pi] (independent)", ev["E_profit"], ref["E_profit"]))
        rows.append(compare(label, "Gurobi objective", info["objective"], ref["E_profit"]))
    else:
        rows.append(compare(label, "revenue R_s", econ["R"], REFERENCE["R"]))
        for part, vals in REFERENCE["cost"].items():
            rows.append(compare(label, f"cost component {part}", econ["cost"][part], vals))
        rows.append(compare(label, "operating cost Z_s", econ["Z"], REFERENCE["Z"]))
        rows.append(compare(label, "fixed cost F", econ["F"], REFERENCE["F"]))
        rows.append(compare(label, "profit Pi_s", econ["Pi"], REFERENCE["Pi"]))
        for k, v in REFERENCE["metrics"].items():
            rows.append(compare(label, f"metric {k}", ev[k], v))
        rows.append(compare(label, "Gurobi objective", info["objective"], REFERENCE["metrics"]["E_profit"]))
    info.update({"case": label, "level": "baseline", "E_profit_independent": ev["E_profit"],
                 "y": {t: np.round(sol["y"][t]).astype(int).tolist() for t in sol["y"]}})
    return rows, info


def run_small(cfg, scen, level):
    label = f"instance_small/{level}"
    inst = load_instance(ROOT / "data" / "instance_small.json")
    md = md_.build_network_model(inst, scenario_probabilities(scen, level), name=label)
    md_.set_risk_neutral(md)
    info = md_.solve(md, cfg["solver"])
    rows, sol, econ, ev = standard_checks(label, inst, md, info, cfg["solver"])
    info.update({"case": "instance_small", "level": level, "E_profit_independent": ev["E_profit"],
                 "y": {t: np.round(sol["y"][t]).astype(int).tolist() for t in sol["y"]},
                 "collected_per_scenario": econ["inflow"].sum(axis=(0, 1)).round(3).tolist(),
                 "sold_per_scenario": sol["w"].sum(axis=(0, 1)).round(3).tolist(),
                 "shortage_per_scenario": sol["sh"].sum(axis=(0, 1)).round(3).tolist(),
                 "excess_per_scenario": sol["ex"].sum(axis=(0, 1)).round(3).tolist()})
    return rows, info


def main():
    cfg = load_config()
    scen = pd.read_csv(ROOT / cfg["paths"]["data_dir"] / "scenarios.csv")
    p_base = scenario_probabilities(scen, "baseline")

    rows, solves = test_metrics(), []
    for forced in [False, True]:
        r, info = run_fixture(cfg, p_base, forced)
        rows += r
        solves.append(info)
    for level in cfg["uncertainty_levels"]:
        r, info = run_small(cfg, scen, level)
        rows += r
        solves.append(info)

    out = ROOT / cfg["paths"]["results_dir"] / "validation"
    out.mkdir(parents=True, exist_ok=True)
    checks = pd.DataFrame(rows, columns=["case", "check", "passed", "detail"])
    checks.to_csv(out / "risk_neutral_checks.csv", index=False)
    pd.DataFrame(solves).to_csv(out / "risk_neutral_solves.csv", index=False)

    print(f"{len(checks)} checks, {int((~checks['passed']).sum())} failed")
    print(checks.groupby("case", sort=False)["passed"].agg(["count", "sum"]).to_string())
    if (~checks["passed"]).any():
        print(checks[~checks["passed"]].to_string(index=False))
    cols = ["case", "level", "status", "objective", "E_profit_independent", "best_bound", "mip_gap",
            "runtime", "num_vars", "num_bin_vars", "num_constrs", "y"]
    print(pd.DataFrame(solves)[cols].to_string(index=False))
    assert not (~checks["passed"]).any(), "validation failed"


if __name__ == "__main__":
    main()
