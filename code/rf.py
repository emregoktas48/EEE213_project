"""EEE213 Week 10 method: Random forest regression on the power-plant data.

Run from the repository folder:  python code/rf.py
Data: Tüfekci and Kaya, Combined Cycle Power Plant, UCI ML Repository,
doi:10.24432/C5002N, CC BY 4.0. File: code/ccpp.csv (header line + 9568 rows).
Split (course standard): first 7654 rows training, last 1914 rows test.
Hyperparameters are chosen by 5-fold cross-validation on the training rows only
(seed 0); the test set is used once, after all choices are made.
No scaling or other preprocessing (trees split on raw feature values).
Every printed number is labelled with its set: [training], [validation] or [test].
"""
import sys
from pathlib import Path
import numpy as np
import sklearn
from sklearn.ensemble import RandomForestRegressor
from sklearn.tree import DecisionTreeRegressor
from sklearn.model_selection import KFold, cross_val_score, GridSearchCV

DATA = Path(__file__).with_name("ccpp.csv")
SEED = 0
N_TRAIN = 7654
FEATURES = ["AT", "V", "AP", "RH"]

print(f"Python {sys.version.split()[0]}, NumPy {np.__version__}, scikit-learn {sklearn.__version__}")

d = np.genfromtxt(DATA, delimiter=",", names=True)
X = np.column_stack([d[c] for c in FEATURES])
y = d["PE"]
X_tr, X_te, y_tr, y_te = X[:N_TRAIN], X[N_TRAIN:], y[:N_TRAIN], y[N_TRAIN:]
mae = lambda a, b: np.mean(np.abs(a - b))
cv = KFold(5, shuffle=True, random_state=SEED)

print(f"rows: training {len(y_tr)}, test {len(y_te)}")
print("validation part sizes in 5-fold CV:", [len(v) for _, v in cv.split(X_tr)])

# Baseline: always the training mean
print(f"\n[training] mean of PE: {y_tr.mean():.2f} MW")
print(f"[test] baseline MAE: {mae(y_te, y_tr.mean()):.2f} MW")


def cv_mae(model):
    s = -cross_val_score(model, X_tr, y_tr, cv=cv, scoring="neg_mean_absolute_error")
    return s.mean(), s.std()


# Effect of the number of trees (validation = 5-fold CV inside training rows)
print("\n[validation] number of trees -> CV MAE, mean ± sd over 5 folds (MW)")
for n in (1, 10, 50, 100, 300):
    m, s = cv_mae(RandomForestRegressor(n_estimators=n, random_state=SEED, n_jobs=-1))
    print(f"  n_estimators={n:4d}: {m:.2f} ± {s:.2f}")

# Effect of tree depth
print("\n[validation] max_depth -> CV MAE, mean ± sd over 5 folds (MW)")
for depth in (2, 5, 10, None):
    m, s = cv_mae(RandomForestRegressor(n_estimators=100, max_depth=depth, random_state=SEED, n_jobs=-1))
    print(f"  max_depth={str(depth):>4}: {m:.2f} ± {s:.2f}")

# Final choice by CV grid search
grid = GridSearchCV(
    RandomForestRegressor(n_estimators=300, random_state=SEED, n_jobs=-1),
    {"max_depth": [10, 20, None], "min_samples_leaf": [1, 3, 5]},
    cv=cv, scoring="neg_mean_absolute_error", n_jobs=-1).fit(X_tr, y_tr)
i = grid.best_index_
cv_mean, cv_sd = -grid.cv_results_["mean_test_score"][i], grid.cv_results_["std_test_score"][i]
print("\n[validation] grid search (n_estimators=300): max_depth in {10, 20, None} x min_samples_leaf in {1, 3, 5}")
for p, m, s in zip(grid.cv_results_["params"], -grid.cv_results_["mean_test_score"], grid.cv_results_["std_test_score"]):
    print(f"  {p}: {m:.2f} ± {s:.2f}")
print(f"[validation] chosen: n_estimators=300, {grid.best_params_}, CV MAE {cv_mean:.2f} ± {cv_sd:.2f} MW")

# Single evaluation of the chosen model (refitted on all training rows)
best = grid.best_estimator_
print(f"\n[training] MAE {mae(y_tr, best.predict(X_tr)):.2f} MW")
print(f"[test]     MAE {mae(y_te, best.predict(X_te)):.2f} MW  (evaluated once)")

print("\nFeature importance (mean decrease in impurity, chosen model):")
for f, imp in sorted(zip(FEATURES, best.feature_importances_), key=lambda t: -t[1]):
    print(f"  {f}: {imp:.3f}")

# Strength: one tree versus the forest (same depth limit 10, comparison only, not used for choices)
tree = DecisionTreeRegressor(max_depth=10, random_state=SEED).fit(X_tr, y_tr)
print(f"\n[test] one decision tree (max_depth=10): MAE {mae(y_te, tree.predict(X_te)):.2f} MW "
      f"(training MAE {mae(y_tr, tree.predict(X_tr)):.2f} MW)")

# Limit: a forest cannot predict outside the training PE range
x_hot = np.array([[45.0, 75.0, 1005.0, 40.0]])   # 45 °C, hotter than any recorded hour
print(f"\nExtrapolation check: AT = 45 °C -> predicted {best.predict(x_hot)[0]:.2f} MW "
      f"([training] PE minimum {y_tr.min():.2f} MW, maximum AT {X_tr[:, 0].max():.2f} °C)")
