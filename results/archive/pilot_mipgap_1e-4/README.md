# Archived pilot with MIPGap = 1e-4 (not part of the final dataset)

Pilot run of 18 Dec 2026: main instance 1, baseline uncertainty, 50 settings, solved with the
provisional solver setting MIPGap = 1e-4 (TimeLimit 600 s). Superseded by the final dataset,
which uses MIPGap = 0. Kept for the record of the solver-gap comparison:

- results.csv, scenario_results.csv, runs/, logs/  pilot outputs of src/run.py at MIPGap = 1e-4
- pilot/                                           tables of src/pilot_analysis.py, including
  solver_resolve.csv (the same 50 settings re-solved with MIPGap = 0: designs unchanged,
  objective gains up to 19,173, M2 at lambda = 1 differs by 0.88M in E[Pi])
- figures: figures/archive/pilot_mipgap_1e-4/

Produced by the code state before the final runner changes (setup fingerprints without
source-code hashes), so src/run.py will not resume from these files.
