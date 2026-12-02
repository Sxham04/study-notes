# Explainable AI Model Optimized by Genetic Algorithms

Semester project for Evolutionary Computing.

**Team:** Soham Sharma, Naitik Sah, Arpita Rana

**Objective:** Develop an accurate classification model while selecting a small and interpretable
set of features.

## Method

NSGA-II, written from first principles with NumPy, selects features for a logistic regression model
on the Breast Cancer Wisconsin dataset. It minimises cross-validated error and the number of features.
See [MODEL.md](MODEL.md) for the design, validation method and limitations.

## How to run

Install the dependencies:

```bash
pip install -r requirements.txt
```

Run the automatic checks (a few seconds):

```bash
python test_project.py
```

Run all experiments. This took about 2 to 4 minutes using 8 worker processes:

```bash
python main.py
```

## Files

| File | Purpose |
|---|---|
| `model.py` | Data, classifier, subset scoring, baselines, explanations |
| `nsga2.py` | NSGA-II operators and the random search control |
| `main.py` | Runs experiments, then writes figures and tables |
| `test_project.py` | 11 checks of the algorithm and model |
| `MODEL.md` | Method details |
| `results/RESULTS.md` | All result tables |
| `results/results.json` | Raw result values |
| `results/*.png` | Figures used in the report |
| `Project_Report.docx` | Final report |

## Main results

Mean of 11 independent splits. Test data was never seen by the search.

| Method | Test accuracy (%) | Features | Stability |
|---|---|---|---|
| All features | 97.13 | 30.0 | 1.00 |
| NSGA-II | 96.41 | 6.5 | 0.25 |
| Random search | 96.41 | 9.9 | 0.26 |
| ANOVA top-k | 95.06 | 6.5 | 0.77 |
| RFE top-k | 96.81 | 6.5 | 0.77 |
| L1 logistic | 97.45 | 14.7 | 0.67 |

Hypervolume over 11 runs: NSGA-II 0.782 (sd 0.024), random search 0.740 (sd 0.025).

## Important caveats

- NSGA-II cut the feature count by 78 % for 0.72 points of accuracy. It did not beat RFE at the same size.
- Selected features varied between runs (stability 0.25), mostly because the features are correlated.
- Malignant recall was 93.72 %, against 95.24 % for all features.
- This is coursework. It is not a medical device and must not guide clinical decisions.

## Change the experiment

Population, generations and run count are constants at the top of `main.py`. The classifier is set in
`make_classifier` in `model.py`.
