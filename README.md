# Mean–MASD vs. mean–CVaR in two-stage stochastic reverse logistics network design

Seminar project (Stochastic Programming). Compares four objectives — risk-neutral,
mean–CVaR, mean–MASD and centered CVaR — on one two-stage stochastic reverse logistics
network design model reconstructed from Soleimani & Govindan (2014, EJOR 237(2), 487–497).

The mathematical model is specified in `docs/formulation.md` (v1.0); the code cites its
equation numbers.

## Structure

```
src/data.py                  instances and scenarios
src/model.py                 shared constraints (1)-(16); risk-neutral objective (26);
                             risk-averse objectives to follow
src/metrics.py               independent profit, cost and risk metrics (numpy only)
src/fixture.py               deterministic validation fixture with integer inputs
src/validate_risk_neutral.py validation of the risk-neutral model and the metrics
src/run.py                   experiment loop (to follow)
data/                        generated instances (JSON) and scenario probabilities
data/validation/             validation fixture (not an experimental instance)
results/, figures/           outputs
config.yaml                  all settings: seeds, sizes, data ranges, lambda, alpha, solver
```

## Reproduce the data

```
pip install -r requirements.txt
python src/data.py
```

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
