"""ResiliGrid simulation engine.

Models one 250 kVA transformer area (about 300 homes + 40 shops) over one year,
in two ways:
  * baseline:   during a cut, everything is dark
  * ResiliGrid: a shared battery keeps the ESSENTIAL load on, and flexible loads
                (pumps, e-rickshaw chargers) are moved out of the evening gap
                when the shortfall was forecast.

Units used everywhere:
  kW  = power (how fast energy flows right now)
  kWh = energy (how much has flowed)   kWh = kW x hours
One simulation tick = 15 minutes = 0.25 hours.
"""

import random

import pandas as pd

TICK_HOURS = 0.25  # 15 minutes


# ---------------------------------------------------------------------------
# One evening, minute by minute (well, 15 minutes by 15 minutes)
# ---------------------------------------------------------------------------
def simulate_evening(start_charge=None, essential=60, cut_hours=3,
                     battery_kwh=200, battery_kw=100, need=250):
    """Simulate 18:00 to 23:00 with the grid cut starting at 18:30.

    Returns a table with one row per 15-minute tick.
    """
    if start_charge is None:
        start_charge = battery_kwh
    charge = start_charge          # battery level now (kWh)
    cut_start = 18.5               # grid goes off at 18:30
    cut_end = cut_start + cut_hours
    rows = []

    for step in range(20):         # 20 ticks of 15 min = 18:00 to 23:00
        hour = 18 + step * TICK_HOURS
        grid_on = not (cut_start <= hour < cut_end)

        if grid_on:
            without = need
            with_ = need
        else:
            without = 0
            # battery gives the smallest of: tap limit, what is left, what is needed
            battery_out = min(battery_kw, charge / TICK_HOURS, essential)
            charge -= battery_out * TICK_HOURS
            with_ = battery_out

        rows.append({
            "time": f"{int(hour)}:{int((hour % 1) * 60):02d}",
            "Without ResiliGrid (kW)": without,
            "With ResiliGrid (kW)": with_,
            "Battery left (kWh)": round(charge, 1),
        })

    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# One full year, with every detail
# ---------------------------------------------------------------------------
def run_year_full(battery_kwh=200, battery_kw=100, cut_chance=0.30,
                  essential=60, need=250, daily_charge_kwh=150,
                  fault_chance=0.12, flexible_kw=30, forecast_accuracy=0.85,
                  seed=42):
    """Run 365 days and return a dictionary with all the results.

    cut_chance        share of days with a supply shortfall in the evening
    fault_chance      share of days with an equipment fault (also a cut)
    flexible_kw       part of the load that can be moved (pumps, chargers)
    forecast_accuracy how often the day-ahead forecast catches the shortfall,
                      so that flexible load is moved in time
    """
    rng = random.Random(seed)             # decides the cuts
    forecast_rng = random.Random(seed + 1)  # decides if the forecast was right
    charge = battery_kwh                  # battery starts full

    out_hours_baseline = 0.0     # hours without essential power, baseline
    out_hours_resiligrid = 0.0   # same, with ResiliGrid
    cut_days = 0
    unserved_baseline_kwh = 0.0
    unserved_resiligrid_kwh = 0.0
    shifted_kwh = 0.0            # flexible energy moved out of the gap
    peak_baseline = need
    peak_resiligrid = need       # lowered below if shifting happens

    for day in range(365):
        # the sun refills the battery a bit each day (never above full)
        charge = min(battery_kwh, charge + daily_charge_kwh)

        shortfall_today = rng.random() < cut_chance
        fault_today = rng.random() < fault_chance
        if shortfall_today or fault_today:
            cut_hours = rng.randint(1, 4)
        else:
            cut_hours = 0

        if cut_hours == 0:
            continue

        cut_days += 1
        df = simulate_evening(start_charge=charge, essential=essential,
                              cut_hours=cut_hours, battery_kwh=battery_kwh,
                              battery_kw=battery_kw, need=need)

        # ticks inside the cut window
        in_cut = (df["Without ResiliGrid (kW)"] == 0)
        served_kwh = df.loc[in_cut, "With ResiliGrid (kW)"].sum() * TICK_HOURS
        demand_kwh = need * cut_hours

        # outage hours = ticks where the essentials are not fully served
        out_hours_baseline += cut_hours
        out_hours_resiligrid += (
            df.loc[in_cut, "With ResiliGrid (kW)"] < essential).sum() * TICK_HOURS

        # load shifting only works for shortfalls (forecastable), not for
        # sudden faults, and only when the forecast was right
        forecast_hit = shortfall_today and (forecast_rng.random() < forecast_accuracy)
        deferred_kwh = flexible_kw * cut_hours if forecast_hit else 0.0
        if forecast_hit:
            shifted_kwh += deferred_kwh
            peak_resiligrid = min(peak_resiligrid, need - flexible_kw)

        unserved_baseline_kwh += demand_kwh
        unserved_resiligrid_kwh += max(0.0, demand_kwh - served_kwh - deferred_kwh)

        charge = df["Battery left (kWh)"].iloc[-1]   # carry leftover to tomorrow

    out_hours_resiligrid = float(out_hours_resiligrid)
    reduction = ((out_hours_baseline - out_hours_resiligrid) / out_hours_baseline * 100
                 if out_hours_baseline > 0 else 0.0)

    return {
        "cut_days": cut_days,
        "outage_hours_baseline": round(out_hours_baseline, 1),
        "outage_hours_resiligrid": round(out_hours_resiligrid, 1),
        "outage_reduction_pct": round(reduction, 2),
        "unserved_mwh_baseline": round(unserved_baseline_kwh / 1000, 2),
        "unserved_mwh_resiligrid": round(float(unserved_resiligrid_kwh) / 1000, 2),
        "shifted_mwh": round(shifted_kwh / 1000, 2),
        "evening_peak_baseline_kw": peak_baseline,
        "evening_peak_resiligrid_kw": peak_resiligrid,
    }


# ---------------------------------------------------------------------------
# The three-number version the dashboard already uses (do not change this)
# ---------------------------------------------------------------------------
def run_year_simulationV2(battery_kwh=200, battery_kw=100, cut_chance=0.30,
                          essential=60, need=250, daily_charge_kwh=150,
                          fault_chance=0.12, seed=42):
    r = run_year_full(battery_kwh=battery_kwh, battery_kw=battery_kw,
                      cut_chance=cut_chance, essential=essential, need=need,
                      daily_charge_kwh=daily_charge_kwh,
                      fault_chance=fault_chance, seed=seed)
    return (r["outage_hours_baseline"], r["outage_hours_resiligrid"],
            r["outage_reduction_pct"])


if __name__ == "__main__":
    for essential in [50, 55, 60, 70, 100]:
        print(essential, run_year_simulationV2(essential=essential))