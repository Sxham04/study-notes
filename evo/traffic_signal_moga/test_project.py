"""Run with: python test_project.py"""
import numpy as np

import nsga2
import traffic


def test_pareto_rank():
    F = np.array([[1.0, 1.0], [2.0, 2.0], [0.5, 3.0], [3.0, 3.0]])
    assert nsga2.pareto_rank(F).tolist() == [0, 1, 0, 2]


def test_equal_points_share_a_front():
    F = np.array([[1.0, 2.0], [1.0, 2.0]])
    assert nsga2.pareto_rank(F).tolist() == [0, 0]


def test_crowding_keeps_boundaries():
    F = np.array([[0.0, 3.0], [1.0, 2.0], [3.0, 0.0]])
    distance = nsga2.crowding_distance(F, np.zeros(3, dtype=int))
    assert np.isinf(distance[0]) and np.isinf(distance[2])
    assert np.isclose(distance[1], 2.0)


def test_operators_respect_bounds():
    rng = np.random.default_rng(1)
    low, high = traffic.LOW, traffic.HIGH
    a, b = rng.uniform(low, high, (2, 50, len(low)))
    child1, child2 = nsga2.crossover(a, b, rng)
    mutated = nsga2.mutate(np.vstack([child1, child2]).clip(low, high), low, high, rng)
    assert (mutated >= low).all() and (mutated <= high).all()


def test_nsga2_solves_known_problem():
    # Schaffer's problem: the Pareto set is 0 <= x <= 2.
    def evaluate(x):
        return np.column_stack([x[:, 0] ** 2, (x[:, 0] - 2) ** 2])

    x, _, _ = nsga2.nsga2(evaluate, np.array([-10.0]), np.array([10.0]), 40, 40, 3)
    assert x.min() > -0.05 and x.max() < 2.05


def test_routing_never_creates_vehicles():
    assert (traffic.ROUTING.sum(1) <= 1 + 1e-9).all()
    assert np.isclose(traffic.ROUTING[traffic.link_id(1, 1, 0)].sum(), 1.0)


def test_feeders_match_routing_matrix():
    served = np.random.default_rng(2).random((5, traffic.LINKS))
    fast = (served[:, traffic.FEEDERS] * traffic.FEEDER_SHARES).sum(2)
    assert np.allclose(fast, served @ traffic.ROUTING)


def test_signal_cycle_length():
    x = np.array([58.0] + [0.4, 0.5] * traffic.NODES)[None]
    green_ns, green_ew, cycle, offset = traffic.decode(x)
    assert (cycle == 58).all() and (offset == 29).all()
    assert (green_ns == 20).all() and (green_ew == 30).all()


def test_minimum_green_is_enforced():
    x = np.array([40.0] + [0.0, 0.0] * traffic.NODES)[None]
    green_ns, green_ew, _, _ = traffic.decode(x)
    assert (green_ns == traffic.GREEN_MIN).all() and (green_ew == 22).all()


def test_light_demand_has_no_congestion_when_scaled_to_zero():
    F = traffic.simulate(traffic.fixed_plan(), scale=1e-9)
    assert F[0, 0] < 1e-6


def test_more_demand_means_more_waiting():
    plan = traffic.webster_plan()
    assert traffic.simulate(plan, 1.2)[0, 1] > traffic.simulate(plan, 0.8)[0, 1]


def test_population_matches_single_runs():
    plans = np.vstack([traffic.fixed_plan(), traffic.webster_plan()])
    together = traffic.simulate(plans)
    alone = np.vstack([traffic.simulate(p[None]) for p in plans])
    assert np.allclose(together, alone)


if __name__ == "__main__":
    tests = [value for name, value in list(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
        print("passed", test.__name__)
    print(len(tests), "checks passed")
