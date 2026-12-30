# ResiliGrid: prototype (Schneider Yuva Yodha 2026, Track 3)

Keeps lights, fans and fridges on in a low-income neighbourhood when the grid
is cut in the evening. One 250 kVA transformer area (about 300 homes + 40 shops)
is simulated for one year in 15-minute steps.

Live repo: https://github.com/Prkarz/ResiliGrid

## Run it
```
pip install -r requirements.txt
python test_sim.py            # engine self-checks, prints OK
python test_twin.py           # feeder-check self-checks, prints OK
python run_experiments.py     # writes the sensitivity tables to results/
python run_twin_benchmark.py  # writes the feeder-check results to results/
streamlit run app.py          # opens the dashboard at localhost:8501
```

## Baseline and metric (defined)
- **Baseline = no ResiliGrid.** During any cut the whole area has no power.
  Both runs use the same random cuts (fixed seed 42), so the comparison is fair.
- **Outage hour** = a 15-minute step in which the *essential* load (lights, fans,
  fridge, phone charging) is not fully served. Non-essential load is still shed
  during a cut, and is reported separately as unserved energy.

## How it works
1. **Essential tier on a shared battery** (200 kWh, 100 kW). The sun refills 150 kWh a day.
2. **Load shifting:** when the day-ahead forecast catches a shortfall (85% of the
   time), flexible loads (30 kW: pumps, e-rickshaw chargers) run in the afternoon
   instead, so that energy is deferred, not lost. Sudden equipment faults cannot
   be forecast, so nothing is shifted for them.
3. **Feeder check:** a small model of the low-voltage feeder confirms each plan
   stays inside voltage, transformer and battery limits.

## Files
- `sim.py`: the engine (`simulate_evening`, `run_year_full`, `run_year_simulationV2`)
- `app.py`: Streamlit dashboard
- `messages.py`: SMS/IVR alert texts (English, Bengali, Hindi draft)
- `twin.py`: feeder check (exact AC solver, fast linearised check, losses, scenarios, speed test)
- `run_experiments.py`, `run_twin_benchmark.py`: save the result tables as CSV in `results/`
- `test_sim.py`, `test_twin.py`: self-checks

## Assumptions (change them in `sim.py` or with the sliders)
| Setting | Value | Note |
|---|---|---|
| Essential load | 60 kW | to be confirmed by the electrical teammate; see sensitivity table |
| Battery | 200 kWh, 100 kW | |
| Shortfall evenings | 30% of days, 1 to 4 h | |
| Equipment faults | 12% of days, 1 to 4 h | |
| Sun refill | 150 kWh/day | |
| Flexible load | 30 kW | |
| Forecast accuracy | 85% | |
| Feeder | 1 of 4 equal LT feeders, 10 buses, 300 m, 0.44 + j0.08 ohm/km | illustrative |

## Results (default settings, seed 42)
| Metric | Without ResiliGrid | With ResiliGrid |
|---|---|---|
| Outage hours a year | 372 | 43.8 (**-88%**) |
| Unserved energy | 93.0 MWh | 66.2 MWh (+ 7.0 MWh deferred by shifting) |
| Evening peak (shifted days) | 250 kW | 220 kW |
| Transformer loading at peak | 105% | 93% |
| Feeder copper losses at peak | 5.35 kW | 4.12 kW (-23%) |

About 95% needs an essential tier of about 51 kW, or a battery of 250 to 300 kWh.
Full tables: `results/`.

## Relationship to the pitch deck
The submitted deck states design targets (594 to 32 outage hours, -95%, and
others). This prototype reproduces results from the stated model above. Figures
that the prototype does not produce (for example 94.7% supply in intermittency
windows and 95% of fault hours on the essential tier) remain design targets.

## Feeder check (`twin.py`)
- **Exact solver:** backward/forward sweep, the standard exact AC solution for a radial feeder.
- **Fast check:** linearised DistFlow, one matrix product for a whole batch of
  scenarios. Anything it flags as close to a limit is re-checked with the exact solver.
- On 2,000 random evenings the fast check is about 30 times faster per
  scenario (measured on a laptop, in Python; the speed varies by computer), with
  a largest voltage error of about 0.003 p.u. and no violation missed.
- With default settings, the 250 kW evening peak loads the transformer to 105%.
  Load shifting brings it to 93%. The essential tier on the battery stays well
  inside the voltage band and battery rating; serving the full load from the
  battery would need 250% of its rating.

## Honest limits
- A simplified energy model, not a full power-flow model.
- The fast check is a linearised solver, **not** the physics-informed graph neural
  network (PI-GNN) from the deck. The PI-GNN is the next sprint.
- Feeder cable data and the even load spread are assumptions, to be confirmed
  by the electrical teammate.
- The Hindi alert is a draft and needs a native speaker's check.
- Forecasting, dispatch optimiser, copilot, settlement ledger and the operator
  app are designed (see deck) but not built.