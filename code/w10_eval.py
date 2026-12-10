"""EEE213 Week 10: generalisation, validation and evaluation of a random forest.

Run from the repository folder:  python code/w10_eval.py
Data: Tüfekci and Kaya, Combined Cycle Power Plant, UCI ML Repository,
doi:10.24432/C5002N, CC BY 4.0. File: code/ccpp.csv (header line + 9568 rows).

Course split: first 7654 rows training, last 1914 rows test (row order kept).
Every choice is made by 5-fold cross-validation inside the training rows
(KFold, shuffled, seed 0). The test rows are used once, at the end.
No scaling: trees split on raw feature values.
Every number is labelled with its set: [training], [validation] or [test].
Figures data are also written to code/w10_results.json (used for the slides).
"""
import json
import os
import sys
import warnings
os.environ.setdefault("PYTHONWARNINGS", "ignore::UserWarning")  # quiet joblib notice in worker processes
from pathlib import Path
import numpy as np
import sklearn
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.tree import DecisionTreeRegressor
from sklearn.model_selection import KFold, GridSearchCV, cross_validate

warnings.filterwarnings("ignore", message=".*sklearn.utils.parallel.delayed.*")  # harmless joblib notice
HERE = Path(__file__).parent
SEED = 0
N_TRAIN = 7654
FEATURES = ["AT", "V", "AP", "RH"]
out = {}

print(f"Python {sys.version.split()[0]}, NumPy {np.__version__}, scikit-learn {sklearn.__version__}")
d = np.genfromtxt(HERE / "ccpp.csv", delimiter=",", names=True)
X = np.column_stack([d[c] for c in FEATURES])
y = d["PE"]
X_tr, X_te, y_tr, y_te = X[:N_TRAIN], X[N_TRAIN:], y[:N_TRAIN], y[N_TRAIN:]
mae = lambda a, b: float(np.mean(np.abs(a - b)))
cv = KFold(5, shuffle=True, random_state=SEED)
print(f"rows: training {len(y_tr)}, test {len(y_te)}; validation part sizes:",
      [len(v) for _, v in cv.split(X_tr)])


def train_and_cv(model):
    """[training] MAE of a fit on all training rows, and [validation] 5-fold CV MAE mean and sd."""
    r = cross_validate(model, X_tr, y_tr, cv=cv, scoring="neg_mean_absolute_error", n_jobs=-1)
    s = -r["test_score"]
    tr = mae(y_tr, model.fit(X_tr, y_tr).predict(X_tr))
    return tr, float(s.mean()), float(s.std())


# ---- 1. Baseline ----
base = mae(y_te, y_tr.mean())
print(f"\n== 1. Baseline ==\n[training] mean PE {y_tr.mean():.2f} MW; [test] baseline MAE {base:.2f} MW")
out["baseline_test"] = base

# ---- 2. Overfitting: training error vs validation error as flexibility grows ----
print("\n== 2. Overfitting: max_depth -> [training] MAE and [validation] CV MAE (MW) ==")
print("depth | one tree: train, CV      | forest (100 trees): train, CV")
depths = [1, 2, 3, 4, 6, 8, 10, 12, 15, 20, None]
curve = []
for dep in depths:
    t_tr, t_cv, _ = train_and_cv(DecisionTreeRegressor(max_depth=dep, random_state=SEED))
    f_tr, f_cv, _ = train_and_cv(RandomForestRegressor(100, max_depth=dep, random_state=SEED, n_jobs=-1))
    curve.append(dict(depth=str(dep), tree_train=t_tr, tree_cv=t_cv, forest_train=f_tr, forest_cv=f_cv))
    print(f"{str(dep):>5} | {t_tr:6.2f}, {t_cv:6.2f}           | {f_tr:6.2f}, {f_cv:6.2f}")
out["depth_curve"] = curve
best_tree = min(curve, key=lambda r: r["tree_cv"])
print(f"[validation] best single-tree depth: {best_tree['depth']} (CV MAE {best_tree['tree_cv']:.2f} MW)")

# ---- 3. Model selection by grid search (5-fold CV, training rows only) ----
grid_space = {"n_estimators": [50, 100, 300], "max_features": [1, 2, 3, 4], "max_depth": [10, 20, None]}
n_comb = int(np.prod([len(v) for v in grid_space.values()]))
print(f"\n== 3. Grid search: {n_comb} combinations x 5 folds = {5 * n_comb} fits ==")
grid = GridSearchCV(RandomForestRegressor(random_state=SEED, n_jobs=-1), grid_space, cv=cv,
                    scoring="neg_mean_absolute_error", n_jobs=-1, return_train_score=True).fit(X_tr, y_tr)
res = grid.cv_results_
rows = []
for p, m, s in zip(res["params"], -res["mean_test_score"], res["std_test_score"]):
    rows.append(dict(n_estimators=p["n_estimators"], max_features=p["max_features"],
                     max_depth=str(p["max_depth"]), cv=float(m), sd=float(s)))
for r in sorted(rows, key=lambda r: r["cv"])[:8]:
    print(f"  trees={r['n_estimators']:3d}, max_features={r['max_features']}, max_depth={r['max_depth']:>4}: "
          f"[validation] {r['cv']:.2f} ± {r['sd']:.2f}")
print("  ... (all rows in code/w10_results.json)")
print("[validation] CV MAE by max_features (300 trees, max_depth=None):")
for r in rows:
    if r["n_estimators"] == 300 and r["max_depth"] == "None":
        print(f"  max_features={r['max_features']}: {r['cv']:.2f} ± {r['sd']:.2f}")
i = grid.best_index_
cv_mean, cv_sd = float(-res["mean_test_score"][i]), float(res["std_test_score"][i])
print(f"[validation] chosen: {grid.best_params_}, CV MAE {cv_mean:.2f} ± {cv_sd:.2f} MW")
out["grid"] = rows
out["chosen"] = {k: str(v) for k, v in grid.best_params_.items()}
out["cv_mean"], out["cv_sd"] = cv_mean, cv_sd

# ---- 4. Final evaluation, test set used once ----
best = grid.best_estimator_                      # refitted on all 7654 training rows
pred_te = best.predict(X_te)
tr_mae, te_mae = mae(y_tr, best.predict(X_tr)), mae(y_te, pred_te)
print(f"\n== 4. Final model ==\n[training] MAE {tr_mae:.2f} MW\n[validation] CV MAE {cv_mean:.2f} ± {cv_sd:.2f} MW")
print(f"[test] MAE {te_mae:.2f} MW (evaluated once), {100 * (1 - te_mae / base):.0f} % below the baseline")
out.update(train=tr_mae, test=te_mae)
err = np.abs(y_te - pred_te)
print(f"[test] 90 % of hours within {np.percentile(err, 90):.2f} MW; largest error {err.max():.2f} MW")
out["test_p90"] = float(np.percentile(err, 90))
imp = sorted(zip(FEATURES, best.feature_importances_), key=lambda t: -t[1])
print("feature importance:", ", ".join(f"{f} {v:.3f}" for f, v in imp))
out["importance"] = {f: float(v) for f, v in imp}

# ---- 5. Data-leakage checks ----
print("\n== 5. Leakage checks ==")
train_set = {tuple(r) for r in np.column_stack([X_tr, y_tr])}
dup = np.array([tuple(r) in train_set for r in np.column_stack([X_te, y_te])])
print(f"test rows that copy a training row exactly: {dup.sum()}")
print(f"[test] MAE without those rows: {mae(y_te[~dup], pred_te[~dup]):.2f} MW ({(~dup).sum()} rows)")
out["dup_test_rows"] = int(dup.sum())
out["test_no_dup"] = mae(y_te[~dup], pred_te[~dup])
# Random split instead of the fixed split (for comparison only, not used for any choice)
rng = np.random.default_rng(SEED)
perm = rng.permutation(len(y))
a, b = perm[:N_TRAIN], perm[N_TRAIN:]
rand = RandomForestRegressor(random_state=SEED, n_jobs=-1, **grid.best_params_).fit(X[a], y[a])
print(f"[test] same model on a random 7654/1914 split: MAE {mae(y[b], rand.predict(X[b])):.2f} MW")
out["test_random_split"] = mae(y[b], rand.predict(X[b]))

# ---- 6. Extrapolation limit ----
x_hot = np.array([[45.0, 75.0, 1005.0, 40.0]])
p_hot = float(best.predict(x_hot)[0])
print(f"\n== 6. Extrapolation ==\nAT = 45 °C -> {p_hot:.2f} MW; [training] max AT {X_tr[:, 0].max():.2f} °C, "
      f"min PE {y_tr.min():.2f} MW")
out["hot_pred"], out["train_min_pe"] = p_hot, float(y_tr.min())

# ---- 7. Classification on the same data (Week 10 class: high output if PE >= training median) ----
thr = float(np.median(y_tr))
c_tr, c_te = (y_tr >= thr).astype(int), (y_te >= thr).astype(int)
print(f"\n== 7. Classification: high output if PE >= {thr:.1f} MW (training median) ==")
gc = GridSearchCV(RandomForestClassifier(300, random_state=SEED, n_jobs=-1),
                  {"max_depth": [5, 10, None], "max_features": [1, 2, 4]}, cv=cv,
                  scoring="accuracy", n_jobs=-1).fit(X_tr, c_tr)
print(f"[validation] chosen: {gc.best_params_}, CV accuracy {gc.best_score_:.3f} "
      f"± {gc.cv_results_['std_test_score'][gc.best_index_]:.3f}")


def report(name, pred):
    tp = int(((pred == 1) & (c_te == 1)).sum()); fp = int(((pred == 1) & (c_te == 0)).sum())
    fn = int(((pred == 0) & (c_te == 1)).sum()); tn = int(((pred == 0) & (c_te == 0)).sum())
    acc = (tp + tn) / len(c_te); prec = tp / (tp + fp) if tp + fp else 0.0; rec = tp / (tp + fn)
    print(f"[test] {name}: TP {tp}, FP {fp}, FN {fn}, TN {tn}; accuracy {acc:.3f}, precision {prec:.3f}, recall {rec:.3f}")
    return dict(tp=tp, fp=fp, fn=fn, tn=tn, acc=acc, prec=prec, rec=rec)


maj = int(c_tr.mean() >= 0.5)
out["cls"] = {
    "threshold": thr,
    "majority": report(f"majority class ({'high' if maj else 'low'})", np.full(len(c_te), maj)),
    "temp_rule": report("temperature rule (AT < 20.6 °C -> high)", (X_te[:, 0] < 20.6).astype(int)),
    "forest": report("random forest classifier", gc.best_estimator_.predict(X_te)),
}

(HERE / "w10_results.json").write_text(json.dumps(out, indent=1))
print("\nwrote code/w10_results.json")
