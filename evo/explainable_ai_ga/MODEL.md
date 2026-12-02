# Model and Algorithm Details

## 1. Dataset

The project uses the Breast Cancer Wisconsin (Diagnostic) dataset bundled with scikit-learn.

| Item | Value |
|---|---|
| Samples | 569 |
| Malignant / benign | 212 / 357 |
| Features | 30 numeric measurements of cell nuclei |
| Target | Malignant is treated as the positive class |

Each feature is the mean, standard error ("error") or worst value of a nucleus measurement such as
radius, texture, area or concavity. Several features are strongly correlated.

## 2. Why this model is explainable

The classifier is L2-regularised logistic regression. Its prediction is a weighted sum:

```text
log-odds(malignant) = intercept + w1*z1 + w2*z2 + ... + wk*zk
```

Each `z` is a feature standardised using the training data only. The model is transparent by design,
so it needs no separate approximate explainer. Three kinds of explanation are produced:

| Explanation | Method |
|---|---|
| Global | Coefficient and odds ratio `exp(w)` for +1 standard deviation |
| Local | Contribution `w * z` of each feature for one patient |
| Selection stability | Share of independent runs that selected each feature |

The contributions plus the intercept equal the model's exact decision score.

## 3. Chromosome

A chromosome is a binary mask of 30 genes, one per feature. A `1` keeps the feature. An empty mask is
repaired by switching on one random gene.

Initial masks use a random density from 5 % to 95 %. A fixed 50 % density would start almost all masks
near 15 features and neglect small subsets.

## 4. Objectives

Both objectives are minimised.

| Objective | Definition |
|---|---|
| Error | Misclassification rate from 5-fold stratified cross-validation on training data |
| Size | Number of selected features |

The scaler is fitted inside every fold. Results are cached by mask, so a repeated mask is never refitted.

## 5. NSGA-II

| Step | Method |
|---|---|
| Ranking | Fast non-dominated sorting |
| Diversity | Crowding distance |
| Selection | Binary tournament on rank, then crowding distance |
| Crossover | Uniform, pair rate 0.9, gene swap rate 0.5 |
| Mutation | Bit flip, gene rate 1/30 |
| Duplicates | Removed before survival |
| Survival | Elitist: best 80 of parents plus children |

Population is 80 for 80 generations. The nominal budget is 6,480 masks per run.

## 6. Choosing one subset

The Pareto front contains many subsets. The final subset follows the one-standard-error rule:

```text
SE = sqrt(best_error * (1 - best_error) / n_train)
choose the fewest features with CV error <= best_error + SE
```

This prefers a smaller model when the extra accuracy of a larger one is within noise.

## 7. Experiment design

Feature selection is performed inside each training set. Selecting features on all the data and then
testing on part of it would leak test information into the choice of features.

- **Outer validation:** 11 independent stratified splits, 80 % training and 20 % test.
- **Search:** NSGA-II sees only the training part, through inner 5-fold cross-validation.
- **Common final step:** every method refits the same logistic regression on the training part, using
  its selected features, and is then scored once on the test part.
- **Reported model:** the run with the median training hypervolume, chosen without test data.
- **Quality measure:** exact 2-D hypervolume, normalised by a shared reference box.
- **Stability:** mean Jaccard similarity between the subsets chosen in different runs.

| Baseline | Description |
|---|---|
| All features | All 30 features |
| Random search | Same budget and same subset-choice rule as NSGA-II |
| ANOVA top-k | Best k features by univariate F-test, where k equals the NSGA-II subset size |
| RFE top-k | Recursive feature elimination to the same k |
| L1 logistic | Features kept by L1 regularisation, with strength chosen by inner CV |

## 8. Limitations

- There is one dataset, of modest size. Results may differ on other data.
- Correlated features can substitute for each other. Individual coefficients and selection frequencies
  must be read with that in mind.
- Coefficients describe association in this dataset. They do not show that a feature causes malignancy.
- The project is a coursework study and is not a medical device or clinical advice.
