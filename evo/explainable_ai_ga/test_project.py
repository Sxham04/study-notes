"""Run with: python test_project.py"""
import numpy as np
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import main
import model
import nsga2


def test_pareto_rank():
    F = np.array([[1.0, 1.0], [2.0, 2.0], [0.5, 3.0], [3.0, 3.0]])
    assert nsga2.pareto_rank(F).tolist() == [0, 1, 0, 2]


def test_crowding_keeps_boundaries():
    F = np.array([[0.0, 3.0], [1.0, 2.0], [3.0, 0.0]])
    distance = nsga2.crowding_distance(F, np.zeros(3, dtype=int))
    assert np.isinf(distance[0]) and np.isinf(distance[2])
    assert np.isclose(distance[1], 2.0)


def test_masks_are_never_empty():
    rng = np.random.default_rng(1)
    masks = np.zeros((20, 30), dtype=bool)
    assert nsga2.repair(masks, rng).any(1).all()
    assert nsga2.random_masks(500, 30, rng).any(1).all()


def test_crossover_only_swaps_parent_genes():
    rng = np.random.default_rng(2)
    a, b = rng.random((2, 40, 30)) < 0.5
    child1, child2 = nsga2.crossover(a, b, rng)
    assert ((child1 == a) | (child1 == b)).all()
    assert (child1.astype(int) + child2.astype(int) == a.astype(int) + b.astype(int)).all()


def test_nsga2_solves_lotz():
    # Leading ones and trailing zeros has a known front with one point per split.
    def evaluate(masks):
        leading = (~masks).argmax(1) + masks.all(1) * masks.shape[1]
        trailing = masks[:, ::-1].argmax(1) + (~masks).all(1) * masks.shape[1]
        return -np.column_stack([leading, trailing]).astype(float)

    _, F, _ = nsga2.nsga2(evaluate, 8, 40, 120, 3)
    found = {tuple(row) for row in (-F).astype(int).tolist()}
    assert {(i, 8 - i) for i in range(1, 8)} <= found


def test_evaluator_matches_sklearn_pipeline():
    X, y, _ = model.load_data()
    mask = np.zeros(X.shape[1], dtype=bool)
    mask[[0, 7, 21]] = True
    error, count = model.make_evaluator(X, y, 5)(mask[None])[0]
    folds = StratifiedKFold(model.INNER_FOLDS, shuffle=True, random_state=5)
    pipeline = make_pipeline(StandardScaler(), model.make_classifier())
    predicted = cross_val_predict(pipeline, X[:, mask], y, cv=folds)
    assert count == 3 and np.isclose(error, (predicted != y).mean())


def test_one_standard_error_rule_prefers_small_models():
    F = np.array([[0.100, 8.0], [0.102, 3.0], [0.300, 1.0]])
    assert model.choose_subset(F, 400) == 1


def test_contributions_rebuild_the_decision_score():
    X, y, _ = model.load_data()
    mask = np.zeros(X.shape[1], dtype=bool)
    mask[[1, 20, 27]] = True
    scaler, fitted = model.fit_model(X, y, mask)
    sample = X[10, mask]
    score = fitted.intercept_[0] + model.contributions(scaler, fitted, sample).sum()
    assert np.isclose(score, fitted.decision_function(scaler.transform(sample[None]))[0])


def test_stability_of_identical_masks_is_one():
    mask = np.array([True, False, True])
    assert model.jaccard_stability([mask, mask, mask]) == 1.0


def test_hypervolume_of_known_front():
    F = np.array([[0.1, 3.0], [0.3, 1.0]])
    value = main.hypervolume(F, np.array([0.5, 5.0]))
    assert np.isclose(value, ((0.5 - 0.1) * 2 + (0.5 - 0.3) * 2) / (0.5 * 5))


def test_split_keeps_test_data_out_of_training():
    X, y, _ = model.load_data()
    train, test = main.outer_split(y, 3)
    assert not set(train) & set(test) and len(train) + len(test) == len(y)


if __name__ == "__main__":
    tests = [value for name, value in list(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
        print("passed", test.__name__)
    print(len(tests), "checks passed")
