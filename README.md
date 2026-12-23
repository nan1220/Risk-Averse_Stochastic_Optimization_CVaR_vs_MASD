# Mean–MASD vs. mean–CVaR in two-stage stochastic reverse logistics network design

Seminar project (Stochastic Programming). Compares four objectives — risk-neutral,
mean–CVaR, mean–MASD and centered CVaR — on one two-stage stochastic reverse logistics
network design model reconstructed from Soleimani & Govindan (2014, EJOR 237(2), 487–497).

The mathematical model is specified in `docs/formulation.md` (v1.0); the code cites its
equation numbers. Structural properties and findings of the experiments are in
`docs/model_limitations.md`.

## Requirements

| Component | Version | Note |
|---|---|---|
| Python | 3.14 (3.14.6 used) | |
| gurobipy | **exactly 14.0.0** | the Gurobi version is part of the setup fingerprint (see below) |
| numpy, pandas, matplotlib, PyYAML | 2.5.5, 3.1.2, 3.11.2, 6.0.3 | pinned in `requirements.txt` |
| Gurobi licence | full licence (e.g. free academic licence) | the pip licence is not sufficient, see below |

Keep the pinned versions: the setup fingerprint also contains the `repr` of the scenario
probabilities read from `data/scenarios.csv`, so a different parser version could change the
fingerprint without any change to the data.

**Gurobi licence.** Every experimental model has 2,175–2,185 variables (15 binary) and
633–642 constraints. The restricted licence that comes with `pip install gurobipy` is limited
to 2,000 variables, so a full licence is needed:

1. Academic users can obtain a free academic licence in the Gurobi User Portal
   (<https://portal.gurobi.com>), e.g. an *Academic Named-User* licence or an *Academic WLS*
   licence.
2. Install it as described in the portal:
   - Named-User licence: run `grbgetkey <licence key>` (included in the full Gurobi Optimizer
     installation) from the university network; it writes `gurobi.lic`.
   - WLS licence: download `gurobi.lic` from the portal.
3. Put `gurobi.lic` in your home directory (a default search location), or set the
   environment variable `GRB_LICENSE_FILE` to its full path.
4. Check: `python -c "import gurobipy as gp; gp.Env()"` prints the licence in use. It must not
   say "Restricted license".

Licence files are never part of the repository (`*.lic` is in `.gitignore`).

## Installation

```
git clone https://github.com/nan1220/Risk-Averse_Stochastic_Optimization_CVaR_vs_MASD.git
cd Risk-Averse_Stochastic_Optimization_CVaR_vs_MASD
python -m venv .venv
.venv\Scripts\activate            # Windows
source .venv/bin/activate         # Linux / macOS
python -m pip install -r requirements.txt
```

All commands below are run from the repository root (on some systems the interpreter is
called `python3`). No path needs to be edited: every script locates the repository from its
own file location and reads the folders from `config.yaml` (`paths`).

**Line endings.** `.gitattributes` checks out `data/instance_*.json` with CRLF line endings on
every platform. `run.py` hashes these files byte for byte, and the stored fingerprints were
computed from the CRLF files, so do not convert them.

## Structure

```
src/data.py                  instances and scenarios
src/model.py                 shared constraints (1)-(16); objectives (26)-(29), fresh model per solve
src/metrics.py               independent profit, cost and risk metrics (numpy only)
src/fixture.py               deterministic validation fixture with integer inputs
src/validate_risk_neutral.py validation of the risk-neutral model and the metrics
src/validate_risk_averse.py  validation of all four models (fixture and small instance only)
src/run.py                   experiment runner: grid from config.yaml, incremental saving, resume
src/pilot_analysis.py        pilot tables (instance 1, baseline); helpers used by analysis.py
src/validate_results.py      validation of the complete dataset (750 runs)
src/analysis.py              final tables and figures (roadmap outputs 1-5, findings L1-L5)
src/visualization.py         figure functions (matplotlib)
src/supplementary_figures.py supplementary presentation figures S1-S4 from stored results (no solver)
data/                        generated instances (JSON) and scenario probabilities
data/validation/             validation fixture (not an experimental instance)
docs/formulation.md          mathematical model (v1.0, approved)
docs/model_limitations.md    structural properties and findings (L1-L5)
results/, figures/           outputs of the final dataset (committed)
config.yaml                  all settings: seeds, sizes, data ranges, lambda, alpha, solver, paths
```

## Which scripts write which files

`<results_dir>` and `<figures_dir>` are `paths.results_dir` and `paths.figures_dir` in
`config.yaml` (default `results` and `figures`). Existing files at the listed locations are
overwritten.

| Script | Solves models | Writes |
|---|---|---|
| `data.py` | no | `data/instance_*.json`, `data/scenarios.csv`, `data/instance_summary.csv`, `data/validation_checks.csv` |
| `fixture.py` | no | `data/validation/fixture_validation.json` |
| `validate_risk_neutral.py` | yes (fixture, small instance) | `<results_dir>/validation/risk_neutral_*.csv` |
| `validate_risk_averse.py` | yes (207 small solves) | `<results_dir>/validation/risk_averse_*.csv` |
| `run.py` | yes (missing runs only) | appends to `<results_dir>/results.csv`, `scenario_results.csv`, `failed_runs.csv`; writes `<results_dir>/runs/`, `<results_dir>/logs/` |
| `validate_results.py` | no | `<results_dir>/dataset_checks.csv` |
| `analysis.py` | no | `<results_dir>/analysis/*.csv`, `<figures_dir>/*.png` |
| `pilot_analysis.py --skip-resolve` | no | `<results_dir>/pilot/*.csv` (except `solver_resolve.csv`), `<figures_dir>/pilot/*.png` |
| `pilot_analysis.py` (without the flag) | yes (50 settings) | the same, plus `<results_dir>/pilot/solver_resolve.csv` |
| `supplementary_figures.py` | no | `<figures_dir>/supplementary/*.png`, `*.pdf`, `supplementary_values.csv` |

`pilot_analysis.py` summarises the pilot setting (instance 1, baseline uncertainty) of the
dataset in `<results_dir>`. Without `--skip-resolve` it also re-solves these 50 settings with
MIPGap = 0 as a diagnostic. That diagnostic was needed for the archived MIPGap = 1e-4 pilot
(its output is kept in `results/archive/pilot_mipgap_1e-4/pilot/solver_resolve.csv`); with the
final setting MIPGap = 0 it is redundant, so use `--skip-resolve`.

## A. Check the submitted results (no optimisation)

```
python src/validate_results.py                 # 24 dataset checks -> results/dataset_checks.csv
python src/analysis.py                         # tables -> results/analysis/, figures -> figures/
python src/pilot_analysis.py --skip-resolve    # pilot tables -> results/pilot/, figures/pilot/
```

These commands only read the committed dataset and rewrite derived files. In fresh Git
checkouts with either line-ending setting (`core.autocrlf` true and false, both tested on
Windows) they pass all 24 checks and reproduce the committed tables and figures: figures byte
for byte, CSV files with identical content. The scripts have not been run on Linux or macOS
machines. Each command takes about 2–11 s.

The supplementary figures are also built from the committed dataset only:

```
python src/supplementary_figures.py            # figures S1-S4 -> figures/supplementary/
```

This script is not covered by the fresh-checkout test above. Two consecutive runs in the same
working copy gave identical PNG, PDF and CSV files; fresh checkouts were not tested.

`validate_results.py` checks the following and exits with code 1 if any check fails:

- completeness: 750 settings, 15 / 315 / 105 / 315 per model, 6,750 scenario rows;
- settings, probabilities and fingerprints;
- status and gaps;
- every solution rebuilt from its detail file and recomputed independently;
- consistency between summary and scenario rows;
- monotonicity in λ;
- CVaR translation equivariance;
- the tied-worst-scenario rule for CVaR = max Z.

## B. Reproduce all runs from scratch

Because the final results are committed, `python src/run.py` in an unchanged checkout skips
all 750 runs ("already complete"). To solve everything again without touching the submitted
outputs, use a **separate checkout** and a separate results directory:

1. Clone the repository into a new folder (see Installation).
2. In `config.yaml` of that checkout, change only the output folders:
   ```yaml
   paths:
     data_dir: data
     results_dir: results_rerun
     figures_dir: figures_rerun
   ```
   `paths` is not part of the setup fingerprint; all other settings must stay unchanged.
3. Run, in this order:
   ```
   python src/fixture.py
   python src/validate_risk_neutral.py           # -> results_rerun/validation/
   python src/validate_risk_averse.py            # -> results_rerun/validation/
   python src/run.py                             # 750 runs -> results_rerun/
   python src/validate_results.py                # -> results_rerun/dataset_checks.csv
   python src/analysis.py                        # -> results_rerun/analysis/, figures_rerun/
   python src/pilot_analysis.py --skip-resolve   # -> results_rerun/pilot/, figures_rerun/pilot/
   ```
4. Optionally regenerate the instances first with `python src/data.py` (writes `data/`). The
   generator uses the fixed seeds in `config.yaml` and reproduces the committed files exactly
   on Windows. On Linux and macOS, Python is expected to write the same content with LF line
   endings (not tested there), which would change `instance_sha256`; that is harmless for a
   run from scratch, but the committed results would then no longer validate in that
   checkout.

**What to expect.** All runs should end with status OPTIMAL, with objective values and best
bounds equal to the committed ones within solver tolerances. Where alternative optima exist,
Gurobi may return a different optimal solution on other hardware or with another thread count.
Designs, individual flows, and the quantities derived from them (e.g. the padding measures and
`identical_flows`) can then differ, although the objective value does not
(`docs/model_limitations.md`, L2 and L5).

**Expected runtime** (16-core machine, Gurobi using 32 threads): the 750 solves take 126 s of
solver time (median 0.09 s, maximum 0.85 s per run); the full `run.py` grid, including the
independent checks and padding LPs, took about 4 minutes. The validation scripts solve only
small models (212 solves, 0.45 s of solver time in total). TimeLimit = 600 s was never reached.

**Resuming and failed runs.** Repeating `run.py` skips completed runs. A run counts as
complete only with an incumbent, status OPTIMAL and every check passed. Any other outcome
(no incumbent, time limit, failed check, exception) is written to `failed_runs.csv` and
retried on the next start. `python src/run.py --instances 1 --levels baseline` runs only the
pilot setting (50 runs).

**Fingerprint.** Each row stores a fingerprint of the formulation version, solver settings
(`config.yaml: solver`), Gurobi version, instance file (byte hash), scenario probabilities and
source code (data, model, metrics, run and the two validation modules; line endings
normalised). If any of these changes, `run.py` stops instead of mixing results, and
`validate_results.py` reports the mismatch.

## Solver settings and tolerances

`config.yaml: solver` sets MIPGap = 0 and TimeLimit = 600 s; these settings were frozen after
the pilot. The model is solved in extensive form, one fresh model per run. All other Gurobi
parameters are defaults, in particular:

| Parameter | Value |
|---|---|
| FeasibilityTol | 1e-6 |
| IntFeasTol | 1e-5 |
| OptimalityTol | 1e-6 |
| MIPGapAbs | 1e-10 |
| Threads | 0 (automatic; 32 threads were used) |
| Seed | 0 |

Configurations are solved sequentially, one after another, but each solve is multi-threaded.
The thread setting is recorded as `threads_param` in the `solver` block of every
`results/runs/<run_id>.json`; the Gurobi log shows the threads actually used.

The first pilot with MIPGap = 1e-4 is archived in `results/archive/pilot_mipgap_1e-4/` (figures
in `figures/archive/`); it is not part of the dataset. The gap was set to 0 because 1e-4 let
some runs stop up to 1.1e5 short of the optimum, which hid small effects (e.g. 0.88M of
over-collection).

**Independent validation tolerances.** Every run is re-evaluated from its solution by
`metrics.py` and the validation code, independently of Gurobi:

| Check | Tolerance | Defined in |
|---|---|---|
| constraints (1)–(16), absolute residual (`max_violation`) | 1e-6 (`tol_feasibility`) | `TOL`, `validate_risk_neutral.py` |
| objective and risk terms recomputed vs. Gurobi | 1e-7 relative to the objective scale (`tol_objective`, absolute per run) | `REL`, `validate_risk_averse.py` |
| reported MIP gap counted as closed | ≤ 1e-9 (floating-point rounding) | `GAP_ROUNDING`, `run.py` |
| dataset re-check from the detail files | 1e-9 relative | `REL`, `validate_results.py` |

`status` / `solver_optimal` is Gurobi's verdict. `gurobi_max_vio` / `gurobi_int_vio` are
Gurobi's own residuals, and `max_violation` is the independent residual.

## Computational outcome (final dataset)

- 750 of 750 runs complete; Gurobi status OPTIMAL in every run. No time limit was reached
  and there were no failed runs.
- Maximum relative MIP gap 1.1e-11 (floating-point level), maximum absolute gap 0.003 on
  objectives of order 1e8–1e9; at most 47 branch-and-bound nodes.
- Solver time 126 s in total, median 0.09 s, maximum 0.85 s per run.
- Maximum independent constraint residual 1.3e-8.
- **Numerical warnings.** In 33 of the 84 mean–CVaR shutdown runs (λ = 7.5 and 10), Gurobi
  logs "max constraint violation exceeds tolerance" (at most 9.4e-6). The likely cause is the
  large objective coefficients λ·F, up to about 1.5e9; the precise mechanism has not been
  established. The independent residual of the CVaR
  constraint (27a) is at most 6.9e-5 in absolute terms (2e-12 relative to Z) over all 84
  shutdown runs, and an analytical calculation of all 84 shutdown solutions confirms the
  objectives and best bounds. This is a tolerance message, not a loss of optimality; see
  [docs/model_limitations.md](docs/model_limitations.md), section L3, "Numerical note".

Per-run values are in `results/results.csv` (`status`, `solver_optimal`, `runtime`,
`objective`, `best_bound`, `mip_gap`, `abs_gap`, `node_count`, `gurobi_max_vio`,
`max_violation`, …); the summary per model is `results/analysis/table_computational.csv`.

## Output files

| File | Content |
|---|---|
| `results/results.csv` | one summary row per complete run: setting, seed, solver record, all metrics, design, checks |
| `results/scenario_results.csv` | 9 rows per run: probability, revenue, cost components, Z, F + Z, profit |
| `results/runs/<run_id>.json` | solver record, design, non-zero flows, capacity utilisation, sold, shortage, excess, uncollected returns, risk auxiliaries |
| `results/logs/<run_id>.log` | Gurobi log (see below) |
| `results/dataset_checks.csv` | the 24 dataset checks |
| `results/validation/` | validation of the models on the fixture and the small instance |
| `results/analysis/`, `figures/` | final tables and figures (below) |
| `results/pilot/`, `figures/pilot/` | pilot tables and figures (instance 1, baseline) |
| `figures/supplementary/` | supplementary figures S1–S4 (instance 1), plotted values, and `FIGURE_NOTES.md` with captions, limitations and reproduction steps |
| `results/failed_runs.csv` | unsuccessful attempts only; not present, because none occurred |

**Solver logs.** The committed logs are Gurobi's original logs with one redaction: in the
line `Set parameter LogFile to value "…"`, the local folder of the repository was replaced
by `<repo>`. All solver output, statistics and warnings are unchanged. The same applies to the
logs of the archived pilot.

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
- *Padding measures* re-solve each scenario's second stage as an LP with the run's collection
  and manufacturing decisions fixed and all redistributors closed. Measure 1 (*avoidable
  operating cost*) minimises $Z_s$ while keeping total scenario revenue at least as high as in
  the run; measure 2 (*avoidable profit loss*) maximises $R_s - Z_s$ while keeping
  second-market sales revenue at least as high as in the run. Both revenue conditions are lower
  bounds, not equalities (`_recourse_lp` in `src/validate_risk_averse.py`).
- *Avoidable profit loss* is not the same as the *total reduction in expected profit*
  (`E_profit_reduction_vs_RN`), which is the drop below the risk-neutral E[Π] and also contains
  design changes and risk trade-offs. The two are reported separately and need not coincide.
- `extra_collection_centre_open` marks runs that open at least one collection-centre location
  that is closed in the risk-neutral design. It does not necessarily mean more centres in
  total: in 31 runs a location is swapped and the total is unchanged (e.g. centered CVaR at
  λ = 1 in 24 of 45 runs). These openings are associated with padding; their individual
  necessity was not tested by counterfactual removal.

## Data generation details

`python src/data.py` writes `data/instance_1.json` … `instance_5.json` (instance 1 is the main
instance; seeds 101–505), `data/instance_small.json` (one site per echelon, for hand checks),
`data/scenarios.csv`, `data/instance_summary.csv` and `data/validation_checks.csv`, and stops
if any of its 70 checks fails. `python src/fixture.py` writes the validation fixture, whose
optimal solution is derived by hand in `validate_risk_neutral.py`.

`validate_risk_neutral.py` solves the fixture (compared with the hand-derived results) and the
small instance. `validate_risk_averse.py` solves all four models on the fixture (λ ≤ 3) and the
small instance (full λ and α grid, three uncertainty levels). These runs are separate from the
experimental grid.
