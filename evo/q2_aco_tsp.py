import random

n = int(input("Enter number of cities: "))
print("Enter distance matrix row by row (space separated):")
dist = []
for i in range(n):
    row = list(map(int, input("Row " + str(i + 1) + ": ").split()))
    dist.append(row)

ants = int(input("Enter number of ants: "))
iterations = int(input("Enter number of iterations: "))
alpha = 1
beta = 2
evaporation = 0.5
Q = 100

pheromone = [[1 for j in range(n)] for i in range(n)]

def tour_length(tour):
    total = 0
    for i in range(n):
        total += dist[tour[i]][tour[(i + 1) % n]]
    return total

best_tour = None
best_length = float("inf")

for it in range(iterations):
    all_tours = []
    for k in range(ants):
        start = random.randint(0, n - 1)
        tour = [start]
        while len(tour) < n:
            current = tour[-1]
            choices = []
            weights = []
            for city in range(n):
                if city not in tour:
                    w = (pheromone[current][city] ** alpha) * ((1 / dist[current][city]) ** beta)
                    choices.append(city)
                    weights.append(w)
            next_city = random.choices(choices, weights)[0]
            tour.append(next_city)
        all_tours.append(tour)

    for i in range(n):
        for j in range(n):
            pheromone[i][j] *= (1 - evaporation)

    for tour in all_tours:
        length = tour_length(tour)
        if length < best_length:
            best_length = length
            best_tour = tour
        for i in range(n):
            a = tour[i]
            b = tour[(i + 1) % n]
            pheromone[a][b] += Q / length
            pheromone[b][a] += Q / length

print("Best Tour:", " -> ".join(str(c) for c in best_tour + [best_tour[0]]))
print("Best Distance:", best_length)
