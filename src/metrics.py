"""Independent evaluation of solutions, following docs/formulation.md v1.0.

Everything here is computed with numpy from the solution values (x, w, y) and the instance
data only. It does not use gurobipy, model expressions, objective values or auxiliary
variables (eta, phi, delta), so it can verify the model.

Shortage and excess are recomputed from (8)-(9): sh = Dem - w, ex = Del - w.
"""

import numpy as np

from data import ARC_TYPES

ALPHAS = (0.80, 0.90, 0.95)


# ---------------------------------------------------------------------------
# Scenario economics, eqs. (17)-(21)
# ---------------------------------------------------------------------------

def scenario_economics(inst, sol):
    """Revenue, operating-cost components, fixed cost and profit per scenario."""
    P, x, w = inst["params"], sol["x"], sol["w"]
    uc = P["unit_cost"]
    g_rep = P["quality_shares"][2]

    inflow = x["CA"].sum(axis=0)                                    # In_aus, (A, U, S)
    delivered = x["AK"].sum(axis=0) + x["MK"].sum(axis=0) + x["RK"].sum(axis=0)   # Del_kus
    shortage = P["demand"][:, :, None] - w                          # (9)
    excess = delivered - w                                          # (8)

    revenue = {                                                     # (17)
        "sales": np.einsum("kus,kus->s", P["price"], w),
        "recycling": np.einsum("us,alus->s", P["recycling_price"], x["AL"]),
    }
    cost = {                                                        # (19)
        "purchase": np.einsum("us,caus->s", P["purchase_price"], x["CA"]),
        "disassembly": np.einsum("au,caus->s", uc["disassembly"], x["CA"]),
        "repair": g_rep * np.einsum("au,aus->s", uc["repair"], inflow),
        "remanufacturing": np.einsum("mu,amus->s", uc["remanufacturing"], x["AM"]),
        "disposal": np.einsum("pu,apus->s", uc["disposal"], x["AP"]),
        "transport": sum(np.einsum("u,ij,ijus->s", P["transport_cost"], P["distance"][at], x[at])
                         for at in ARC_TYPES),
        "shortage": np.einsum("ku,kus->s", uc["shortage"], shortage),
        "holding": np.einsum("ku,kus->s", uc["holding"], excess),
    }
    F = float(sum(P["fixed_cost"][t] @ sol["y"][t] for t in ["A", "M", "R"]))   # (18)
    R = revenue["sales"] + revenue["recycling"]
    Z = sum(cost.values())
    return {"R": R, "Z": Z, "F": F, "Pi": R - F - Z,                # (20)
            "revenue": revenue, "cost": cost,
            "inflow": inflow, "delivered": delivered, "shortage": shortage, "excess": excess}


# ---------------------------------------------------------------------------
# Risk measures on a discrete distribution (values v_s, probabilities p_s), eqs. (22)-(24)
# ---------------------------------------------------------------------------

def _check(v, p):
    v, p = np.asarray(v, dtype=float), np.asarray(p, dtype=float)
    assert v.shape == p.shape and np.all(p >= 0) and abs(p.sum() - 1) < 1e-9, "invalid distribution"
    return v, p


def expectation(v, p):
    v, p = _check(v, p)
    return float(p @ v)


def cvar(v, p, alpha):
    """CVaR_alpha (22), alpha = confidence level: mean of the worst (largest) 1 - alpha
    probability mass. Works with unequal probabilities, ties, negative values and an atom
    that is only partly inside the tail (it enters with the fraction that fits)."""
    v, p = _check(v, p)
    tail = 1.0 - alpha
    assert tail > 0
    order = np.argsort(-v, kind="stable")                   # worst outcomes first
    v_sorted, p_sorted = v[order], p[order]
    mass_before = np.cumsum(p_sorted) - p_sorted
    weight = np.clip(np.minimum(p_sorted, tail - mass_before), 0.0, None)
    return float(weight @ v_sorted / tail)


def cvar_rockafellar_uryasev(v, p, alpha):
    """Same quantity via (22): min over eta of eta + E[(v - eta)^+] / (1 - alpha).
    The minimum is attained at one of the values v_s; used as a cross-check of cvar()."""
    v, p = _check(v, p)
    return float(min(eta + p @ np.maximum(v - eta, 0.0) / (1.0 - alpha) for eta in v))


def masd(v, p):
    """Mean absolute upper semideviation (23): E[(v - E v)^+]."""
    v, p = _check(v, p)
    return float(p @ np.maximum(v - p @ v, 0.0))


def centered_cvar(v, p, alpha):
    """CVaR_alpha(v) - E[v] (24)."""
    return cvar(v, p, alpha) - expectation(v, p)


# ---------------------------------------------------------------------------
# Objectives (26)-(29), recomputed independently
# ---------------------------------------------------------------------------

def risk_penalty(econ, p, model, alpha=None):
    """The model's own risk penalty (the term multiplied by lambda)."""
    Z, F = econ["Z"], econ["F"]
    if model == "risk_neutral":
        return 0.0
    if model == "mean_cvar":
        return F + cvar(Z, p, alpha)              # (27): CVaR of total cost F + Z
    if model == "mean_masd":
        return masd(Z, p)                         # (28)
    if model == "centered_cvar":
        return centered_cvar(Z, p, alpha)         # (29)
    raise ValueError(f"unknown model {model}")


def objective_value(econ, p, model, lam=0.0, alpha=None):
    """E[Pi] - lambda * penalty, i.e. the value of (26)-(29) for this solution."""
    return expectation(econ["Pi"], p) - lam * risk_penalty(econ, p, model, alpha)


# ---------------------------------------------------------------------------
# All evaluation metrics of D.5, eqs. (33)-(36)
# ---------------------------------------------------------------------------

def evaluate(econ, p, alphas=ALPHAS):
    R, Z, F, Pi = econ["R"], econ["Z"], econ["F"], econ["Pi"]
    T = F + Z                      # total cost (31)
    loss = -Pi                     # profit loss (32), negative when profit is positive
    out = {"E_profit": expectation(Pi, p), "E_revenue": expectation(R, p), "fixed_cost": F,
           "E_operating_cost": expectation(Z, p)}                                  # (33)
    for a in alphas:
        tag = f"{a:.2f}"
        out[f"CVaR_Z_{tag}"] = cvar(Z, p, a)                                       # (33a)
        out[f"centered_CVaR_Z_{tag}"] = centered_cvar(Z, p, a)                     # (24)
        out[f"CVaR_T_{tag}"] = cvar(T, p, a)                                       # (33b)
        out[f"CVaR_loss_{tag}"] = cvar(loss, p, a)                                 # (34)
    out["MASD_Z"] = masd(Z, p)                                                     # (33a)
    out["max_Z"] = float(np.max(Z))
    out["max_T"] = float(np.max(T))                                                # (33b)
    out["MASD_loss"] = masd(loss, p)                                               # (35)
    out["min_profit"] = float(np.min(Pi))                                          # (36)
    return out
