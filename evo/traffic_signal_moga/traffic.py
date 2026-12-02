"""Queue-based traffic simulator for a grid of signalised intersections.

Every intersection has four approaches and two signal phases. A whole
population of signal plans is simulated at once with NumPy arrays.
See MODEL.md for the equations and the source of each assumption.
"""
import numpy as np

# Network
ROWS, COLS = 3, 3
NODES = ROWS * COLS
LINKS = 4 * NODES                # one incoming approach per direction per node
HEADINGS = [(1, 0), (-1, 0), (0, 1), (0, -1)]    # S-bound, N-bound, E-bound, W-bound
STRAIGHT, TURN = 0.8, 0.1        # share going straight, and share per turn side
ROW_GAP_KM = [0.29, 0.41]        # block lengths are unequal, as in a real city
COL_GAP_KM = [0.34, 0.47]
SPEED_KM_S = 0.015               # 54 km/h

# Signal limits (seconds)
CYCLE_MIN, CYCLE_MAX = 40, 120
GREEN_MIN = 10
LOST = 4                         # amber + all-red after each phase

# Simulation (seconds)
DEMAND_TIME = 1800               # vehicles enter during this time
CLEAR_TIME = 300                 # extra time for queues to discharge
SATURATION = 0.5                 # discharge rate in veh/s per approach
DISPERSION, TRAVEL_FACTOR = 0.35, 0.8            # Robertson platoon model

# Assumed per-vehicle rates. Calibrate these with local fleet data.
FUEL_IDLE, FUEL_STOP, FUEL_KM = 0.00028, 0.012, 0.07     # L/s, L/stop, L/km
NOX_IDLE, NOX_STOP, NOX_KM = 0.0008, 0.06, 0.4           # g/s, g/stop, g/km
CO2_PER_LITRE = 2.31                                     # kg/L for petrol

OBJECTIVES = ["Congestion (veh)", "Waiting (s/veh)", "Fuel (mL/veh)", "NOx (g/veh)"]

# Search space: one shared cycle, then N-S green share and offset share per node.
# Signals must share a cycle, otherwise their offsets drift and coordination is lost.
LOW = np.array([CYCLE_MIN] + [0.0, 0.0] * NODES, dtype=float)
HIGH = np.array([CYCLE_MAX] + [1.0, 1.0] * NODES, dtype=float)


def link_id(row, col, direction):
    return 4 * (row * COLS + col) + direction


def build_routing():
    """Return R where R[a, b] is the share of link a's outflow entering link b."""
    routing = np.zeros((LINKS, LINKS))
    for row in range(ROWS):
        for col in range(COLS):
            for d in range(4):
                for h, (dr, dc) in enumerate(HEADINGS):
                    is_turn = h // 2 != d // 2
                    if h != d and not is_turn:
                        continue                 # no U-turns
                    r, c = row + dr, col + dc
                    if 0 <= r < ROWS and 0 <= c < COLS:
                        share = STRAIGHT if h == d else TURN
                        routing[link_id(row, col, d), link_id(r, c, h)] = share
    return routing


def build_demand():
    """Return external arrivals in veh/s; the east-west arterial is the busiest."""
    rng = np.random.default_rng(42)
    base = [0.13, 0.11, 0.21, 0.17]              # by travel direction
    demand = np.zeros(LINKS)
    for row in range(ROWS):
        for col in range(COLS):
            entry = [row == 0, row == ROWS - 1, col == 0, col == COLS - 1]
            for d in range(4):
                if entry[d]:
                    demand[link_id(row, col, d)] = base[d] * rng.uniform(0.85, 1.15)
    return demand


def build_link_lengths():
    """Return the length in km of the road segment leading into each link."""
    km = np.zeros(LINKS)
    for row in range(ROWS):
        for col in range(COLS):
            if row > 0:
                km[link_id(row, col, 0)] = ROW_GAP_KM[row - 1]
            if row < ROWS - 1:
                km[link_id(row, col, 1)] = ROW_GAP_KM[row]
            if col > 0:
                km[link_id(row, col, 2)] = COL_GAP_KM[col - 1]
            if col < COLS - 1:
                km[link_id(row, col, 3)] = COL_GAP_KM[col]
    return km


def build_feeders(routing):
    """Return the feeder links of each link and their shares (at most 3 each)."""
    feeders = np.zeros((LINKS, 3), dtype=int)
    shares = np.zeros((LINKS, 3))
    for link in range(LINKS):
        sources = np.flatnonzero(routing[:, link])
        feeders[link, :len(sources)] = sources
        shares[link, :len(sources)] = routing[sources, link]
    return feeders, shares


ROUTING = build_routing()
FEEDERS, FEEDER_SHARES = build_feeders(ROUTING)
DEMAND = build_demand()
LINK_KM = build_link_lengths()
FREE_TIME = LINK_KM / SPEED_KM_S
DELAY = np.maximum(np.rint(TRAVEL_FACTOR * FREE_TIME).astype(int), 1)
SMOOTHING = 1 / (1 + DISPERSION * TRAVEL_FACTOR * FREE_TIME)
BUFFER = DELAY.max() + 1
# Steady-state flow per link: flow = demand + flow @ ROUTING
LINK_FLOW = np.linalg.solve(np.eye(LINKS) - ROUTING.T, DEMAND)


def decode(x):
    """Turn genes into whole-second green, cycle and offset arrays."""
    cycle = np.rint(x[:, :1])
    usable = cycle - 2 * LOST
    green_ns = np.clip(np.rint(x[:, 1::2] * usable), GREEN_MIN, usable - GREEN_MIN)
    green_ew = usable - green_ns
    offset = np.rint(x[:, 2::2] * cycle)
    return green_ns, green_ew, cycle, offset


def simulate(x, scale=1.0, seed=None, return_trace=False):
    """Simulate plans x (shape: plans, genes) and return objectives (plans, 4).

    scale multiplies demand. A seed switches arrivals from fluid to Poisson.
    return_trace also returns total queued vehicles for each second.
    """
    # ponytail: point queues ignore spillback, add link storage limits for gridlock studies
    green_ns, green_ew, cycle, offset = decode(x)
    plans = len(x)
    rng = None if seed is None else np.random.default_rng(seed)

    queue = np.zeros((plans, LINKS))
    in_transit = np.zeros((BUFFER, plans, LINKS))
    platoon = np.zeros((plans, LINKS))
    link_index = np.arange(LINKS)
    peak = np.zeros((plans, LINKS))
    wait = stops = km = 0.0
    entered = 0.0
    trace = []

    for t in range(DEMAND_TIME + CLEAR_TIME):
        phase = (t + offset) % cycle
        ns = phase < green_ns
        ew = (phase >= green_ns + LOST) & (phase < green_ns + LOST + green_ew)
        green = np.stack([ns, ns, ew, ew], axis=2).reshape(plans, LINKS)

        platoon += SMOOTHING * (in_transit[t % BUFFER] - platoon)
        arrivals = platoon
        if t < DEMAND_TIME:
            external = DEMAND * scale
            if rng is not None:
                external = rng.poisson(external).astype(float)
            arrivals = arrivals + external
            entered += external.sum()

        stops = stops + (arrivals * (~green | (queue > 0))).sum(1)
        queue += arrivals
        served = np.minimum(queue, SATURATION * green)
        queue -= served
        leaving = (served[:, FEEDERS] * FEEDER_SHARES).sum(2)    # same as served @ ROUTING
        in_transit[(t + DELAY) % BUFFER, :, link_index] = leaving.T

        peak = np.maximum(peak, queue)
        wait = wait + queue.sum(1)
        km = km + (leaving * LINK_KM).sum(1)
        if return_trace:
            trace.append(queue.sum(1))

    congestion = peak.mean(1)
    waiting = wait / entered
    fuel = 1000 * (FUEL_IDLE * wait + FUEL_STOP * stops + FUEL_KM * km) / entered
    nox = (NOX_IDLE * wait + NOX_STOP * stops + NOX_KM * km) / entered
    objectives = np.column_stack([congestion, waiting, fuel, nox])
    return (objectives, np.array(trace)) if return_trace else objectives


def fixed_plan():
    """Baseline: a 60 s cycle with equal greens and no coordination."""
    return np.array([60.0] + [0.5, 0.0] * NODES)[None]


def webster_plan():
    """Baseline: Webster's splits, the critical node's cycle and zero offsets."""
    cycles, plan = [], []
    for node in range(NODES):
        flow = LINK_FLOW[4 * node:4 * node + 4] / SATURATION
        y_ns, y_ew = max(flow[:2]), max(flow[2:])
        cycles.append((1.5 * 2 * LOST + 5) / (1 - min(y_ns + y_ew, 0.95)))
        plan += [y_ns / (y_ns + y_ew), 0.0]
    return np.array([np.clip(max(cycles), CYCLE_MIN, CYCLE_MAX)] + plan)[None]
