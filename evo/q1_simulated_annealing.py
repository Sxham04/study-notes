import random
import math

def f(x):
    return x * x + 4

x = random.uniform(-11, 11)
best_x = x
temp = 100
cooling = 0.95

print("Initial x =", round(x, 4), " f(x) =", round(f(x), 4))

for i in range(1000):
    new_x = x + random.uniform(-1, 1)
    if new_x < -11 or new_x > 11:
        continue
    delta = f(new_x) - f(x)
    if delta < 0 or random.random() < math.exp(-delta / temp):
        x = new_x
    if f(x) < f(best_x):
        best_x = x
    temp = temp * cooling
    if temp < 0.0001:
        break

print("Best x =", round(best_x, 4))
print("Minimum f(x) =", round(f(best_x), 4))
