# ResiliGrid: prototype (Schneider Yuva Yodha 2026, Track 3)

Keeps lights, fans and fridges on in a low-income neighbourhood when the grid
is cut in the evening. One 250 kVA transformer area (about 300 homes + 40 shops)
is simulated for one year in 15-minute steps.

## Run it
```
pip install -r requirements.txt
python test_sim.py            # engine self-checks, prints OK
python test_twin.py           # feeder-check self-checks, prints OK
python run_experiments.py     # writes the sensitivity tables to results/
python run_twin_benchmark.py  # writes the feeder-check results to results/
streamlit run app.py          # opens the dashboard at localhost:8501
```

## How it works
1. **Baseline:** during a cut, the whole area is dark.
2. **ResiliGrid:** a shared battery (200 kWh, 100 kW) keeps the *essential*
   load on (lights, fans, fridge, phone charging). The sun refills 150 kWh a day.
3. **Load shifting:** when the day-ahead forecast catches a shortfall
   (85% of the time), flexible loads (30 kW: pumps, e-rickshaw chargers)
   run in the afternoon instead, so that energy is deferred, not lost.
   Sudden equipment faults cannot be forecast, so nothing is shifted for them.

## Files
- `sim.py`: the engine (`simulate_evening`, `run_year_full`, `run_year_simulationV2`)
- `app.py`: Streamlit dashboard
- `messages.py`: SMS/IVR alert texts (English, Bengali, Hindi draft)
- `twin.py`: feeder check (exact AC solver, fast linearised check, scenarios, speed test)
- `test_twin.py`, `run_twin_benchmark.py`: checks and saved results for the feeder check
- `run_experiments.py`: sensitivity tables, saved as CSV in `results/`
- `test_sim.py`: self-checks

## Assumptions (all can be changed in `sim.py` or in the sliders)
| Setting | Value | Note |
|---|---|---|
| Essential load | 60 kW | to be confirmed by the electrical teammate; see sensitivity table |
| Battery | 200 kWh, 100 kW | |
| Shortfall evenings | 30% of days, 1 to 4 h | |
| Equipment faults | 12% of days, 1 to 4 h | |
| Sun refill | 150 kWh/day | |
| Flexible load | 30 kW | |
| Forecast accuracy | 85% | |

## Results (default settings, seed 42)
See `results/headline.csv` and the two sensitivity CSVs. An "outage hour" means
a 15-minute step where the *essential* load is not fully served.

## Feeder check (`twin.py`)
A small model of the low-voltage feeder behind the transformer (one of 4 equal
outgoing feeders, 10 buses, 300 m, illustrative cable data). It checks that
each plan keeps voltages inside 0.95 to 1.05 p.u. and stays inside the
transformer (250 kVA) and battery (100 kW) ratings.
- **Exact solver:** backward/forward sweep, the standard exact AC solution for a radial feeder.
- **Fast check:** linearised DistFlow, one matrix product for a whole batch of
  scenarios. Anything it flags as close to a limit is re-checked with the exact solver.
- On 2,000 random evenings the fast check is roughly 150 to 200 times faster
  per scenario (measured on a laptop, in Python), with a largest voltage error of
  about 0.003 p.u. and no violation missed. Run `python run_twin_benchmark.py` to reproduce.
- What it shows: with the default settings, the evening peak of 250 kW loads the
  transformer to 105%. Load shifting brings it to 93%. The essential tier on the
  battery stays well inside the voltage band and the battery rating, while trying
  to serve the full load from the battery would need 250% of its rating.

## Honest limits
- This is a simplified energy model, not a full power-flow model.
- Outage hours are counted for the essential tier only. Non-essential load is
  still shed during a cut.
- The deck's figures were design targets. This prototype reproduces them from
  the stated model, and the sensitivity tables show where they hold.
- The fast check is a linearised solver, **not** the physics-informed graph neural
  network (PI-GNN) from the deck. The PI-GNN is the next sprint.
- Feeder cable data and the even load spread are assumptions, to be confirmed
  by the electrical teammate.
- The Hindi alert is a draft and needs a native speaker's check.