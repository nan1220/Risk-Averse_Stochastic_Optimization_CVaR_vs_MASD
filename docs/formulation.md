# Mathematical formulation: mean–MASD vs. mean–CVaR in reverse logistics network design

> **Status: v1.0 — APPROVED (18 Dec 2026).**
> This file is the single source of truth for the code. The code implements it exactly and cites its equation numbers. Changes require explicit approval and a change-log entry (Section 9).

**Origin labels** used throughout:

| Label | Meaning | Source |
|---|---|---|
| **[A]** | Anchor-paper assumption, retained as in the paper | Soleimani & Govindan (2014) |
| **[L]** | Lecturer-approved decision | `references/consultation_notes.md`, "Feedback on the simulation plan" |
| **[O]** | Our reconstruction assumption, decided and approved (roadmap, "Subsequent implementation decisions" in the consultation notes, decisions Q1–Q10, or the final review of v0.2) | `references/Final_simulation_plan.md`, this file |

Source priority (CLAUDE.local.md): consultation notes > this file > simulation roadmap > anchor paper > slides.

Anchor paper: Soleimani, H. & Govindan, K. (2014). Reverse logistics network design and planning utilizing conditional value at risk. *EJOR* 237(2), 487–497. Equation numbers (3.x) and (4.x) refer to that paper; equation numbers (1)–(36) are ours.

---

## Contents

1. Problem description
2. Part A — The anchor model as published
3. Part B — Issues found in the anchor model
4. Part C — Reconstructed network model (shared by all four models)
5. Part D — The four objectives, their linearisations and the evaluation metrics
6. Part E — Reconstruction decisions (anchor vs. lecturer vs. ours)
7. Part F — Decisions on Q1–Q10 and remaining issues
8. Appendix — notation map and model size
9. Change log

---

## 1 Problem description

A reverse supply chain buys used products from **first customers** (C) and routes them through **collection and disassembly centres** (A). At A, every collected unit falls into one of four quality classes with fixed shares **[A]**:

| Quality class | Share | Destination | Fig. 2 flow |
|---|---|---|---|
| Recyclable | 20 % | sold to **recycling centres** (L, third party) | 2 |
| Remanufacturable | 50 % | **manufacturers** (M), then to redistributors (R) or second customers (K) | 4, then 7 / 9 |
| Repairable | 20 % | repaired at A, then to R or directly to K | 5 / 6 |
| Waste | 10 % | **disposal centres** (P, third party, paid service) | 3 |

Redistributors (R) forward repaired and remanufactured products to **second customers** (K) (flow 8). Flow 1 is C → A.

**Stages.**
- Stage 1 (here-and-now): open candidate sites of type A, M and R; binary **[L]**.
- Uncertainty is revealed: one of 9 scenarios = (return level) × (second-market price level) **[A]**.
- Stage 2 (wait-and-see): flows, sales, shortages and excess deliveries in the realised scenario; continuous, ≥ 0 **[L]**.

Single planning period, no inventory carried between periods **[A]**.

---

## 2 Part A — The anchor model as published (Section 4 of the paper)

This part transcribes the paper as written, in the paper's own notation, including its errors. Problems are listed in Part B. Everything in Part A is **[A]**.

### A.1 Sets and indices

| Symbol | Meaning |
|---|---|
| $S$, $s$ | scenarios |
| $U$, $u$ | products |
| $C$, $c$ | first customers |
| $L$, $l$ | recycling centres |
| $P$, $p$ | disposal centres |
| $K$, $k$ | second customers |
| $A$, $a$ | potential collection/disassembly centres |
| $M$, $f$ | potential manufacturers (constraints use $m \in M$; sums use $f \in F$) |
| $R$, $r$ | potential redistributors |
| $i$ / $j$ | any origin / destination node |

### A.2 Parameters

| Symbol | Meaning |
|---|---|
| $\alpha$ | parameter of CVaR / VaR |
| $\lambda$ | weight of the risk term |
| $Prob_s$ | scenario probability |
| $Dem_{kus}$ | demand of second customer $k$ for product $u$ in scenario $s$ |
| $Pur_{cus}$ | purchase price of a returned unit at first customer $c$ |
| $Pri_{kus}$ | selling price at second customer $k$ |
| $Pri_{lus}$ | selling price at recycling centre $l$ |
| $Fix_j$ | fixed cost of facility $j \in \{A,M,R\}$ |
| $Dis_{ij}$ | distance on the arcs $(C,A),(A,L),(A,M),(A,P),(A,R),(M,K),(M,R),(R,K),(A,K)$ |
| $Cap_{iu}$ | capacity of facility $i \in \{A,L,P,M,R\}$ for product $u$ |
| $Cos_{fu}$ | remanufacturing cost per unit at manufacturer $f$ |
| $Cos_{au}$ | collection and disassembly cost per unit at $a$ |
| $Cos_{a'u}$ | repair cost per unit at $a$ |
| $Cos_{pu}$ | disposal cost per unit at $p$ |
| $Cos_{ku}$ | shortage cost per unit at $k$ |
| $Cos_{ru}$ | holding and distribution cost per unit "at the store of distributor $d$" |
| $Cos_u$ | transport cost per unit per km |
| $B_{iu}$ | transport batch size of product $u$ at location $i$ |
| $Rec, Rem, Rep, Red$ | recycling, remanufacturing, repair, disposal ratios (0.2, 0.5, 0.2, 0.1 in Section 5) |
| $M$ | a sufficiently large number (not used anywhere) |
| $L'_A, L'_M, L'_R$ | maximum number of open A, M, R sites |

### A.3 Decision variables

- First stage: $L_j \in \{0,1\}$, $j \in A \cup M \cup R$.
- Second stage: $Q_{ijus} \ge 0$, number of batches of product $u$ on arc $(i,j)$ in scenario $s$; units shipped are $Q_{ijus} B_{iu}$.

### A.4 Objective (4.1)–(4.14)

$$\max\ \text{Total expected sales} - \text{Total costs}$$

- Sales to second customers (4.1): $\sum_{s} Prob_s \sum_{k,u}\big(\sum_r Q_{rkus}B_{ru} + \sum_f Q_{fkus}B_{fu} + \sum_a Q_{akus}B_{au}\big) Pri_{kus}$
- Sales to recycling centres (4.2): $\sum_{a,l,u,s} Q_{alus}B_{au}\,Pri_{aus}\,Prob_s$
- Total costs (4.3): $(1+\lambda)\,\text{Fixed costs} + \text{Total expected costs} + \lambda\,\text{Total CVaR costs}$
- Fixed costs (4.4): $\sum_{j\in\{A,M,R\}} Fix_j L_j$
- Total expected costs (4.5) = remanufacturing (4.7) + shortage (4.8) + purchasing (4.9) + collection/disassembly (4.10) + repair (4.11) + disposal (4.12) + transport (4.13) + inventory holding (4.14), where
  - (4.7) $\sum_{a,f,u,s} Q_{afus}B_{au}Cos_{fu}Prob_s$
  - (4.8) $\sum_{k,u,s} Cos_{ku}\max\{0,\ Dem_{kus} - (\sum_{a,k,u,s}Q_{akus}B_{au} + \sum_{r,k,u,s}Q_{rkus}B_{ru} + \sum_{f,k,u,s}Q_{fkus}B_{fu})\}$
  - (4.9) $\sum_{c,a,u,s} Q_{caus}B_{cu}Pur_{cus}Prob_s$
  - (4.10) $\sum_{c,a,u,s} Q_{caus}B_{au}Cos_{au}Prob_s$
  - (4.11) $\sum_{c,a,u,s} Rep\cdot Q_{caus}B_{au}Cos_{a'u}Prob_s$
  - (4.12) $\sum_{a,p,u,s} Q_{apus}B_{au}Cos_{pu}Prob_s$
  - (4.13) $\sum_{(i,j)} Q_{ijus}Dis_{ij}B_{iu}$
  - (4.14) $\sum_{k,u,s} Cos_{ru}\max\{0,\ (\sum_{a,k,u,s}Q_{akus}B_{au} + \sum_{r,k,u,s}Q_{rkus}B_{ru} + \sum_{f,k,u,s}Q_{fkus}B_{fu}) - Dem_{kus}\}$
- Total CVaR cost (p. 492): "$\eta + \frac{1}{1-\alpha}\{$CVaR remanufacturing + CVaR shortage + … + CVaR recycling + CVaR transportation + CVaR inventory holding$\}$", to be computed "based on the general Eq. (3.7)".

General mean–CVaR deterministic equivalent (3.7), as printed:

$$\min\ (1+\lambda)c^\top x + E[Q(x,\xi)] + \sum_s p^s (q^s)^\top y^s + \lambda\Big(\eta + \tfrac{1}{1-\alpha}\sum_s p^s v^s\Big)$$
$$\text{s.t. } W^s y^s = h^s - T^s x,\quad y^s \ge 0,\quad v^s \ge (q^s)^\top y^s - \eta,\quad v^s\ge 0,\quad \eta\in\mathbb R,\quad 0\le\lambda\le 1.$$

### A.5 Constraints (4.15)–(4.21)

- (4.15) Balance at A: $\sum_c Q_{caus}B_{cu} = \sum_l Q_{alus}B_{au} + \sum_m Q_{amus}B_{au} + \sum_r Q_{arus}B_{au} + \sum_p Q_{apus}B_{au} + \sum_k Q_{akus}B_{au}$  $\forall s,u,a$
- (4.16) Balance at M: $\sum_a Q_{amus}B_{au} = \sum_r Q_{mrus}B_{mu} + \sum_k Q_{mkus}B_{mu}$  $\forall s,u,m$
- (4.17) Balance at R: $\sum_a Q_{arus}B_{au} + \sum_m Q_{mrus}B_{mu} = \sum_k Q_{rkus}B_{ru}$  $\forall s,u,r$
- (4.18) Capacity: $\sum_{i\in\{C,A,M\}} Q_{ijus}B_{iu} \le Cap_{ju}\,L_j$  $\forall j\in\{A,L,P,R,M\},\,u$ (no "$\forall s$" printed)
- (4.19)–(4.21) Site limits: $\sum_{j\in A}L_j\le L'_A$, $\sum_{j\in M}L_j\le L'_M$, $\sum_{j\in R}L_j\le L'_R$

### A.6 Computational study (Section 5, Tables 1–2)

- 5 units in each of M, A, R, P, L, K ($|C|$ and $|U|$ not stated).
- Rates: recycling 0.2, remanufacturing 0.5, repair 0.2, disposal 0.1.
- Table 1 (uniform ranges): returns 0–6000; second-product price 100,000–160,000; purchase cost 5 % of price; manufacturer capacity 15,000–45,000; other capacities 6,000–14,000; recycling capacity 9,000–21,000; recycling price 10 % of price; manufacturing cost 100–1,000; other costs 10–100; shortage cost 1,000–5,000; fixed cost M 70–150 million, A 0.1–1 million, R 0.1–1 million; batch size 5.
- Table 2: 3 return levels × 3 price levels, joint probability = product of marginals.
- $\alpha\in\{0.05,0.1,0.2\}$, $\lambda\in\{0.1,0.4,0.7,1,2,3,5,10\}$ plus $\lambda=0$; CPLEX 12.2.

---

## 3 Part B — Issues found in the anchor model

Each issue: what the paper says, why it is a problem, and how the reconstruction handles it. "Resolution" refers to the decision IDs in Part E.

### B.1 Inconsistencies and typos (clear fixes)

| # | Location | Problem | Resolution |
|---|---|---|---|
| I1 | Eq. (3.7) | $E[Q(x,\xi)]$ and $\sum_s p^s (q^s)^\top y^s$ both appear: expected recourse cost counted twice. | Noyan (2012) form, recourse cost once. |
| I2 | Eq. (3.7) vs. Sec. 5 | States $0\le\lambda\le1$, but runs use $\lambda$ up to 10. | No upper bound on $\lambda$ for mean–CVaR (D16). |
| I3 | $\alpha$, Eq. (3.6)–(3.7) vs. Sec. 5 | Formula $\frac{1}{1-\alpha}$ treats $\alpha$ as a confidence level, but $\alpha\in\{0.05,0.1,0.2\}$ and the text says *larger $\alpha$ is less risk-averse* ("permission to ignore more scenarios"); Tables 3–4 agree with the text (objective rises with $\alpha$). Results are consistent only with $\alpha$ as **tail probability**, i.e. a $\frac{1}{\alpha}$ formula. | D1: $\alpha$ = confidence level; ours $\{0.80,0.90,0.95\}$ ↔ anchor $\{0.20,0.10,0.05\}$. |
| I4 | "Total CVaR cost", p. 492 | Written as $\eta + \frac{1}{1-\alpha}\{\text{sum of CVaRs of cost components}\}$. CVaR is not additive, the excess $(Z_s-\eta)^+$ is missing, and "recycling cost" is in fact a revenue. | CVaR of the total scenario operating cost $Z_s$, linearised as in (3.7) (D11, D15). |
| I5 | Eq. (4.2) | Recycling price written $Pri_{aus}$ (index of collection centre). | Read as $Pri_{lus}$. |
| I6 | Eqs. (4.8), (4.14) | Inner sums run again over $k,u,s$ although $k,u,s$ are fixed by the outer sum; $Prob_s$ is missing, so these are not expectations. | Per-$(k,u,s)$ shortage and excess, weighted by $p_s$ (D7). |
| I7 | Eq. (4.13) | No sum over $u,s$, no $Prob_s$, and the unit transport cost $Cos_u$ (defined in the parameter list) is missing. | Transport cost $=\sum c^{tr}_u\,Dis_{ij}\,x_{ijus}$ inside $Z_s$ (D9). |
| I8 | Eq. (4.14) | Holding cost $Cos_{ru}$ is indexed by redistributor $r$ (and described "at distributor $d$"), but the excess is measured at customer $k$ and there is no sum over $r$: the index is undefined. | Holding cost indexed by $(k,u)$ (D7). |
| I9 | Notation | Manufacturers: set $M$, index $f$, sums over undefined $F$, constraints use $m$; $M$ is also the big-M constant; $L$ is both the set of recycling centres and the opening variable; $Cos$ is reused for 7 different costs. | Renamed (Appendix, notation map). Big-M dropped (unused). |
| I10 | Eq. (4.18) | Capacity applies to $j\in\{A,L,P,R,M\}$ with $Cap_{ju}L_j$, but $L$ and $P$ have no opening variable (third-party). No "$\forall s$". | Capacities of L, P are unconditional; all capacities hold in every scenario (D10). |
| I11 | Eq. (4.15) | Balance at A uses $B_{cu}$ for inflow and $B_{au}$ for outflow; harmless only if batch sizes are equal (Table 1: 5 everywhere). | Flows in units, no batches (D4). |
| I12 | Table 2 | Marginal return probabilities printed as High 0.15 / Mid 0.60 / Low 0.25, but the joint probabilities (0.05, 0.15, 0.05, …, 0.03, 0.09, 0.03) imply High **0.25** / Low **0.15**. | Use the joint probabilities, i.e. 0.25/0.60/0.15 — the roadmap's baseline. |
| I13 | Sec. 5 | "3000 binary variables", but the model has only $|A|+|M|+|R| = 15$ binaries. | Cannot be reconciled; not needed. Noted only. |

### B.2 Missing information (no value or constraint in the paper)

| # | What is missing | Why it matters | Resolution |
|---|---|---|---|
| M1 | **Return availability.** Returns are a stochastic parameter (abstract, Table 1 row 1, Table 2 "Demand" column), but no parameter or constraint limits $Q_{caus}$. | Without it collection is bounded only by A-capacity, and the return scenarios have no effect. | New parameter $Ret_{cus}$ and constraint (1) (D5). |
| M2 | **Quality splits are not in any constraint.** $Rec, Rem, Rep, Red$ are defined, but only $Rep$ appears (in cost (4.11)). | Without them A can send everything to the most profitable outlet; the network structure loses meaning. | Split equalities (2)–(5) (D6, Q5). |
| M3 | **Second-customer demand values.** $Dem_{kus}$ appears in (4.8), (4.14) but Table 1 gives no range; Table 2's "Demand" column is in fact the *return* quantity (same 0–6000 range as Table 1 row 1). | Demand determines shortage, excess and the cap on sales. | Deterministic $Dem_{ku}\sim U[1400,2800]$ (D17, Q1). |
| M4 | **Distances and unit transport cost.** No locations, distances or $Cos_u$ values. | Transport is the only cost that differs by route. | Coordinates in a 100 × 100 km square, Euclidean distances, $c^{tr}_u\sim U[1,10]$ per unit-km (D18, Q2). |
| M5 | **Which costs are "Other costs 10–100".** Table 1 gives one range for disassembly, repair, disposal, holding (and possibly transport). | Needed for data generation. | D12 (transport excluded, see M4). |
| M6 | **$|U|$ and $|C|$.** Not stated ("five units in each entity" lists M, A, R, P, L, K only). | Model size and data. | $|U|=1$, $|C|=5$ (D19, Q3). |
| M7 | **Site limits $L'_A, L'_M, L'_R$.** No values. | May or may not bind. | $N_A=N_M=N_R=5$, i.e. redundant (D20, Q4). |
| M8 | **Price links.** Purchase price "5 % of price" and recycling price "10 % of price": price of which customer? $Pur$ is indexed by $c$, $Pri$ by $k$. | Needed for data generation. | Reference price $\bar P_{us}$ = mean of $Pri_{kus}$ over $k$ (D13). |

### B.3 Modelling flaws in a literal reading

| # | Problem | Consequence | Resolution |
|---|---|---|---|
| F1 | **Sales are not capped by demand.** (4.1) pays the price for *every* unit delivered to $K$, while (4.14) charges only a holding cost (10–100) on units beyond demand. | With price ≈ 130,000 ≫ holding cost, delivering far beyond demand is profitable; demand becomes irrelevant to revenue. | Explicit sales variable $w_{kus}\le Dem_{ku}$; revenue only on sales; shortage and excess by equalities (D7, Q6). |
| F2 | **Shortage/holding as $\max\{0,\cdot\}$.** Non-linear; the usual linearisation $sh \ge Dem - \text{delivered}$, $sh\ge0$ is exact only if a larger $sh$ is never rewarded. | For MASD and centered CVaR with $\lambda>1$, the objective can *reward* higher cost in low-cost scenarios, so an inequality-defined shortage could be inflated without any physical change. | Shortage and excess defined by **equalities** (8)–(9) tied to real flows; exactness proven in D.3 item 7. |
| F3 | **Reported magnitudes are not reproducible.** Tables 3–4 report total expected costs ≈ 2,077 vs. total sales ≈ 147,380 (1.4 %). Under Table 1, each purchased return costs 5 % of the price $P$ and yields at most $0.7P$ (repaired or remanufactured and sold) $+\ 0.2\times0.1P$ (recycled) $=0.72P$ of revenue, so purchase cost alone is ≥ 0.05/0.72 ≈ 7 % of sales. | The anchor's numbers cannot be matched with our reading of its data. | No action: exact reproduction is not required **[L]**; the anchor comparison is a plausibility check. |
| F4 | **Risk is measured on operating cost, while revenue is also random.** $Z_s$ combines components that respond to the scenario in opposite directions: purchase, processing and transport costs rise with the collected volume and (for purchases) with the price level, whereas shortage cost rises when returns are low. Which scenarios form the cost tail, and whether they are high- or low-profit scenarios, therefore depends on the data and on the decisions; it is **not** known in advance. | A penalty on the cost tail can also penalise revenue-generating activity, so cost risk and profit risk may rank solutions differently. The correlation between $Z_s$ and $R_s$ alone does not decide whether the rankings agree: a correlation describes one solution, whereas a ranking compares several, and agreement depends on how the whole joint distributions of $(Z_s,R_s)$ differ between the compared solutions (which scenarios fall in each tail, how large the revenue differences are, and the probabilities $p_s$). Example: two solutions with identical cost distributions tie on every cost-risk measure, yet can differ in profit risk because their revenues differ, whatever the correlations. | Cost-based risk retained **[A]**. Profit-loss risk reported as a secondary metric (D.5, Q9) so the relationship is measured, not assumed. |

---

## 4 Part C — Reconstructed network model (shared by all four models)

### C.1 Sets and indices

| Symbol | Meaning | Size |
|---|---|---|
| $C$, $c$ | first customers (sources of returns) | 5 **[O]** (Q3) |
| $A$, $a$ | candidate collection/disassembly centres | 5 **[A]** |
| $M$, $m$ | candidate manufacturers (remanufacturing) | 5 **[A]** |
| $R$, $r$ | candidate redistributors | 5 **[A]** |
| $L$, $l$ | recycling centres (third party, always available) | 5 **[A]** |
| $P$, $p$ | disposal centres (third party, always available) | 5 **[A]** |
| $K$, $k$ | second customers | 5 **[A]** |
| $U$, $u$ | products | 1 **[O]** (Q3); the index is kept so that the formulation stays general |
| $J = A\cup M\cup R$, $j$ | sites with an opening decision | 15 |
| $G=\{hi,mid,lo\}$, $g$ | return levels | 3 **[A]** |
| $H=\{hi,mid,lo\}$, $h$ | price levels | 3 **[A]** |
| $S$, $s$ | scenarios, $s \leftrightarrow (g(s),h(s)) \in G\times H$ | 9 **[A]** |
| $N$ | all nodes, $N = C\cup A\cup M\cup R\cup L\cup P\cup K$ (35 nodes) | |
| $E$ | arcs: $C{\times}A,\ A{\times}L,\ A{\times}P,\ A{\times}M,\ A{\times}R,\ A{\times}K,\ M{\times}R,\ M{\times}K,\ R{\times}K$ (Fig. 2 flows 1, 2, 3, 4, 5, 6, 7, 9, 8) | 9 arc types, 225 arcs **[A]** |

Scenario order (as anchor Table 2): $s=1,\dots,9$ = (hi,hi), (hi,mid), (hi,lo), (mid,hi), (mid,mid), (mid,lo), (lo,hi), (lo,mid), (lo,lo) for (return, price).

### C.2 Parameters

**Uncertainty and scenarios**

| Symbol | Meaning | Value / generation | Origin |
|---|---|---|---|
| $\pi^{ret}_g$, $\pi^{pri}_h$ | marginal probabilities of return and price levels | Table in D.1, per uncertainty level | **[O]** roadmap; baseline = anchor Table 2 (I12) |
| $p_s = \pi^{ret}_{g(s)}\,\pi^{pri}_{h(s)}$ | joint scenario probability (independence of returns and prices) | (25) | **[A]** |
| $Ret^{mid}_{cu}$ | middle return value of first customer $c$, product $u$ | $\sim U[2001,\,4000]$ (anchor's mid band) | **[O]** (Q8) |
| $Ret^{hi}_{cu},\ Ret^{lo}_{cu}$ | high and low return values | $Ret^{mid}_{cu} \pm 2000$, which lie in $[4001,6000]$ and $[1,2000]$, i.e. inside the anchor's hi and lo bands | **[O]** (Q8) |
| $Ret_{cus}$ | returns offered in scenario $s$ | $Ret^{g(s)}_{cu}$ | **[O]** (D5) |
| $Pri^{mid}_{ku}$ | middle selling price at second customer $k$ | $\sim U[120001,\,140000]$ (anchor's mid band) | **[O]** (Q8) |
| $Pri^{hi}_{ku},\ Pri^{lo}_{ku}$ | high and low prices | $Pri^{mid}_{ku} \pm 20000$, which lie in $[140001,160000]$ and $[100001,120000]$, inside the anchor's bands | **[O]** (Q8) |
| $Pri_{kus}$ | selling price in scenario $s$ | $Pri^{h(s)}_{ku}$ | **[A]** (stochastic price) |
| $\bar P_{us}=\frac{1}{|K|}\sum_k Pri_{kus}$ | reference second-market price | | **[O]** (D13) |
| $Pur_{us}=\theta^{pur}\bar P_{us}$ | purchase price per returned unit, $\theta^{pur}=0.05$ | Table 1 row 3 | **[A]** rate, **[O]** link |
| $Pri^{L}_{us}=\theta^{rec}\bar P_{us}$ | price paid by recycling centres, $\theta^{rec}=0.10$ | Table 1 row 7 | **[A]** rate, **[O]** link |

Scenario values are drawn once per instance (fixed seed) and stay fixed across uncertainty levels; only $\pi$ changes **[O]**. All draws are continuous uniform.

*Consequence of the symmetric construction (Q8).* For every draw and every uncertainty level,
$E[Ret_{cu}] = Ret^{mid}_{cu} + 2000\,(\pi^{ret}_{hi}-\pi^{ret}_{lo}) = Ret^{mid}_{cu} + 200$ (since $\pi^{ret}_{hi}-\pi^{ret}_{lo}=0.10$ at all three levels) and $E[Pri_{ku}] = Pri^{mid}_{ku}$ (since $\pi^{pri}_{hi}=\pi^{pri}_{lo}$). The same holds for $\bar P_{us}$, $Pur_{us}$ and $Pri^L_{us}$, which are linear in the prices. The uncertainty levels therefore change only the spread of the parameters (standard deviation of returns: 1,077 / 1,249 / 1,536; of prices: 10,954 / 12,649 / 15,492 for low / baseline / high), not their means. Expected *outcomes* (profit, cost) can still differ between levels, because the recourse problem is not linear in the parameters.

**Network and costs (deterministic)**

| Symbol | Meaning | Anchor | Value / generation | Origin |
|---|---|---|---|---|
| $Dem_{ku}$ | demand of second customer $k$ for product $u$ | $Dem_{kus}$ | $\sim U[1400,\,2800]$, deterministic | **[O]** (Q1) |
| $(\xi_n,\zeta_n)$ | coordinates of node $n\in N$ (km) | — | $\sim U[0,100]^2$, independent per node | **[O]** (Q2) |
| $Dis_{ij}$ | distance on arc $(i,j)\in E$ | $Dis_{ij}$ | $\sqrt{(\xi_i-\xi_j)^2+(\zeta_i-\zeta_j)^2}$ | **[O]** (Q2) |
| $c^{tr}_u$ | transport cost per unit per km | $Cos_u$ | $\sim U[1,\,10]$ | **[O]** (Q2) |
| $Fix_j$ | fixed opening cost, $j\in J$ | $Fix_j$ | M: 70–150 M; A: 0.1–1 M; R: 0.1–1 M (Table 1) | **[A]**, retained (Q10) |
| $Cap_{ju}$ | capacity (inflow, units) of site $j\in A\cup M\cup R\cup L\cup P$ | $Cap_{ju}$ | M: 15,000–45,000; L: 9,000–21,000; A, R, P: 6,000–14,000 (Table 1) | **[A]** |
| $c^{dis}_{au}$ | collection and disassembly cost per unit | $Cos_{au}$ | 10–100 ("other costs") | **[A]** range, **[O]** mapping (D12) |
| $c^{rep}_{au}$ | repair cost per repaired unit | $Cos_{a'u}$ | 10–100 | **[A]** range, **[O]** mapping (D12) |
| $c^{rem}_{mu}$ | remanufacturing cost per unit | $Cos_{fu}$ | 100–1,000 ("manufacturing cost") | **[A]** |
| $c^{dsp}_{pu}$ | disposal fee per unit | $Cos_{pu}$ | 10–100 | **[A]** range, **[O]** mapping (D12) |
| $c^{sh}_{ku}$ | shortage cost per unit of unmet demand | $Cos_{ku}$ | 1,000–5,000 | **[A]** |
| $c^{ex}_{ku}$ | holding cost per unit delivered beyond demand | $Cos_{ru}$ | 10–100, re-indexed (I8) | **[A]** range, **[O]** index |
| $\gamma^{rec},\gamma^{rem},\gamma^{rep},\gamma^{dsp}$ | quality shares, sum to 1 | $Rec, Rem, Rep, Red$ | 0.2, 0.5, 0.2, 0.1 (Sec. 5) | **[A]** |
| $N_A, N_M, N_R$ | maximum number of open sites | $L'_A, L'_M, L'_R$ | 5, 5, 5 (redundant) | **[O]** (Q4) |
| $\alpha$ | CVaR confidence level | $1-\alpha_{\text{anchor}}$ | 0.80, 0.90, 0.95 | **[O]** (consultation notes, implementation decisions) |
| $\lambda$ | risk weight | $\lambda$ | 0, 0.5, 1, 2, 3, 5, 7.5, 10 | range **[L]**, grid **[O]** |

Dropped: batch size $B_{iu}$ (D4), big-M (unused).

### C.3 Decision variables

| Variable | Domain | Meaning | Stage |
|---|---|---|---|
| $y_j$ | $\{0,1\}$, $j\in J$ | 1 if site $j$ is opened (anchor $L_j$) | 1 **[L]** |
| $x_{ijus}$ | $\ge 0$, $(i,j)\in E$ | units of product $u$ shipped on arc $(i,j)$ in scenario $s$ (anchor $Q_{ijus}B_{iu}$) | 2 **[L]** |
| $w_{kus}$ | $\ge 0$ | units sold to second customer $k$ (D7) | 2 |
| $sh_{kus}$ | $\ge 0$ | unmet demand (shortage) | 2 |
| $ex_{kus}$ | $\ge 0$ | units delivered beyond demand (held) | 2 |
| $\eta$ | $\in\mathbb R$ (free: `lb=-GRB.INFINITY`) | CVaR threshold (a VaR at the optimum) | aux, M1 and M3 |
| $\varphi_s$ | $\ge 0$ | cost excess over $\eta$ in scenario $s$ (roadmap's $u_s$, renamed: $u$ is the product index) | aux, M1 and M3 |
| $\delta_s$ | $\ge 0$ | cost excess over the mean in scenario $s$ (roadmap's $v_s$) | aux, M2 |

Shorthand (expressions, not variables):

$$In_{aus} = \sum_{c\in C} x_{caus}\qquad\text{(units collected at } a\text{)}$$
$$Del_{kus} = \sum_{a\in A} x_{akus} + \sum_{m\in M} x_{mkus} + \sum_{r\in R} x_{rkus}\qquad\text{(units delivered to } k\text{)}$$

### C.4 Constraints (all $u\in U$, $s\in S$ unless stated)

**Return availability** (M1, D5)
$$\sum_{a\in A} x_{caus} \le Ret_{cus} \qquad \forall c \tag{1}$$

Collection is optional: returns that are not bought stay with the first customer at no cost.

**Quality split at collection/disassembly centres** (M2, D6)
$$\sum_{l\in L} x_{alus} = \gamma^{rec}\, In_{aus} \qquad \forall a \tag{2}$$
$$\sum_{m\in M} x_{amus} = \gamma^{rem}\, In_{aus} \qquad \forall a \tag{3}$$
$$\sum_{r\in R} x_{arus} + \sum_{k\in K} x_{akus} = \gamma^{rep}\, In_{aus} \qquad \forall a \tag{4}$$
$$\sum_{p\in P} x_{apus} = \gamma^{dsp}\, In_{aus} \qquad \forall a \tag{5}$$

*Relation to the anchor's balance (4.15).* Because $\gamma^{rec}+\gamma^{rem}+\gamma^{rep}+\gamma^{dsp}=1$, summing (2)–(5) gives (4.15), so (4.15) is implied and is not added separately (it becomes a validation check). Conversely, the four equalities are **equivalent** to four upper bounds "class outflow $\le \gamma\,In_{aus}$" *together with* the exact conservation (4.15): the four non-negative slacks of the upper bounds sum to $(1-\sum\gamma)\,In_{aus} = 0$ under (4.15), so each slack is zero. The equality form is used because it states the fixed quality shares directly. What must be avoided is upper bounds *without* (4.15): collected units could then vanish at A, which would be free disposal.

**Flow balance at manufacturers** (4.16)
$$\sum_{a\in A} x_{amus} = \sum_{r\in R} x_{mrus} + \sum_{k\in K} x_{mkus} \qquad \forall m \tag{6}$$

**Flow balance at redistributors** (4.17)
$$\sum_{a\in A} x_{arus} + \sum_{m\in M} x_{mrus} = \sum_{k\in K} x_{rkus} \qquad \forall r \tag{7}$$

**Second customers: sales, excess and shortage** (replaces the $\max\{0,\cdot\}$ terms of (4.8), (4.14); D7, Q6)
$$w_{kus} + ex_{kus} = Del_{kus} \qquad \forall k \tag{8}$$
$$w_{kus} + sh_{kus} = Dem_{ku} \qquad \forall k \tag{9}$$

Every delivered unit is either sold or held as excess; every unit of demand is either served or short. Hence $w_{kus}\le\min\{Del_{kus},Dem_{ku}\}$: sales never exceed demand. At every optimum of M0–M3 at every $\lambda$ of the grid, $w_{kus}=\min\{Del_{kus},Dem_{ku}\}$, so $sh_{kus}=\max\{0,Dem_{ku}-Del_{kus}\}$ and $ex_{kus}=\max\{0,Del_{kus}-Dem_{ku}\}$, exactly as in (4.8) and (4.14). The proof and its condition on the data are in D.3 item 7.

**Capacities** (4.18), every scenario (I10, D10)
$$In_{aus} \le Cap_{au}\, y_a \qquad \forall a \tag{10}$$
$$\sum_{a\in A} x_{amus} \le Cap_{mu}\, y_m \qquad \forall m \tag{11}$$
$$\sum_{a\in A} x_{arus} + \sum_{m\in M} x_{mrus} \le Cap_{ru}\, y_r \qquad \forall r \tag{12}$$
$$\sum_{a\in A} x_{alus} \le Cap_{lu} \qquad \forall l \tag{13}$$
$$\sum_{a\in A} x_{apus} \le Cap_{pu} \qquad \forall p \tag{14}$$

A closed site has zero inflow by (10)–(12), and therefore zero outflow by (2)–(7).

**Site limits** (4.19)–(4.21)
$$\sum_{a\in A} y_a \le N_A,\qquad \sum_{m\in M} y_m \le N_M,\qquad \sum_{r\in R} y_r \le N_R \tag{15}$$

With $N_A=N_M=N_R=5=|A|=|M|=|R|$ (Q4), (15) is redundant: it is implied by $y_j\in\{0,1\}$ and removes no feasible design. It is kept so that the formulation matches the anchor's structure.

**Domains**
$$y_j\in\{0,1\};\quad x_{ijus},\ w_{kus},\ sh_{kus},\ ex_{kus} \ge 0 \tag{16}$$

### C.5 Revenue, cost and profit per scenario

Revenue (4.1), (4.2):
$$R_s = \sum_{k\in K}\sum_{u\in U} Pri_{kus}\, w_{kus} + \sum_{a\in A}\sum_{l\in L}\sum_{u\in U} Pri^{L}_{us}\, x_{alus} \tag{17}$$

Fixed cost (4.4), first stage, scenario-independent:
$$F = \sum_{j\in J} Fix_j\, y_j \tag{18}$$

Operating cost of scenario $s$ (4.5), with the anchor term each line reconstructs:
$$
\begin{aligned}
Z_s =\;& \sum_{c,a,u} Pur_{us}\, x_{caus} && \text{purchase (4.9)}\\
+\;& \sum_{c,a,u} c^{dis}_{au}\, x_{caus} && \text{collection and disassembly (4.10)}\\
+\;& \sum_{a,u} c^{rep}_{au}\,\gamma^{rep}\, In_{aus} && \text{repair (4.11)}\\
+\;& \sum_{a,m,u} c^{rem}_{mu}\, x_{amus} && \text{remanufacturing (4.7)}\\
+\;& \sum_{a,p,u} c^{dsp}_{pu}\, x_{apus} && \text{disposal (4.12)}\\
+\;& \sum_{(i,j)\in E}\sum_u c^{tr}_u\, Dis_{ij}\, x_{ijus} && \text{transport (4.13)}\\
+\;& \sum_{k,u} c^{sh}_{ku}\, sh_{kus} && \text{shortage (4.8)}\\
+\;& \sum_{k,u} c^{ex}_{ku}\, ex_{kus} && \text{holding (4.14)}
\end{aligned}
\tag{19}
$$

Profit of scenario $s$ and expectations:
$$\Pi_s = R_s - F - Z_s \tag{20}$$
$$E[R]=\sum_s p_s R_s,\qquad E[Z]=\sum_s p_s Z_s,\qquad E[\Pi] = E[R] - F - E[Z] \tag{21}$$

$R_s$ and $Z_s$ are linear expressions in the variables; in code they are `LinExpr`s, not variables.

---

## 5 Part D — The four objectives, their linearisations and the evaluation metrics

All four models share (1)–(21) and differ only in the objective and in which auxiliary constraints are added. The four objectives are unchanged from v0.1 **[L]**.

### D.1 Risk measures (definitions on a discrete distribution $\{(X_s,p_s)\}$)

$$\mathrm{CVaR}_\alpha(X) = \min_{\eta\in\mathbb R}\Big\{\eta + \tfrac{1}{1-\alpha}\sum_s p_s\,(X_s-\eta)^+\Big\} \tag{22}$$
(Rockafellar & Uryasev 2000/2002; $\alpha$ = confidence level, tail mass $1-\alpha$; correct also for discrete distributions with atoms.)

$$\mathrm{MASD}(X) = \sum_s p_s\,\Big(X_s - \sum_t p_t X_t\Big)^+ \tag{23}$$
(Mean absolute **upper** semideviation; $X$ is a cost or loss, so outcomes above the mean are bad. Ogryczak & Ruszczyński 1999.)

$$\mathrm{CVaR}_\alpha(X) - E[X] \tag{24}$$
(Centered CVaR = CVaR deviation.)

In the optimisation models, $X=Z$ (operating cost). D.4 relates this to total cost and profit loss.

Scenario probabilities:
$$p_s = \pi^{ret}_{g(s)}\cdot\pi^{pri}_{h(s)} \tag{25}$$

| Uncertainty | $\pi^{ret}$ hi / mid / lo | $\pi^{pri}$ hi / mid / lo | $p_1,\dots,p_9$ |
|---|---|---|---|
| Low | 0.20 / 0.70 / 0.10 | 0.15 / 0.70 / 0.15 | 0.030, 0.140, 0.030, 0.105, 0.490, 0.105, 0.015, 0.070, 0.015 |
| Baseline | 0.25 / 0.60 / 0.15 | 0.20 / 0.60 / 0.20 | 0.050, 0.150, 0.050, 0.120, 0.360, 0.120, 0.030, 0.090, 0.030 |
| High | 0.35 / 0.40 / 0.25 | 0.30 / 0.40 / 0.30 | 0.105, 0.140, 0.105, 0.120, 0.160, 0.120, 0.075, 0.100, 0.075 |

The baseline equals the anchor's Table 2 joint probabilities (I12). With the symmetric scenario values of Q8, the expected returns and prices are identical across the three levels (C.2).

### D.2 Objectives

**(M0) Risk-neutral** — baseline, run only at $\lambda=0$
$$\max\ E[\Pi] = \sum_s p_s (R_s - Z_s) - F \tag{26}$$

**(M1) Mean–CVaR** — reconstructed anchor model
$$\max\ \sum_s p_s (R_s - Z_s) - F - \lambda\Big[F + \eta + \tfrac{1}{1-\alpha}\sum_s p_s\,\varphi_s\Big] \tag{27}$$
$$\text{s.t. } \varphi_s \ge Z_s - \eta,\quad \varphi_s\ge 0\quad \forall s;\qquad \eta\in\mathbb R \tag{27a}$$

This is the anchor's (4.3): $E[R] - \big[(1+\lambda)F + E[Z] + \lambda\,\mathrm{CVaR}_\alpha(Z)\big]$. By D.4, the penalty $F+\mathrm{CVaR}_\alpha(Z)$ equals $\mathrm{CVaR}_\alpha(F+Z)$, the CVaR of **total** cost.

**(M2) Mean–MASD** — own extension
$$\max\ \sum_s p_s (R_s - Z_s) - F - \lambda\sum_s p_s\,\delta_s \tag{28}$$
$$\text{s.t. } \delta_s \ge Z_s - \sum_{t\in S} p_t Z_t,\quad \delta_s \ge 0\quad\forall s \tag{28a}$$

**(M3) Centered CVaR** — like-for-like comparison with MASD **[L]**
$$\max\ \sum_s p_s (R_s - Z_s) - F - \lambda\Big[\eta + \tfrac{1}{1-\alpha}\sum_s p_s\,\varphi_s - \sum_s p_s Z_s\Big] \tag{29}$$
$$\text{s.t. (27a)} \tag{29a}$$

Run grid: M0 at $\lambda=0$; M1 and M3 at the 7 values $\lambda>0$ × 3 values of $\alpha$; M2 at the 7 values $\lambda>0$ → 50 settings × 3 uncertainty levels × 5 instances = 750 runs **[O]** (consultation notes). Main instance: instance 1 **[O]** (Q7).

### D.3 Properties and consistency checks

1. **Translation behaviour.** $F$ is deterministic, so $\mathrm{CVaR}_\alpha(F+Z)=F+\mathrm{CVaR}_\alpha(Z)$, $\mathrm{MASD}(F+Z)=\mathrm{MASD}(Z)$ and $\mathrm{CVaR}_\alpha(F+Z)-E[F+Z]=\mathrm{CVaR}_\alpha(Z)-E[Z]$. M1 contains $F$ in its penalty; M2 and M3 cannot distinguish operating-cost from total-cost risk (D.4).
2. **Mean–CVaR = centered CVaR + extra weight on expected cost.** Rewriting (27):
   $$E[R] - (1+\lambda)\big(F + E[Z]\big) - \lambda\big[\mathrm{CVaR}_\alpha(Z) - E[Z]\big] \tag{30}$$
   Check: $(1+\lambda)(F+E[Z]) + \lambda(\mathrm{CVaR}_\alpha(Z)-E[Z]) = (1+\lambda)F + E[Z] + \lambda\,\mathrm{CVaR}_\alpha(Z)$, which is the cost part of (27). So (27) = (29) $-\ \lambda\,(F+E[Z])$: M1 and M3 have the same deviation term, and M1 additionally weights fixed and expected operating costs by $1+\lambda$ instead of 1. Part of M1's "risk aversion" is a plain cost-versus-revenue reweighting, not a reaction to variability, which is why M3 is the like-for-like partner of M2 and the separate fixed-cost control was dropped **[L]**.
3. **Scale of the two deviation penalties.** For $\alpha\ge 0.5$ (all our values):
   $$\mathrm{MASD}(Z)\ \le\ \mathrm{CVaR}_\alpha(Z)-E[Z]\ \le\ \tfrac{1}{1-\alpha}\,\mathrm{MASD}(Z).$$
   *Upper bound:* set $\eta=E[Z]$ in (22). *Lower bound:* use the dual form $\mathrm{CVaR}_\alpha(Z)=\max\{E[\zeta Z]: 0\le\zeta_s\le\frac{1}{1-\alpha},\ E[\zeta]=1\}$. Let $q=\Pr(Z>E[Z])$; if $q=0$ then $\mathrm{MASD}=0$ and the bound is trivial. Otherwise take $\zeta_s = 1 + t\,(\mathbb 1[Z_s>E Z] - q)$. Then $E[\zeta]=1$, and $\zeta$ is feasible for $t\le t^*=\min\{1/q,\ \alpha/((1-\alpha)(1-q))\}$. It gives $E[(\zeta-1)Z] = t\,E[(\mathbb 1[Z>EZ]-q)(Z-EZ)] = t\,\mathrm{MASD}(Z)$, so $\mathrm{CVaR}_\alpha(Z)-E[Z]\ge t^*\,\mathrm{MASD}(Z)$, and $t^*\ge1$ when $\alpha\ge0.5$. At equal $\lambda$, M3 therefore penalises 1 to $1/(1-\alpha)$ (= 5, 10, 20) times as much as M2, and models are compared on the profit–risk frontier, not at equal $\lambda$ **[O]** (roadmap). (Checked numerically on 20,000 random 9-point distributions.)
4. **$\lambda>1$ is exploratory for M2 and M3.** As a cost criterion, $E[Z]+\lambda\,\mathrm{MASD}(Z)$ is guaranteed to be consistent with second-order stochastic dominance, and hence monotone, for $\lambda\in[0,1]$ (Ogryczak & Ruszczyński 1999); for $\lambda>1$ monotonicity can fail. $E[Z]+\lambda(\mathrm{CVaR}_\alpha(Z)-E[Z]) = (1-\lambda)E[Z]+\lambda\,\mathrm{CVaR}_\alpha(Z)$ is a convex combination of two monotone, coherent criteria for $\lambda\le1$, but puts a **negative** weight on the mean for $\lambda>1$. Then raising cost in a low-cost scenario can improve the objective ("padding"). The mean–CVaR cost criterion $E[Z]+\lambda(F+\mathrm{CVaR}_\alpha(Z))$ is monotone for every $\lambda\ge0$. Padding is checked in the pilot **[O]** (roadmap).
5. **Exactness of the risk linearisations.** For $\lambda>0$ the objective penalises $\varphi_s$ (coefficient $\lambda p_s/(1-\alpha)>0$) and $\delta_s$ (coefficient $\lambda p_s>0$). The variables $\eta,\varphi$ resp. $\delta$ appear nowhere else, so at the optimum $\varphi_s=(Z_s-\eta)^+$, $\eta$ minimises (22), and $\delta_s=(Z_s-E[Z])^+$. This holds for every $\lambda>0$, including $\lambda>1$: the auxiliaries are pushed down even when the objective is not monotone in $Z_s$. At $\lambda=0$ they are arbitrary, which is why only M0 is run at $\lambda=0$ **[O]**. Risk values in the results are recomputed from $Z_s$ in `metrics.py`, not read from $\eta,\varphi,\delta$.
6. **Boundedness and feasibility.** All flows are bounded by the returns (1) together with the split and balance equalities, and $w,sh\le Dem$ and $ex\le Del$ by (8)–(9). Every model is therefore bounded for every $\lambda$, including the non-monotone cases. Zero flows with $w=ex=0$, $sh=Dem$ are feasible for every $y$ (relatively complete recourse).
7. **Exactness of the sales, shortage and excess definitions (8)–(9) for all four objectives.**
   *Claim.* Let $\bar c=\max_{k,u}(c^{sh}_{ku}+c^{ex}_{ku})$ and $\underline P=\min_{k,u,s}Pri_{kus}$. At every optimum of M0 and M1 (any $\lambda\ge0$), and of M2 and M3 for every $\lambda<1+\underline P/\bar c$, we have $w_{kus}=\min\{Del_{kus},Dem_{ku}\}$ for all $k,u,s$.
   *Proof.* Fix all flows $x$ (so $Del$ is fixed) and suppose $w_{kus}<\min\{Del_{kus},Dem_{ku}\}$ for some $(k,u,s)$. Raising $w_{kus}$ by a small $\varepsilon>0$ and lowering $sh_{kus}$ and $ex_{kus}$ by $\varepsilon$ keeps (8)–(9) and all other constraints feasible. It raises $R_s$ by $Pri_{kus}\varepsilon$ and lowers $Z_s$ by $\Delta=(c^{sh}_{ku}+c^{ex}_{ku})\varepsilon$; no other scenario changes. The mean part $E[R]-E[Z]$ rises by $p_s(Pri_{kus}+c^{sh}_{ku}+c^{ex}_{ku})\varepsilon>0$. The penalty changes as follows (evaluated at the optimal auxiliaries, by item 5):
   - M0: no penalty.
   - M1: $\mathrm{CVaR}_\alpha$ is monotone, so lowering $Z_s$ does not raise $F+\mathrm{CVaR}_\alpha(Z)$.
   - M2: lowering $Z_s$ by $\Delta$ lowers $E[Z]$ by $p_s\Delta$; each term $(Z_t-E Z)^+$, $t\ne s$, rises by at most $p_s\Delta$ and the term of $s$ does not rise. So $\mathrm{MASD}$ rises by at most $p_s(1-p_s)\Delta$.
   - M3: $\mathrm{CVaR}_\alpha(Z)$ does not rise and $E[Z]$ falls by $p_s\Delta$, so $\mathrm{CVaR}_\alpha(Z)-E[Z]$ rises by at most $p_s\Delta$.

   For M0 and M1 the objective therefore rises by at least $p_s\varepsilon\,(Pri_{kus}+c^{sh}_{ku}+c^{ex}_{ku})>0$, for every $\lambda\ge0$. For M2 and M3 it rises by at least $p_s\varepsilon\,[\,Pri_{kus}+(c^{sh}_{ku}+c^{ex}_{ku})(1-\lambda)\,]$ (for M2 even with $\lambda(1-p_s)$ in place of $\lambda$), which is positive whenever $\lambda<1+Pri_{kus}/(c^{sh}_{ku}+c^{ex}_{ku})$; it suffices that $\lambda<1+\underline P/\bar c$. (The perturbation bounds above hold for any $\Delta>0$, so $\varepsilon$ need not be small.) So $w$ cannot be below the minimum at an optimum. ∎

   *Check against the data.* $\underline P\ge100{,}001$ (low price band) and $\bar c\le5{,}000+100=5{,}100$, so $1+\underline P/\bar c\ge20.6>10=\max\lambda$. The condition holds for every instance that can be generated from the ranges, every model and every $\lambda$ of the grid. For $\lambda\le1$ it holds for any positive prices. The data generator will assert the condition **[O]**.

   *What this does not exclude.* Padding through physical decisions remains possible for M2 and M3 at $\lambda>1$, e.g. buying and shipping units that end up as excess ($ex>0$), or longer routes. These are genuine (wasteful) decisions, not artefacts of the linearisation, and are what the pilot's padding check looks for.

### D.4 Operating-cost, total-cost and profit-loss risk

Three random quantities must be kept apart:

$$Z_s\ \ \text{(operating cost, (19))},\qquad T_s = F + Z_s\ \ \text{(total cost)} \tag{31}$$
$$\ell_s = -\Pi_s = F + Z_s - R_s\ \ \text{(profit loss)} \tag{32}$$

| Measure | Operating cost $Z$ | Total cost $T=F+Z$ | Profit loss $\ell=-\Pi$ |
|---|---|---|---|
| Random parts | $Z_s$ | $Z_s$ ($F$ is deterministic) | $Z_s$ **and** $R_s$ |
| $\mathrm{CVaR}_\alpha$ | $\mathrm{CVaR}_\alpha(Z)$ | $F+\mathrm{CVaR}_\alpha(Z)$ | $\mathrm{CVaR}_\alpha(Z-R)+F$; not a function of the $Z$-distribution alone |
| $\mathrm{MASD}$ | $\mathrm{MASD}(Z)$ | $=\mathrm{MASD}(Z)$ | $\mathrm{MASD}(Z-R)$ = lower semideviation of profit |
| $\mathrm{CVaR}_\alpha - E$ | $\mathrm{CVaR}_\alpha(Z)-E[Z]$ | $=$ same | $\mathrm{CVaR}_\alpha(\ell)-E[\ell]$ |
| Worst case | $\max_s Z_s$ | $F+\max_s Z_s$ | $-\min_s \Pi_s$ |

- **Which risk each model penalises.** M1 penalises the CVaR of **total** cost, $\mathrm{CVaR}_\alpha(T)=F+\mathrm{CVaR}_\alpha(Z)$ **[A]**. M2 and M3 penalise deviation measures of operating cost, which are identical for total cost. None of the models penalises profit-loss risk; revenue enters only through $E[R]$ **[A]** (D2).
- **Why the distinction matters.** Total-cost and operating-cost risk differ only by the constant $F$ (and only for CVaR and worst case), but $F$ differs between solutions, so total-cost and operating-cost CVaR can rank two designs differently. Profit-loss risk can differ further, because $\ell_s$ also moves with $R_s$. Whether the cost-risk and profit-risk rankings agree is an empirical question about the compared solutions' joint distributions of $(Z_s,R_s)$; the correlation between $Z_s$ and $R_s$ alone does not settle it (F4).
- **Notation in results.** "CVaR" and "MASD" without qualifier refer to operating cost $Z$; total-cost and profit-loss values are labelled explicitly.

### D.5 Evaluation metrics (computed after solving, in `metrics.py`, from the scenario values $R_s$, $Z_s$, $F$)

Primary metrics **[O]** (roadmap; total-cost risk added in v1.0):
$$E[\Pi],\quad E[R],\quad F,\quad E[Z] \tag{33}$$
$$\text{operating-cost risk:}\quad \mathrm{CVaR}_\alpha(Z)\ \text{for}\ \alpha\in\{0.80,0.90,0.95\},\quad \mathrm{MASD}(Z),\quad \max_s Z_s \tag{33a}$$
$$\text{total-cost risk:}\quad \mathrm{CVaR}_\alpha(T)\ \text{for}\ \alpha\in\{0.80,0.90,0.95\},\quad \max_s T_s,\qquad T_s=F+Z_s \tag{33b}$$

$\mathrm{CVaR}_\alpha(T)$ is computed from the $T_s$ directly and checked against the identity $\mathrm{CVaR}_\alpha(T)=F+\mathrm{CVaR}_\alpha(Z)$; $\mathrm{MASD}(T)=\mathrm{MASD}(Z)$ is not reported separately. $\mathrm{CVaR}_\alpha(T)$ is the quantity penalised by M1 (D.4).

Secondary metrics, for evaluation only and never optimised **[O]** (Q9):
$$\mathrm{CVaR}_\alpha(\ell)\ \text{for}\ \alpha\in\{0.80,0.90,0.95\} \tag{34}$$
$$\mathrm{MASD}(\ell)=\sum_s p_s\big(E[\Pi]-\Pi_s\big)^+ \tag{35}$$
$$\Pi_{\min}=\min_s \Pi_s \quad\text{(worst-scenario profit)} \tag{36}$$

All metrics are evaluated for every solution on the same 9 scenarios of its instance and uncertainty level (cross-evaluation), regardless of which model produced it.

---

## 6 Part E — Reconstruction decisions (anchor vs. lecturer vs. ours)

| ID | Decision | Anchor | Ours | One-line reason | Origin |
|---|---|---|---|---|---|
| D1 | $\alpha$ is the confidence level | $\alpha\in\{0.05,0.1,0.2\}$, ambiguous (I3) | $\alpha\in\{0.80,0.90,0.95\}$, $\frac{1}{1-\alpha}$ | Standard Rockafellar–Uryasev convention; matches the anchor's reported behaviour with $\alpha_{\text{anchor}}=1-\alpha$. | **[O]** |
| D2 | Risk on operating cost (M1: total cost) only, not on profit | yes | yes | Fidelity to anchor (4.3); revenue enters only through its expectation. | **[A]** retained |
| D3 | Binary first stage, continuous second-stage flows | binary $L_j$; "batch flows", integrality unstated | $y_j\in\{0,1\}$; $x\ge0$ continuous | LP recourse; integer-flow comparison dropped. | **[L]** |
| D4 | No batch size | $Q_{ijus}B_{iu}$, $B=5$ | unit flows $x_{ijus}$ | With continuous flows and a common $B$, batches are only a rescaling. | **[O]** (follows from D3) |
| D5 | Limited collected returns | missing (M1) | (1), collection optional ($\le$) | Makes the stochastic return quantity enter the model. | **[O]** roadmap |
| D6 | Quality splits | ratios defined, not used (M2) | equalities (2)–(5) | Fixed physical shares; equivalent to upper bounds plus exact conservation (4.15). | **[O]** (roadmap, Q5) |
| D7 | Linear shortage and holding with explicit sales, capped by demand | $\max\{0,\cdot\}$ terms; sales uncapped (F1, F2) | $w$, $sh$, $ex$ with equalities (8)–(9); revenue on $w$ only; holding cost re-indexed to $(k,u)$ | Linear; exact for all models on the grid (D.3 item 7); revenue cannot exceed demand. | **[O]** (roadmap, Q6, final review) |
| D8 | Four objectives on one network | mean–CVaR only | (26)–(29) | Research question; centered CVaR as MASD's comparison; fixed-cost control removed. | **[L]** |
| D9 | Transport cost per unit-distance | (4.13) without $Cos_u$, $u$, $s$, $p_s$ (I7) | $c^{tr}_u Dis_{ij}x_{ijus}$ in $Z_s$ | Restores the parameter the paper defines; makes it a scenario cost. | **[O]** (form: final review; data: Q2) |
| D10 | Capacity per scenario; L and P always available | (4.18) with undefined $L_l, L_p$ (I10) | (10)–(14) | Third-party sites have no opening decision. | **[O]** |
| D11 | CVaR of the total scenario cost, not a sum of component CVaRs | sum of component CVaRs (I4) | CVaR of $Z_s$ (27a) | CVaR is not additive; (3.7) applies it to $(q^s)^\top y^s$. | **[O]** (matches (3.7)) |
| D12 | "Other costs 10–100" cover $c^{dis}, c^{rep}, c^{dsp}, c^{ex}$ | unclear (M5) | drawn from 10–100 | Only remaining Table 1 row that can cover them; transport has its own range (Q2). | **[O]** |
| D13 | Purchase and recycling prices tied to $\bar P_{us}$ | "5 % / 10 % of price" (M8) | $Pur_{us}=0.05\bar P_{us}$, $Pri^L_{us}=0.10\bar P_{us}$ | Index mismatch ($c$ vs. $k$); the mean second-market price is the neutral choice; keeps purchase cost stochastic via the price level. | **[O]** |
| D14 | Symmetric scenario values, fixed across uncertainty levels | independent uniform draws per band (Table 2) | mid value drawn in the mid band; hi/lo = mid ± 2,000 (returns), ± 20,000 (prices) | Keeps the anchor's bands and makes the uncertainty levels exactly mean-preserving, so they change only the spread. | **[O]** (roadmap, Q8) |
| D15 | Recycling is revenue | listed as "CVaR recycling cost" (I4) | in $R_s$ (17), not in $Z_s$ | Recycling centres pay for the products (paper's own assumption, Sec. 4). | **[O]** |
| D16 | No upper bound on $\lambda$; grid up to 10 | $0\le\lambda\le1$ in (3.7) (I2) | $\{0,0.5,1,2,3,5,7.5,10\}$ | Anchor's own runs use up to 10; lecturer asked for $[0,10]$ with larger steps. | range **[L]**, grid **[O]** |
| D17 | Deterministic second-customer demand | $Dem_{kus}$, no values (M3) | $Dem_{ku}\sim U[1400,2800]$ | Scenarios are returns × prices only; range balances expected sellable supply (≈ 0.7 × 5 × 3,200 ≈ 11,200) against expected demand (5 × 2,100 = 10,500). | **[O]** (Q1) |
| D18 | Coordinates and transport cost | none (M4) | $U[0,100]^2$ km, Euclidean, $c^{tr}\sim U[1,10]$ per unit-km | Transport ≈ 100–1,600 per unit over 2–3 arcs: visible, but below the purchase price (≈ 6,500). | **[O]** (Q2) |
| D19 | One product, five first customers | not stated (M6) | $|U|=1$, $|C|=5$ | Products interact only through shared opening decisions; one product keeps every mechanism. | **[O]** (Q3) |
| D20 | Redundant site limits | not stated (M7) | $N_A=N_M=N_R=5$ | No exogenous restriction on the design comparison. | **[O]** (Q4) |
| D21 | Fixed costs and other Table 1 ranges retained | Table 1 | unchanged | Adjust only if the pilot shows a problem. | **[A]** retained (Q10) |
| D22 | Profit-loss risk as secondary metric | — | (34)–(36) | Measures, rather than assumes, how cost risk and profit risk relate (F4). | **[O]** (Q9) |

---

## 7 Part F — Decisions on Q1–Q10 and remaining issues

### F.1 Decisions (18 Dec 2026)

| Q | Decision | Where it enters |
|---|---|---|
| Q1 | Deterministic demand $Dem_{ku}\sim U[1400,2800]$ | C.2, D17 |
| Q2 | Coordinates in a 100 × 100 km square, Euclidean distances, $c^{tr}_u\sim U[1,10]$ per unit-km | C.2, D18 |
| Q3 | One product, five first customers | C.1, D19, Appendix |
| Q4 | Site limits of 5 per facility type, i.e. redundant | C.2, (15), D20 |
| Q5 | Equality quality-split constraints | (2)–(5), D6 |
| Q6 | Sales capped by customer demand | (8)–(9), D7, D.3 item 7 |
| Q7 | Instance 1 is the main instance | D.2 |
| Q8 | Symmetric scenario values: mid drawn in the mid band, ± 2,000 (returns) and ± 20,000 (prices); bands respected; means preserved across levels | C.2, D14 |
| Q9 | $\mathrm{CVaR}_\alpha$ and $\mathrm{MASD}$ of profit loss and worst-scenario profit as secondary metrics only | D.4, D.5, D22 |
| Q10 | Keep the original fixed-cost ranges; inspect the pilot before any adjustment | C.2, D21 |

### F.2 Points to keep in view (no open decisions)

All reconstruction assumptions are approved (v1.0, 18 Dec 2026), including D4, D9, D10, D11, D12, D13, D15 and the $(k,u)$ index of the holding cost in D7. The following points stay relevant for the implementation and the paper:

1. **Data-dependent condition for (8)–(9).** Exactness for M2 and M3 needs $\lambda<1+\underline P/\bar c$ (≥ 20.6 with the chosen ranges). It holds for the whole grid and is asserted by the data generator; it must be re-checked if the price or shortage-cost ranges ever change.
2. **Dependence structure of the scenario draws (Q8).** For a given $(c,u)$ the hi and lo values are exact shifts of the mid value, whereas the anchor's bands suggest independent draws. Intended (mean preservation); to be stated as a reconstruction assumption in the paper.
3. **Fixed-cost calibration (Q10).** Facility decisions might not react to the risk measure if fixed costs are small relative to margins. To be inspected in the pilot; no change before that.
4. **Cost risk vs. profit risk (F4).** Measured through the secondary metrics (34)–(36) and the total-cost metrics (33b); no change to the objectives.
5. **Instance seeds.** Fixed in `config.yaml`; instance 1 is the main instance.

Divergence from the slides (no action needed): the kick-off topic sheet suggested a "capacity-limited emergency recovery option" as the own contribution; the interim presentation, the lecturer's feedback and the roadmap replaced it with the MASD extension.

---

## 8 Appendix

### Notation map (anchor → ours)

| Anchor | Ours | Note |
|---|---|---|
| $L_j$ | $y_j$ | $L$ is also the set of recycling centres |
| $Q_{ijus}B_{iu}$ | $x_{ijus}$ | units, not batches |
| $Prob_s$ | $p_s$ | |
| $Dem_{kus}$ | $Dem_{ku}$ | deterministic (Q1) |
| — | $Ret_{cus}$ | new (M1) |
| $Pur_{cus}$ | $Pur_{us}$ | D13 |
| $Pri_{kus}$ | $Pri_{kus}$ | |
| $Pri_{lus}$ ($Pri_{aus}$ in (4.2)) | $Pri^L_{us}$ | D13, I5 |
| $Cos_{au}, Cos_{a'u}, Cos_{fu}, Cos_{pu}, Cos_{ku}, Cos_{ru}, Cos_u$ | $c^{dis}_{au}, c^{rep}_{au}, c^{rem}_{mu}, c^{dsp}_{pu}, c^{sh}_{ku}, c^{ex}_{ku}, c^{tr}_u$ | I8, I9 |
| $Rec, Rem, Rep, Red$ | $\gamma^{rec},\gamma^{rem},\gamma^{rep},\gamma^{dsp}$ | |
| $L'_A, L'_M, L'_R$ | $N_A, N_M, N_R$ | |
| $f\in F$, $m\in M$ | $m\in M$ | I9 |
| $v^s$ in (3.7) | $\varphi_s$ | roadmap's $u_s$ |
| — | $\delta_s$ | roadmap's $v_s$ |
| $\alpha$ | $1-\alpha$ | D1 |

### Model size (per instance: $|S|=9$, 5 sites per echelon, $|C|=5$, $|U|=1$)

| Item | Count |
|---|---|
| Binary $y_j$ | 15 |
| Flows $x$ (225 arcs × 9 scenarios) | 2,025 |
| $w, sh, ex$ | 135 |
| Risk auxiliaries ($\eta$ and 9 $\varphi_s$, or 9 $\delta_s$) | ≤ 10 |
| Constraints (1)–(15) (+ 9 for (27a) or (28a)) | 633 (+ 9) |

Total ≈ 2,185 variables: above the 2,000-variable limit of the size-limited pip licence, so the academic licence is needed (roadmap Phase 1).

---

## 9 Change log

### v1.0 (18 Dec 2026) — APPROVED

- **Status:** approved; this file is now the single source of truth for the code.
- **Labels:** all [O\*] assumptions approved (D4, D9, D10, D11, D12, D13, D15, holding-cost index in D7) and relabelled [O]; the [O\*] label is retired.
- **Site limits:** described as redundant (implied by $|A|=|M|=|R|=5$ and binary $y$) rather than "never binding": (15), M7, C.2, D20, Q4.
- **Cost risk vs. profit risk:** F4 and D.4 now state that the correlation between $Z_s$ and $R_s$ alone does not determine whether cost-risk and profit-risk rankings agree, with an example; D.4 also notes that total-cost and operating-cost CVaR can rank designs differently because $F$ differs between designs.
- **Post-processing:** (33) split into (33), (33a) operating-cost risk and (33b) total-cost risk ($\mathrm{CVaR}_\alpha(T)$ for the three $\alpha$, $\max_s T_s$), with the identity check $\mathrm{CVaR}_\alpha(T)=F+\mathrm{CVaR}_\alpha(Z)$.
- **F.2:** turned from "remaining issues" into "points to keep in view"; no open decisions.
- **Unchanged:** the four objectives, constraints (1)–(16), parameter ranges, run grid and experimental design.

### v0.2 (18 Dec 2026) — decisions Q1–Q10 and mathematical checks

- **Status:** still a draft, now for final review.
- **Labels:** replaced [ROADMAP]/[PROPOSED]/[OPEN] by [A] anchor / [L] lecturer (consultation notes) / [O] ours, decided / [O\*] ours, proposed and awaiting final review. Classification added to the parameter tables, the variable table and Part E.
- **Q1–Q4, Q7, Q10:** values entered in C.1–C.2, (15) and D.2; new decisions D17–D21.
- **Q5, quality splits:** explanation after (5) corrected. v0.1 wrongly said that upper bounds plus conservation would make the outflow mix a decision; in fact they are equivalent to the equalities when the shares sum to 1. The real risk is upper bounds *without* conservation (free disposal). D6 reason updated.
- **Q6 and constraints (8)–(9):** v0.1 justified exactness informally ("price ≫ shortage + holding cost"). v0.2 adds a proof for all four objectives (D.3 item 7) with the explicit condition $\lambda<1+\underline P/\bar c$, verified for the data ranges (≥ 20.6 > 10).
- **Q8:** scenario values now symmetric around a drawn mid value (C.2, D14). Exact mean preservation across uncertainty levels shown in C.2; D.1 note updated. The v0.1 open question on mean shifts is resolved.
- **Q9:** new D.4 (operating-cost vs. total-cost vs. profit-loss risk, (31)–(32)) and D.5 (evaluation metrics (33)–(36)); new D22.
- **F4 corrected:** v0.1 asserted that the cost tail consists of the most profitable scenarios. v0.2 states that the direction depends on data and decisions (purchase and processing costs rise with volume and price, shortage cost with low returns) and that it is measured through the secondary metrics.
- **Operating- vs. total-cost risk:** made explicit in (27), D.3 item 1, D.4 and D2.
- **Derivations re-checked:** (30) verified term by term and stated as (27) = (29) − λ(F+E[Z]). The bound in D.3 item 3 is now written out with its dual-weight argument and the $q=0$ case, and checked numerically. D.3 item 4 now says "guaranteed for $\lambda\in[0,1]$; can fail for $\lambda>1$" instead of "only for". Item 6 states the bounds on $sh$ and $ex$ via (8)–(9).
- **Appendix:** the size table is reduced to $|U|=1$; the constraint count (633) is stated exactly.
- **Unchanged:** the four objectives (26)–(29), constraint numbering (1)–(30), the run grid and the experimental scope.
