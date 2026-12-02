import numpy as np

np.random.seed(1)

X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]])
y = np.array([[0], [1], [1], [0]])


def sigmoid(x):
    return 1 / (1 + np.exp(-x))


def sigmoid_derivative(x):
    return x * (1 - x)


w1 = np.random.uniform(-1, 1, (2, 4))
b1 = np.zeros((1, 4))
w2 = np.random.uniform(-1, 1, (4, 1))
b2 = np.zeros((1, 1))
lr = 0.5
epochs = 10000

for epoch in range(epochs):
    hidden = sigmoid(np.dot(X, w1) + b1)
    output = sigmoid(np.dot(hidden, w2) + b2)

    error = y - output
    d_output = error * sigmoid_derivative(output)
    d_hidden = np.dot(d_output, w2.T) * sigmoid_derivative(hidden)

    w2 += np.dot(hidden.T, d_output) * lr
    b2 += np.sum(d_output, axis=0, keepdims=True) * lr
    w1 += np.dot(X.T, d_hidden) * lr
    b1 += np.sum(d_hidden, axis=0, keepdims=True) * lr

    if epoch % 2000 == 0:
        print("Epoch", epoch, "Loss:", round(np.mean(error ** 2), 6))

print("\nInput:")
print(X)
print("Actual Output:")
print(y)
print("Predicted Output:")
print(np.round(output, 4))
print("Rounded Prediction:")
print(np.round(output).astype(int))
