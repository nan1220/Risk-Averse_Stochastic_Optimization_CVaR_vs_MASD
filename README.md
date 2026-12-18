# Mean–MASD vs. mean–CVaR in two-stage stochastic reverse logistics network design

Seminar project (Stochastic Programming). Compares four objectives — risk-neutral,
mean–CVaR, mean–MASD and centered CVaR — on one two-stage stochastic reverse logistics
network design model reconstructed from Soleimani & Govindan (2014, EJOR 237(2), 487–497).

The mathematical model is specified in `docs/formulation.md` (v1.0); the code cites its
equation numbers.

## Structure

```
src/data.py                  instances and scenarios
src/model.py                 shared constraints (1)-(16); objectives (26)-(29), fresh model per solve
src/metrics.py               independent profit, cost and risk metrics (numpy only)
src/fixture.py               deterministic validation fixture with integer inputs
src/validate_risk_neutral.py validation of the risk-neutral model and the metrics
src/validate_risk_averse.py  validation of all four models (fixture and small instance only)
src/run.py                   experiment runner: grid from config.yaml, incremental saving, resume
src/pilot_analysis.py        pilot checks and tables (instance 1, baseline); helpers used by analysis.py
src/validate_results.py      validation of the complete dataset (750 runs)
src/analysis.py              final tables and figures (roadmap outputs 1-5, findings L1-L5)
src/visualization.py         figure functions (matplotlib)
data/                        generated instances (JSON) and scenario probabilities
data/validation/             validation fixture (not an experimental instance)
docs/formulation.md          mathematical model (v1.0, approved)
docs/model_limitations.md    structural properties and pilot findings (L1-L5)
results/, figures/           outputs
config.yaml                  all settings: seeds, sizes, data ranges, lambda, alpha, solver
```

## Reproduce the data

```
pip install -r requirements.txt
python src/data.py
```

`requirements.txt` pins the versions used (Python 3.14, gurobipy 14.0.0, numpy 2.5.5,
pandas 3.1.2, matplotlib 3.11.2, PyYAML 6.0.3). Keep them: the setup fingerprint includes the
`repr` of the scenario probabilities read from CSV, so a different parser version could change
the fingerprint without any change to the data.

Writes `data/instance_1.json` … `instance_5.json` (instance 1 is the main instance),
`data/instance_small.json` (one site per echelon, for hand checks), `data/scenarios.csv`,
`data/instance_summary.csv` and `data/validation_checks.csv`, and stops if any check fails.

## Validate the risk-neutral model

```
python src/fixture.py
python src/validate_risk_neutral.py
```

Solves the fixture (compared with hand-derived results) and the small instance, and writes
`results/validation/risk_neutral_checks.csv` and `risk_neutral_solves.csv`.

## Validate the risk-averse models

```
python src/validate_risk_averse.py
```

Solves all four models on the fixture (lambda <= 3) and the small instance (full lambda and alpha
grid, three uncertainty levels); these runs are separate from the experimental grid. Writes
`results/validation/risk_averse_checks.csv` and `risk_averse_solves.csv`. Structural findings
are in `docs/model_limitations.md`.

## Settings (frozen after the pilot)

`config.yaml`: Gurobi 14.0.0 (academic licence), extensive form, MIPGap = 0, TimeLimit = 600 s,
default Gurobi parameters otherwise. Configurations are solved sequentially, one after
another, but each solve uses Gurobi's default internal thread setting (`Threads = 0`, recorded
as `threads_param`; Gurobi then chooses the number of threads, up to 32 on the machine used).
Runtimes are therefore wall-clock times of a multi-threaded solver. The first pilot with
MIPGap = 1e-4 is archived in `results/archive/pilot_mipgap_1e-4/` (with its figures in
`figures/archive/`); it is not part of the dataset. The gap was set to 0 because 1e-4 let some
runs stop up to 1.1e5 short of the optimum, which hid small effects (e.g. 0.88M of
over-collection).

## Run the experiments

```
python src/run.py --instances 1 --levels baseline    # pilot: main instance, 50 settings
python src/run.py                                    # full grid: 5 instances x 3 levels x 50 = 750 runs
```

Each run uses a fresh model and is checked independently: feasibility, objective and risk
terms recomputed by `metrics.py`, status, gap and both padding measures. Results are saved at
once:

| File | Content |
|---|---|
| `results/results.csv` | one summary row per complete run: setting, seed, solver record, all metrics, design, checks |
| `results/scenario_results.csv` | 9 rows per run: probability, revenue, cost components, Z, F + Z, profit |
| `results/runs/<run_id>.json` | design, non-zero flows, capacity utilisation, sold, shortage, excess, uncollected returns |
| `results/logs/<run_id>.log` | Gurobi log |
| `results/failed_runs.csv` | unsuccessful attempts only (none in the final dataset) |

**When a run counts as complete.** It needs an incumbent, status OPTIMAL and every check
passed. Any other outcome (no incumbent, time limit, failed check, exception) is written to
`failed_runs.csv` and retried on the next start.

**Resuming.** Repeat the command: completed runs are skipped.

**Fingerprint.** Each row stores a fingerprint of the formulation version, solver settings,
Gurobi version, instance file, probabilities and source code (data, model, metrics, run and the
two validation modules). If any of these changes, `run.py` stops instead of mixing results.

**Optimality vs. tolerances.** `status` / `solver_optimal` is Gurobi's verdict. Separately,
`gurobi_max_vio` / `gurobi_int_vio` are Gurobi's residuals, and `max_violation` is the
independent residual of (1)–(16), checked against `tol_feasibility`.

## Validate and analyse the dataset

```
python src/validate_results.py     # 24 dataset checks -> results/dataset_checks.csv
python src/analysis.py             # tables -> results/analysis/, figures -> figures/
python src/pilot_analysis.py --skip-resolve   # pilot tables -> results/pilot/ (optional)
```

`validate_results.py` checks the following and exits with code 1 if any check fails:

- completeness: 750 settings, 15 / 315 / 105 / 315 per model, 6,750 scenario rows;
- settings, probabilities and fingerprints;
- status and gaps;
- every solution rebuilt from its detail file and recomputed independently;
- consistency between summary and scenario rows;
- monotonicity in λ;
- CVaR translation equivariance;
- the tied-worst-scenario rule for CVaR = max Z.

Outputs of `analysis.py` (roadmap Phase 5):

| Output | Files |
|---|---|
| 1 Profit–risk outcomes of the tested configurations (instance 1, three levels; CVaR and MASD; α by line style) | `figures/frontier_instance1.png`, `..._with_shutdown.png`, `..._secondary.png` (total-cost and profit-loss risk) |
| 2 Facility decisions as λ rises | `figures/facility_instance1_<level>.png`, `results/analysis/table_facility_instance1.csv` |
| 3 Scenario cost distributions | `figures/scenario_costs_instance1_baseline_lambda1.png`, `..._exploratory.png` |
| 4 Robustness across instances | `results/analysis/table_robustness.csv`, `figures/frontier_robustness_baseline.png` |
| 5 Computational table | `results/analysis/table_computational.csv` |
| Findings L1–L5 | `table_padding.csv`, `table_shutdown.csv`, `table_alpha.csv`, `table_lambda_le1.csv`, `table_efficiency.csv` |

Shutdown solutions (mean–CVaR with nothing open) are listed under each zoomed panel
and plotted in `frontier_instance1_with_shutdown.png`. Hollow markers indicate λ > 1 for
mean–MASD and centered CVaR, which is exploratory. Structural findings are in
`docs/model_limitations.md`.

**Reading the tables.**

- *Nondominated* (`nondominated_*` in `table_efficiency.csv`) means nondominated among the
  tested configurations of one environment (E[Π] against one risk metric). The plotted points
  connect λ values; they are not the complete mathematical Pareto frontier.
- *Same solution* means the same facility design and scenario economics
  (`same_design_and_scenario_economics`: equal $Z_s$ and revenue in every scenario).
  Individual flows may still differ; `identical_flows` marks pairs whose flows also agree.
- *Avoidable profit loss* (padding measure 2) is the profit recoverable by re-optimising flows
  with the design fixed. *Total reduction in expected profit* (`E_profit_reduction_vs_RN`) is
  the drop below the risk-neutral E[Π] and also contains design changes and risk trade-offs.
  The two are reported separately.
- `extra_collection_centre_open` marks runs that open more collection centres than the
  risk-neutral design. These openings are associated with padding; their individual necessity
  was not tested by counterfactual removal.
