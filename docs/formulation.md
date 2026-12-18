# Mathematical formulation: mean–MASD vs. mean–CVaR in reverse logistics network design

> **Status: DRAFT v0.1 for review — NOT approved.**
> Once approved, this file becomes the single source of truth for the code. Until then, nothing here is final.
> Items marked **[OPEN]** need a decision; items marked **[PROPOSED]** are reconstruction choices I suggest but that are not yet covered by the roadmap; items marked **[ROADMAP]** are already approved in `references/Final_simulation_plan.md`.

Source priority (CLAUDE.local.md): consultation notes > this file (once approved) > simulation roadmap > anchor paper > slides.
`references/consultation_notes.md` contains no decisions yet.

Anchor paper: Soleimani, H. & Govindan, K. (2014). Reverse logistics network design and planning utilizing conditional value at risk. *EJOR* 237(2), 487–497. Equation numbers (3.x) and (4.x) below refer to that paper; equation numbers (1)–(30) are ours.

---

## Contents

1. Problem description
2. Part A — The anchor model as published
3. Part B — Issues found in the anchor model
4. Part C — Reconstructed network model (shared by all four models)
5. Part D — The four objectives and their linearisations
6. Part E — Reconstruction decisions (original vs. modified)
7. Part F — Open questions
8. Appendix — notation map and model size

---

## 1 Problem description

A reverse supply chain buys used products from **first customers** (C) and routes them through **collection and disassembly centres** (A). At A, every collected unit falls into one of four quality classes with fixed shares:

| Quality class | Share | Destination | Fig. 2 flow |
|---|---|---|---|
| Recyclable | 20 % | sold to **recycling centres** (L, third party) | 2 |
| Remanufacturable | 50 % | **manufacturers** (M), then to redistributors (R) or second customers (K) | 4, then 7 / 9 |
| Repairable | 20 % | repaired at A, then to R or directly to K | 5 / 6 |
| Waste | 10 % | **disposal centres** (P, third party, paid service) | 3 |

Redistributors (R) forward repaired and remanufactured products to **second customers** (K) (flow 8). Flow 1 is C → A.

**Stages.**
- Stage 1 (here-and-now): open candidate sites of type A, M and R (binary).
- Uncertainty is revealed: one of 9 scenarios = (return level) × (second-market price level).
- Stage 2 (wait-and-see): flows, sales, shortages and excess deliveries in the realised scenario (continuous, ≥ 0).

Single planning period, no inventory carried between periods.

---

## 2 Part A — The anchor model as published (Section 4 of the paper)

This part transcribes the paper as written, in the paper's own notation, including its errors. Problems are listed in Part B.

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

Each issue: what the paper says, why it is a problem, and how this draft handles it. "Resolution" refers to the decision IDs in Part E.

### B.1 Inconsistencies and typos (clear fixes)

| # | Location | Problem | Resolution |
|---|---|---|---|
| I1 | Eq. (3.7) | $E[Q(x,\xi)]$ and $\sum_s p^s (q^s)^\top y^s$ both appear: expected recourse cost counted twice. | Use Noyan (2012) form, recourse cost once (already noted in interim slides). |
| I2 | Eq. (3.7) vs. Sec. 5 | States $0\le\lambda\le1$, but runs use $\lambda$ up to 10. | No upper bound on $\lambda$ for mean–CVaR [ROADMAP]. |
| I3 | $\alpha$, Eq. (3.6)–(3.7) vs. Sec. 5 | Formula $\frac{1}{1-\alpha}$ treats $\alpha$ as a confidence level, but $\alpha\in\{0.05,0.1,0.2\}$ and the text says *larger $\alpha$ is less risk-averse* ("permission to ignore more scenarios"); Tables 3–4 agree with the text (objective rises with $\alpha$). Results are consistent only with $\alpha$ as **tail probability**, i.e. a $\frac{1}{\alpha}$ formula. | D1: $\alpha$ = confidence level; ours $\{0.80,0.90,0.95\}$ ↔ anchor $\{0.20,0.10,0.05\}$ [ROADMAP]. |
| I4 | "Total CVaR cost", p. 492 | Written as $\eta + \frac{1}{1-\alpha}\{\text{sum of CVaRs of cost components}\}$. CVaR is not additive, the excess $(Z_s-\eta)^+$ is missing, and "recycling cost" is in fact a revenue. | CVaR of the total scenario operating cost $Z_s$, linearised as in (3.7) (D11). |
| I5 | Eq. (4.2) | Recycling price written $Pri_{aus}$ (index of collection centre). | Read as $Pri_{lus}$. |
| I6 | Eqs. (4.8), (4.14) | Inner sums run again over $k,u,s$ although $k,u,s$ are fixed by the outer sum; $Prob_s$ is missing, so these are not expectations. | Per-$(k,u,s)$ shortage and excess, weighted by $p_s$ (D7). |
| I7 | Eq. (4.13) | No sum over $u,s$, no $Prob_s$, and the unit transport cost $Cos_u$ (defined in the parameter list) is missing. | Transport cost $=\sum c^{tr}_u\,Dis_{ij}\,x_{ijus}$ inside $Z_s$ (D9). |
| I8 | Eq. (4.14) | Holding cost $Cos_{ru}$ is indexed by redistributor $r$ (and described "at distributor $d$"), but the excess is measured at customer $k$ and there is no sum over $r$: the index is undefined. | Holding cost indexed by $(k,u)$ (D7, [PROPOSED]). |
| I9 | Notation | Manufacturers: set $M$, index $f$, sums over undefined $F$, constraints use $m$; $M$ is also the big-M constant; $L$ is both the set of recycling centres and the opening variable; $Cos$ is reused for 7 different costs. | Renamed (Appendix, notation map). Big-M dropped (unused). |
| I10 | Eq. (4.18) | Capacity applies to $j\in\{A,L,P,R,M\}$ with $Cap_{ju}L_j$, but $L$ and $P$ have no opening variable (third-party). No "$\forall s$". | Capacities of L, P are unconditional; all capacities hold for every scenario (D10). |
| I11 | Eq. (4.15) | Balance at A uses $B_{cu}$ for inflow and $B_{au}$ for outflow; harmless only if batch sizes are equal (Table 1: 5 everywhere). | Flows in units, no batches (D4). |
| I12 | Table 2 | Marginal return probabilities printed as High 0.15 / Mid 0.60 / Low 0.25, but the joint probabilities (0.05, 0.15, 0.05, …, 0.03, 0.09, 0.03) imply High **0.25** / Low **0.15**. | Use the joint probabilities, i.e. 0.25/0.60/0.15 — this is the roadmap's baseline [ROADMAP]. |
| I13 | Sec. 5 | "3000 binary variables", but the model has only $|A|+|M|+|R| = 15$ binaries. | Cannot be reconciled; not needed. Noted only. |

### B.2 Missing information (no value or constraint in the paper)

| # | What is missing | Why it matters | Resolution |
|---|---|---|---|
| M1 | **Return availability.** Returns are a stochastic parameter (abstract, Table 1 row 1, Table 2 "Demand" column), but no parameter or constraint limits $Q_{caus}$. | Without it collection is bounded only by A-capacity, and the return scenarios have no effect. | New parameter $Ret_{cus}$ and constraint (1) [ROADMAP: "limited collected returns"]. |
| M2 | **Quality splits are not in any constraint.** $Rec, Rem, Rep, Red$ are defined, but only $Rep$ appears (in cost (4.11)). | Without them A can send everything to the most profitable outlet; the network structure loses meaning. | Split constraints (2)–(5) [ROADMAP: "quality splits"]; equality vs. "at most" is **[OPEN] Q5**. |
| M3 | **Second-customer demand values.** $Dem_{kus}$ appears in (4.8), (4.14) but Table 1 gives no range; Table 2's "Demand" column is in fact the *return* quantity (same 0–6000 range as Table 1 row 1). | Demand determines shortage, excess and the cap on sales. | **[OPEN] Q1.** |
| M4 | **Distances and unit transport cost.** No locations, distances or $Cos_u$ values. | Transport is the only cost that differs by route; it drives routing and part of the "padding" risk. | **[OPEN] Q2.** |
| M5 | **Which costs are "Other costs 10–100".** Table 1 gives one range for disassembly, repair, disposal, holding and (probably) transport. | Needed for data generation. | **[PROPOSED]** D12, confirm in **Q2**. |
| M6 | **$|U|$ and $|C|$.** Not stated ("five units in each entity" lists M, A, R, P, L, K only). | Model size and data. | **[OPEN] Q3.** |
| M7 | **Site limits $L'_A, L'_M, L'_R$.** No values. | May or may not bind. | **[OPEN] Q4.** |
| M8 | **Price links.** Purchase price "5 % of price" and recycling price "10 % of price": price of which customer? $Pur$ is indexed by $c$, $Pri$ by $k$. | Needed for data generation. | **[PROPOSED]** D13: reference price $\bar P_{us}$ = mean of $Pri_{kus}$ over $k$. |

### B.3 Modelling flaws in a literal reading

| # | Problem | Consequence | Resolution |
|---|---|---|---|
| F1 | **Sales are not capped by demand.** (4.1) pays the price for *every* unit delivered to $K$, while (4.14) charges only a holding cost (10–100) on units beyond demand. | With price ≈ 130,000 ≫ holding cost, delivering far beyond demand is profitable; demand becomes irrelevant to revenue. | Explicit sales variable $w_{kus}\le Dem_{ku}$; revenue only on sales; shortage and excess by equalities (D7, **[PROPOSED]**). |
| F2 | **Shortage/holding as $\max\{0,\cdot\}$.** Non-linear; the usual linearisation $sh \ge Dem - \text{delivered}$, $sh\ge0$ is exact only if a larger $sh$ is never rewarded. | For MASD and centered CVaR with $\lambda>1$, the objective *rewards* higher cost in low-cost scenarios, so an inequality-defined shortage would be inflated artificially (or the LP becomes unbounded). | Shortage and excess defined by **equalities** with the sales variable, so they are bounded by real flows (D7). |
| F3 | **Reported magnitudes are not reproducible.** Tables 3–4 report total expected costs ≈ 2,077 vs. total sales ≈ 147,380 (1.4 %). Under Table 1, each purchased return costs 5 % of the price $P$ and yields at most $0.7P$ (repaired or remanufactured and sold) $+\ 0.2\times0.1P$ (recycled) $=0.72P$ of revenue, so purchase cost alone is ≥ 0.05/0.72 ≈ 7 % of sales. | The anchor's numbers cannot be matched with our reading of its data; the anchor comparison stays qualitative (roadmap Phase 3 already says so). | Noted; no action. |
| F4 | **Risk measured on operating cost only, while revenue is also random.** The cost tail is made of high-return / high-price scenarios (most purchases at the highest purchase price), which are also the *most profitable* scenarios. | "Risk-averse" solutions may cut activity in good scenarios, not protect against bad profit outcomes. This is a property of the anchor's design that we keep [ROADMAP: "risk on operating costs only"]. | Kept. Flagged for interpretation; see **[OPEN] Q9** on an extra post-hoc metric. |

---

## 4 Part C — Reconstructed network model (shared by all four models)

### C.1 Sets and indices

| Symbol | Meaning | Size |
|---|---|---|
| $C$, $c$ | first customers (sources of returns) | [OPEN] Q3, proposed 5 |
| $A$, $a$ | candidate collection/disassembly centres | 5 [ROADMAP] |
| $M$, $m$ | candidate manufacturers (remanufacturing) | 5 |
| $R$, $r$ | candidate redistributors | 5 |
| $L$, $l$ | recycling centres (third party, always available) | 5 |
| $P$, $p$ | disposal centres (third party, always available) | 5 |
| $K$, $k$ | second customers | 5 |
| $U$, $u$ | products | [OPEN] Q3 |
| $J = A\cup M\cup R$, $j$ | sites with an opening decision | 15 |
| $G=\{hi,mid,lo\}$, $g$ | return levels | 3 |
| $H=\{hi,mid,lo\}$, $h$ | price levels | 3 |
| $S$, $s$ | scenarios, $s \leftrightarrow (g(s),h(s)) \in G\times H$ | 9 [ROADMAP] |
| $E$ | arcs: $C{\times}A,\ A{\times}L,\ A{\times}P,\ A{\times}M,\ A{\times}R,\ A{\times}K,\ M{\times}R,\ M{\times}K,\ R{\times}K$ (Fig. 2 flows 1, 2, 3, 4, 5, 6, 7, 9, 8) | 9 arc types |

Scenario order (as anchor Table 2): $s=1,\dots,9$ = (hi,hi), (hi,mid), (hi,lo), (mid,hi), (mid,mid), (mid,lo), (lo,hi), (lo,mid), (lo,lo) for (return, price).

### C.2 Parameters

Uncertainty and scenarios

| Symbol | Meaning | Source / value |
|---|---|---|
| $\pi^{ret}_g$, $\pi^{pri}_h$ | marginal probabilities of return and price levels | roadmap table, per uncertainty level [ROADMAP] |
| $p_s = \pi^{ret}_{g(s)}\,\pi^{pri}_{h(s)}$ | joint scenario probability (independence, as in anchor Table 2) | (25) |
| $Ret_{cus}$ | returns of product $u$ offered by first customer $c$ in scenario $s$; $Ret_{cus}=Ret^{g(s)}_{cu}$ | drawn per $(c,u,g)$ from the Table 2 band of level $g$: hi [4001, 6000], mid [2001, 4000], lo [0, 2000] |
| $Pri_{kus}$ | selling price at second customer $k$; $Pri_{kus}=Pri^{h(s)}_{ku}$ | drawn per $(k,u,h)$ from the band of level $h$: hi [140001, 160000], mid [120001, 140000], lo [100000, 120000] |
| $\bar P_{us}=\frac{1}{|K|}\sum_k Pri_{kus}$ | reference second-market price | [PROPOSED] D13 |
| $Pur_{us}=\theta^{pur}\bar P_{us}$ | purchase price per returned unit, $\theta^{pur}=0.05$ | Table 1 row 3 |
| $Pri^{L}_{us}=\theta^{rec}\bar P_{us}$ | price paid by recycling centres, $\theta^{rec}=0.10$ | Table 1 row 7 |

Scenario values are drawn once per instance and stay fixed across uncertainty levels; only $\pi$ changes [ROADMAP].

Network and costs (deterministic)

| Symbol | Meaning | Anchor | Source / value |
|---|---|---|---|
| $Dem_{ku}$ | demand of second customer $k$ for product $u$ | $Dem_{kus}$ | **[OPEN] Q1** (proposed deterministic) |
| $Fix_j$ | fixed opening cost, $j\in J$ | $Fix_j$ | M: 70–150 M; A: 0.1–1 M; R: 0.1–1 M (Table 1) |
| $Cap_{ju}$ | capacity of site $j\in A\cup M\cup R\cup L\cup P$ for product $u$ (inflow, units) | $Cap_{ju}$ | M: 15,000–45,000; L: 9,000–21,000; A, R, P: 6,000–14,000 (Table 1) |
| $c^{dis}_{au}$ | collection and disassembly cost per unit | $Cos_{au}$ | "other costs" 10–100 [PROPOSED] |
| $c^{rep}_{au}$ | repair cost per repaired unit | $Cos_{a'u}$ | "other costs" 10–100 [PROPOSED] |
| $c^{rem}_{mu}$ | remanufacturing cost per unit | $Cos_{fu}$ | 100–1,000 (Table 1 "manufacturing cost") |
| $c^{dsp}_{pu}$ | disposal fee per unit | $Cos_{pu}$ | "other costs" 10–100 [PROPOSED] |
| $c^{sh}_{ku}$ | shortage cost per unit of unmet demand | $Cos_{ku}$ | 1,000–5,000 (Table 1) |
| $c^{ex}_{ku}$ | holding cost per unit delivered beyond demand | $Cos_{ru}$ | "other costs" 10–100 [PROPOSED], re-indexed (I8) |
| $c^{tr}_u$ | transport cost per unit per distance unit | $Cos_u$ | **[OPEN] Q2** |
| $Dis_{ij}$ | distance on arc $(i,j)\in E$ | $Dis_{ij}$ | **[OPEN] Q2** |
| $\gamma^{rec},\gamma^{rem},\gamma^{rep},\gamma^{dsp}$ | quality shares, sum to 1 | $Rec, Rem, Rep, Red$ | 0.2, 0.5, 0.2, 0.1 (Sec. 5) |
| $N_A, N_M, N_R$ | maximum number of open sites | $L'_A, L'_M, L'_R$ | **[OPEN] Q4** |
| $\alpha$ | CVaR confidence level | $1-\alpha_{\text{anchor}}$ | 0.80, 0.90, 0.95 [ROADMAP] |
| $\lambda$ | risk weight | $\lambda$ | 0, 0.5, 1, 2, 3, 5, 7.5, 10 [ROADMAP] |

Dropped: batch size $B_{iu}$ (D4), big-M (unused).

### C.3 Decision variables

| Variable | Domain | Meaning | Stage |
|---|---|---|---|
| $y_j$ | $\{0,1\}$, $j\in J$ | 1 if site $j$ is opened (anchor $L_j$) | 1 |
| $x_{ijus}$ | $\ge 0$, $(i,j)\in E$ | units of product $u$ shipped on arc $(i,j)$ in scenario $s$ (anchor $Q_{ijus}B_{iu}$) | 2 |
| $w_{kus}$ | $\ge 0$ | units sold to second customer $k$ (new, D7) | 2 |
| $sh_{kus}$ | $\ge 0$ | unmet demand (shortage) | 2 |
| $ex_{kus}$ | $\ge 0$ | units delivered beyond demand (held) | 2 |
| $\eta$ | $\in\mathbb R$ (free: `lb=-GRB.INFINITY`) | CVaR threshold (≈ VaR at optimum) | aux, models CVaR and centered CVaR |
| $\varphi_s$ | $\ge 0$ | cost excess over $\eta$ in scenario $s$ (roadmap's $u_s$, renamed: $u$ is the product index) | aux |
| $\delta_s$ | $\ge 0$ | cost excess over the mean in scenario $s$ (roadmap's $v_s$) | aux, model MASD |

Shorthand (expressions, not variables):

$$In_{aus} = \sum_{c\in C} x_{caus}\qquad\text{(units collected at } a\text{)}$$
$$Del_{kus} = \sum_{a\in A} x_{akus} + \sum_{m\in M} x_{mkus} + \sum_{r\in R} x_{rkus}\qquad\text{(units delivered to } k\text{)}$$

### C.4 Constraints (all $u\in U$, $s\in S$ unless stated)

**Return availability** (new, M1)
$$\sum_{a\in A} x_{caus} \le Ret_{cus} \qquad \forall c \tag{1}$$

**Quality split at collection/disassembly centres** (new, M2; replaces anchor balance (4.15))
$$\sum_{l\in L} x_{alus} = \gamma^{rec}\, In_{aus} \qquad \forall a \tag{2}$$
$$\sum_{m\in M} x_{amus} = \gamma^{rem}\, In_{aus} \qquad \forall a \tag{3}$$
$$\sum_{r\in R} x_{arus} + \sum_{k\in K} x_{akus} = \gamma^{rep}\, In_{aus} \qquad \forall a \tag{4}$$
$$\sum_{p\in P} x_{apus} = \gamma^{dsp}\, In_{aus} \qquad \forall a \tag{5}$$

Because $\gamma^{rec}+\gamma^{rem}+\gamma^{rep}+\gamma^{dsp}=1$, summing (2)–(5) gives the anchor's balance (4.15), so (4.15) is implied and not added separately (it becomes a validation check).

**Flow balance at manufacturers** (4.16)
$$\sum_{a\in A} x_{amus} = \sum_{r\in R} x_{mrus} + \sum_{k\in K} x_{mkus} \qquad \forall m \tag{6}$$

**Flow balance at redistributors** (4.17)
$$\sum_{a\in A} x_{arus} + \sum_{m\in M} x_{mrus} = \sum_{k\in K} x_{rkus} \qquad \forall r \tag{7}$$

**Second customers: sales, excess and shortage** (replaces the $\max\{0,\cdot\}$ terms of (4.8), (4.14); D7)
$$w_{kus} + ex_{kus} = Del_{kus} \qquad \forall k \tag{8}$$
$$w_{kus} + sh_{kus} = Dem_{ku} \qquad \forall k \tag{9}$$

Every delivered unit is either sold or held as excess; every unit of demand is either served or short. Hence $w\le\min\{Del, Dem\}$, and for any objective that values sales (price ≫ shortage + holding cost), $w=\min\{Del,Dem\}$, $sh=\max\{0,Dem-Del\}$, $ex=\max\{0,Del-Dem\}$, exactly as in (4.8) and (4.14).

**Capacities** (4.18), every scenario (I10)
$$In_{aus} \le Cap_{au}\, y_a \qquad \forall a \tag{10}$$
$$\sum_{a\in A} x_{amus} \le Cap_{mu}\, y_m \qquad \forall m \tag{11}$$
$$\sum_{a\in A} x_{arus} + \sum_{m\in M} x_{mrus} \le Cap_{ru}\, y_r \qquad \forall r \tag{12}$$
$$\sum_{a\in A} x_{alus} \le Cap_{lu} \qquad \forall l \tag{13}$$
$$\sum_{a\in A} x_{apus} \le Cap_{pu} \qquad \forall p \tag{14}$$

A closed site has zero inflow by (10)–(12), and therefore zero outflow by (2)–(7).

**Site limits** (4.19)–(4.21)
$$\sum_{a\in A} y_a \le N_A,\qquad \sum_{m\in M} y_m \le N_M,\qquad \sum_{r\in R} y_r \le N_R \tag{15}$$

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

## 5 Part D — The four objectives

All four models share (1)–(21) and differ only in the objective and in which auxiliary constraints are added.

### D.1 Risk measures (definitions on the discrete distribution $\{(Z_s,p_s)\}$)

$$\mathrm{CVaR}_\alpha(Z) = \min_{\eta\in\mathbb R}\Big\{\eta + \tfrac{1}{1-\alpha}\sum_s p_s\,(Z_s-\eta)^+\Big\} \tag{22}$$
(Rockafellar & Uryasev 2000/2002; $\alpha$ = confidence level, tail mass $1-\alpha$; correct also for discrete distributions with atoms.)

$$\mathrm{MASD}(Z) = \sum_s p_s\,\Big(Z_s - \sum_t p_t Z_t\Big)^+ \tag{23}$$
(Mean absolute **upper** semideviation: costs above the mean are bad. Ogryczak & Ruszczyński 1999.)

$$\mathrm{CVaR}_\alpha(Z) - E[Z] \tag{24}$$
(Centered CVaR = CVaR deviation.)

Scenario probabilities:
$$p_s = \pi^{ret}_{g(s)}\cdot\pi^{pri}_{h(s)} \tag{25}$$

| Uncertainty | $\pi^{ret}$ hi / mid / lo | $\pi^{pri}$ hi / mid / lo | $p_1,\dots,p_9$ |
|---|---|---|---|
| Low | 0.20 / 0.70 / 0.10 | 0.15 / 0.70 / 0.15 | 0.030, 0.140, 0.030, 0.105, 0.490, 0.105, 0.015, 0.070, 0.015 |
| Baseline | 0.25 / 0.60 / 0.15 | 0.20 / 0.60 / 0.20 | 0.050, 0.150, 0.050, 0.120, 0.360, 0.120, 0.030, 0.090, 0.030 |
| High | 0.35 / 0.40 / 0.25 | 0.30 / 0.40 / 0.30 | 0.105, 0.140, 0.105, 0.120, 0.160, 0.120, 0.075, 0.100, 0.075 |

The baseline equals the anchor's Table 2 joint probabilities (I12).

### D.2 Objectives

**(M0) Risk-neutral** — baseline, run only at $\lambda=0$
$$\max\ E[\Pi] = \sum_s p_s (R_s - Z_s) - F \tag{26}$$

**(M1) Mean–CVaR** — reconstructed anchor model
$$\max\ \sum_s p_s (R_s - Z_s) - F - \lambda\Big[F + \eta + \tfrac{1}{1-\alpha}\sum_s p_s\,\varphi_s\Big] \tag{27}$$
$$\text{s.t. } \varphi_s \ge Z_s - \eta,\quad \varphi_s\ge 0\quad \forall s;\qquad \eta\in\mathbb R \tag{27a}$$

This is the anchor's (4.3): $E[R] - \big[(1+\lambda)F + E[Z] + \lambda\,\mathrm{CVaR}_\alpha(Z)\big]$. Since $\mathrm{CVaR}_\alpha(F+Z) = F + \mathrm{CVaR}_\alpha(Z)$ ($F$ is deterministic), it penalises the CVaR of **total** cost.

**(M2) Mean–MASD** — own extension
$$\max\ \sum_s p_s (R_s - Z_s) - F - \lambda\sum_s p_s\,\delta_s \tag{28}$$
$$\text{s.t. } \delta_s \ge Z_s - \sum_{t\in S} p_t Z_t,\quad \delta_s \ge 0\quad\forall s \tag{28a}$$

**(M3) Centered CVaR** — like-for-like comparison with MASD
$$\max\ \sum_s p_s (R_s - Z_s) - F - \lambda\Big[\eta + \tfrac{1}{1-\alpha}\sum_s p_s\,\varphi_s - \sum_s p_s Z_s\Big] \tag{29}$$
$$\text{s.t. (27a)} \tag{29a}$$

Run grid [ROADMAP]: M0 at $\lambda=0$; M1 and M3 at 7 values $\lambda>0$ × 3 values of $\alpha$; M2 at 7 values $\lambda>0$ → 50 settings × 3 uncertainty levels × 5 instances = 750 runs.

### D.3 Why these four, and how they relate

1. **Fixed cost in the penalty.** MASD and CVaR − E are translation-invariant deviation measures: $\mathrm{MASD}(F+Z)=\mathrm{MASD}(Z)$ and $\mathrm{CVaR}(F+Z)-E[F+Z]=\mathrm{CVaR}(Z)-E[Z]$. So the "risk of total cost" and the "risk of operating cost" coincide for M2 and M3; only M1 contains $F$.
2. **Mean–CVaR = centered CVaR + extra weight on expected cost.** Rewriting (27):
   $$E[R] - (1+\lambda)\big(F + E[Z]\big) - \lambda\big[\mathrm{CVaR}_\alpha(Z) - E[Z]\big] \tag{30}$$
   M1 is M3 with all costs (fixed and expected operating) weighted by $1+\lambda$ instead of 1. Part of M1's "risk aversion" is thus a plain cost-versus-revenue reweighting, not a reaction to variability. M3 removes this, which is why M3 and M2 form the like-for-like pair (and why the separate fixed-cost control was dropped [ROADMAP]).
3. **Scale of the two deviation penalties.** For $\alpha\ge 0.5$ (all our values):
   $$\mathrm{MASD}(Z)\ \le\ \mathrm{CVaR}_\alpha(Z)-E[Z]\ \le\ \tfrac{1}{1-\alpha}\,\mathrm{MASD}(Z).$$
   Upper bound: set $\eta=E[Z]$ in (22). Lower bound: take the dual weights $\zeta_s = 1 + t(\mathbb 1[Z_s>E Z] - q)$ with $q=\Pr(Z>EZ)$, which are feasible for $t\le\min\{1/q,\ \alpha/((1-\alpha)(1-q))\}$, a bound that is $\ge1$ when $\alpha\ge0.5$. Hence at equal $\lambda$, M3 penalises 1 to $1/(1-\alpha)$ (= 5, 10, 20) times as much as M2; models are compared on the profit–risk frontier, not at equal $\lambda$ [ROADMAP].
4. **$\lambda>1$ is exploratory for M2 and M3.** As a cost criterion, $E[Z]+\lambda\,\mathrm{MASD}(Z)$ is consistent with second-order stochastic dominance only for $\lambda\in[0,1]$ (Ogryczak & Ruszczyński 1999), and $E[Z]+\lambda(\mathrm{CVaR}_\alpha(Z)-E[Z]) = (1-\lambda)E[Z]+\lambda\,\mathrm{CVaR}_\alpha(Z)$ puts a **negative** weight on the mean when $\lambda>1$. The criterion is then no longer monotone: raising cost in a low-cost scenario can improve the objective ("padding"). M1 is monotone for every $\lambda\ge0$. Padding is checked in the pilot [ROADMAP].
5. **Exactness of the linearisations.** For $\lambda>0$ the objective strictly penalises $\varphi_s$ and $\delta_s$, so at the optimum $\varphi_s=(Z_s-\eta)^+$, $\eta$ is a minimiser of (22), and $\delta_s=(Z_s-E[Z])^+$. This holds for any $\lambda>0$, including $\lambda>1$: the auxiliary variables are pushed down even when the objective is non-monotone in $Z_s$. At $\lambda=0$ they are arbitrary, which is why only M0 is run at $\lambda=0$ [ROADMAP]. Risk values in results are recomputed from $Z_s$ in `metrics.py`, not read from $\eta,\varphi,\delta$ (CLAUDE.local.md).
6. **Boundedness and feasibility.** All flows are bounded by returns (1) and the split/balance equalities; $w,sh\le Dem$; $ex\le Del$. So every model is bounded for every $\lambda$, including the non-monotone cases; F2 is the reason shortage and excess are defined by equalities rather than by "$\ge$" inequalities. Zero flows with $sh=Dem$ are feasible for every $y$ (relatively complete recourse).

---

## 6 Part E — Reconstruction decisions (original vs. modified)

| ID | Decision | Anchor | Ours | One-line reason | Status |
|---|---|---|---|---|---|
| D1 | $\alpha$ is the confidence level | $\alpha\in\{0.05,0.1,0.2\}$, ambiguous (I3) | $\alpha\in\{0.80,0.90,0.95\}$, $\frac{1}{1-\alpha}$ | Standard Rockafellar–Uryasev convention; matches the anchor's reported behaviour with $\alpha_{\text{anchor}}=1-\alpha$. | ROADMAP |
| D2 | Risk on operating cost $Z$ only | yes | yes | Fidelity to anchor (4.3); revenue enters only through its expectation. | ROADMAP |
| D3 | Continuous second-stage flows | "batch flows", integrality unstated | continuous, $\ge0$ | LP recourse; integer-flow comparison dropped. | ROADMAP |
| D4 | No batch size | $Q_{ijus}B_{iu}$, $B=5$ | unit flows $x_{ijus}$ | With continuous flows and a common $B$, batches are only a rescaling. | PROPOSED (follows from D3) |
| D5 | Limited collected returns | missing (M1) | (1), collection optional ($\le$) | Makes the stochastic return quantity enter the model. | ROADMAP (the "$\le$" form is PROPOSED) |
| D6 | Quality splits | ratios defined, not used (M2) | equalities (2)–(5) | Shares are a physical property of returns; equalities stop A from sending repairable units to disposal, etc. | ROADMAP (equality form: **[OPEN] Q5**) |
| D7 | Linearised shortage and holding with explicit sales | $\max\{0,\cdot\}$ terms; sales uncapped (F1, F2) | $w$, $sh$, $ex$ with equalities (8)–(9); revenue on $w$ | Linear, exact, bounded for non-monotone objectives, and revenue cannot exceed demand. | ROADMAP ("linearised shortage and holding"); the sales variable is PROPOSED |
| D8 | One objective framework | mean–CVaR only | four objectives (26)–(29) | Research question. | ROADMAP |
| D9 | Transport cost per unit-distance | (4.13) without $Cos_u$, $u$, $s$, $p_s$ (I7) | $c^{tr}_u Dis_{ij}x_{ijus}$ in $Z_s$ | Restores the parameter the paper defines; makes it a scenario cost. | PROPOSED |
| D10 | Capacity per scenario, L and P always available | (4.18) with undefined $L_l, L_p$ (I10) | (10)–(14) | Third-party sites have no opening decision. | PROPOSED |
| D11 | CVaR of total scenario cost | sum of component CVaRs (I4) | CVaR of $Z_s$ (27a) | CVaR is not additive; (3.7) applies it to $(q^s)^\top y^s$. | PROPOSED (matches (3.7)) |
| D12 | "Other costs 10–100" cover $c^{dis}, c^{rep}, c^{dsp}, c^{ex}$ | unclear (M5) | drawn from 10–100 | Only remaining Table 1 row that can cover them. | PROPOSED |
| D13 | Purchase and recycling prices tied to $\bar P_{us}$ | "5 % / 10 % of price" (M8) | $Pur_{us}=0.05\bar P_{us}$, $Pri^L_{us}=0.10\bar P_{us}$ | Index mismatch ($c$ vs. $k$); the mean second-market price is the neutral choice; keeps purchase cost stochastic via the price level. | PROPOSED |
| D14 | Scenario values per level drawn once | ranges per level (Table 2) | $Ret^{g}_{cu}$, $Pri^{h}_{ku}$ uniform in band, fixed seeds | Same draws in all 9 scenarios that share a level; uncertainty levels change probabilities only. | ROADMAP |
| D15 | Recycling is revenue | listed as "CVaR recycling cost" (I4) | in $R_s$ (17), not in $Z_s$ | Recycling centres pay for the products (paper's own assumption, Sec. 4). | PROPOSED |
| D16 | No upper bound on $\lambda$ | $0\le\lambda\le1$ in (3.7) (I2) | grid up to 10 | Anchor's own runs use up to 10. | ROADMAP |

---

## 7 Part F — Open questions

Blocking (needed before data generation in Phase 2):

- **Q1 — Second-customer demand $Dem_{ku}$.** The paper gives no values (M3). Proposal: deterministic (the roadmap's scenarios are returns × prices only), drawn per $(k,u)$ from a range calibrated to the expected sellable supply. With $|C|=5$ and mid returns ≈ 3,000 per $(c,u)$, sellable supply ≈ $0.7\times5\times3{,}000 = 10{,}500$ per product, i.e. ≈ 2,100 per customer, so e.g. $Dem_{ku}\sim U[1{,}400,\ 2{,}800]$. Then high-return scenarios have excess supply and low-return scenarios have shortages. Alternatives: a range taken from Table 1 (e.g. 0–6,000, which would make shortages dominate), or stochastic demand (contradicts the 3 × 3 scenario design).
- **Q2 — Distances and transport cost.** No data in the paper (M4). Proposal: site coordinates uniform in a square, Euclidean distances, and $c^{tr}_u$ chosen so transport is a visible but secondary cost. Scale check: a unit travels 2–3 arcs; with coordinates in $[0,100]^2$ km (mean distance ≈ 52) and $c^{tr}_u\in[10,100]$ per unit-km (if "other costs" were used), transport would cost ≈ 1,000–15,000 per unit — as large as the purchase price (≈ 6,500) and the dominant operating cost. A smaller $c^{tr}_u$ (e.g. 1–10 per unit-km) gives ≈ 100–1,500 per unit. Please decide the square size and the $c^{tr}$ range.
- **Q3 — $|U|$ and $|C|$.** Proposal: $|C|=5$ ("5 sites per echelon"). For $|U|$: products interact only through the shared opening decisions (capacities are per product), so $|U|=1$ is the simplest instance that keeps every mechanism. $|U|=5$ would roughly match the anchor's "about 10,000 variables". Both solve easily (see Appendix).
- **Q4 — Site limits $N_A, N_M, N_R$.** Proposal: non-binding ($=5$), since the paper gives no values and binding limits would add an exogenous restriction to the design comparison. Alternative: e.g. 3 each.
- **Q5 — Quality splits as equalities or as "at most".** Proposal: equalities (2)–(5). "At most" would let A choose not to process some units, but every collected unit must go somewhere, so with ≤ for each class plus (4.15) the outflow mix would become a decision, which contradicts fixed quality shares.

Non-blocking (affect interpretation or data only):

- **Q6 — Sales variable (D7).** Confirm that revenue is earned only on $w_{kus}\le Dem_{ku}$, not on every delivered unit as a literal reading of (4.1) implies (F1).
- **Q7 — Main instance.** Roadmap asks to fix it now, before any results. Proposal: instance 1 (the first seed), chosen by rule rather than by any data feature.
- **Q8 — Mean-preserving uncertainty levels.** With band midpoints (5,000 / 3,000 / 1,000 and 150k / 130k / 110k), all three uncertainty levels have the same expected return (3,200) and price (130,000), so they change only the spread. With drawn values the means differ slightly (by up to ≈ ±12 % of expected returns per $(c,u)$ in the worst case, a few percent typically). Options: (a) accept and report realised $E[\text{returns}]$ and $E[\text{price}]$ per level; (b) draw symmetric values, e.g. draw the mid value and set hi/lo = mid ± 2,000 (returns) and ± 20,000 (prices), which makes the levels exactly mean-preserving but departs from the anchor's independent draws. Proposal: (a).
- **Q9 — Profit-based risk as an extra metric.** Because of F4, cost risk and profit risk can disagree. Computing CVaR and MASD of the loss $-\Pi_s$ post hoc in `metrics.py` costs nothing and needs no extra runs. Not in the roadmap — include or not?
- **Q10 — Calibration of fixed costs (for the pilot, not now).** With Table 1 values, fixed costs are small relative to margins (anchor: ≈ 1–2 % of sales). If almost every site is open in every model, facility decisions may not react to the risk measure, and differences would show up mainly in second-stage volumes. This is something to watch on the small validation instance in Phase 3; no change proposed now.

Already decided by the roadmap, listed for completeness: $\alpha$ convention, $\lambda$ grid, cost-only risk, continuous flows, 9 scenarios with the three probability tables, extensive form in gurobipy.

Divergence from the slides (no action needed): the kick-off topic sheet suggested a "capacity-limited emergency recovery option" as the own contribution; the interim presentation and the roadmap replaced it with the MASD extension.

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

### Model size (per instance, $|S|=9$, 5 sites per echelon, $|C|=5$)

Arcs per product: 9 arc types × 25 pairs = 225.

| | $|U|=1$ | $|U|=5$ |
|---|---|---|
| Binary $y_j$ | 15 | 15 |
| Flows $x$ | 2,025 | 10,125 |
| $w, sh, ex$ | 135 | 675 |
| Risk auxiliaries ($\eta$, 9 $\varphi_s$ or 9 $\delta_s$) | ≤ 10 | ≤ 10 |
| Constraints (1)–(15) | ≈ 640 | ≈ 3,200 |

Both exceed the 2,000-variable limit of the size-limited pip licence, so the academic licence is needed (roadmap Phase 1).
