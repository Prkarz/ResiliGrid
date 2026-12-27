"""Small self-checks. Run:  python test_sim.py   (prints OK if all pass)"""
from sim import run_year_full, run_year_simulationV2, simulate_evening


def test_same_seed_same_result():
    assert run_year_full(seed=1) == run_year_full(seed=1)


def test_battery_starts_where_told():
    df = simulate_evening(start_charge=50)
    assert df["Battery left (kWh)"].iloc[0] == 50


def test_essential_served_for_two_hours():
    # 200 kWh at 100 kW lasts exactly 2 hours = 8 ticks inside a 3-hour cut
    df = simulate_evening(essential=100, cut_hours=3)
    in_cut = df["Without ResiliGrid (kW)"] == 0
    on = (df.loc[in_cut, "With ResiliGrid (kW)"] >= 100).sum()
    assert on == 8


def test_no_cuts_no_outage():
    r = run_year_full(cut_chance=0.0, fault_chance=0.0)
    assert r["outage_hours_baseline"] == 0 and r["outage_reduction_pct"] == 0


def test_bigger_battery_never_worse():
    small = run_year_full(battery_kwh=150)["outage_hours_resiligrid"]
    big = run_year_full(battery_kwh=300)["outage_hours_resiligrid"]
    assert big <= small


def test_dashboard_contract():
    out = run_year_simulationV2()
    assert len(out) == 3


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("OK: all checks passed")