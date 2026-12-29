"""Save the feeder-check results as CSV files.  Run:  python run_twin_benchmark.py"""
import os

import pandas as pd

from twin import benchmark, feeder_scenarios

os.makedirs("results", exist_ok=True)
rows, _ = feeder_scenarios()
pd.DataFrame(rows).to_csv("results/feeder_scenarios.csv", index=False)
bench = benchmark()
pd.DataFrame([bench]).to_csv("results/twin_benchmark.csv", index=False)

print(pd.DataFrame(rows).to_string(index=False))
print()
for k, v in bench.items():
    print(f"{k}: {round(v, 5) if isinstance(v, float) else v}")
print("\nSaved results/feeder_scenarios.csv and results/twin_benchmark.csv")