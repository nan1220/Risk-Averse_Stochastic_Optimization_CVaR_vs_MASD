# Model limitations and validation findings

Companion note to `docs/formulation.md` (v1.0, approved). This note does not change the
formulation. It records structural properties of the reconstructed model that the experiments
inherit. Numbers come from `src/validate_risk_averse.py` (fixture and small instance only;
the main instances have not been solved yet). Model labels: M0 risk-neutral (26), M1 mean–CVaR
(27), M2 mean–MASD (28), M3 centered CVaR (29).

## L1. Redistributors are dominated (triangle inequality)

**Argument.** Redistributors only forward repaired units (A → R → K) and remanufactured units
(M → R → K), by (4), (6), (7). For every such unit the model also has a direct arc to the same
second customer (A → K, M → K):

- Distances are Euclidean (Q2), so $d_{ak} \le d_{ar} + d_{rk}$ and $d_{mk} \le d_{mr} + d_{rk}$.
  The unit transport cost is $c^{tr}_u\,d$, so the direct arc never costs more than the detour.
- R has no unit cost or revenue of its own. Repair, remanufacturing and the other processing
  costs do not depend on the route.
- The direct arcs and K have no capacity. Moving flow off R only loosens (12).

So any solution that sends flow through R can be rerouted to deliver the same quantities to
every customer in every scenario. Revenue $R_s$ is unchanged, every $Z_s$ falls or stays the
same, and R can be closed, which lowers $F$ by $f_r > 0$.

**Consequence.** $F$ enters every objective with a negative coefficient: −1 in M0, M2 and M3,
and −(1+λ) in M1. So under any criterion that does not increase when some $Z_s$ falls, closing
R strictly improves the objective, and **no redistributor is open at an optimum**. This covers:

- M0 and M1 at every λ;
- M2 and M3 for λ ≤ 1 (formulation D.3 item 4).

Near-optimal solutions could open R only if $f_r$ were below the absolute MIP gap.

**Status.** Accepted by the user as a structural property of the reconstructed model. The
redistributor variables and constraints are kept unchanged. The anchor's redistributors can
only be useful with features the reconstruction does not have, such as capacitated direct arcs,
non-Euclidean costs or processing at R. Results about R in the anchor paper therefore do not
carry over.

**Where it can fail.** For M2 and M3 at λ > 1 the criterion is no longer monotone in $Z$. In
principle the optimiser could open R as a cost-padding device: routing through R to add cost in
low-cost scenarios. This happens only if the gain in the penalty exceeds $f_r$ plus the extra
transport, and no cheaper padding route exists.

**Observed.** In 207 validation solves (all four models, λ up to 10, three α values, three
uncertainty levels) $y_R = 0$ and the flow via R is zero everywhere. The checks "R closed under
monotone criteria" (88 solves) all passed. Padding at λ > 1 used cheaper channels instead (L2).
The pilot must still record $y_R$ and the flow via R on the main instances.

## L2. Padding and wasteful activity in M2 and M3

The validation script measures two quantities for each solution:

1. **Avoidable operating cost (revenue held).** Keep A and M as in the solution, close R, and
   re-solve the second stage per scenario. Each scenario keeps at least its revenue $R_s$ while
   minimising $Z_s$. A positive gap means the solution pays more for the same revenue: pure
   padding.
2. **Avoidable profit loss (sales held).** Same, but only sales revenue is held, and
   $R_s - Z_s$ is maximised. A positive gap also captures loss-making activity whose only "gain"
   is recycling revenue, i.e. units collected only to be held as excess.

M0 has zero on both measures, as it must (checked). M1 has zero on both at every λ tested.

**Fixture** (baseline, λ ≤ 3 because the D.3 item 7 bound is 4.636 there):

| Model, λ | E[avoidable cost] | E[avoidable profit loss] | Mechanism |
|---|---|---|---|
| M3, λ = 1 (α 0.80–0.95) | 6.0 | 20.3–76.8 | ties under the weakly monotone criterion; over-collection, excess 0.4–2.2 |
| M2, λ = 2, 3 | 30.0 | 42.9 | low-return scenarios 7–9 collected through the dearer site A2 (+4 per unit), plus excess 0.4 |
| M3, λ = 2, 3 | 30.0 | 100.8 | same, plus over-collection that levels $Z_s$ at 1,992 in the high/mid return scenarios |

**Small instance** (one site per echelon, so routing cannot pad; full λ grid):

- M2 at λ ≥ 1 (low and baseline levels) and λ ≥ 2 (high): over-collection with expected excess
  6–22 units. E[avoidable profit loss] 40k–141k, i.e. ≤ 0.3 % of E[Π].
- M3 at λ ≥ 1: expected excess mostly 157–180 units (29.8 for low, α = 0.80, λ = 1). E[avoidable
  profit loss] mostly 1.06M–1.26M, about 2 % of E[Π] (0.19M in that low-level case; λ = 10 at the
  high level is a different effect, see below). E[Z] rises (e.g. 13.89M → 15.45M at the high level) while CVaR_0.90(Z) is unchanged.
- No avoidable cost with revenue held (all values below numerical tolerance).

**Why over-collection appears even at λ = 1.** The risk penalties are computed on operating
cost $Z$, not on profit. A collected unit earns recycling revenue and adds cost. If its net
contribution is only slightly negative, adding it to a below-average-cost scenario lowers the
dispersion of $Z$ (MASD, or CVaR − E) by more than it costs. Monotonicity in $Z$ alone does not
exclude this, because revenue moves with cost. For M2 the effect already appears at λ = 1,
where the criterion is still monotone in $Z$ for fixed revenue. This follows from the approved
choice of operating-cost risk (Q9; profit-loss risk is reported as a secondary metric). It is
not a bug.

**M3, λ = 10, high uncertainty.** Sales fall from 1,262 to 1,220 units. CVaR_0.90(Z) falls
from 17.85M to 15.77M and E[Π] from 55.7M to 49.5M. This is a real risk–return trade-off
(lower tail cost at the price of shortage). It is flagged by measure 2 only because that
measure holds sales fixed.

## L3. Mean–CVaR shuts the network down at moderate λ

M1 penalises total cost $F + \mathrm{CVaR}_\alpha(Z)$. Fixed cost therefore carries weight
(1+λ) (formulation (30)), and opening nothing becomes optimal once λ is large enough:

- Small instance, α = 0.90: the network is open at λ = 0.5 (E[Π] = 55.7M at the high level) and
  closed from λ = 1 on (E[Π] = −1.76M, shortage cost only). Rough break-even: λ ≈ 0.5.
- Fixture: closed from λ = 2 on (E[Π] = −1,260).

This is a property of the formulation, not a bug. If it also happens on the main instances, most
of the M1 grid collapses to the shutdown design and the M1–M2 comparison becomes uninformative
for large λ. The pilot should report the λ at which each model's design changes.

## L4. Scope of the validation instances

- The fixture is used only for λ ≤ 3, below its D.3 item 7 bound (4.636); the full grid runs on
  the small instance (bound 85.6).
- The small instance has one site per echelon, so its design choices are trivial, and the M2 and
  M3 solutions do not change between λ = 1 or 2 and λ = 10. It tests correctness, not the
  richness of the risk trade-offs.
- None of the findings above was obtained on the main instances.
