"""Deterministic validation fixture with simple integer inputs (not an experimental instance).

Uses the same data structure as src/data.py, so the same model and metrics code reads it.
All nodes lie on a line (y = 0) so that every Euclidean distance is an integer:

    P(1)  A1(2)  L(3)  M(4)  A2(6)  K(8)  R(12)       first customer C at x = 0

Design (derivation of the optimal solution: src/validate_risk_neutral.py, REFERENCE):
- 1 first customer, 2 candidate collection centres (A1 cheap with capacity 60, A2 dearer),
  1 manufacturer, 1 redistributor, 1 recycling centre, 1 disposal centre, 1 second customer.
- Returns 150 / 100 / 50 (hi / mid / lo, shift 50), prices 120 / 100 / 80 (shift 20).
- Demand 63 = 0.7 * 90, so collecting more than 90 units only creates excess.
- R lies beyond K, so A -> R -> K and M -> R -> K are longer than the direct arcs.

Run from the repository root:  python src/fixture.py
Writes data/validation/fixture_validation.json.
"""

import numpy as np

from data import (ARC_TYPES, FORMULATION_VERSION, G_OF_S, H_OF_S, LEVEL_NAMES, N_SCEN,
                  ROOT, SHIFT_SIGN, save_instance)

X_POS = {"C": [0], "A": [2, 6], "M": [4], "R": [12], "L": [3], "P": [1], "K": [8]}


def make_fixture():
    coords = {t: np.array([[x, 0.0] for x in xs], dtype=float) for t, xs in X_POS.items()}
    distance = {at: np.abs(coords[at[0]][:, None, 0] - coords[at[1]][None, :, 0]) for at in ARC_TYPES}

    returns_mid = np.array([[100.0]])                      # (C, U)
    price_mid = np.array([[100.0]])                        # (K, U)
    returns_level = returns_mid[:, :, None] + 50 * SHIFT_SIGN     # 150, 100, 50
    price_level = price_mid[:, :, None] + 20 * SHIFT_SIGN         # 120, 100, 80
    returns = returns_level[:, :, G_OF_S]
    price = price_level[:, :, H_OF_S]
    mean_price = price.mean(axis=0)
    # 5 % and 10 % of the mean price (D13); rounded to remove float noise (6, 5, 4 and 12, 10, 8)
    purchase_price = np.round(0.05 * mean_price, 9)
    recycling_price = np.round(0.10 * mean_price, 9)

    sizes = {"first_customers": 1, "collection_centres": 2, "manufacturers": 1,
             "redistributors": 1, "recycling_centres": 1, "disposal_centres": 1,
             "second_customers": 1, "products": 1}
    params = {
        "coords": coords, "distance": distance,
        "returns_mid": returns_mid, "returns_level": returns_level, "returns": returns,
        "price_mid": price_mid, "price_level": price_level, "price": price,
        "mean_price": mean_price, "purchase_price": purchase_price,
        "recycling_price": recycling_price,
        "demand": np.array([[63.0]]),
        "fixed_cost": {"A": np.array([100.0, 500.0]), "M": np.array([1000.0]),
                       "R": np.array([300.0])},
        "capacity": {"A": np.array([[60.0], [60.0]]), "M": np.array([[100.0]]),
                     "R": np.array([[100.0]]), "L": np.array([[100.0]]),
                     "P": np.array([[100.0]])},
        "unit_cost": {"disassembly": np.array([[2.0], [2.0]]), "repair": np.array([[5.0], [5.0]]),
                      "remanufacturing": np.array([[10.0]]), "disposal": np.array([[3.0]]),
                      "shortage": np.array([[20.0]]), "holding": np.array([[2.0]])},
        "transport_cost": np.array([1.0]),
        "quality_shares": np.array([0.2, 0.5, 0.2, 0.1]),
        "site_limits": np.array([2.0, 1.0, 1.0]),          # = number of candidates (redundant)
    }
    meta = {"name": "fixture_validation", "seed": None, "formulation": FORMULATION_VERSION,
            "note": "deterministic validation fixture with integer inputs; not an experimental instance",
            "scenario_order": [f"{LEVEL_NAMES[G_OF_S[s]]}-{LEVEL_NAMES[H_OF_S[s]]}" for s in range(N_SCEN)],
            "level_order": LEVEL_NAMES, "arc_types": ARC_TYPES}
    return {"meta": meta, "sizes": sizes, "params": params}


def main():
    out = ROOT / "data" / "validation"
    out.mkdir(parents=True, exist_ok=True)
    save_instance(make_fixture(), out / "fixture_validation.json")
    print("wrote", out / "fixture_validation.json")


if __name__ == "__main__":
    main()
