"""NSGA-II for binary feature masks. All objectives are minimised."""
import numpy as np

CROSSOVER_RATE = 0.9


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


def repair(masks, rng):
    """Give every empty mask one random feature."""
    empty = ~masks.any(1)
    masks[empty, rng.integers(0, masks.shape[1], empty.sum())] = True
    return masks


def random_masks(count, genes, rng):
    """Sample masks of varied size. A fixed 50 % density would miss small subsets."""
    density = rng.uniform(0.05, 0.95, (count, 1))
    return repair(rng.random((count, genes)) < density, rng)


def crossover(a, b, rng):
    """Uniform crossover of parent arrays a and b."""
    swap = rng.random(a.shape) < 0.5
    swap &= rng.random((len(a), 1)) < CROSSOVER_RATE
    return np.where(swap, b, a), np.where(swap, a, b)


def mutate(masks, rng):
    """Bit-flip mutation, with an expected one changed gene per child."""
    return masks ^ (rng.random(masks.shape) < 1 / masks.shape[1])


def nsga2(evaluate, genes, pop_size, generations, seed):
    """Return final Pareto masks, their objectives and each generation's front."""
    rng = np.random.default_rng(seed)
    X = np.unique(random_masks(pop_size, genes, rng), axis=0)
    F = evaluate(X)
    rank = pareto_rank(F)
    crowd = crowding_distance(F, rank)
    history = [F[rank == 0]]

    for _ in range(generations):
        parents = tournament(rank, crowd, 2 * pop_size, rng)
        child1, child2 = crossover(X[parents[::2]], X[parents[1::2]], rng)
        children = repair(mutate(np.vstack([child1, child2])[:pop_size], rng), rng)

        # Duplicates are removed, otherwise copies of good masks fill the population.
        X = np.unique(np.vstack([X, children]), axis=0)
        F = evaluate(X)
        rank = pareto_rank(F)
        crowd = crowding_distance(F, rank)
        best = np.lexsort((-crowd, rank))[:pop_size]
        X, F, rank, crowd = X[best], F[best], rank[best], crowd[best]
        history.append(F[rank == 0])

    return X[rank == 0], F[rank == 0], history


def random_search(evaluate, genes, pop_size, generations, seed):
    """Control method: spend the same evaluation budget on random masks."""
    rng = np.random.default_rng(seed)
    X = np.empty((0, genes), dtype=bool)
    history = []
    for _ in range(generations + 1):
        X = np.unique(np.vstack([X, random_masks(pop_size, genes, rng)]), axis=0)
        F = evaluate(X)
        front = pareto_rank(F) == 0
        X, F = X[front], F[front]
        history.append(F)
    return X, F, history
