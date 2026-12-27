"""Run the sensitivity experiments and save them as CSV files.

Usage:  python run_experiments.py
Writes: results/essential_sensitivity.csv
        results/battery_sensitivity.csv
        results/headline.csv
"""
import os

import pandas as pd

from sim import run_year_full

os.makedirs("results", exist_ok=True)

# 1. How small must the essential tier be? (battery fixed at 200 kWh / 100 kW)
rows = []
for e in range(40, 101, 2):
    r = run_year_full(essential=e)
    rows.append({"essential_kw": e, **r})
ess = pd.DataFrame(rows)
ess.to_csv("results/essential_sensitivity.csv", index=False)

# 2. How big must the battery be? (essential tier fixed at 60 kW)
rows = []
for b in [100, 150, 200, 250, 300, 400, 500]:
    r = run_year_full(battery_kwh=b)
    rows.append({"battery_kwh": b, **r})
bat = pd.DataFrame(rows)
bat.to_csv("results/battery_sensitivity.csv", index=False)

# 3. The headline run: the default settings
head = pd.DataFrame([run_year_full()])
head.to_csv("results/headline.csv", index=False)

print("Essential-load sensitivity (battery 200 kWh):")
print(ess[["essential_kw", "outage_hours_baseline",
           "outage_hours_resiligrid", "outage_reduction_pct"]].to_string(index=False))
print()
print("Battery-size sensitivity (essential 60 kW):")
print(bat[["battery_kwh", "outage_hours_baseline",
           "outage_hours_resiligrid", "outage_reduction_pct"]].to_string(index=False))
print()
print("Headline (defaults):")
print(head.T.to_string(header=False))
print("\nSaved CSV files in the results/ folder.")