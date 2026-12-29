"""Self-checks for the feeder check. Run:  python test_twin.py"""
import numpy as np

from messages import alert_text
from twin import (V_MAX, V_MIN, benchmark, feeder_losses_kw, feeder_scenarios,
                  solve_exact, solve_fast, spread, transformer_loading_pct)


def test_no_load_means_nominal_voltage():
    v = solve_exact(np.zeros(10), np.zeros(10))
    assert np.allclose(v, 1.0)


def test_more_load_lowers_voltage():
    low = solve_exact(*spread(100)).min()
    high = solve_exact(*spread(300)).min()
    assert high < low < 1.0


def test_solar_raises_voltage():
    p, q = spread(100)
    assert solve_exact(p - 50, q).max() > solve_exact(p, q).max()


def test_fast_close_to_exact():
    p, q = spread(250, share=0.4)
    assert np.max(np.abs(solve_fast(p, q) - solve_exact(p, q))) < 0.01


def test_transformer_loading():
    assert round(transformer_loading_pct(250)) == 105     # 250 kW at 0.95 pf


def test_essential_tier_is_safe_and_full_load_on_battery_is_not():
    rows, _ = feeder_scenarios(demand_kw=250, shifted_demand_kw=220,
                               essential_kw=60, battery_kw=100)
    by_name = {r["Scenario"]: r for r in rows}
    assert by_name["Cut: battery serves the essential tier only"]["Within limits?"] == "yes"
    assert by_name["Cut: battery tries to serve everything (not done)"]["Within limits?"] == "NO"
    assert by_name["Evening peak after load shifting"]["Within limits?"] == "yes"


def test_screen_misses_nothing():
    assert benchmark(n=500)["violations_missed_by_screen"] == 0


def test_lower_load_means_lower_losses():
    assert feeder_losses_kw(0) == 0
    assert feeder_losses_kw(220) < feeder_losses_kw(250)


def test_messages():
    assert "6:30–9:30" in alert_text(3, "English")
    assert "৬:৩০–৯:৩০" in alert_text(3, "বাংলা (Bengali)")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("OK: all twin checks passed")