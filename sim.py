import random
import pandas as pd
def run_year_simulation(battery_kwh=200, battery_kw=100, cut_chance=0.30,
                        need=250, daily_charge_kwh=150, seed=42):
    rng = random.Random(seed)      # fixed seed = same result every time
    charge = battery_kwh           # battery starts full
    total_without = 0
    total_with = 0

    for day in range(365):
        # the sun refills the battery a bit each day (but never above full)
        charge = min(battery_kwh, charge + daily_charge_kwh)

        if rng.random() < cut_chance:
            cut_hours = rng.randint(1, 4)
        else:
            cut_hours = 0

        dark_without = cut_hours
        dark_with = 0

        if cut_hours > 0:
            kwh_needed = need * cut_hours
            # battery gives the smaller of: what it has, or what its tap allows
            given = min(charge, battery_kw * cut_hours)
            charge -= given        # bucket gets emptier
            dark_with = cut_hours * (1 - given / kwh_needed)

        total_without += dark_without
        total_with += dark_with

    return round(total_without, 1), round(total_with, 1)


def run_year_simulationV2(battery_kwh=200, battery_kw=100, cut_chance=0.30,
                          essential=60, need=250, daily_charge_kwh=150,
                          fault_chance=0.12, seed=42):
    rng = random.Random(seed)      # fixed seed = same result every time
    charge = battery_kwh           # battery starts full
    total_without = 0
    total_with = 0

    for day in range(365):
        # the sun refills the battery a bit each day (but never above full)
        charge = min(battery_kwh, charge + daily_charge_kwh)

        shortfall_today = rng.random() < cut_chance   # supply shortfall evening
        fault_today = rng.random() < fault_chance     # equipment fault

        if shortfall_today or fault_today:
            cut_hours = rng.randint(1, 4)
        else:
            cut_hours = 0

        dark_without = cut_hours
        dark_with = 0

        if cut_hours > 0:
            df = simulate_evening(start_charge=charge, essential=essential,
                                  cut_hours=cut_hours, battery_kwh=battery_kwh,
                                  battery_kw=battery_kw, need=need)
            dark_with = (df["With ResiliGrid (kW)"] < essential).sum() * 0.25
            charge = df["Battery left (kWh)"].iloc[-1]   # carry leftover to tomorrow

        total_without += dark_without
        total_with += dark_with

    if total_without > 0:
        reduction_percentage = (total_without - total_with) / total_without * 100
    else:
        reduction_percentage = 0

    return round(total_without, 1), float(round(total_with, 1)), round(reduction_percentage, 2)


def simulate_evening(start_charge=None, essential=70, cut_hours=3, battery_kwh=200, battery_kw=100, need=250):
    if start_charge is None:
        start_charge = battery_kwh
    charge = start_charge         # battery starts at what is left from the day before
    cut_start = 18.5              # grid goes off at 18:30
    cut_end = cut_start + cut_hours
    rows = []

    for step in range(20):        # 20 steps of 15 min = 18:00 to 23:00
        hour = 18 + step * 0.25
        grid_on = not (cut_start <= hour < cut_end)

        if grid_on:
            without = need
            with_ = need
            battery_out = 0
        else:
            without = 0
            # battery gives the smallest of: its tap limit, what's left in it, what's needed
            battery_out = min(battery_kw, charge / 0.25, essential)
            charge -= battery_out * 0.25    # 15 min = 0.25 hours
            with_ = battery_out

        rows.append({
            "time": f"{int(hour)}:{int((hour % 1) * 60):02d}",
            "Without ResiliGrid (kW)": without,
            "With ResiliGrid (kW)": with_,
            "Battery left (kWh)": round(charge, 1),
        })

    return pd.DataFrame(rows)

if __name__ == "__main__":
    ess = [53, 54]
    for essential in ess:
        result = run_year_simulationV2(essential=essential)
        print(essential, result)
    