"""Extensive-form model in gurobipy, following docs/formulation.md v1.0.

build_network_model() creates the variables and the shared constraints (1)-(16) and the
expressions (17)-(21) used by all four models. Each objective is set by its own function;
only the risk-neutral objective (26) is implemented so far.

Index order of the variables (0-based):
    y[t][j]            t in "A", "M", "R"                      (C.3)
    x[arc][i, j, u, s] arc in ARC_TYPES, e.g. "CA" = C -> A      (C.3)
    w[k, u, s], sh[k, u, s], ex[k, u, s]                       (C.3)
"""

import gurobipy as gp
from gurobipy import GRB
import numpy as np

from data import ARC_TYPES, NODE_TYPES, SIZE_KEY

STATUS_NAMES = {GRB.OPTIMAL: "OPTIMAL", GRB.TIME_LIMIT: "TIME_LIMIT", GRB.INFEASIBLE: "INFEASIBLE",
                GRB.INF_OR_UNBD: "INF_OR_UNBD", GRB.UNBOUNDED: "UNBOUNDED",
                GRB.SUBOPTIMAL: "SUBOPTIMAL", GRB.INTERRUPTED: "INTERRUPTED"}


def build_network_model(inst, p, name="network"):
    """Variables, constraints (1)-(16) and expressions (17)-(21). No objective is set."""
    P = inst["params"]
    n = {t: inst["sizes"][SIZE_KEY[t]] for t in NODE_TYPES}
    rng = {t: range(n[t]) for t in NODE_TYPES}
    U = range(inst["sizes"]["products"])
    S = range(len(p))
    g_rec, g_rem, g_rep, g_dsp = P["quality_shares"]          # gamma (C.2)
    uc = P["unit_cost"]

    m = gp.Model(name)

    # ---- Variables (C.3), domains (16) ----
    y = {t: m.addVars(n[t], vtype=GRB.BINARY, name=f"y_{t}") for t in ["A", "M", "R"]}
    x = {at: m.addVars(n[at[0]], n[at[1]], len(U), len(S), lb=0.0, name=f"x_{at}")
         for at in ARC_TYPES}
    w = m.addVars(n["K"], len(U), len(S), lb=0.0, name="w")
    sh = m.addVars(n["K"], len(U), len(S), lb=0.0, name="sh")
    ex = m.addVars(n["K"], len(U), len(S), lb=0.0, name="ex")

    # ---- Shorthand In_aus and Del_kus (C.3) ----
    inflow = {(a, u, s): gp.quicksum(x["CA"][c, a, u, s] for c in rng["C"])
              for a in rng["A"] for u in U for s in S}
    delivered = {(k, u, s): gp.quicksum(x["AK"][a, k, u, s] for a in rng["A"])
                 + gp.quicksum(x["MK"][mm, k, u, s] for mm in rng["M"])
                 + gp.quicksum(x["RK"][r, k, u, s] for r in rng["R"])
                 for k in rng["K"] for u in U for s in S}

    # ---- Constraints ----
    # (1) return availability
    m.addConstrs((gp.quicksum(x["CA"][c, a, u, s] for a in rng["A"]) <= P["returns"][c, u, s]
                  for c in rng["C"] for u in U for s in S), name="c1_returns")
    # (2)-(5) quality split at collection/disassembly centres
    m.addConstrs((gp.quicksum(x["AL"][a, l, u, s] for l in rng["L"]) == g_rec * inflow[a, u, s]
                  for a in rng["A"] for u in U for s in S), name="c2_recycle")
    m.addConstrs((gp.quicksum(x["AM"][a, mm, u, s] for mm in rng["M"]) == g_rem * inflow[a, u, s]
                  for a in rng["A"] for u in U for s in S), name="c3_remanufacture")
    m.addConstrs((gp.quicksum(x["AR"][a, r, u, s] for r in rng["R"])
                  + gp.quicksum(x["AK"][a, k, u, s] for k in rng["K"]) == g_rep * inflow[a, u, s]
                  for a in rng["A"] for u in U for s in S), name="c4_repair")
    m.addConstrs((gp.quicksum(x["AP"][a, pp, u, s] for pp in rng["P"]) == g_dsp * inflow[a, u, s]
                  for a in rng["A"] for u in U for s in S), name="c5_dispose")
    # (6) flow balance at manufacturers (4.16)
    m.addConstrs((gp.quicksum(x["AM"][a, mm, u, s] for a in rng["A"])
                  == gp.quicksum(x["MR"][mm, r, u, s] for r in rng["R"])
                  + gp.quicksum(x["MK"][mm, k, u, s] for k in rng["K"])
                  for mm in rng["M"] for u in U for s in S), name="c6_balance_M")
    # (7) flow balance at redistributors (4.17)
    m.addConstrs((gp.quicksum(x["AR"][a, r, u, s] for a in rng["A"])
                  + gp.quicksum(x["MR"][mm, r, u, s] for mm in rng["M"])
                  == gp.quicksum(x["RK"][r, k, u, s] for k in rng["K"])
                  for r in rng["R"] for u in U for s in S), name="c7_balance_R")
    # (8) delivered = sold + excess;  (9) demand = sold + shortage
    m.addConstrs((w[k, u, s] + ex[k, u, s] == delivered[k, u, s]
                  for k in rng["K"] for u in U for s in S), name="c8_delivered")
    m.addConstrs((w[k, u, s] + sh[k, u, s] == P["demand"][k, u]
                  for k in rng["K"] for u in U for s in S), name="c9_demand")
    # (10)-(12) capacities of sites with an opening decision; (13)-(14) third-party sites
    m.addConstrs((inflow[a, u, s] <= P["capacity"]["A"][a, u] * y["A"][a]
                  for a in rng["A"] for u in U for s in S), name="c10_cap_A")
    m.addConstrs((gp.quicksum(x["AM"][a, mm, u, s] for a in rng["A"]) <= P["capacity"]["M"][mm, u] * y["M"][mm]
                  for mm in rng["M"] for u in U for s in S), name="c11_cap_M")
    m.addConstrs((gp.quicksum(x["AR"][a, r, u, s] for a in rng["A"])
                  + gp.quicksum(x["MR"][mm, r, u, s] for mm in rng["M"]) <= P["capacity"]["R"][r, u] * y["R"][r]
                  for r in rng["R"] for u in U for s in S), name="c12_cap_R")
    m.addConstrs((gp.quicksum(x["AL"][a, l, u, s] for a in rng["A"]) <= P["capacity"]["L"][l, u]
                  for l in rng["L"] for u in U for s in S), name="c13_cap_L")
    m.addConstrs((gp.quicksum(x["AP"][a, pp, u, s] for a in rng["A"]) <= P["capacity"]["P"][pp, u]
                  for pp in rng["P"] for u in U for s in S), name="c14_cap_P")
    # (15) site limits (redundant with the chosen limits, kept as in the anchor)
    for t, limit in zip(["A", "M", "R"], P["site_limits"]):
        m.addConstr(y[t].sum() <= limit, name=f"c15_limit_{t}")

    # ---- Expressions (17)-(21) ----
    # (17) revenue per scenario: sales to second customers + sales to recycling centres
    R = [gp.quicksum(P["price"][k, u, s] * w[k, u, s] for k in rng["K"] for u in U)
         + gp.quicksum(P["recycling_price"][u, s] * x["AL"][a, l, u, s]
                       for a in rng["A"] for l in rng["L"] for u in U) for s in S]
    # (18) fixed cost
    F = gp.quicksum(P["fixed_cost"][t][j] * y[t][j] for t in ["A", "M", "R"] for j in rng[t])
    # (19) operating cost per scenario, by component
    Z_parts = {
        "purchase": [gp.quicksum(P["purchase_price"][u, s] * x["CA"][c, a, u, s]
                                 for c in rng["C"] for a in rng["A"] for u in U) for s in S],
        "disassembly": [gp.quicksum(uc["disassembly"][a, u] * x["CA"][c, a, u, s]
                                    for c in rng["C"] for a in rng["A"] for u in U) for s in S],
        "repair": [gp.quicksum(uc["repair"][a, u] * g_rep * inflow[a, u, s]
                               for a in rng["A"] for u in U) for s in S],
        "remanufacturing": [gp.quicksum(uc["remanufacturing"][mm, u] * x["AM"][a, mm, u, s]
                                        for a in rng["A"] for mm in rng["M"] for u in U) for s in S],
        "disposal": [gp.quicksum(uc["disposal"][pp, u] * x["AP"][a, pp, u, s]
                                 for a in rng["A"] for pp in rng["P"] for u in U) for s in S],
        "transport": [gp.quicksum(P["transport_cost"][u] * P["distance"][at][i, j] * x[at][i, j, u, s]
                                  for at in ARC_TYPES for i in rng[at[0]] for j in rng[at[1]] for u in U)
                      for s in S],
        "shortage": [gp.quicksum(uc["shortage"][k, u] * sh[k, u, s] for k in rng["K"] for u in U)
                     for s in S],
        "holding": [gp.quicksum(uc["holding"][k, u] * ex[k, u, s] for k in rng["K"] for u in U)
                    for s in S],
    }
    Z = [gp.quicksum(Z_parts[part][s] for part in Z_parts) for s in S]
    # (21) expectations
    ER = gp.quicksum(p[s] * R[s] for s in S)
    EZ = gp.quicksum(p[s] * Z[s] for s in S)

    return {"model": m, "p": np.asarray(p), "y": y, "x": x, "w": w, "sh": sh, "ex": ex,
            "R": R, "F": F, "Z": Z, "Z_parts": Z_parts, "ER": ER, "EZ": EZ, "inst": inst}


def set_risk_neutral(md):
    """(26) M0: max E[Pi] = sum_s p_s (R_s - Z_s) - F."""
    md["model"].setObjective(md["ER"] - md["F"] - md["EZ"], GRB.MAXIMIZE)
    md["objective"] = "risk_neutral"


def solve(md, solver_cfg, output=False):
    """Apply the solver settings from config.yaml, optimise and return the solve record."""
    m = md["model"]
    m.Params.OutputFlag = 1 if output else 0
    for key, value in solver_cfg.items():
        m.setParam(key, value)
    m.optimize()
    return {"status": STATUS_NAMES.get(m.Status, str(m.Status)),
            "runtime": m.Runtime,
            "objective": m.ObjVal if m.SolCount > 0 else float("nan"),
            "best_bound": m.ObjBound,
            "mip_gap": m.MIPGap if m.SolCount > 0 else float("nan"),
            "gurobi_version": ".".join(map(str, gp.gurobi.version())),
            "num_vars": m.NumVars, "num_bin_vars": m.NumBinVars, "num_constrs": m.NumConstrs}


def extract_solution(md):
    """Variable values as numpy arrays with the index order given in the module docstring."""
    def to_array(tdict, shape):
        arr = np.zeros(shape)
        for idx, var in tdict.items():
            arr[idx] = var.X
        return arr

    inst = md["inst"]
    n = {t: inst["sizes"][SIZE_KEY[t]] for t in NODE_TYPES}
    nu, ns = inst["sizes"]["products"], len(md["p"])
    return {
        "y": {t: to_array(md["y"][t], (n[t],)) for t in md["y"]},
        "x": {at: to_array(md["x"][at], (n[at[0]], n[at[1]], nu, ns)) for at in ARC_TYPES},
        "w": to_array(md["w"], (n["K"], nu, ns)),
        "sh": to_array(md["sh"], (n["K"], nu, ns)),
        "ex": to_array(md["ex"], (n["K"], nu, ns)),
    }
