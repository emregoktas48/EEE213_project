"""EEE213 term project - model page.

Predict the mean received power (nW) of a point-to-point LoRa link from its
configuration: distance (m), spreading factor, bandwidth (kHz) and transmit
power (mW). The data file stores power on the logarithmic dBm scale; this
script converts every packet to real power first and trains on the real values.
Every number shown on model.md is printed by this script.

Run from the repository folder:
    python code/model.py > code/model_output.txt
"""
import json
import platform
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.model_selection import (GridSearchCV, KFold, LeaveOneGroupOut,
                                     cross_val_predict, cross_validate, learning_curve,
                                     train_test_split)
# Note: max_depth=None (unlimited) is the upper end of its grid by construction.
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from sklearn.svm import SVR

import figstyle                # site colours for the figures (code/figstyle.py)

figstyle.use()
SEED = 0                       # the only seed; used for split, folds, RF, boosting, permutation
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "measurements.csv"
FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)

RAW_KEYS = ["distance_m", "sf", "bw_hz", "tp_dbm"]        # columns of the data file
FEATURES = ["distance_m", "sf", "bw_khz", "tp_mw"]        # the same settings in real units
TARGET = "rx_power_nw"


def dbm_to_mw(dbm):
    """Definition of dBm: P(dBm) = 10 log10(P / 1 mW), so P = 10^(dBm/10) mW."""
    return 10.0 ** (np.asarray(dbm, dtype=float) / 10.0)


def dbm_to_nw(dbm):
    """1 mW = 10^6 nW."""
    return dbm_to_mw(dbm) * 1e6


def pow10(x):
    return 10.0 ** x


def rel_err(y_true, y_pred):
    """Median of |error| / true value, in %: the typical relative error."""
    y_true = np.asarray(y_true)
    return 100 * np.median(np.abs(np.asarray(y_pred) - y_true) / y_true)


def section(title):
    print("\n" + "=" * 70 + "\n" + title + "\n" + "=" * 70)


# ---------------------------------------------------------------- versions
section("0. Software versions")
print(f"Python {platform.python_version()}")
print(f"numpy {np.__version__} | pandas {pd.__version__} | "
      f"scikit-learn {sklearn.__version__} | matplotlib {matplotlib.__version__}")
print(f"SEED = {SEED}")

# ---------------------------------------------------------------- data card
section("1. Data card numbers (raw packet-level file)")
raw = pd.read_csv(DATA)
print(f"Packet rows: {len(raw)} | columns: {raw.shape[1]}")
print(f"Configurations (distance, SF, BW, TP): "
      f"{raw[RAW_KEYS].drop_duplicates().shape[0]}")
print(f"SF/BW/TP combinations per distance: "
      f"{raw[['sf', 'bw_hz', 'tp_dbm']].drop_duplicates().shape[0]}")
print(f"Distances: {raw.distance_m.nunique()} "
      f"({raw.distance_m.min()} m to {raw.distance_m.max()} m)")
print(f"SF values: {sorted(int(v) for v in raw.sf.unique())}")
print(f"BW values (Hz): {sorted(int(v) for v in raw.bw_hz.unique())}")
print(f"TP values (dBm): {sorted(int(v) for v in raw.tp_dbm.unique())}")
print(f"Timestamp range: {raw.timestamp.min()[:10]} to {raw.timestamp.max()[:10]}")
const = pd.read_csv(ROOT / "data" / "experiment_constants.csv").set_index("name")
for key in ["rf_frequency_hz", "etsi_sub_band", "coding_rate", "distance_step_m",
            "target_packets_per_configuration"]:
    unit = const.loc[key, "unit"]
    print(f"Constant {key}: {const.loc[key, 'value']}"
          + (f" {unit}" if isinstance(unit, str) else ""))
raw["date"] = raw.timestamp.str[:10]
multi_day = raw.groupby("distance_m").date.nunique()
print(f"Distances measured on more than one date: "
      f"{(multi_day > 1).sum()} of {len(multi_day)} "
      f"({', '.join(str(d) for d in multi_day[multi_day > 1].index)} m)")

# ---------------------------------------------------------------- unit conversion
section("1b. Unit conversion: dBm (logarithmic) to real power")
print("P(mW) = 10^(P(dBm)/10); 1 mW = 1 000 000 nW")
print("Transmit power:")
for v in sorted(int(v) for v in raw.tp_dbm.unique()):
    print(f"  {v:3d} dBm = {dbm_to_mw(v):.2f} mW")
print("Received power:")
for v in [-40, -50, -60, -70, -80]:
    print(f"  {v:3d} dBm = {dbm_to_nw(v):g} nW")
first = raw.iloc[0]
print(f"First packet in the file: RSSI {first.rssi:.0f} dBm = 10^({first.rssi:.0f}/10) mW = "
      f"{dbm_to_nw(first.rssi):.4f} nW")
print(f"Why convert before averaging: the mean of -50 and -60 dBm is -55 dBm = "
      f"{dbm_to_nw(-55):.2f} nW, but the mean of 10 nW and 1 nW is "
      f"{(dbm_to_nw(-50) + dbm_to_nw(-60)) / 2:.2f} nW")

# ---------------------------------------------------------------- EDA
section("2. EDA checks")
print("Missing values per column (non-zero only):")
na = raw.isna().sum()
print(na[na > 0].to_string())
print(f"Duplicated rows: {raw.duplicated().sum()}")
lost = raw[raw.packet_lost == 1]
print(f"Lost packets: {len(lost)} ({100 * len(lost) / len(raw):.2f} % of rows); "
      f"their payload_size_bytes is {lost.payload_size_bytes.unique().tolist()} "
      f"but rssi is filled (mean {lost.rssi.mean():.1f} dBm) -> excluded")
rx = raw[raw.packet_lost == 0].copy()
rx["power_nw"] = dbm_to_nw(rx.rssi)
rx["tp_mw"] = dbm_to_mw(rx.tp_dbm)
rx["bw_khz"] = rx.bw_hz / 1000
print(f"Received packets kept: {len(rx)}")
print(f"RSSI range of received packets: {rx.rssi.min():.0f} to {rx.rssi.max():.0f} dBm = "
      f"{rx.power_nw.min():.4f} to {rx.power_nw.max():.1f} nW (physically plausible: "
      f"far below the {rx.tp_mw.max():.0f} mW transmitted)")
g = rx.groupby(FEATURES).power_nw
cv_pct = 100 * g.std() / g.mean()
print(f"Within-configuration spread of the power (sd / mean): median {cv_pct.median():.1f} %; "
      f"across all received packets: {100 * rx.power_nw.std() / rx.power_nw.mean():.0f} % "
      f"-> one row per configuration")
print("Rank correlation (Spearman) of features with received power:")
print(rx[FEATURES + ["power_nw"]].corr(method="spearman")["power_nw"].drop("power_nw").round(3).to_string())
print("Dropped columns: rssi_corrected, kalman_rssi, sma_rssi (transforms of the "
      "target -> leakage); per_config, energy_*, timing columns, payload, "
      "airtime_ms (lookup of SF/BW/payload, redundant)")

# aggregate to one row per configuration: the mean is taken over real power, not over dBm
df = (rx.groupby(FEATURES)
        .agg(rx_power_nw=("power_nw", "mean"), n_rx=("power_nw", "size"),
             rssi_mean_dbm=("rssi", "mean"))
        .reset_index())
print(f"Modelling table: {len(df)} rows (configurations) x {len(FEATURES)} features; "
      f"received packets per configuration: min {df.n_rx.min()}, "
      f"median {df.n_rx.median():.0f}, max {df.n_rx.max()}")
low_by = 100 * (1 - dbm_to_nw(df.rssi_mean_dbm) / df[TARGET])
print(f"Averaging dBm instead of nW would give a power that is too low by "
      f"{low_by.mean():.1f} % on average and {low_by.max():.1f} % at worst")
per_cfg = raw.assign(tp_mw=dbm_to_mw(raw.tp_dbm), bw_khz=raw.bw_hz / 1000)
per_cfg = per_cfg.groupby(FEATURES).packet_lost.mean().rename("per").reset_index()
low = df.merge(per_cfg, on=FEATURES).nsmallest(3, "n_rx")
print("Configurations with fewest received packets:")
for _, r in low.iterrows():
    print(f"  d={r.distance_m} m, SF{int(r.sf)}, BW={r.bw_khz:g} kHz, TP={r.tp_mw:.3g} mW: "
          f"{int(r.n_rx)} received, PER {r.per:.2f}")
print(f"Target {TARGET}: median {df[TARGET].median():.3f} nW, mean {df[TARGET].mean():.3f} nW, "
      f"range {df[TARGET].min():.3f} to {df[TARGET].max():.1f} nW "
      f"(largest / smallest = {df[TARGET].max() / df[TARGET].min():.0f})")
by_dist = df.groupby("distance_m")[TARGET].mean()
print("Mean received power per distance (nW):")
print(by_dist.round(3).to_string())

# is the weak signal at 56.25 m caused by the day or by the place? compare it with 62.5 m,
# setting by setting, separately for each day on which 56.25 m was measured
rx["date"] = rx.timestamp.str[:10]
link = ["sf", "bw_khz", "tp_mw"]
ref = rx[rx.distance_m == 62.5].groupby(link).power_nw.mean()
print(f"62.5 m was measured on: {', '.join(sorted(rx[rx.distance_m == 62.5].date.unique()))}")
for day, q in rx[rx.distance_m == 56.25].groupby("date"):
    ratio = (ref / q.groupby(link).power_nw.mean()).dropna()
    print(f"  56.25 m on {day}, {len(ratio)} settings: 62.5 m receives {ratio.median():.2f} times "
          f"more power (median; minimum {ratio.min():.2f} times)")

# Figure 1: received power vs distance, per transmit power
TPS = sorted(df.tp_mw.unique())
TP_NAME = {tp: f"{tp:.2f}".rstrip("0").rstrip(".") + " mW" for tp in TPS}
fig, ax = plt.subplots(figsize=(6.4, 4.2))
for tp, mk, colour in zip(TPS, ["o", "s", "^"], figstyle.TP_COLOURS.values()):
    m = df[df.tp_mw == tp].groupby("distance_m")[TARGET].mean()
    ax.plot(m.index, m.values, marker=mk, color=colour, label=f"transmit power {TP_NAME[tp]}")
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xticks([6.25, 12.5, 25, 50, 100], ["6.25", "12.5", "25", "50", "100"])
ax.set_xticks([], minor=True)
ax.set_yticks([0.01, 0.1, 1, 10, 100], ["0.01", "0.1", "1", "10", "100"])
ax.set_xlabel("Distance (m), log scale")
ax.set_ylabel("Mean received power (nW), log scale")
ax.set_title("Received power vs distance, averaged over SF and BW")
ax.grid(True, which="both")
ax.legend()
fig.tight_layout()
fig.savefig(FIG / "fig1_rssi_vs_distance.png", dpi=150)
plt.close(fig)
for tp in TPS:
    print(f"Mean received power at transmit power {TP_NAME[tp]}: {df[df.tp_mw == tp][TARGET].mean():.3f} nW")

# ---------------------------------------------------------------- split
section("3. Split and folds")
X, y = df[FEATURES], df[TARGET]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=SEED)
print(f"Random 80/20 split of configurations, random_state={SEED}: "
      f"train {len(X_tr)} rows, test {len(X_te)} rows")
print(f"Strongest configuration: {y_tr.max():.1f} nW in training, {y_te.max():.1f} nW in test")
cv = KFold(n_splits=5, shuffle=True, random_state=SEED)
print(f"CV: KFold(n_splits=5, shuffle=True, random_state={SEED}) on training rows only; "
      "metric MAE in nW")

# ---------------------------------------------------------------- models
section("4. Models (pipelines, CV hyperparameter search)")
# Path loss is a power law, P = K * d^-n * P_tx^a * ...; taking log10 of both sides makes it
# linear, so it can be fitted by linear regression. Predictions are turned back into nW.
path_loss_features = ColumnTransformer([
    ("log10", FunctionTransformer(np.log10), ["distance_m", "bw_khz", "tp_mw"]),
    ("linear", "passthrough", ["sf"]),
])
DUMMY, LINEAR = "Dummy (median)", "Linear (path-loss power law)"
models = {
    DUMMY: (make_pipeline(DummyRegressor(strategy="median")), {}),
    LINEAR: (TransformedTargetRegressor(
        make_pipeline(path_loss_features, LinearRegression()),
        func=np.log10, inverse_func=pow10), {}),
    "k-NN": (
        make_pipeline(StandardScaler(), KNeighborsRegressor()),
        {"kneighborsregressor__n_neighbors": [1, 2, 3, 5, 8, 12, 20, 30],
         "kneighborsregressor__weights": ["uniform", "distance"]}),
    "SVR": (
        make_pipeline(StandardScaler(), SVR(kernel="rbf")),
        {"svr__C": [10, 100, 1000, 3000],
         "svr__gamma": [0.03, 0.1, 0.3],
         "svr__epsilon": [0.01, 0.1]}),
    "Random forest": (
        make_pipeline(RandomForestRegressor(n_estimators=300, random_state=SEED)),
        {"randomforestregressor__max_depth": [4, 8, 16, None],
         "randomforestregressor__min_samples_leaf": [1, 2, 4, 8],
         "randomforestregressor__max_features": [0.5, 1.0]}),
    "Gradient boosting": (
        make_pipeline(GradientBoostingRegressor(random_state=SEED)),
        {"gradientboostingregressor__n_estimators": [100, 300, 600],
         "gradientboostingregressor__learning_rate": [0.03, 0.1, 0.3],
         "gradientboostingregressor__max_depth": [3, 5, 7, 9]}),
}

results = {}
fitted = {}
for name, (pipe, grid) in models.items():
    gs = GridSearchCV(pipe, grid or {}, cv=cv, scoring="neg_mean_absolute_error",
                      n_jobs=-1)
    gs.fit(X_tr, y_tr)
    i = gs.best_index_
    folds = np.array([-gs.cv_results_[f"split{k}_test_score"][i] for k in range(5)])
    best = {k.split("__")[1]: v for k, v in gs.best_params_.items()}
    results[name] = {"params": best, "cv_mae_mean": folds.mean(),
                     "cv_mae_sd": folds.std(ddof=1), "folds": folds.round(3).tolist()}
    fitted[name] = gs.best_estimator_
    edge = []
    for k, vals in (grid or {}).items():
        v = gs.best_params_[k]
        if isinstance(vals[0], (int, float)) and None not in vals and len(vals) > 2:
            num = [x for x in vals if x is not None]
            if v in (num[0], num[-1]):
                short = k.split("__")[1]
                lowest = {"min_samples_leaf": 1, "n_neighbors": 1}.get(short)
                edge.append(short + (" (= smallest allowed value)" if v == lowest
                                     else " (no further gain, see next line)" if short == "n_estimators"
                                     else " -> widen grid"))
    print(f"{name}: grid size {len(gs.cv_results_['params'])}, best {best or 'fixed settings'}, "
          f"CV MAE {folds.mean():.3f} +/- {folds.std(ddof=1):.3f} nW"
          + (f"  [best on grid edge: {', '.join(edge)}]" if edge else ""))

    if name == "Gradient boosting":
        g_cv = pd.DataFrame(gs.cv_results_)
        same = g_cv[(g_cv.param_gradientboostingregressor__max_depth == best["max_depth"])
                    & (g_cv.param_gradientboostingregressor__learning_rate == best["learning_rate"])]
        print("  CV MAE against number of trees: " + ", ".join(
            f"{n} trees {-m:.3f} nW" for n, m in
            zip(same.param_gradientboostingregressor__n_estimators, same.mean_test_score)))

# exponents of the fitted power law
lin = fitted[LINEAR].regressor_[-1]
coef = dict(zip(["distance_m", "bw_khz", "tp_mw", "sf"], lin.coef_))
n_pl = -coef["distance_m"]
print(f"Fitted power law: P_rx = K * d^{coef['distance_m']:.2f} * P_tx^{coef['tp_mw']:.3f} * "
      f"BW^{coef['bw_khz']:.3f} * 10^({coef['sf']:.4f} SF)")
print(f"Fitted path-loss exponent n = {n_pl:.2f} (free space: n = 2); "
      f"doubling the distance divides the received power by {2 ** n_pl:.2f}")
print(f"Doubling the transmit power multiplies the received power by {2 ** coef['tp_mw']:.2f} "
      f"(ideal: 2)")

# choose by CV error only (test set not yet used)
non_dummy = {k: v for k, v in results.items() if not k.startswith("Dummy")}
chosen = min(non_dummy, key=lambda k: non_dummy[k]["cv_mae_mean"])
print(f"Chosen model (lowest CV MAE): {chosen}")
runner_up = sorted(non_dummy, key=lambda k: non_dummy[k]["cv_mae_mean"])[1]
gap_cv = results[runner_up]["cv_mae_mean"] - results[chosen]["cv_mae_mean"]
print(f"CV MAE gap to runner-up ({runner_up}): {gap_cv:.3f} nW = "
      f"{gap_cv / results[chosen]['cv_mae_sd']:.1f} fold-sd of the chosen model")
wins = sum(a < b for a, b in zip(results[chosen]["folds"], results[runner_up]["folds"]))
print(f"{chosen} has the lower MAE in {wins} of 5 folds")

# ---------------------------------------------------------------- test once
section("5. Test set, not used for any choice")
for name, est in fitted.items():
    pred = est.predict(X_te)
    results[name]["test_mae"] = mean_absolute_error(y_te, pred)
    results[name]["test_rmse"] = root_mean_squared_error(y_te, pred)
    results[name]["test_rel"] = rel_err(y_te, pred)
    results[name]["test_negative"] = int((pred < 0).sum())

print(f"{'Model':34s} | {'hyperparameters':55s} | {'CV MAE (nW)':15s} | test MAE | test RMSE | median rel. error")
for name, r in results.items():
    params = ", ".join(f"{k}={v}" for k, v in r["params"].items()) or "fixed settings"
    print(f"{name:34s} | {params:55s} | {r['cv_mae_mean']:.3f} +/- {r['cv_mae_sd']:.3f} | "
          f"{r['test_mae']:.3f}    | {r['test_rmse']:6.3f}    | {r['test_rel']:.1f} %")
print("Test predictions below 0 nW (physically impossible): "
      + ", ".join(f"{k} {r['test_negative']}" for k, r in results.items()))
d = results[DUMMY]["test_mae"]
c = results[chosen]["test_mae"]
print(f"{chosen} test MAE is {100 * (1 - c / d):.1f} % lower than the dummy "
      f"({c:.3f} vs {d:.3f} nW)")

# ---------------------------------------------------------------- generalisation to unseen distances
section("6. Limitation check: leave-one-distance-out CV (training rows only)")
logo = LeaveOneGroupOut()
near = X_tr.distance_m.values <= 25
for name, est in fitted.items():
    held = cross_val_predict(clone(est), X_tr, y_tr, groups=X_tr.distance_m, cv=logo, n_jobs=-1)
    err = pd.Series(np.abs(held - y_tr.values)).groupby(X_tr.distance_m.values).mean()
    results[name]["lodo_mae_mean"] = err.mean()
    results[name]["lodo_mae_sd"] = err.std(ddof=1)
    results[name]["lodo_rel"] = rel_err(y_tr, held)
    within = cross_val_predict(clone(est), X_tr, y_tr, cv=cv, n_jobs=-1)
    results[name]["cv_rel"] = rel_err(y_tr, within)
    print(f"{name}: held-out distance MAE {err.mean():.3f} +/- {err.std(ddof=1):.3f} nW over "
          f"{len(err)} distances, median relative error {results[name]['lodo_rel']:.1f} %  "
          f"(random folds: {results[name]['cv_mae_mean']:.3f} nW, {results[name]['cv_rel']:.1f} %); "
          f"held-out MAE up to 25 m {np.abs(held - y_tr.values)[near].mean():.3f} nW, "
          f"beyond 25 m {np.abs(held - y_tr.values)[~near].mean():.3f} nW")

# ---------------------------------------------------------------- diagnostics
section(f"7. Diagnostics for the chosen model: {chosen}")
best_est = fitted[chosen]

# 7a learning curve
sizes, tr_sc, va_sc = learning_curve(
    clone(best_est), X_tr, y_tr, cv=cv, scoring="neg_mean_absolute_error",
    train_sizes=np.linspace(0.1, 1.0, 8), n_jobs=-1, shuffle=True, random_state=SEED)
tr_mae, va_mae = -tr_sc.mean(axis=1), -va_sc.mean(axis=1)
print("Learning curve (training rows | train MAE | validation MAE, nW):")
for s, a, b in zip(sizes, tr_mae, va_mae):
    print(f"  {s:4d} | {a:.3f} | {b:.3f}")
gap = va_mae[-1] - tr_mae[-1]
print(f"At {sizes[-1]} rows: train {tr_mae[-1]:.3f} nW, validation {va_mae[-1]:.3f} nW, "
      f"gap {gap:.3f} nW; validation MAE fell {va_mae[-2] - va_mae[-1]:.3f} nW over the "
      f"last step ({sizes[-2]} -> {sizes[-1]} rows)")
print("Minimum leaf size of the forest (train MAE | validation MAE, nW):")
for leaf in [1, 2, 4, 8]:
    q = cross_validate(clone(best_est).set_params(randomforestregressor__min_samples_leaf=leaf),
                       X_tr, y_tr, cv=cv, scoring="neg_mean_absolute_error",
                       return_train_score=True, n_jobs=-1)
    print(f"  {leaf} | {-q['train_score'].mean():.3f} | {-q['test_score'].mean():.3f}")
fig, ax = plt.subplots(figsize=(6.4, 4.2))
ax.plot(sizes, tr_mae, "o-", color=figstyle.MUTED, label="Training MAE")
ax.plot(sizes, va_mae, "s-", color=figstyle.TURQUOISE, label="Validation MAE (5-fold CV)")
ax.set_xscale("log")
ax.set_xlabel("Training rows (configurations), log scale")
ax.set_ylabel("MAE (nW)")
ax.set_title(f"Learning curve - {chosen}")
ax.grid(True, which="both")
ax.legend()
fig.tight_layout()
fig.savefig(FIG / "fig2_learning_curve.png", dpi=150)
plt.close(fig)

# 7b residuals on the test set (same single evaluation as section 5)
pred = best_est.predict(X_te)
res = y_te.values - pred
print(f"Test residual y - y_hat: mean {res.mean():.3f} nW, sd {res.std(ddof=1):.3f} nW, "
      f"max |r| {np.abs(res).max():.3f} nW")
band = pd.DataFrame({"distance_m": X_te.distance_m.values, "r": res,
                     "tp_mw": X_te.tp_mw.values, "y": y_te.values})
band["a"] = band.r.abs()
band["rel"] = 100 * band.a / band.y
band_mean = band.groupby("distance_m").r.agg(["mean", "count"])
print("Test residuals per distance (mean residual nW | mean |residual| nW | median relative error | n):")
for dist, q in band.groupby("distance_m"):
    print(f"  {dist:6.2f} m: {q.r.mean():+7.3f} | {q.a.mean():6.3f} | {q.rel.median():5.1f} % | {len(q)}")
print(f"Mean |residual| up to 25 m: {band[band.distance_m <= 25].a.mean():.3f} nW; "
      f"beyond 25 m: {band[band.distance_m > 25].a.mean():.3f} nW")
print(f"Share of the total absolute test error from the 10 largest residuals: "
      f"{100 * band.a.nlargest(10).sum() / band.a.sum():.0f} %")
print("Per transmit power (mean |residual| nW | median relative error):")
for tp, q in band.groupby("tp_mw"):
    print(f"  {TP_NAME[tp]:8s}: {q.a.mean():.3f} | {q.rel.median():.1f} %")
fig, ax = plt.subplots(figsize=(6.4, 4.2))
ax.scatter(band.distance_m, band.r, s=14, alpha=0.6, color=figstyle.TURQUOISE,
           label="Test configuration")
ax.plot(band_mean.index, band_mean["mean"], "_-", ms=14, lw=1.2,
        color=figstyle.MAGENTA, mew=2,
        label="Mean residual per distance")
ax.axhline(0, c=figstyle.MUTED, lw=0.8)
ax.set_xlabel("Distance (m)")
ax.set_yscale("symlog", linthresh=0.1)
ax.set_ylim(-40, 90)
ax.set_yticks([-10, -1, -0.1, 0, 0.1, 1, 10], ["-10", "-1", "-0.1", "0", "0.1", "1", "10"])
ax.set_ylabel("Residual: true - predicted (nW), symlog scale")
ax.set_title(f"Test residuals vs distance - {chosen}")
ax.grid(True)
ax.legend(loc="upper right", ncol=2, fontsize=8)
fig.tight_layout()
fig.savefig(FIG / "fig3_residuals.png", dpi=150)
plt.close(fig)

# 7c permutation importance on the test set
N_REPEATS = 30
pi = permutation_importance(best_est, X_te, y_te, n_repeats=N_REPEATS, n_jobs=-1,
                            random_state=SEED, scoring="neg_mean_absolute_error")
print(f"Permutation importance (rise in test MAE when shuffled, nW; "
      f"n_repeats={N_REPEATS}, random_state={SEED}):")
order = np.argsort(-pi.importances_mean)
for j in order:
    print(f"  {FEATURES[j]:11s} {pi.importances_mean[j]:.3f} +/- {pi.importances_std[j]:.3f}")
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.barh([FEATURES[j] for j in order][::-1], pi.importances_mean[order][::-1],
        xerr=pi.importances_std[order][::-1], color=figstyle.TURQUOISE, ecolor=figstyle.INK)
ax.set_xlabel("Rise in test MAE when feature is shuffled (nW)")
ax.set_title(f"Permutation importance - {chosen}")
ax.grid(True, axis="x")
fig.tight_layout()
fig.savefig(FIG / "fig4_permutation_importance.png", dpi=150)
plt.close(fig)

# ---------------------------------------------------------------- save
out = {"seed": SEED, "n_train": len(X_tr), "n_test": len(X_te), "chosen": chosen,
       "path_loss_exponent": n_pl, "results": results,
       "permutation_importance_nw": {FEATURES[j]: pi.importances_mean[j] for j in order}}
(ROOT / "code" / "model_results.json").write_text(
    json.dumps(out, indent=2, default=float), encoding="utf-8")
# data for the animated charts on index.md (nothing printed): the curves of figure 1 and the MAEs above
(FIG / "data").mkdir(exist_ok=True)
story = {"distance_m": [float(d) for d in sorted(df.distance_m.unique())],
         "power_by_tp_nw": [{"tp": TP_NAME[tp], "nw": [round(float(v), 4) for v in
                             df[df.tp_mw == tp].groupby("distance_m")[TARGET].mean()]} for tp in TPS],
         "test_mae": {k: round(float(v["test_mae"]), 3) for k, v in results.items()},
         "cv_rel": {k: round(float(v["cv_rel"]), 1) for k, v in results.items()},
         "unseen_distance_rel": {k: round(float(v["lodo_rel"]), 1) for k, v in results.items()},
         "n_configs": len(df), "chosen": chosen}
(FIG / "data" / "lora_story.json").write_text(json.dumps(story, separators=(",", ":")), encoding="utf-8")
# and one row per configuration for the 3D point cloud at the start of the model part
cfg = {"columns": FEATURES + [TARGET],
       "rows": [[float(f"{v:.4g}") for v in r] for r in df[FEATURES + [TARGET]].itertuples(index=False)]}
(FIG / "data" / "lora_configs.json").write_text(json.dumps(cfg, separators=(",", ":")), encoding="utf-8")
print("\nSaved figures to figures/ and results to code/model_results.json")
