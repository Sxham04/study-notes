"""Data, transparent classifier, feature-subset scoring and explanations.

See MODEL.md for the method and the reason for each choice.
"""
import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.feature_selection import RFE, SelectKBest, f_classif
from sklearn.linear_model import LogisticRegression, LogisticRegressionCV
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix, recall_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import StandardScaler

INNER_FOLDS = 5
L1_STRENGTHS = np.logspace(-3, 2, 10)


def load_data():
    """Return X, y and feature names, with malignant as the positive class."""
    data = load_breast_cancer()
    return data.data, 1 - data.target, list(data.feature_names)


def make_classifier():
    return LogisticRegression(C=1.0, solver="liblinear", max_iter=1000)


def make_evaluator(X, y, seed):
    """Return a cached function: masks -> array of (CV error, feature count).

    The scaler is fitted inside each fold, so validation data never leaks into it.
    """
    folds = []
    splitter = StratifiedKFold(INNER_FOLDS, shuffle=True, random_state=seed)
    for fit, valid in splitter.split(X, y):
        scaler = StandardScaler().fit(X[fit])
        folds.append((scaler.transform(X[fit]), y[fit], scaler.transform(X[valid]), y[valid]))
    cache = {}

    def cv_error(mask):
        key = mask.tobytes()
        if key not in cache:
            wrong = 0
            for x_fit, y_fit, x_valid, y_valid in folds:
                fitted = make_classifier().fit(x_fit[:, mask], y_fit)
                wrong += int((fitted.predict(x_valid[:, mask]) != y_valid).sum())
            cache[key] = wrong / len(y)
        return cache[key]

    def evaluate(masks):
        return np.array([[cv_error(mask), mask.sum()] for mask in masks], dtype=float)

    return evaluate


def choose_subset(F, n_samples):
    """One-standard-error rule: fewest features within 1 SE of the best CV error."""
    best = F[:, 0].min()
    standard_error = np.sqrt(best * (1 - best) / n_samples)
    allowed = np.flatnonzero(F[:, 0] <= best + standard_error)
    return allowed[np.lexsort((F[allowed, 0], F[allowed, 1]))[0]]


def fit_model(X, y, mask):
    """Fit the scaler and classifier on the training data for one subset."""
    scaler = StandardScaler().fit(X[:, mask])
    return scaler, make_classifier().fit(scaler.transform(X[:, mask]), y)


def assess(X_train, y_train, X_test, y_test, mask):
    """Refit on training data and return test metrics and confusion counts."""
    scaler, fitted = fit_model(X_train, y_train, mask)
    z = scaler.transform(X_test[:, mask])
    predicted = fitted.predict(z)
    tn, fp, fn, tp = confusion_matrix(y_test, predicted, labels=[0, 1]).ravel()
    return {
        "accuracy": accuracy_score(y_test, predicted),
        "balanced_accuracy": balanced_accuracy_score(y_test, predicted),
        "recall_malignant": recall_score(y_test, predicted),
        "auc": roc_auc_score(y_test, fitted.decision_function(z)),
        "features": int(mask.sum()),
        "confusion": [int(tn), int(fp), int(fn), int(tp)],
    }


def anova_mask(X, y, k):
    return SelectKBest(f_classif, k=k).fit(X, y).get_support()


def rfe_mask(X, y, k):
    z = StandardScaler().fit_transform(X)
    return RFE(make_classifier(), n_features_to_select=k).fit(z, y).get_support()


def lasso_mask(X, y, seed):
    """Return the features kept by L1 logistic regression tuned with inner CV."""
    z = StandardScaler().fit_transform(X)
    folds = StratifiedKFold(INNER_FOLDS, shuffle=True, random_state=seed)
    fitted = LogisticRegressionCV(Cs=L1_STRENGTHS, l1_ratios=(1.0,), solver="liblinear", cv=folds,
                                  scoring="accuracy", max_iter=20000,
                                  use_legacy_attributes=False).fit(z, y)
    return fitted.coef_[0] != 0


def contributions(scaler, fitted, x):
    """Return each feature's contribution to the log-odds for one raw sample x."""
    return fitted.coef_[0] * scaler.transform(x[None])[0]


def jaccard_stability(masks):
    """Return the mean Jaccard similarity over all pairs of feature subsets."""
    scores = []
    for i, a in enumerate(masks):
        for b in masks[i + 1:]:
            scores.append((a & b).sum() / (a | b).sum())
    return float(np.mean(scores))
