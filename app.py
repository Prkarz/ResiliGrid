"""ResiliGrid dashboard.  Run:  python -m streamlit run app.py

Every result on this page comes from sim.py or the CSV files in results/.
The only typed-in figures are the deck's own claims (DECK) and the sample
credit message in messages.py.
"""
from pathlib import Path

import pandas as pd
import streamlit as st

from messages import CREDIT_MESSAGE, LANGUAGES, alert_text
from sim import run_year_full, simulate_evening
from twin import V_MAX, V_MIN, benchmark, feeder_scenarios

RESULTS = Path(__file__).parent / "results"
BATTERY_KW = 100
FORECAST_ACCURACY = 0.85
BLUE, ORANGE = "#2a78d6", "#eb6834"

# What the submitted deck claims
DECK = {
    "Outage hours": "594 → 32",
    "Reduction": "95%",
    "Unserved energy": "122.4 → 27.6 MWh",
    "Evening peak": "286 → 238 kW",
}


@st.cache_data
def year_results(**settings):
    return run_year_full(**settings)


@st.cache_data
def speed_test():
    return benchmark()


@st.cache_data
def load_csv(name):
    return pd.read_csv(RESULTS / name)


st.set_page_config(page_title="ResiliGrid", page_icon="⚡", layout="wide")

# --- 1. Title ---------------------------------------------------------------
st.title("⚡ ResiliGrid")
st.write("Keeps lights, fans and fridges on in a low-income neighbourhood when "
         "the grid is cut in the evening. One transformer area (about 300 homes "
         "and 40 shops), simulated for a year in 15-minute steps.")

# --- 2. Sidebar -------------------------------------------------------------
with st.sidebar:
    st.header("Settings")
    battery = st.slider("Battery size (kWh)", 0, 500, 200)
    chance = st.slider("Share of days with an evening shortfall", 0.0, 1.0, 0.30)
    essential = st.slider("Essential load (kW)", 50, 250, 60)
    cut = st.slider("Cut length for 'One bad evening' (hours)", 1, 4, 3)
    offline = st.checkbox("Cloud disconnected")
    st.caption("Equipment faults (12% of days) are always included, so some cuts "
               "remain even with the shortfall slider at 0.")

if offline:
    st.warning("Offline mode: battery and essential tier keep running; "
               "forecast-based load shifting is paused.", icon="📡")
if essential > BATTERY_KW:
    st.info(f"The battery can deliver at most {BATTERY_KW} kW, so an essential "
            f"load of {essential} kW is never fully served during a cut.")

# --- 3. Year results --------------------------------------------------------
year = year_results(
    battery_kwh=battery,
    battery_kw=BATTERY_KW,
    cut_chance=chance,
    essential=essential,
    forecast_accuracy=0.0 if offline else FORECAST_ACCURACY,
)

st.header("One year")
a, b, c = st.columns(3)
a.metric("Outage hours without ResiliGrid", f"{year['outage_hours_baseline']:g} h")
b.metric("Outage hours with ResiliGrid", f"{year['outage_hours_resiligrid']:g} h")
c.metric("Reduction in outage hours", f"{year['outage_reduction_pct']:.2f}%")

a, b, c = st.columns(3)
a.metric("Unserved energy without ResiliGrid", f"{year['unserved_mwh_baseline']:.2f} MWh")
b.metric("Unserved energy with ResiliGrid", f"{year['unserved_mwh_resiligrid']:.2f} MWh")
c.metric("Energy deferred by load shifting" + (" (paused)" if offline else ""),
         f"{year['shifted_mwh']:.2f} MWh")

a, b, c = st.columns(3)
a.metric("Evening peak without ResiliGrid", f"{year['evening_peak_baseline_kw']:g} kW")
b.metric("Evening peak with load shifting" + (" (paused)" if offline else ""),
         f"{year['evening_peak_resiligrid_kw']:g} kW")
c.metric("Days with a cut", year["cut_days"])
st.caption("An outage hour is time when the essential load is not fully served. "
           "The lower evening peak applies on days when the shortfall was forecast "
           "and flexible load was moved to the afternoon.")

st.subheader("Deck vs prototype")
head = load_csv("headline.csv").iloc[0]
prototype = {
    "Outage hours": f"{head['outage_hours_baseline']:g} → {head['outage_hours_resiligrid']:g}",
    "Reduction": f"{head['outage_reduction_pct']:.0f}%",
    "Unserved energy": f"{head['unserved_mwh_baseline']:.1f} → "
                       f"{head['unserved_mwh_resiligrid']:.1f} MWh",
    "Evening peak": f"{head['evening_peak_baseline_kw']:g} → "
                    f"{head['evening_peak_resiligrid_kw']:g} kW",
}
st.table(pd.DataFrame({"Deck": DECK, "Prototype": prototype}).rename_axis("Metric"))
st.caption("Deck figures were design targets; the prototype reproduces results from "
           "a stated model. See sensitivity charts. The prototype column uses the "
           "default settings and does not move with the sliders.")

# --- 4. One bad evening -----------------------------------------------------
st.header("One bad evening")
evening = simulate_evening(cut_hours=cut, battery_kwh=battery,
                           battery_kw=BATTERY_KW, essential=essential)
in_cut = evening["Without ResiliGrid (kW)"] == 0
served = evening.loc[in_cut, "With ResiliGrid (kW)"] >= essential
served_hours = served.sum() * cut / len(served)
st.write(f"Grid cut from 18:30 for {cut} h, starting with a full battery: essential "
         f"load fully served for **{served_hours:g} of {cut} h**.")

left, right = st.columns(2)
with left:
    st.markdown("**Power delivered to the neighbourhood**")
    st.line_chart(evening, x="time",
                  y=["Without ResiliGrid (kW)", "With ResiliGrid (kW)"],
                  x_label="Time", y_label="kW", color=[ORANGE, BLUE])
with right:
    st.markdown("**Energy left in the battery**")
    st.line_chart(evening, x="time", y="Battery left (kWh)",
                  x_label="Time", y_label="kWh", color=BLUE)

# --- 5. Sensitivity charts --------------------------------------------------
st.header("Why 60 kW, and how big a battery?")
ess = load_csv("essential_sensitivity.csv")
bat = load_csv("battery_sensitivity.csv")
TARGET = 95  # the deck's reduction claim, in percent

left, right = st.columns(2)
with left:
    st.markdown("**Outage hours vs essential load** (200 kWh battery)")
    st.line_chart(ess, x="essential_kw", y="outage_hours_resiligrid",
                  x_label="Essential load (kW)",
                  y_label="Outage hours a year, with ResiliGrid", color=BLUE)
    ok = ess.loc[ess["outage_reduction_pct"] >= TARGET, "essential_kw"]
    if not ok.empty:
        st.caption(f"The deck's {TARGET}% reduction needs an essential load of "
                   f"about {ok.max()} kW or less.")
with right:
    st.markdown("**Outage hours vs battery size** (60 kW essential load)")
    st.line_chart(bat, x="battery_kwh", y="outage_hours_resiligrid",
                  x_label="Battery size (kWh)",
                  y_label="Outage hours a year, with ResiliGrid", color=BLUE)
    ok = bat.loc[bat["outage_reduction_pct"] >= TARGET, "battery_kwh"]
    short = bat.loc[bat["outage_reduction_pct"] < TARGET, "battery_kwh"]
    if not ok.empty and not short.empty:
        st.caption(f"The deck's {TARGET}% reduction needs a battery of about "
                   f"{short.max()} to {ok.min()} kWh.")
with st.expander("See the numbers behind these charts"):
    columns = ["outage_hours_resiligrid", "outage_reduction_pct"]
    left, right = st.columns(2)
    left.dataframe(ess[["essential_kw"] + columns], hide_index=True)
    right.dataframe(bat[["battery_kwh"] + columns], hide_index=True)

# --- 5b. Feeder check --------------------------------------------------------
st.header("Is the plan safe for the wires?")
st.write("A small model of the low-voltage feeder behind the transformer checks "
         "that each plan keeps voltages inside 0.95 to 1.05 p.u. and stays within "
         "the transformer and battery ratings.")
rows, profiles = feeder_scenarios(
    demand_kw=year["evening_peak_baseline_kw"],
    shifted_demand_kw=year["evening_peak_resiligrid_kw"],
    essential_kw=essential,
    battery_kw=BATTERY_KW,
)
st.dataframe(pd.DataFrame(rows).set_index("Scenario"))
profile = pd.DataFrame(profiles)
profile.index.name = "Bus (0 = transformer)"
profile["Lower limit 0.95"] = V_MIN
profile["Upper limit 1.05"] = V_MAX
st.line_chart(profile.reset_index(), x="Bus (0 = transformer)",
              y_label="Voltage (p.u.)")
st.caption("Illustrative feeder: one of 4 equal outgoing feeders, 10 buses over "
           "300 m. Cable data and the even load spread are assumptions to be "
           "confirmed by the electrical teammate. The deck's physics-informed "
           "graph neural network (PI-GNN) is the next sprint; this exact "
           "backward/forward-sweep check is what it would be compared against.")

with st.expander("Speed test: exact solver vs fast check"):
    st.write("Two solvers on 2,000 random evenings (some with rooftop solar): "
             "the exact AC solver, and a fast linearised check that handles "
             "all of them in one step. Anything the fast check flags as close "
             "to a limit is re-checked with the exact solver.")
    if st.button("Run speed test"):
        r = speed_test()
        a, b, c = st.columns(3)
        a.metric("Exact solver", f"{r['exact_ms_per_scenario']:.3f} ms each")
        b.metric("Fast check", f"{r['fast_ms_per_scenario']:.4f} ms each")
        c.metric("Speed-up", f"{r['speedup']:.0f}x")
        a, b, c = st.columns(3)
        a.metric("Largest voltage error", f"{r['max_voltage_error_pu']:.4f} p.u.")
        b.metric("Flagged for exact re-check",
                 f"{r['flagged_for_exact_recheck']} of {r['scenarios']}")
        c.metric("Violations missed", r["violations_missed_by_screen"])
        st.caption(f"Screen plus re-check is {r['hybrid_speedup']:.1f}x faster than "
                   "using the exact solver on everything. Times are measured on "
                   "this computer, in Python, and will differ on another machine.")

# --- 6. Message mock --------------------------------------------------------
st.header("What residents receive")
st.caption("Mock text for SMS, or read aloud on an IVR call. Nothing is actually sent.")
if offline:
    st.info("The day-ahead alert needs the cloud forecast, so it is paused while "
            "the cloud is disconnected.")
else:
    language = st.selectbox("Language", LANGUAGES)
    st.markdown("**Preview message**")
    st.success(alert_text(cut, language), icon="💬")
    if served_hours < cut:
        st.warning("With these settings the battery cannot carry the essential load "
                   "for the whole cut, so 'lights and fans stay on' would not hold.")
st.markdown("**Credit message**")
st.success(CREDIT_MESSAGE, icon="💬")
st.caption("Sample amounts for illustration, not a simulation result.")

# --- 7. Assumptions ---------------------------------------------------------
with st.expander("Assumptions (default settings)"):
    st.markdown("""
- Essential load: 60 kW
- Battery: 200 kWh, 100 kW
- Shortfalls: 30% of days, 1 to 4 hours
- Equipment faults: 12% of days, 1 to 4 hours
- Sun refill: 150 kWh a day
- Flexible load: 30 kW
- Forecast accuracy: 85%

Essential load to be confirmed by the electrical teammate.
""")