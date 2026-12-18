"""Instance and scenario generation, following docs/formulation.md v1.0.

Sections and decisions cited in comments refer to that file:
C.1 sets, C.2 parameters, D.1 scenario probabilities (25), D.3 item 7 (condition
for the exactness of constraints (8)-(9)), and decisions Q1-Q10 / D1-D22.

Run from the repository root:
    python src/data.py
This writes to data/: one JSON file per instance (instance_1..5, instance_small),
scenarios.csv (scenario probabilities per uncertainty level), instance_summary.csv
and validation_checks.csv. The JSON files are the reference data for all runs.
"""

from pathlib import Path
import json

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
FORMULATION_VERSION = "v1.0"

LEVEL_NAMES = ["hi", "mid", "lo"]          # order of return levels g and price levels h (C.1)
SHIFT_SIGN = np.array([1.0, 0.0, -1.0])    # hi = mid + shift, lo = mid - shift (Q8)
N_SCEN = 9
# Scenario s = 1..9 <-> (g, h) in the order (hi,hi), (hi,mid), (hi,lo), (mid,hi), ... (C.1)
G_OF_S = [s // 3 for s in range(N_SCEN)]
H_OF_S = [s % 3 for s in range(N_SCEN)]

NODE_TYPES = ["C", "A", "M", "R", "L", "P", "K"]
SIZE_KEY = {"C": "first_customers", "A": "collection_centres", "M": "manufacturers",
            "R": "redistributors", "L": "recycling_centres", "P": "disposal_centres",
            "K": "second_customers"}
# Arc set E (C.1): flows 1, 2, 3, 4, 5, 6, 7, 9, 8 of anchor Fig. 2
ARC_TYPES = ["CA", "AL", "AP", "AM", "AR", "AK", "MR", "MK", "RK"]

# Anchor Table 2 joint probabilities = baseline level (I12)
ANCHOR_BASELINE_P = [0.05, 0.15, 0.05, 0.12, 0.36, 0.12, 0.03, 0.09, 0.03]


def load_config(path=ROOT / "config.yaml"):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


# ---------------------------------------------------------------------------
# Scenario probabilities (D.1, eq. 25)
# ---------------------------------------------------------------------------

def scenario_table(levels):
    """One row per (uncertainty level, scenario): p_s = pi_ret[g(s)] * pi_pri[h(s)] (25)."""
    rows = []
    for level, pr in levels.items():
        for s in range(N_SCEN):
            g, h = G_OF_S[s], H_OF_S[s]
            rows.append({"level": level, "scenario": s + 1,
                         "return_level": LEVEL_NAMES[g], "price_level": LEVEL_NAMES[h],
                         "pi_ret": pr["returns"][g], "pi_pri": pr["prices"][h],
                         "p": pr["returns"][g] * pr["prices"][h]})
    return pd.DataFrame(rows)


def scenario_probabilities(scen, level):
    """Vector p_1..p_9 of one uncertainty level (an 'environment' = instance + this vector)."""
    return scen[scen["level"] == level].sort_values("scenario")["p"].to_numpy()


# ---------------------------------------------------------------------------
# Instance generation (C.2)
# ---------------------------------------------------------------------------

def generate_instance(name, seed, sizes, d):
    """Draw one instance. The draw order is fixed, so a seed always gives the same data."""
    rng = np.random.default_rng(seed)
    n = {t: sizes[SIZE_KEY[t]] for t in NODE_TYPES}
    nu = sizes["products"]

    def unif(bounds, shape):
        return rng.uniform(bounds[0], bounds[1], size=shape)

    # 1. Node coordinates in the 100 x 100 km square (Q2), in the order of NODE_TYPES
    coords = {t: unif(d["coordinate_range"], (n[t], 2)) for t in NODE_TYPES}
    # 2. Middle scenario values (Q8): Ret^mid_cu and Pri^mid_ku
    returns_mid = unif(d["returns_mid"], (n["C"], nu))
    price_mid = unif(d["price_mid"], (n["K"], nu))
    # 3. Deterministic demand Dem_ku (Q1)
    demand = unif(d["demand"], (n["K"], nu))
    # 4. Fixed opening costs Fix_j, j in A, M, R
    fixed_cost = {"A": unif(d["fixed_cost"]["collection"], n["A"]),
                  "M": unif(d["fixed_cost"]["manufacturer"], n["M"]),
                  "R": unif(d["fixed_cost"]["redistributor"], n["R"])}
    # 5. Capacities Cap_ju
    capacity = {"A": unif(d["capacity"]["collection"], (n["A"], nu)),
                "M": unif(d["capacity"]["manufacturer"], (n["M"], nu)),
                "R": unif(d["capacity"]["redistributor"], (n["R"], nu)),
                "L": unif(d["capacity"]["recycling"], (n["L"], nu)),
                "P": unif(d["capacity"]["disposal"], (n["P"], nu))}
    # 6. Unit costs (D12) and transport cost per unit-km c^tr_u (Q2)
    uc = d["unit_cost"]
    unit_cost = {"disassembly": unif(uc["disassembly"], (n["A"], nu)),
                 "repair": unif(uc["repair"], (n["A"], nu)),
                 "remanufacturing": unif(uc["remanufacturing"], (n["M"], nu)),
                 "disposal": unif(uc["disposal"], (n["P"], nu)),
                 "shortage": unif(uc["shortage"], (n["K"], nu)),
                 "holding": unif(uc["holding"], (n["K"], nu))}
    transport_cost = unif(d["transport_cost"], nu)

    # Derived values (no further random draws)
    # Euclidean distances Dis_ij for every arc type in E (Q2)
    distance = {at: np.linalg.norm(coords[at[0]][:, None, :] - coords[at[1]][None, :, :], axis=2)
                for at in ARC_TYPES}
    # Level values hi/mid/lo, shape (sites, products, 3) (Q8)
    returns_level = returns_mid[:, :, None] + d["returns_shift"] * SHIFT_SIGN
    price_level = price_mid[:, :, None] + d["price_shift"] * SHIFT_SIGN
    # Scenario values Ret_cus = Ret^{g(s)}_cu and Pri_kus = Pri^{h(s)}_ku, shape (sites, products, 9)
    returns = returns_level[:, :, G_OF_S]
    price = price_level[:, :, H_OF_S]
    # Reference price P-bar_us, purchase price Pur_us, recycling price Pri^L_us (D13)
    mean_price = price.mean(axis=0)
    purchase_price = d["purchase_rate"] * mean_price
    recycling_price = d["recycling_price_rate"] * mean_price

    g = d["quality_shares"]
    return {
        "meta": {"name": name, "seed": seed, "formulation": FORMULATION_VERSION,
                 "scenario_order": [f"{LEVEL_NAMES[G_OF_S[s]]}-{LEVEL_NAMES[H_OF_S[s]]}"
                                    for s in range(N_SCEN)],
                 "level_order": LEVEL_NAMES, "arc_types": ARC_TYPES},
        "sizes": dict(sizes),
        "params": {
            "coords": coords, "distance": distance,
            "returns_mid": returns_mid, "returns_level": returns_level, "returns": returns,
            "price_mid": price_mid, "price_level": price_level, "price": price,
            "mean_price": mean_price, "purchase_price": purchase_price,
            "recycling_price": recycling_price,
            "demand": demand, "fixed_cost": fixed_cost, "capacity": capacity,
            "unit_cost": unit_cost, "transport_cost": transport_cost,
            "quality_shares": np.array([g["recycling"], g["remanufacturing"],
                                        g["repair"], g["disposal"]]),
            "site_limits": np.array([d["site_limits"]["collection"],
                                     d["site_limits"]["manufacturer"],
                                     d["site_limits"]["redistributor"]], dtype=float),
        },
    }


# ---------------------------------------------------------------------------
# Saving and loading
# ---------------------------------------------------------------------------

def _to_lists(x):
    if isinstance(x, dict):
        return {k: _to_lists(v) for k, v in x.items()}
    if isinstance(x, np.ndarray):
        return x.tolist()
    return x


def _to_arrays(x):
    if isinstance(x, dict):
        return {k: _to_arrays(v) for k, v in x.items()}
    return np.array(x, dtype=float)


def save_instance(inst, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"meta": inst["meta"], "sizes": inst["sizes"],
                   "params": _to_lists(inst["params"])}, f, indent=1)


def load_instance(path):
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    return {"meta": raw["meta"], "sizes": raw["sizes"], "params": _to_arrays(raw["params"])}


def _same(a, b):
    """Exact equality of two nested dicts of arrays."""
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    return np.array_equal(np.asarray(a), np.asarray(b))


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def _in(x, bounds):
    return bool(np.all(x >= bounds[0]) and np.all(x <= bounds[1]))


def _level_stats(values, probs):
    """Mean and standard deviation over the 3 levels (last axis), probabilities hi/mid/lo."""
    p = np.asarray(probs)
    mean = values @ p
    sd = np.sqrt(((values - mean[..., None]) ** 2) @ p)
    return mean, sd


def exactness_bound(inst):
    """1 + min Pri_kus / max(c^sh_ku + c^ex_ku): D.3 item 7 requires lambda < this bound."""
    p = inst["params"]
    c_bar = np.max(p["unit_cost"]["shortage"] + p["unit_cost"]["holding"])
    return 1.0 + np.min(p["price"]) / c_bar


def validate_probabilities(cfg, scen):
    out = []
    for level, pr in cfg["uncertainty_levels"].items():
        p = scenario_probabilities(scen, level)
        ok = (np.all(p >= 0) and abs(p.sum() - 1) < 1e-12
              and abs(sum(pr["returns"]) - 1) < 1e-12 and abs(sum(pr["prices"]) - 1) < 1e-12
              and np.allclose(p, np.outer(pr["returns"], pr["prices"]).ravel(), rtol=0, atol=1e-15))
        out.append(("all", f"P1 probabilities {level}: non-negative, sum 1, product of marginals",
                    bool(ok), f"sum={p.sum():.15f}"))
    p_base = scenario_probabilities(scen, "baseline")
    ok = np.allclose(p_base, ANCHOR_BASELINE_P, rtol=0, atol=1e-12)
    out.append(("all", "P2 baseline equals anchor Table 2 joint probabilities", bool(ok),
                " ".join(f"{x:.2f}" for x in p_base)))
    return out


def validate_instance(inst, cfg, gen_args):
    """All checks for one instance; returns rows (instance, check, passed, detail)."""
    d, levels = cfg["data"], cfg["uncertainty_levels"]
    p, name = inst["params"], inst["meta"]["name"]
    rows = []

    def add(check, ok, detail=""):
        rows.append((name, check, bool(ok), detail))

    # R1 drawn parameters inside the configured ranges (C.2)
    uc = d["unit_cost"]
    r1 = (all(_in(p["coords"][t], d["coordinate_range"]) for t in NODE_TYPES)
          and _in(p["returns_mid"], d["returns_mid"]) and _in(p["price_mid"], d["price_mid"])
          and _in(p["demand"], d["demand"]) and _in(p["transport_cost"], d["transport_cost"])
          and _in(p["fixed_cost"]["A"], d["fixed_cost"]["collection"])
          and _in(p["fixed_cost"]["M"], d["fixed_cost"]["manufacturer"])
          and _in(p["fixed_cost"]["R"], d["fixed_cost"]["redistributor"])
          and _in(p["capacity"]["A"], d["capacity"]["collection"])
          and _in(p["capacity"]["M"], d["capacity"]["manufacturer"])
          and _in(p["capacity"]["R"], d["capacity"]["redistributor"])
          and _in(p["capacity"]["L"], d["capacity"]["recycling"])
          and _in(p["capacity"]["P"], d["capacity"]["disposal"])
          and all(_in(p["unit_cost"][k], uc[k]) for k in uc))
    add("R1 drawn parameters within configured ranges", r1)

    # R2 scenario values inside the anchor's Table 2 bands, per level
    bands = d["anchor_bands"]
    r2 = all(_in(p["returns_level"][:, :, i], bands["returns"][lv]) and
             _in(p["price_level"][:, :, i], bands["price"][lv]) for i, lv in enumerate(LEVEL_NAMES))
    add("R2 hi/mid/lo values within anchor bands", r2,
        f"returns [{p['returns_level'].min():.0f}, {p['returns_level'].max():.0f}], "
        f"prices [{p['price_level'].min():.0f}, {p['price_level'].max():.0f}]")

    # R3 price links (D13) and scenario mapping (C.2)
    r3 = (np.allclose(p["purchase_price"], d["purchase_rate"] * p["price"].mean(axis=0), rtol=1e-14)
          and np.allclose(p["recycling_price"], d["recycling_price_rate"] * p["price"].mean(axis=0),
                          rtol=1e-14)
          and np.array_equal(p["returns"], p["returns_level"][:, :, G_OF_S])
          and np.array_equal(p["price"], p["price_level"][:, :, H_OF_S]))
    add("R3 Pur, Pri^L tied to mean price; scenario values follow (g(s), h(s))", r3)

    # R4 distances are Euclidean and inside the square's diagonal
    def euclid(a, b):
        return np.sqrt(((a[:, None, :] - b[None, :, :]) ** 2).sum(axis=2))
    r4 = all(np.allclose(p["distance"][at], euclid(p["coords"][at[0]], p["coords"][at[1]]))
             and _in(p["distance"][at], [0, np.hypot(100, 100)]) for at in ARC_TYPES)
    add("R4 distances Euclidean, within [0, 100*sqrt(2)] km", r4)

    # R5 quality shares sum to 1 (needed for (4.15) to follow from (2)-(5)); R6 site limits redundant
    add("R5 quality shares sum to 1", abs(p["quality_shares"].sum() - 1) < 1e-12,
        f"sum={p['quality_shares'].sum()}")
    n_cand = [inst["sizes"]["collection_centres"], inst["sizes"]["manufacturers"],
              inst["sizes"]["redistributors"]]
    add("R6 site limits (15) >= number of candidates (redundant)",
        np.all(p["site_limits"] >= n_cand), f"limits={p['site_limits'].tolist()}, candidates={n_cand}")

    # M1 exact mean preservation across uncertainty levels (Q8, C.2)
    means = {}
    for level, pr in levels.items():
        mr, _ = _level_stats(p["returns_level"], pr["returns"])
        mp, _ = _level_stats(p["price_level"], pr["prices"])
        means[level] = (mr, mp)
    expected_ret = p["returns_mid"] + d["returns_shift"] * (levels["baseline"]["returns"][0]
                                                           - levels["baseline"]["returns"][2])
    ref_r, ref_p = means["baseline"]
    m1 = all(np.allclose(mr, ref_r, rtol=1e-13, atol=0) and np.allclose(mp, ref_p, rtol=1e-13, atol=0)
             for mr, mp in means.values())
    m1 = m1 and np.allclose(ref_r, expected_ret, rtol=1e-13) and np.allclose(ref_p, p["price_mid"], rtol=1e-13)
    dev = max(max(np.max(np.abs(mr - ref_r)), np.max(np.abs(mp - ref_p))) for mr, mp in means.values())
    add("M1 E[returns] and E[price] identical across levels (= mid + 200, = mid)", m1,
        f"max abs difference {dev:.2e}")

    # D1 strictly increasing dispersion low < baseline < high, element by element
    sds = {lv: (_level_stats(p["returns_level"], pr["returns"])[1],
                _level_stats(p["price_level"], pr["prices"])[1]) for lv, pr in levels.items()}
    d1 = all(np.all(sds["low"][i] < sds["baseline"][i]) and np.all(sds["baseline"][i] < sds["high"][i])
             for i in range(2))
    add("D1 SD of returns and prices strictly increasing low < baseline < high", d1,
        "returns SD " + " / ".join(f"{sds[lv][0].mean():.0f}" for lv in ["low", "baseline", "high"])
        + "; prices SD " + " / ".join(f"{sds[lv][1].mean():.0f}" for lv in ["low", "baseline", "high"]))

    # C1 D.3 item 7: lambda_max < 1 + min price / max(shortage + holding cost)
    bound = exactness_bound(inst)
    lam_max = max(cfg["experiment"]["lambdas"])
    add("C1 D.3 item 7: max lambda < 1 + min Pri / max(c^sh + c^ex)", lam_max < bound,
        f"bound {bound:.2f} > lambda_max {lam_max}")

    # X1 reproducibility: same seed gives identical data; JSON round trip is exact
    again = generate_instance(*gen_args)
    add("X1 regeneration with the same seed is identical", _same(again["params"], p))
    return rows


def instance_summary(inst, cfg):
    """Descriptive statistics per uncertainty level (for the report, not used by the models)."""
    p, d = inst["params"], cfg["data"]
    rows = []
    for level, pr in cfg["uncertainty_levels"].items():
        mr, sr = _level_stats(p["returns_level"], pr["returns"])
        mp, sp = _level_stats(p["price_level"], pr["prices"])
        rows.append({
            "instance": inst["meta"]["name"], "seed": inst["meta"]["seed"], "level": level,
            "E_returns_total": mr.sum(), "SD_returns_mean": sr.mean(),
            "E_price_mean": mp.mean(), "SD_price_mean": sp.mean(),
            "sellable_supply_expected": (d["quality_shares"]["repair"]
                                         + d["quality_shares"]["remanufacturing"]) * mr.sum(),
            "demand_total": p["demand"].sum(),
            "fixed_cost_total_all_open": sum(v.sum() for v in p["fixed_cost"].values()),
            "exactness_bound": exactness_bound(inst),
        })
    return rows


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    cfg = load_config()
    out = ROOT / cfg["paths"]["data_dir"]
    out.mkdir(exist_ok=True)

    scen = scenario_table(cfg["uncertainty_levels"])
    scen.to_csv(out / "scenarios.csv", index=False)
    checks = validate_probabilities(cfg, scen)

    jobs = [(f"instance_{i + 1}", seed, cfg["instances"]["sizes"])
            for i, seed in enumerate(cfg["instances"]["seeds"])]
    jobs.append(("instance_small", cfg["validation_instance"]["seed"],
                 cfg["validation_instance"]["sizes"]))

    summary = []
    for name, seed, sizes in jobs:
        gen_args = (name, seed, sizes, cfg["data"])
        inst = generate_instance(*gen_args)
        checks += validate_instance(inst, cfg, gen_args)
        path = out / f"{name}.json"
        save_instance(inst, path)
        checks.append((name, "X2 JSON round trip is exact", _same(load_instance(path)["params"],
                                                                  inst["params"]), path.name))
        summary += instance_summary(inst, cfg)

    pd.DataFrame(summary).to_csv(out / "instance_summary.csv", index=False)
    checks_df = pd.DataFrame(checks, columns=["instance", "check", "passed", "detail"])
    checks_df.to_csv(out / "validation_checks.csv", index=False)

    n_fail = int((~checks_df["passed"]).sum())
    print(f"{len(checks_df)} checks, {n_fail} failed")
    if n_fail:
        print(checks_df[~checks_df["passed"]].to_string(index=False))
    assert n_fail == 0, "data validation failed"


if __name__ == "__main__":
    main()
