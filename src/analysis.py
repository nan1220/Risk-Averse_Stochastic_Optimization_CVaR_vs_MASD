"""Analysis of the full dataset (roadmap Phase 5): tables in results/analysis/, figures in figures/.

Run from the repository root after src/run.py and src/validate_results.py:
    python src/analysis.py

Per environment (instance x uncertainty level) it applies the pilot functions (padding,
alpha equivalence, distinct solutions with profit-risk efficiency, facility summary) and builds:

  table_computational.csv     roadmap output 5: status, gap, runtime, nodes, memory, residuals
  table_robustness.csv        roadmap output 4: key indicators for every instance and level
  table_lambda_le1.csv        lambda <= 1 comparison against risk-neutral on common metrics
  table_efficiency.csv        how many of each model's outcomes are nondominated in (E[Pi], risk)
                              among the tested configurations (not the complete Pareto frontier)
  table_padding.csv           L1/L2: R openings, pure padding, over-collection, trade-offs
  table_shutdown.csv          L3: mean-CVaR shutdown threshold per environment and alpha
  table_alpha.csv             L5: alpha equivalence and the tied worst-cost probability
  table_facility_instance1.csv  designs for instance 1 at every level
  padding_all.csv, alpha_pairs_all.csv, solutions_all.csv, cvar_tail_all.csv  (per-run detail)

Figures (roadmap outputs 1-3 and robustness):
  frontier_instance1.png, frontier_instance1_with_shutdown.png, frontier_instance1_secondary.png,
  frontier_robustness_baseline.png, facility_instance1_<level>.png,
  scenario_costs_instance1_baseline_lambda1.png, scenario_costs_instance1_baseline_exploratory.png

Classification of a solution (against the risk-neutral solution of the same environment):
  pure padding      avoidable operating cost at unchanged revenue (measure 1) or an open R
  over-collection   avoidable profit loss at unchanged sales with units held as excess (measure 2)
  risk trade-off    fewer units sold than risk-neutral, no excess (forgone sales, not waste)
Avoidable profit loss (measure 2, same design and sales) is not the same as the total reduction
in E[Pi] relative to risk-neutral (E_profit_reduction_vs_RN); both are reported. Extra collection
centres are recorded as associated with padding; whether each one is needed for it was not tested.
"Same solution" means the same design and scenario economics (Z_s, R_s); individual flows can
differ (identical_flows). "Nondominated" refers to the tested configurations only.
"""

import glob
import os

import numpy as np
import pandas as pd

from data import ROOT, load_config
import pilot_analysis as pa
import run as rn
import visualization as vz

M = 1e6
DESIGN = {"y_A": str, "y_M": str, "y_R": str}
RISK = {"CVaR_Z_0.90": "CVaR_0.90(Z)", "MASD_Z": "MASD(Z)", "CVaR_T_0.90": "CVaR_0.90(F + Z)",
        "CVaR_loss_0.90": "CVaR_0.90(profit loss)", "MASD_loss": "MASD(profit loss)", "max_Z": "max Z"}


def first_lambda(g, mask):
    lams = sorted(g.loc[mask, "lambda"].unique())
    return lams[0] if lams else np.nan


def tied_worst_p(scen):
    """Probability of the scenarios tied at the maximum operating cost, per run."""
    def one(g):
        z = g["Z"].to_numpy()
        return g["p"].to_numpy()[z >= z.max() - 1e-9 * max(1.0, abs(z.max()))].sum()
    return scen.groupby("run_id").apply(one, include_groups=False).rename("p_tied_worst")


def classify(ps, base):
    ps = ps.copy()
    ps["pure_padding"] = ps["padding"]
    ps["over_collection"] = ps["wasteful_activity"] & (ps["E_excess"] > 1e-6)
    ps["risk_trade_off"] = (ps["E_sold"] < base["E_sold"] - 1e-6) & ~ps["over_collection"]
    ps["R_open"] = ps["y_R"].str.contains("1")
    ps["extra_collection_centre_open"] = ps["y_A"].apply(lambda a: any(x == "1" and y == "0" for x, y in zip(a, base["y_A"])))
    return ps


def main():
    cfg = load_config()
    out = ROOT / cfg["paths"]["results_dir"]
    tab, fig = out / "analysis", ROOT / cfg["paths"]["figures_dir"]
    tab.mkdir(parents=True, exist_ok=True)
    fig.mkdir(parents=True, exist_ok=True)
    res = pd.read_csv(out / "results.csv", dtype=DESIGN)
    scen = pd.read_csv(out / "scenario_results.csv")
    res = res.merge(tied_worst_p(scen), left_on="run_id", right_index=True)
    levels = list(cfg["uncertainty_levels"])
    main_inst = cfg["instances"]["main_instance"]

    pad, pairs, sols, sols_le1, tails, facs, rob, le1 = [], [], [], [], [], [], [], []
    for (i, lv), g in res.groupby(["instance", "level"], sort=True):
        sg = scen[scen["run_id"].isin(g["run_id"])]
        env = {"instance": i, "level": lv}
        base = g[g["model"] == "risk_neutral"].iloc[0]
        ps = pa.padding_summary(g)
        ps["run_id"] = g.loc[ps.index, "run_id"]
        ps = classify(ps, base)
        pad.append(ps.assign(**env))
        ae = pa.alpha_equivalence(g, sg, out / "runs")
        t = g.set_index(["model", "lambda", "alpha"])["p_tied_worst"]
        ae["p_tied_worst_1"] = [t[(m, l, a)] for m, l, a in zip(ae["model"], ae["lambda"], ae["alpha_1"])]
        ae["p_tied_worst_2"] = [t[(m, l, a)] for m, l, a in zip(ae["model"], ae["lambda"], ae["alpha_2"])]
        ae["both_tails_in_tied_worst_set"] = np.minimum(ae["p_tied_worst_1"], ae["p_tied_worst_2"]) \
            >= 1 - np.minimum(ae["alpha_1"], ae["alpha_2"]) - 1e-12
        pairs.append(ae.assign(**env))
        sols.append(pa.distinct_solutions(g, sg, RISK).assign(**env))
        sols_le1.append(pa.distinct_solutions(g[g["lambda"] <= 1], sg, RISK).assign(**env))
        tails.append(pa.cvar_tail(g, sg).assign(**env))
        facs.append(pa.facility_summary(g).assign(**env))

        # robustness indicators
        def mod(m):
            return ps[ps["model"] == m]
        m1 = g[g["model"] == "mean_cvar"]
        changed = m1[[not pa.same_solution(base, r, sg) for _, r in m1.iterrows()]]
        r = {**env, "E_profit_RN_M": base["E_profit"] / M,
             "design_RN": f"A{base['y_A']} M{base['y_M']} R{base['y_R']}",
             "M1_first_change_lambda": first_lambda(changed, changed.index == changed.index),
             "M1_first_design_change_lambda": first_lambda(m1, (m1["y_A"] + m1["y_M"]) != (base["y_A"] + base["y_M"])),
             "M1_shutdown_lambda_by_alpha": " / ".join(
                 f"{first_lambda(m1[np.isclose(m1['alpha'], a)], m1[np.isclose(m1['alpha'], a)]['network_closed']):g}"
                 for a in cfg["experiment"]["alphas"]),
             "M2_M3_ever_closed": bool(g.loc[g["model"].isin(["mean_masd", "centered_cvar"]), "network_closed"].any()),
             "R_open_under_monotone_criterion": int((ps["R_open"] & ps["monotone_criterion"]).sum())}
        for m, tag in [("mean_masd", "M2"), ("centered_cvar", "M3")]:
            pm = mod(m)
            r[f"{tag}_R_open_first_lambda"] = first_lambda(pm, pm["R_open"])
            r[f"{tag}_pure_padding_first_lambda"] = first_lambda(pm, pm["pure_padding"])
            r[f"{tag}_over_collection_first_lambda"] = first_lambda(pm, pm["over_collection"])
        r["alpha_090_095_equivalent_pairs"] = (f"{int(ae.loc[(ae['alpha_1'] == 0.9) & (ae['alpha_2'] == 0.95), 'mutually_optimal_within_gap'].sum())}"
                                               f"/{int(((ae['alpha_1'] == 0.9) & (ae['alpha_2'] == 0.95)).sum())}")
        r["alpha_080_090_equivalent_pairs"] = (f"{int(ae.loc[(ae['alpha_1'] == 0.8) & (ae['alpha_2'] == 0.9), 'mutually_optimal_within_gap'].sum())}"
                                               f"/{int(((ae['alpha_1'] == 0.8) & (ae['alpha_2'] == 0.9)).sum())}")
        for m, tag in [("mean_masd", "M2"), ("centered_cvar", "M3")]:
            gm = g[(g["model"] == m) & (g["lambda"] > 1)]
            red = 100 * (1 - gm["CVaR_Z_0.90"] / base["CVaR_Z_0.90"])
            r[f"{tag}_runs_lambda_gt1_reducing_CVaR090"] = int((red > 1e-6).sum())
            r[f"{tag}_max_CVaR090_reduction_pct_lambda_gt1"] = float(max(red.max(), 0.0))
        r["share_runs_CVaR090_eq_CVaR095"] = float(np.isclose(g["CVaR_Z_0.90"], g["CVaR_Z_0.95"], rtol=1e-9).mean())
        for m, tag in [("mean_cvar", "M1"), ("mean_masd", "M2"), ("centered_cvar", "M3")]:
            gm = g[(g["model"] == m) & (g["lambda"] <= 1)]
            for col, name in [("CVaR_Z_0.90", "CVaR090"), ("MASD_Z", "MASD")]:
                best = gm.loc[gm[col].idxmin()]
                r[f"{tag}_max_{name}_reduction_pct_le1"] = 100 * (1 - best[col] / base[col])
                r[f"{tag}_E_profit_change_pct_at_min_{name}_le1"] = 100 * (best["E_profit"] / base["E_profit"] - 1)
        rob.append(r)

        for _, x in g[g["lambda"] <= 1].iterrows():
            le1.append({**env, "model": x["model"], "alpha": x["alpha"], "lambda": x["lambda"],
                        "E_profit_change_pct": 100 * (x["E_profit"] / base["E_profit"] - 1),
                        "CVaR_Z_090_change_pct": 100 * (x["CVaR_Z_0.90"] / base["CVaR_Z_0.90"] - 1),
                        "MASD_Z_change_pct": 100 * (x["MASD_Z"] / base["MASD_Z"] - 1),
                        "CVaR_T_090_change_pct": 100 * (x["CVaR_T_0.90"] / base["CVaR_T_0.90"] - 1),
                        "CVaR_loss_090_change_M": (x["CVaR_loss_0.90"] - base["CVaR_loss_0.90"]) / M,
                        "E_operating_cost_change_pct": 100 * (x["E_operating_cost"] / base["E_operating_cost"] - 1),
                        "E_excess": x["E_excess"], "extra_collected": x["E_collected"] - base["E_collected"],
                        "same_design_and_economics_as_RN": pa.same_solution(base, x, sg)})

    pad, pairs, tails = pd.concat(pad), pd.concat(pairs), pd.concat(tails)
    sols, sols_le1, facs = pd.concat(sols), pd.concat(sols_le1), pd.concat(facs)
    rob, le1 = pd.DataFrame(rob), pd.DataFrame(le1)
    le1 = le1.merge(pad[["instance", "level", "model", "alpha", "lambda", "pure_padding", "over_collection",
                         "risk_trade_off", "E_avoidable_operating_cost", "E_avoidable_profit_loss"]],
                    on=["instance", "level", "model", "alpha", "lambda"], how="left")
    pad.to_csv(tab / "padding_all.csv", index=False)
    pairs.to_csv(tab / "alpha_pairs_all.csv", index=False)
    sols.to_csv(tab / "solutions_all.csv", index=False)
    tails.merge(res[["run_id", "p_tied_worst"]], on="run_id").to_csv(tab / "cvar_tail_all.csv", index=False)
    rob.to_csv(tab / "table_robustness.csv", index=False)
    le1.to_csv(tab / "table_lambda_le1.csv", index=False)
    facs[facs["instance"] == main_inst].to_csv(tab / "table_facility_instance1.csv", index=False)

    # ---- computational table (output 5) ----
    warn = {os.path.basename(f)[:-4] for f in glob.glob(str(out / "logs" / "*.log"))
            if "exceeds tolerance" in open(f, encoding="utf-8", errors="ignore").read()}
    res["gurobi_tolerance_warning"] = res["run_id"].isin(warn)
    agg = {"runs": ("run_id", "size"), "optimal": ("solver_optimal", "sum"), "max_mip_gap": ("mip_gap", "max"),
           "max_abs_gap": ("abs_gap", "max"), "runtime_mean_s": ("runtime", "mean"),
           "runtime_max_s": ("runtime", "max"), "runtime_total_s": ("runtime", "sum"),
           "max_nodes": ("node_count", "max"), "max_mem_gb": ("max_mem_gb", "max"),
           "max_independent_residual": ("max_violation", "max"), "max_gurobi_maxvio": ("gurobi_max_vio", "max"),
           "gurobi_tolerance_warnings": ("gurobi_tolerance_warning", "sum")}
    comp = pd.concat([res.groupby("model").agg(**agg), res.groupby("level").agg(**agg),
                      res.assign(all="all").groupby("all").agg(**agg)])
    comp.to_csv(tab / "table_computational.csv")

    # ---- padding classification (L1, L2) ----
    padt = pad.groupby(["model", "lambda"]).agg(
        runs=("run_id", "size"), R_open=("R_open", "sum"),
        extra_collection_centre_open=("extra_collection_centre_open", "sum"),
        pure_padding=("pure_padding", "sum"), over_collection=("over_collection", "sum"),
        risk_trade_off=("risk_trade_off", "sum"),
        max_avoidable_operating_cost_M=("E_avoidable_operating_cost", lambda s: s.max() / M),
        max_avoidable_profit_loss_pct=("avoidable_profit_loss_pct_of_E_profit", "max"),
        max_E_profit_reduction_vs_RN_pct=("E_profit_reduction_vs_RN_pct", "max"),
        max_E_excess=("E_excess", "max")).reset_index()
    padt.to_csv(tab / "table_padding.csv", index=False)

    # ---- shutdown (L3) ----
    m1 = res[res["model"] == "mean_cvar"]
    sd = m1.groupby(["instance", "level", "alpha"]).apply(lambda g: pd.Series({
        "last_open_lambda": g.loc[~g["network_closed"], "lambda"].max(),
        "first_closed_lambda": g.loc[g["network_closed"], "lambda"].min(),
        "closed_runs": int(g["network_closed"].sum())}), include_groups=False).reset_index()
    sd.to_csv(tab / "table_shutdown.csv", index=False)

    # ---- alpha (L5) ----
    pairs["pair"] = pairs["alpha_1"].map("{:.2f}".format) + "-" + pairs["alpha_2"].map("{:.2f}".format)
    alt = pairs.groupby(["model", "pair", "lambda"]).agg(
        environments=("instance", "size"),
        same_design_and_scenario_economics=("same_design_and_scenario_economics", "sum"),
        identical_flows=("identical_flows", "sum"),
        mutually_optimal=("mutually_optimal_within_gap", "sum"),
        both_tails_in_tied_worst_set=("both_tails_in_tied_worst_set", "sum")).reset_index()
    implication = pairs.loc[pairs["both_tails_in_tied_worst_set"], "mutually_optimal_within_gap"]
    alt.to_csv(tab / "table_alpha.csv", index=False)

    # ---- efficiency on common metrics ----
    eff = []
    for scope, S in [("lambda <= 1", sols_le1), ("all lambda", sols)]:
        S = S[~S["models"].str.contains("risk_neutral")]          # solutions that differ from risk-neutral
        for m in ["mean_cvar", "mean_masd", "centered_cvar"]:
            Sm = S[S["models"].str.contains(m)]
            row = {"scope": scope, "model": m, "distinct_outcomes_not_RN": len(Sm)}
            for col in RISK:
                row[f"nondominated_{col}"] = int(Sm[f"nondominated_{col}"].sum())
            eff.append(row)
    eff = pd.DataFrame(eff)
    eff.to_csv(tab / "table_efficiency.csv", index=False)

    # ---- figures ----
    r1 = res[res["instance"] == main_inst]
    lv_title = lambda lv: f"{lv} uncertainty"
    two = {"CVaR_Z_0.90": "CVaR_0.90(Z) (million)", "MASD_Z": "MASD(Z) (million)"}
    vz.frontier_grid(r1, fig / "frontier_instance1.png",
                     f"Profit–risk outcomes of the tested configurations, instance {main_inst} (main); points in λ order"
                     "\n(lines connect λ values; not a complete Pareto frontier)", two, "level", levels, lv_title)
    vz.frontier_grid(r1, fig / "frontier_instance1_with_shutdown.png",
                     f"Profit–risk outcomes of the tested configurations, instance {main_inst}, including shutdown solutions", two, "level", levels,
                     lv_title, include_closed=True)
    vz.frontier_grid(r1, fig / "frontier_instance1_secondary.png",
                     f"Total-cost and profit-loss risk (secondary metrics) of the tested configurations, instance {main_inst}",
                     {"CVaR_T_0.90": "CVaR_0.90(F + Z) (million)", "CVaR_loss_0.90": "CVaR_0.90(profit loss) (million)"},
                     "level", levels, lv_title)
    vz.frontier_grid(res[res["level"] == "baseline"], fig / "frontier_robustness_baseline.png",
                     "Robustness: profit–risk outcomes of the tested configurations, all five instances, baseline uncertainty", two, "instance",
                     sorted(res["instance"].unique()), lambda i: f"instance {i}")
    for lv in levels:
        vz.facility_openings(r1[r1["level"] == lv], fig / f"facility_instance1_{lv}.png",
                             f"Instance {main_inst}, {lv} uncertainty")
    pick = lambda m, a, l: rn.run_id(main_inst, "baseline", m, l, a)
    vz.scenario_costs(scen, [(pick("risk_neutral", None, 0.0), "Risk-neutral", "risk_neutral"),
                             (pick("mean_cvar", 0.90, 1.0), "Mean–CVaR, α = 0.90, λ = 1", "mean_cvar"),
                             (pick("mean_masd", None, 1.0), "Mean–MASD, λ = 1", "mean_masd"),
                             (pick("centered_cvar", 0.90, 1.0), "Centered CVaR, α = 0.90, λ = 1", "centered_cvar")],
                      fig / "scenario_costs_instance1_baseline_lambda1.png",
                      f"Instance {main_inst}, baseline: scenario operating costs at λ = 1")
    vz.scenario_costs(scen, [(pick("risk_neutral", None, 0.0), "Risk-neutral", "risk_neutral"),
                             (pick("mean_cvar", 0.90, 3.0), "Mean–CVaR, α = 0.90, λ = 3", "mean_cvar"),
                             (pick("mean_masd", None, 5.0), "Mean–MASD, λ = 5 (exploratory)", "mean_masd"),
                             (pick("centered_cvar", 0.90, 3.0), "Centered CVaR, α = 0.90, λ = 3 (exploratory)",
                              "centered_cvar")],
                      fig / "scenario_costs_instance1_baseline_exploratory.png",
                      f"Instance {main_inst}, baseline: scenario operating costs at λ > 1")

    # ---- console summary ----
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 60)
    print("COMPUTATIONAL\n", comp.round(4).to_string())
    print("\nROBUSTNESS\n", rob.round(2).to_string(index=False))
    print("\nPADDING\n", padt.round(2).to_string(index=False))
    print("\nSHUTDOWN first closed lambda counts\n", sd.groupby(["first_closed_lambda"]).size().to_string())
    print("\nALPHA (mutually optimal / environments)\n",
          alt.pivot_table(index=["model", "lambda"], columns="pair", values="mutually_optimal").to_string())
    print(f"implication 'both tails in tied worst set => mutually optimal': {int(implication.sum())}/{len(implication)}")
    print("\nEFFICIENCY\n", eff.to_string(index=False))


if __name__ == "__main__":
    main()
