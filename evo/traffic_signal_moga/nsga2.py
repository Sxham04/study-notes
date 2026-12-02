"""NSGA-II for real-valued genes. All objectives are minimised."""
import numpy as np

CROSSOVER_RATE = 0.9
ETA_CROSSOVER = 15
ETA_MUTATION = 20


def pareto_rank(F):
    """Return each point's non-domination rank, where 0 is the Pareto front."""
    dominates = (F[:, None] <= F).all(2) & (F[:, None] < F).any(2)
    dominated_by = dominates.sum(0)
    rank = np.full(len(F), -1)
    level = 0
    while (rank < 0).any():
        front = (dominated_by == 0) & (rank < 0)
        rank[front] = level
        dominated_by -= dominates[front].sum(0)
        level += 1
    return rank


def crowding_distance(F, rank):
    """Return crowding distance, measured inside each front."""
    distance = np.zeros(len(F))
    for level in range(rank.max() + 1):
        members = np.flatnonzero(rank == level)
        for values in F[members].T:
            order = members[np.argsort(values)]
            ordered = values[np.argsort(values)]
            spread = ordered[-1] - ordered[0]
            distance[order[[0, -1]]] = np.inf
            if spread > 0:
                distance[order[1:-1]] += (ordered[2:] - ordered[:-2]) / spread
    return distance


def tournament(rank, crowd, count, rng):
    """Binary tournament: lower rank wins, then larger crowding distance."""
    a, b = rng.integers(0, len(rank), (2, count))
    a_wins = (rank[a] < rank[b]) | ((rank[a] == rank[b]) & (crowd[a] > crowd[b]))
    return np.where(a_wins, a, b)


def crossover(a, b, rng):
    """Simulated binary crossover (SBX) of parent arrays a and b."""
    u = rng.random(a.shape)
    power = 1 / (ETA_CROSSOVER + 1)
    beta = np.where(u <= 0.5, (2 * u) ** power, (1 / (2 * (1 - u))) ** power)
    child1 = 0.5 * ((1 + beta) * a + (1 - beta) * b)
    child2 = 0.5 * ((1 - beta) * a + (1 + beta) * b)
    skip_pair = rng.random(len(a))[:, None] > CROSSOVER_RATE
    skip_gene = rng.random(a.shape) > 0.5
    keep = skip_pair | skip_gene
    return np.where(keep, a, child1), np.where(keep, b, child2)


def mutate(x, low, high, rng):
    """Polynomial mutation, with an expected one changed gene per child."""
    u = rng.random(x.shape)
    power = 1 / (ETA_MUTATION + 1)
    delta = np.where(u < 0.5, (2 * u) ** power - 1, 1 - (2 * (1 - u)) ** power)
    changed = rng.random(x.shape) < 1 / x.shape[1]
    return np.clip(x + changed * delta * (high - low), low, high)


def nsga2(evaluate, low, high, pop_size, generations, seed):
    """Return final genes, final objectives and each generation's Pareto front."""
    rng = np.random.default_rng(seed)
    X = rng.uniform(low, high, (pop_size, len(low)))
    F = evaluate(X)
    rank = pareto_rank(F)
    crowd = crowding_distance(F, rank)
    history = [F[rank == 0]]

    for _ in range(generations):
        parents = tournament(rank, crowd, 2 * pop_size, rng)
        child1, child2 = crossover(X[parents[::2]], X[parents[1::2]], rng)
        children = mutate(np.vstack([child1, child2])[:pop_size], low, high, rng)

        X = np.vstack([X, children])
        F = np.vstack([F, evaluate(children)])
        rank = pareto_rank(F)
        crowd = crowding_distance(F, rank)
        best = np.lexsort((-crowd, rank))[:pop_size]
        X, F, rank, crowd = X[best], F[best], rank[best], crowd[best]
        history.append(F[rank == 0])

    return X[rank == 0], F[rank == 0], history


def random_search(evaluate, low, high, pop_size, generations, seed):
    """Control method: spend the same evaluations on uniform random plans."""
    rng = np.random.default_rng(seed)
    X = F = None
    history = []
    for _ in range(generations + 1):
        new_x = rng.uniform(low, high, (pop_size, len(low)))
        new_f = evaluate(new_x)
        X = new_x if X is None else np.vstack([X, new_x])
        F = new_f if F is None else np.vstack([F, new_f])
        front = pareto_rank(F) == 0
        X, F = X[front], F[front]
        history.append(F)
    return X, F, history
