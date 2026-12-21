import streamlit as st
import pandas as pd
from sim import run_year_simulationV2, simulate_evening

st.title("ResiliGrid demo")

battery = st.slider("Battery size (kWh)", 0, 500, 200)
chance = st.slider("How often the grid is cut", 0.0, 1.0, 0.30)
essential = st.slider("Essential load (kW)", 50, 250, 60)

without, with_, reduction = run_year_simulationV2(
    battery_kwh=battery,
    battery_kw=100,
    cut_chance=chance,
    essential=essential,
)

st.subheader("One year")
st.metric("Dark hours WITHOUT ResiliGrid", without)
st.metric("Dark hours WITH ResiliGrid", with_)
st.metric("Reduction in dark hours (%)", reduction)

table = pd.DataFrame({"Baseline": [without], "ResiliGrid": [with_]},
                     index=["Outage hours"])
st.table(table)
st.bar_chart({"Without": [without], "With": [with_]})

st.subheader("One bad evening")
cut = st.slider("Cut length (hours)", 1, 4, 3)
df = simulate_evening(
    cut_hours=cut,
    battery_kwh=battery,
    battery_kw=100,
    essential=essential,
)
st.line_chart(df.set_index("time")[["Without ResiliGrid (kW)", "With ResiliGrid (kW)"]])
st.line_chart(df.set_index("time")[["Battery left (kWh)"]])