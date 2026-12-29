"""ResiliGrid feeder check (the 'feeder twin' of the architecture slide).

A small radial low-voltage feeder behind the 250 kVA transformer:
    transformer -- bus 1 -- bus 2 -- ... -- bus 10      (loads sit on the buses)

Two solvers, both pure numpy:
  * solve_exact: backward/forward sweep, the classic exact AC solver for a
                 radial feeder (the slow, trusted reference).
  * solve_fast:  linearised DistFlow, a closed-form matrix product that
                 checks a whole batch of scenarios at once.

The fast solver is NOT the physics-informed graph neural network (PI-GNN) of
the deck. It sits in the same place in the architecture and answers the same
question ("is every voltage inside 0.95 to 1.05 p.u.?") quickly, so the
PI-GNN stays a next-sprint item. Anything the fast solver flags as risky is
re-checked with the exact solver (the 'safety check').

Units: per-unit on 250 kVA and 0.415 kV. Loads in kW / kvar, positive = load,
negative = generation (rooftop solar).

ILLUSTRATIVE FEEDER DATA, to be confirmed by the electrical teammate:
  the transformer has 4 equal outgoing LT feeders; we model one of them
  (25% of the load): 10 segments x 30 m of overhead cable (300 m),
  R = 0.44 and X = 0.08 ohm/km, load spread evenly over its buses,
  power factor 0.95.
"""

import time

import numpy as np

S_BASE_KVA = 250.0
V_BASE_KV = 0.415
Z_BASE_OHM = V_BASE_KV ** 2 / (S_BASE_KVA / 1000.0)    # kV^2 / MVA = ohm

N_BUSES = 10          # load buses (bus 0 is the transformer secondary)
SEGMENT_KM = 0.03
N_FEEDERS = 4         # outgoing LT feeders on the transformer
FEEDER_SHARE = 1.0 / N_FEEDERS
R_OHM_KM = 0.44
X_OHM_KM = 0.08
POWER_FACTOR = 0.95
V_MIN, V_MAX = 0.95, 1.05   # allowed voltage band (p.u.)

R_PU = np.full(N_BUSES, R_OHM_KM * SEGMENT_KM / Z_BASE_OHM)
X_PU = np.full(N_BUSES, X_OHM_KM * SEGMENT_KM / Z_BASE_OHM)
_TAN = np.tan(np.arccos(POWER_FACTOR))

# matrices for the linearised solver: coefficient of load j on the V^2 drop at bus i
_IDX = np.minimum.outer(np.arange(N_BUSES), np.arange(N_BUSES))
MR = np.cumsum(R_PU)[_IDX]
MX = np.cumsum(X_PU)[_IDX]


def spread(total_kw, share=FEEDER_SHARE):
    """Take the modelled feeder's share of the transformer load and spread it
    evenly over its buses. Returns (p_kw, q_kvar)."""
    p = np.full(N_BUSES, total_kw * share / N_BUSES)
    return p, p * _TAN


def solve_exact(p_kw, q_kvar, v_slack=1.0, tol=1e-10, max_iter=100):
    """Exact AC voltages (p.u.) for one scenario. Returns array of length N+1
    (bus 0 first). Backward/forward sweep."""
    s = (np.asarray(p_kw) + 1j * np.asarray(q_kvar)) / S_BASE_KVA
    z = R_PU + 1j * X_PU
    v = np.full(N_BUSES, v_slack, dtype=complex)
    for _ in range(max_iter):
        i_load = np.conj(s / v)
        i_branch = np.cumsum(i_load[::-1])[::-1]       # current in each line
        v_new = v_slack - np.cumsum(z * i_branch)
        if np.max(np.abs(v_new - v)) < tol:
            v = v_new
            break
        v = v_new
    return np.concatenate(([v_slack], np.abs(v)))


def solve_fast(p_kw, q_kvar):
    """Linearised DistFlow voltages (p.u.). Accepts one scenario (N,) or a
    batch (S, N). Returns (N+1,) or (S, N+1) with bus 0 first."""
    p = np.asarray(p_kw, dtype=float) / S_BASE_KVA
    q = np.asarray(q_kvar, dtype=float) / S_BASE_KVA
    v2 = 1.0 - 2.0 * (p @ MR + q @ MX)
    v = np.sqrt(np.maximum(v2, 0.0))
    if v.ndim == 1:
        return np.concatenate(([1.0], v))
    return np.hstack([np.ones((v.shape[0], 1)), v])


def feeder_losses_kw(total_kw, share=FEEDER_SHARE):
    """Copper (I^2 R) losses in the low-voltage feeders, in kW, for a total
    transformer load. Uses the exact solution of the modelled feeder and
    scales it to all N_FEEDERS equal feeders."""
    p, q = spread(total_kw, share)
    s = (p + 1j * q) / S_BASE_KVA
    z = R_PU + 1j * X_PU
    v = np.ones(N_BUSES, dtype=complex)
    for _ in range(100):
        i_branch = np.cumsum(np.conj(s / v)[::-1])[::-1]
        v_new = 1.0 - np.cumsum(z * i_branch)
        done = np.max(np.abs(v_new - v)) < 1e-10
        v = v_new
        if done:
            break
    i_branch = np.cumsum(np.conj(s / v)[::-1])[::-1]
    loss_pu = np.sum(R_PU * np.abs(i_branch) ** 2)
    return float(loss_pu * S_BASE_KVA * (1.0 / share))


def transformer_loading_pct(total_kw):
    """Transformer loading (% of 250 kVA) for a total load in kW."""
    return 100.0 * (total_kw / POWER_FACTOR) / S_BASE_KVA


# ---------------------------------------------------------------------------
# Scenarios shown on the dashboard
# ---------------------------------------------------------------------------
def feeder_scenarios(demand_kw=250.0, shifted_demand_kw=220.0,
                     essential_kw=60.0, battery_kw=100.0):
    """Check four evenings with the exact solver.

    Returns (table, profiles): a list of dict rows and a dict of
    {scenario name: voltage array} for plotting.
    """
    cases = [
        ("Evening peak, grid supplies everything", demand_kw, "Grid", 250.0),
        ("Evening peak after load shifting", shifted_demand_kw, "Grid", 250.0),
        ("Cut: battery serves the essential tier only", essential_kw,
         "Battery", battery_kw),
        ("Cut: battery tries to serve everything (not done)", demand_kw,
         "Battery", battery_kw),
    ]
    rows, profiles = [], {}
    for name, load, source, limit in cases:
        p, q = spread(load)
        v = solve_exact(p, q)
        vmin = float(v.min())
        if source == "Grid":
            loading = transformer_loading_pct(load)      # % of 250 kVA
            limit_text = "transformer 250 kVA"
        else:
            loading = 100.0 * load / limit               # % of battery kW
            limit_text = f"battery {limit:g} kW"
        ok = (vmin >= V_MIN) and (loading <= 100.0)
        rows.append({
            "Scenario": name,
            "Load (kW)": round(load, 1),
            "Lowest voltage (p.u.)": round(vmin, 3),
            "Voltage in 0.95-1.05?": "yes" if vmin >= V_MIN else "NO",
            "Loading": f"{loading:.0f}% of {limit_text}",
            "Feeder losses (kW)": round(feeder_losses_kw(load), 2),
            "Within limits?": "yes" if ok else "NO",
        })
        profiles[name] = v
    return rows, profiles


# ---------------------------------------------------------------------------
# Speed and accuracy test
# ---------------------------------------------------------------------------
def benchmark(n=2000, seed=0, margin=0.01):
    """Compare the two solvers on n random scenarios (transformer load 40-300 kW,
    modelled feeder taking 15-50% of it, some scenarios with rooftop solar). Reports measured speed, accuracy and the result of the
    'screen with fast, confirm risky ones with exact' safety check."""
    rng = np.random.default_rng(seed)
    total = rng.uniform(40, 300, size=n)               # transformer load, kW
    feeder_share = rng.uniform(0.15, 0.50, size=n)     # uneven split between feeders
    split = rng.dirichlet(np.ones(N_BUSES), size=n)    # how it spreads over buses
    p = (total * feeder_share)[:, None] * split
    q = p * _TAN
    has_pv = rng.random(n) < 0.3                       # 30% of scenarios have solar
    pv = rng.uniform(0, 150, size=n) * has_pv * feeder_share
    p = p - pv[:, None] * rng.dirichlet(np.ones(N_BUSES), size=n)

    t0 = time.perf_counter()
    v_exact = np.array([solve_exact(p[i], q[i]) for i in range(n)])
    t_exact = time.perf_counter() - t0

    t0 = time.perf_counter()
    v_fast = solve_fast(p, q)
    t_fast = time.perf_counter() - t0

    err = np.abs(v_fast - v_exact)

    # safety check: fast screen, exact re-check of anything near a limit
    t0 = time.perf_counter()
    v_screen = solve_fast(p, q)
    risky = (v_screen.min(axis=1) < V_MIN + margin) | (v_screen.max(axis=1) > V_MAX - margin)
    for i in np.flatnonzero(risky):
        solve_exact(p[i], q[i])
    t_hybrid = time.perf_counter() - t0

    truly_bad = (v_exact.min(axis=1) < V_MIN) | (v_exact.max(axis=1) > V_MAX)
    missed = int(np.sum(truly_bad & ~risky))

    return {
        "scenarios": n,
        "exact_ms_per_scenario": 1000 * t_exact / n,
        "fast_ms_per_scenario": 1000 * t_fast / n,
        "speedup": t_exact / t_fast if t_fast > 0 else float("inf"),
        "max_voltage_error_pu": float(err.max()),
        "mean_voltage_error_pu": float(err.mean()),
        "scenarios_with_violation": int(truly_bad.sum()),
        "flagged_for_exact_recheck": int(risky.sum()),
        "violations_missed_by_screen": missed,
        "hybrid_speedup": t_exact / t_hybrid if t_hybrid > 0 else float("inf"),
    }


if __name__ == "__main__":
    rows, _ = feeder_scenarios()
    for r in rows:
        print(r)
    print()
    for k, v in benchmark().items():
        print(k, v if not isinstance(v, float) else round(v, 5))