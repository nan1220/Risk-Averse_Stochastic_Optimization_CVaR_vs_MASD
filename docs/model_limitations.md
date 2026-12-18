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

Both padding measures re-solve the second stage with A and M fixed and R closed.

- **Pure padding.** Operating cost is avoidable at unchanged revenue (measure 1), or a
  redistributor is open. Cost is spent for nothing.
- **Over-collection.** Profit is avoidable at unchanged sales, with collected units held as
  excess (measure 2).
- **Risk trade-off.** Fewer units are sold than in the risk-neutral solution, with no excess.
  This is forgone sales in exchange for lower tail cost, not waste. Measure 2 reports it too,
  because it holds sales fixed, so measure 2 alone does not identify waste.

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
- The same runs usually also open extra collection centres, which serve the same purpose.

Every redistributor opening in the dataset is therefore padding at λ > 1. On instance 1 the
detour flows run through scenarios 5–9 (`figures/scenario_costs_instance1_baseline_exploratory.png`).

## L2. Padding and over-collection in M2 and M3

**Full experiment** (`table_padding.csv`; percentages are of the risk-neutral E[Π] of the
environment):

| Model, λ | Pure padding | Over-collection | Size |
|---|---|---|---|
| M0; M1 at every λ | never | never | M1 changes are risk trade-offs (fewer sales): 2, 30, 42 and 45 of 45 runs at λ = 1, 2, 3, ≥ 5 |
| M2, λ = 0.5 | never | never | identical to M0 in all 15 environments |
| M2, λ = 1 | never | 10 of 15 | excess ≤ 231 units, avoidable profit loss ≤ 0.12 % |
| M2, λ ≥ 2 | 15 of 15 | 15 of 15 | avoidable cost ≤ 3.6M, loss ≤ 0.57 %, excess ≤ 294 units |
| M3, λ = 0.5 | never | never | identical to M0 in all 45 runs |
| M3, λ = 1 | 45 of 45 | 45 of 45 | avoidable cost 0.004M–1.3M, loss 0.02–0.69 %, excess 6–1,252 units |
| M3, λ ≥ 2 | 45 of 45 | 45 of 45 | avoidable cost ≤ 8.4M, loss ≤ 5.1 %, excess ≤ 1,252 units |

**Why over-collection appears at λ = 1.** The risk penalties are computed on operating cost
$Z$, not on profit. A collected unit earns recycling revenue and adds cost. A slightly
loss-making unit added to a below-average-cost scenario can lower MASD, or CVaR − E, by more
than it costs. Monotonicity in $Z$ does not exclude this, because revenue moves with cost. This
follows from the approved choice of operating-cost risk (D2, Q9). It is not a bug.

**Why M3 pads already at λ = 1.** At λ = 1 the M3 criterion is $E[R] - F - \mathrm{CVaR}_\alpha(Z)$.
Costs outside the CVaR tail have zero weight, so:

- over-collection that adds recycling revenue is profitable however much it costs;
- the remaining avoidable cost in those scenarios is arbitrary (alternative optima, "weak
  monotonicity").

This is why M3 also opens extra collection centres at λ = 1 in instances 3–5 (24 runs). It is
the only model whose design changes at λ ≤ 1.

**Effect on the common metrics.**

- M2 never lowers CVaR_0.90(Z) at λ ≤ 1, in any environment.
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

**Numerical note.** In 33 of the 84 shutdown runs, λ·F produces objective coefficients up to
about 1.5e9. Gurobi then warns "max constraint violation exceeds tolerance". The residual is in the
CVaR constraint (27a): at most 6.9e-5 in absolute terms, 2e-12 relative to Z. Independent
recomputation confirms the objective, the penalty and constraints (1)–(16) within 1e-12. So
this is a tolerance message, not a loss of optimality.

## L4. Scope of the instances

- The fixture is used only for λ ≤ 3, below its D.3 item 7 bound of 4.636.
- The small instance has one site per echelon. It tests correctness, not design trade-offs.
- The main instances all have D.3 item 7 bounds of at least 22.7, so the whole λ grid is exact.
- **What the designs look like.** Each risk-neutral design opens 2 collection centres and
  1 manufacturer. The manufacturer changes only on instance 5, for M2 and M3 at λ ≥ 5 (16 runs).
  Facility decisions are therefore insensitive to risk aversion at λ ≤ 1, apart from M3's
  extra collection centres. This relates to the fixed-cost calibration (formulation F.2 item 3).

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
- α = 0.90 vs 0.95 for M1 and M3: equivalent in 205 of 210 pairs, i.e. identical in 194 and
  equal-valued alternative optima in 11.
  - The sufficient condition (q ≥ 0.10 for both solutions) holds in 202 pairs, and all of them
    are equivalent. Over all α pairs, 428 of 428 pairs that meet the condition are equivalent.
  - The 5 non-equivalent pairs are all on instance 3 (baseline and low) at λ ≤ 1. There the
    risk-neutral-like solution has a single worst scenario, hi/hi, with p = 0.05 or 0.03,
    below 0.10.
- α = 0.80 differs from 0.90 mainly at λ = 1–3. For example, M1 at λ = 2 differs in all 15
  environments, and M3 at λ = 1 differs in all 15.

**Status.** This follows from the nine-scenario distribution and is not a bug. α = 0.95 adds
almost no information beyond α = 0.90 on these instances. Whether to drop it in the reporting
is for the user to decide; the roadmap allows it only if solutions are identical at every
uncertainty level, which is not strictly the case (5 exceptions).
