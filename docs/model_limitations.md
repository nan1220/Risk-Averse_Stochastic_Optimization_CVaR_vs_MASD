# Model limitations and validation findings

Companion note to `docs/formulation.md` (v1.0, approved). This note does not change the
formulation. It records structural properties of the reconstructed model that the experiments
inherit. L1–L3 were accepted by the user as properties and limitations of the reconstructed
model.

Model labels: M0 risk-neutral (26), M1 mean–CVaR (27), M2 mean–MASD (28), M3 centered CVaR (29).

**Sources**

- Validation: `src/validate_risk_averse.py` (fixture and small instance).
- Full experiment: 750 runs, MIPGap = 0, all OPTIMAL (`results/results.csv`), checked by
  `src/validate_results.py` and analysed by `src/analysis.py`. Tables are in `results/analysis/`.
- An "environment" is one instance at one uncertainty level (5 × 3 = 15).
- The first pilot, solved with MIPGap = 1e-4, is archived in `results/archive/pilot_mipgap_1e-4/`.

## Classification used throughout

Both padding measures re-solve the second stage of each scenario as an LP, with the run's
collection and manufacturing decisions (A, M) fixed and all redistributors (R) closed
(`_recourse_lp` and `padding_check` in `src/validate_risk_averse.py`):

- *Measure 1* minimises $Z_s$ subject to a total scenario revenue $R_s$ at least as high as in
  the run (a lower bound, not an equality). The difference is the avoidable operating cost.
- *Measure 2* maximises $R_s - Z_s$ subject to second-market sales revenue at least as high as
  in the run (again a lower bound; units sold and recycling revenue are free). The difference
  is the avoidable profit loss.

Classification:

- **Pure padding.** Measure 1 finds avoidable operating cost, or a redistributor is open. Cost
  is spent for nothing.
- **Over-collection.** Measure 2 finds avoidable profit loss, with collected units held as
  excess.
- **Risk trade-off.** Fewer units are sold than in the risk-neutral solution, with no excess.
  This is forgone sales in exchange for lower tail cost, not waste. Measure 2 reports it too,
  because its sales-revenue constraint is only a lower bound and the LP may sell more than
  the run does, so measure 2 alone does not identify waste.

**Two different profit measures.** The *avoidable profit loss* (measure 2) is the profit that
the recourse LP recovers with the run's own A and M fixed, R closed and at least the run's
sales revenue. The *total reduction in expected
profit* (`E_profit_reduction_vs_RN`) is the drop of E[Π] below the risk-neutral E[Π] of the
same environment. It also contains design changes and risk trade-offs, so it is at least as
large and the two are not interchangeable. `table_padding.csv` reports both.

**Collection-centre indicator.** `extra_collection_centre_open` is true when a run opens at
least one collection-centre location that is closed in the risk-neutral design of the same
environment. It does not necessarily mean that more collection centres are open in total: in
31 runs a new location replaces a risk-neutral one, so the total stays the same (24 of them
are M3 at λ = 1). These openings occur together with padding, but no counterfactual removal
test was run, so the necessity of any individual location for the padding (or for the risk
reduction) has not been established.

**Terminology.** "Same solution" in the tables means the same facility design and the same
scenario economics ($Z_s$ and revenue in every scenario, `same_design_and_scenario_economics`).
Individual flows may still differ; `identical_flows` marks pairs whose flows also agree (max
absolute difference ≤ 1e-6). "Nondominated" means nondominated among the tested configurations
of one environment, not a point of the complete mathematical Pareto frontier.

## L1. Redistributors are dominated (triangle inequality)

**Argument.** Redistributors only forward repaired units (A → R → K) and remanufactured units
(M → R → K), by (4), (6), (7). For every such unit the model also has a direct arc to the same
second customer (A → K, M → K):

- Distances are Euclidean (Q2), so $d_{ak} \le d_{ar} + d_{rk}$ and $d_{mk} \le d_{mr} + d_{rk}$.
  The direct arc never costs more than the detour.
- R has no unit cost or revenue of its own.
- The direct arcs and K have no capacity.

So any flow through R can be rerouted at the same revenue and with no higher $Z_s$, and R can
then be closed, which saves $f_r > 0$. $F$ has a negative coefficient in every objective. Hence
**no redistributor is open at an optimum of a criterion that is monotone in Z**:

- M0 and M1 at every λ;
- M2 and M3 for λ ≤ 1 (formulation D.3 item 4).

The redistributor variables and constraints are kept unchanged. Results about R in the anchor
paper do not carry over.

**Where it fails.** M2 and M3 at λ > 1 are not monotone in $Z$. There, opening R can pay as a
padding device: units are routed the long way in low-cost scenarios to narrow the spread of $Z$.

**Observed** (`table_padding.csv`):

- R is closed in all 450 runs with a monotone criterion (30 per environment) and in all 207
  validation solves.
- With a non-monotone criterion it opens frequently:
  - M2: 2, 10, 14, 14 and 15 of 15 environments at λ = 2, 3, 5, 7.5 and 10;
  - M3: 44 of 45 runs (environments × α) at λ = 2, and all 45 from λ = 3.
- The same runs usually also open a collection-centre location that is closed in the
  risk-neutral design: M2 in 60 of 75 runs at λ > 1 (54 of them with more centres open in
  total), M3 in 225 of 225 (224 with more in total). These openings are associated with
  padding; their individual necessity was not tested (see the classification section).

Every redistributor opening in the dataset is therefore padding at λ > 1. On instance 1 the
detour flows run through scenarios 5–9 (`figures/scenario_costs_instance1_baseline_exploratory.png`).

## L2. Padding and over-collection in M2 and M3

**Full experiment** (`table_padding.csv`; percentages are of the risk-neutral E[Π] of the
environment):

| Model, λ | Pure padding | Over-collection | Size | Total E[Π] reduction vs M0 |
|---|---|---|---|---|
| M0; M1 at every λ | never | never | M1 changes are risk trade-offs (fewer sales): 2, 30, 42 and 45 of 45 runs at λ = 1, 2, 3, ≥ 5; measure 2 ≤ 4.9 % | ≤ 4.9 % at λ ≤ 5; 103.4 % at shutdown |
| M2, λ = 0.5 | never | never | same design as M0 in 15 of 15 environments; same scenario economics in 12 of 15 (instance 3 differs in operational decisions) | ≤ 0.0004 % |
| M2, λ = 1 | never | 10 of 15 | excess ≤ 231 units, avoidable profit loss ≤ 0.12 % | ≤ 0.12 % |
| M2, λ ≥ 2 | 15 of 15 | 15 of 15 | avoidable cost ≤ 3.6M, avoidable loss ≤ 0.57 %, excess ≤ 294 units | ≤ 0.85 % |
| M3, λ = 0.5 | never | never | same design as M0 in 45 of 45 runs; same scenario economics in 36 of 45 (instance 3, all levels and α, differs in operational decisions) | ≤ 0.002 % |
| M3, λ = 1 | 45 of 45 | 45 of 45 | avoidable cost 0.004M–1.3M, avoidable loss 0.02–0.69 %, excess 6–1,252 units | ≤ 0.69 % |
| M3, λ ≥ 2 | 45 of 45 | 45 of 45 | avoidable cost ≤ 8.4M, avoidable loss ≤ 5.1 %, excess ≤ 1,252 units | ≤ 5.5 % |

The last column is the total reduction in expected profit, not the avoidable part (see the
classification section). For M2 at λ = 1 the design is unchanged and the maxima of the two
measures coincide (0.12 %), although the measures differ in 7 of the 15 runs (by up to
0.034 percentage points). For M3 at λ = 1
they differ: the avoidable loss is at most 0.689 % and the total reduction at most 0.694 %,
and the collection-centre locations change in 24 of 45 runs. At λ ≥ 2 the total reduction is
larger for both models.

At λ = 0.5 neither model pads, over-collects or sells less than M0. The differences on
instance 3 are operational decisions with slightly lower E[Π] and a lower risk penalty (MASD,
or CVaR − E) than M0, i.e. a small risk–return trade-off.

**Why over-collection appears at λ = 1.** The risk penalties are computed on operating cost
$Z$, not on profit. A collected unit earns recycling revenue and adds cost. A slightly
loss-making unit added to a below-average-cost scenario can lower MASD, or CVaR − E, by more
than it costs. Monotonicity in $Z$ does not exclude this, because revenue moves with cost. This
follows from the approved choice of operating-cost risk (D2, Q9). It is not a bug.

**Why M3 pads already at λ = 1.** At λ = 1 the M3 criterion is $E[R] - F - \mathrm{CVaR}_\alpha(Z)$.
An increase of $Z_s$ in a non-tail scenario receives zero marginal weight as long as it leaves
$\mathrm{CVaR}_\alpha(Z)$ unchanged. Therefore:

- over-collection that adds recycling revenue is profitable however much it costs;
- the remaining avoidable cost in non-tail scenarios is not penalised ("weak monotonicity").
  Part of the padding measured at λ = 1 may therefore be one of several alternative optima
  that the solver happened to return, rather than something the criterion strictly prefers.

At λ = 1, M3 also opens a collection-centre location that is closed in the risk-neutral
design in 24 of 45 runs (instances 3–5). In all 24 it closes another location instead, so the
number of open centres is unchanged. It is the only model whose design changes at λ ≤ 1.

**Effect on the common metrics.**

- M2 never lowers CVaR_0.90(Z) below the risk-neutral value at λ ≤ 1, in any environment.
- At λ > 1 (exploratory), M2 lowers it in 34 of 75 runs, by at most 3.21 %: instance 2
  (5, 4 and 5 runs at baseline, high and low; ≤ 0.09 %), instance 4 (4 per level; ≤ 0.51 %) and
  instance 5 (3, 3 and 2 runs; ≤ 3.21 %). All 34 runs are also classified as pure padding, so
  these reductions coexist with avoidable cost and should be interpreted with caution
  (`table_robustness.csv`).
- M3 at λ ≤ 1 lowers it in 5 of the 15 environments, and only slightly: instance 3 at
  baseline by 1.9 % and at low by 1.0 %, and instance 4 at every level by 0.5 %.
- Instead, M3 lowers CVaR − E by raising $E[Z]$: on instance 1 at λ = 3, $Z_s$ is levelled at
  137.34M in scenarios 1–5.

**Validation instances** (for reference):

- Fixture, λ ≤ 3: M2 and M3 at λ = 2–3 route low-return scenarios through the dearer site
  (avoidable cost 30).
- Small instance: M2 and M3 over-collect from λ = 1 (≤ 0.3 % and about 2 % of E[Π]).

## L3. Mean–CVaR shuts the network down at moderate λ

M1 penalises total cost $F + \mathrm{CVaR}_\alpha(Z)$, so fixed cost carries weight (1+λ)
(formulation (30)), and opening nothing becomes optimal once λ is large enough.

**Full experiment** (`table_shutdown.csv`, `table_robustness.csv`):

- **When it shuts down.** M1 shuts down at λ = 7.5 in 39 of 45 environment × α
  combinations. In the other 6 (instances 2 and 4 at the low level, every α) it shuts down at
  λ = 10.
- **Value at shutdown.** E[Π] is −29.7M to −36.2M: the shortage cost of the whole demand.
- **Before shutdown.** M1 never closes the network at λ ≤ 5, and it never changes the
  facility design before shutting down. It only adjusts flows, starting at λ = 2 (λ = 1 for
  instance 3 at baseline and low).
- **α makes no difference to the threshold.**
- **M2 and M3 never shut down.**

So 2 of the 7 M1 λ values give the shutdown design in most environments. Figures show these
solutions separately, under each zoomed panel and in `figures/frontier_instance1_with_shutdown.png`.
They are never dropped silently.

**Validation instances.** The small instance shuts down from λ = 1, and the fixture from λ = 2.

**Numerical note.** In 33 of the 84 shutdown runs, Gurobi warns "max constraint violation
exceeds tolerance" (at most 9.4e-6). The likely cause is the large objective coefficients:
λ·F reaches about 1.5e9 in these runs; the precise mechanism has not been established. The
independent residual of the CVaR constraint (27a) is at most 6.9e-5 in absolute terms over all
84 shutdown runs, 2e-12 relative to Z. Independent
recomputation confirms the objective, the penalty and constraints (1)–(16) within 1e-12.
In addition, an independent analytical calculation for all 84 shutdown solutions (nothing
open, so all demand is shortage and $Z_s$ is known in closed form) reproduces the reported
objectives within 0.001 (max 6.1e-4) and the best bounds within about 0.0035 (max 3.45e-3),
in absolute terms on objectives of order 1e8. So the warning is a tolerance message, not a
loss of optimality. It is kept here as a disclosure.

## L4. Scope of the instances

- The fixture is used only for λ ≤ 3, below its D.3 item 7 bound of 4.636.
- The small instance has one site per echelon. It tests correctness, not design trade-offs.
- The main instances all have D.3 item 7 bounds of at least 22.7, so the whole λ grid is exact.
- **What the designs look like.** Each risk-neutral design opens 2 collection centres and
  1 manufacturer. The manufacturer changes only on instance 5, for M2 and M3 at λ ≥ 5 (16 runs).
  Facility decisions are therefore insensitive to risk aversion at λ ≤ 1, apart from M3 at
  λ = 1, which swaps a collection-centre location in 24 of 45 runs (same number open). This relates to the fixed-cost calibration (formulation F.2 item 3).

## L5. CVaR at α = 0.90 and 0.95 usually equals the worst-case cost

**Rule.** Let $q$ be the combined probability of the scenarios tied at the maximum operating
cost. On a discrete distribution, $\mathrm{CVaR}_\alpha(Z) = \max_s Z_s$ exactly when the
tail mass fits inside these scenarios, i.e. $q \ge 1-\alpha$. The rule was checked in all
2,250 (run, α) pairs (`src/validate_results.py`).

**Why both α reach the same optimum.** $\mathrm{CVaR}_{0.95} \ge \mathrm{CVaR}_{0.90}$ for
every solution, so the α = 0.95 objective $f_{0.95}$ is never above $f_{0.90}$. Suppose both
optimal solutions $x_{0.90}$, $x_{0.95}$ have $q \ge 0.10$. Then the two objectives coincide
at both solutions, and

$$f_{0.95}(x_{0.95}) = f_{0.90}(x_{0.95}) \le f_{0.90}(x_{0.90}) = f_{0.95}(x_{0.90}) \le f_{0.95}(x_{0.95}).$$

So both solutions are optimal for both α. This holds for M1 and M3 alike.

**Observed** (`table_alpha.csv`, `alpha_pairs_all.csv`, `cvar_tail_all.csv`):

- CVaR_0.90(Z) = CVaR_0.95(Z) = max Z in 706 of 750 runs. The worst scenario usually has
  mid returns and a high price, with p ≥ 0.105 at every level, or worst-cost scenarios are
  levelled to a tie by M3.
- α = 0.90 vs 0.95 for M1 and M3: mutually optimal in 205 of 210 pairs. Of these, 194 have
  the same design and scenario economics and 11 are equal-valued alternative optima. Among the
  194, 141 also have identical flows and 53 differ in individual flows only (max absolute flow
  difference > 1e-6; still 53 at a threshold of 1 unit). "Same solution" here therefore means
  economic equivalence, not identical flows.
  - The sufficient condition (q ≥ 0.10 for both solutions) holds in 202 pairs, and all of them
    are equivalent. Over all α pairs, 428 of 428 pairs that meet the condition are equivalent.
  - The 5 non-equivalent pairs are all on instance 3 (baseline and low) at λ ≤ 1. There the
    risk-neutral-like solution has a single worst scenario, hi/hi, with p = 0.05 or 0.03,
    below 0.10.
- α = 0.80 differs from 0.90 mainly at λ = 1–3. For example, M1 at λ = 2 differs in all 15
  environments, and M3 at λ = 1 differs in all 15.

**Status.** This follows from the nine-scenario distribution and is not a bug. α = 0.95 adds
little information beyond α = 0.90 on these instances, but it is not redundant: 5 pairs are
not equivalent, and 53 equivalent pairs differ in flows. All three α values are kept in the
reporting.
