"""EEE213 term project - model page.

Predict the mean received signal strength (RSSI, dBm) of a point-to-point
LoRa link from its configuration: distance, spreading factor, bandwidth and
transmit power. Every number shown on model.md is printed by this script.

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
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.model_selection import (GridSearchCV, KFold, LeaveOneGroupOut,
                                     cross_val_score, learning_curve,
                                     train_test_split)
# Note: max_depth=None (unlimited) is the upper end of its grid by construction.
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

import figstyle                # site colours for the figures (code/figstyle.py)

figstyle.use()
SEED = 0                       # the only seed; used for split, folds, RF, permutation
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "measurements.csv"
FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)

FEATURES = ["distance_m", "sf", "bw_hz", "tp_dbm"]
TARGET = "rssi_mean_dbm"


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
      f"{raw[FEATURES].drop_duplicates().shape[0]}")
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
rx = raw[raw.packet_lost == 0]
print(f"Received packets kept: {len(rx)}")
print(f"RSSI range of received packets: {rx.rssi.min():.0f} to {rx.rssi.max():.0f} dBm "
      f"(physically plausible: above receiver noise floor, below 20 dBm TX)")
cfg_sd = rx.groupby(FEATURES).rssi.std()
print(f"Within-configuration RSSI sd: median {cfg_sd.median():.2f} dB, "
      f"mean {cfg_sd.mean():.2f} dB -> one row per configuration")
print(f"Total RSSI sd across all received packets: {rx.rssi.std():.2f} dB")
print("Correlation of features with packet RSSI:")
print(rx[FEATURES + ["rssi"]].corr()["rssi"].drop("rssi").round(3).to_string())
print("Dropped columns: rssi_corrected, kalman_rssi, sma_rssi (transforms of the "
      "target -> leakage); per_config, energy_*, timing columns, payload, "
      "airtime_ms (lookup of SF/BW/payload, redundant)")

# aggregate to one row per configuration
df = (rx.groupby(FEATURES)
        .agg(rssi_mean_dbm=("rssi", "mean"), n_rx=("rssi", "size"))
        .reset_index())
print(f"Modelling table: {len(df)} rows (configurations) x {len(FEATURES)} features; "
      f"received packets per configuration: min {df.n_rx.min()}, "
      f"median {df.n_rx.median():.0f}, max {df.n_rx.max()}")
per_cfg = raw.groupby(FEATURES).packet_lost.mean().rename("per").reset_index()
low = df.merge(per_cfg, on=FEATURES).nsmallest(3, "n_rx")
print("Configurations with fewest received packets:")
for _, r in low.iterrows():
    print(f"  d={r.distance_m} m, SF{int(r.sf)}, BW={int(r.bw_hz)} Hz, TP={int(r.tp_dbm)} dBm: "
          f"{int(r.n_rx)} received, PER {r.per:.2f}")
print(f"Target {TARGET}: mean {df[TARGET].mean():.2f} dBm, "
      f"sd {df[TARGET].std():.2f} dBm, range {df[TARGET].min():.2f} "
      f"to {df[TARGET].max():.2f} dBm")
by_dist = df.groupby("distance_m")[TARGET].mean()
print("Mean RSSI per distance (dBm):")
print(by_dist.round(2).to_string())

# Figure 1: RSSI vs distance, per transmit power
fig, ax = plt.subplots(figsize=(6.4, 4.2))
for tp, mk in zip([2, 12, 20], ["o", "s", "^"]):
    m = df[df.tp_dbm == tp].groupby("distance_m")[TARGET].mean()
    ax.plot(m.index, m.values, marker=mk, color=figstyle.TP_COLOURS[tp],
            label=f"TP = {tp} dBm")
ax.set_xscale("log")
ax.set_xlabel("Distance (m), log scale")
ax.set_ylabel("Mean RSSI (dBm)")
ax.set_title("Mean RSSI vs distance, averaged over SF and BW")
ax.grid(True, which="both")
ax.legend()
fig.tight_layout()
fig.savefig(FIG / "fig1_rssi_vs_distance.png", dpi=150)
plt.close(fig)
for tp in [2, 12, 20]:
    print(f"Mean RSSI at TP = {tp} dBm: {df[df.tp_dbm == tp][TARGET].mean():.2f} dBm")

# ---------------------------------------------------------------- split
section("3. Split and folds")
X, y = df[FEATURES], df[TARGET]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=SEED)
print(f"Random 80/20 split of configurations, random_state={SEED}: "
      f"train {len(X_tr)} rows, test {len(X_te)} rows")
cv = KFold(n_splits=5, shuffle=True, random_state=SEED)
print(f"CV: KFold(n_splits=5, shuffle=True, random_state={SEED}) on training rows only; "
      "metric MAE in dB")

# ---------------------------------------------------------------- models
section("4. Models (pipelines, CV hyperparameter search)")
path_loss_features = ColumnTransformer([
    ("log10_distance", FunctionTransformer(np.log10), ["distance_m"]),
    ("log2_bw", FunctionTransformer(np.log2), ["bw_hz"]),
    ("linear", "passthrough", ["sf", "tp_dbm"]),
])
models = {
    "Dummy (mean)": (make_pipeline(DummyRegressor(strategy="mean")), {}),
    "Linear (log-distance path loss)": (
        make_pipeline(path_loss_features, LinearRegression()), {}),
    "k-NN": (
        make_pipeline(StandardScaler(), KNeighborsRegressor()),
        {"kneighborsregressor__n_neighbors": [1, 2, 3, 5, 8, 12, 20, 30],
         "kneighborsregressor__weights": ["uniform", "distance"]}),
    "Random forest": (
        make_pipeline(RandomForestRegressor(n_estimators=300, random_state=SEED)),
        {"randomforestregressor__max_depth": [4, 8, 16, None],
         "randomforestregressor__min_samples_leaf": [1, 2, 4, 8],
         "randomforestregressor__max_features": [0.5, 1.0]}),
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
        if isinstance(vals[0], (int, float)) and v is not None and len(vals) > 2:
            num = [x for x in vals if x is not None]
            if v in (num[0], num[-1]):
                short = k.split("__")[1]
                lowest = {"min_samples_leaf": 1, "n_neighbors": 1}.get(short)
                edge.append(short + (" (= smallest allowed value)" if v == lowest
                                     else " -> widen grid"))
    print(f"{name}: grid size {len(gs.cv_results_['params'])}, best {best or 'fixed settings'}, "
          f"CV MAE {folds.mean():.3f} +/- {folds.std(ddof=1):.3f} dB"
          + (f"  [best on grid edge: {', '.join(edge)}]" if edge else ""))

# path-loss exponent from the linear model
lin = fitted["Linear (log-distance path loss)"][-1]
coef = dict(zip(["log10_distance", "log2_bw", "sf", "tp_dbm"], lin.coef_))
n_pl = -coef["log10_distance"] / 10
print(f"Linear model coefficients: log10(d) {coef['log10_distance']:.2f} dB/decade, "
      f"log2(BW) {coef['log2_bw']:.3f} dB/doubling, SF {coef['sf']:.3f} dB/step, "
      f"TP {coef['tp_dbm']:.3f} dB/dB")
print(f"Fitted path-loss exponent n = {n_pl:.2f} (free space: n = 2)")

# choose by CV error only (test set not yet used)
non_dummy = {k: v for k, v in results.items() if not k.startswith("Dummy")}
chosen = min(non_dummy, key=lambda k: non_dummy[k]["cv_mae_mean"])
print(f"Chosen model (lowest CV MAE): {chosen}")
runner_up = sorted(non_dummy, key=lambda k: non_dummy[k]["cv_mae_mean"])[1]
gap_cv = results[runner_up]["cv_mae_mean"] - results[chosen]["cv_mae_mean"]
print(f"CV MAE gap to runner-up ({runner_up}): {gap_cv:.2f} dB = "
      f"{gap_cv / results[chosen]['cv_mae_sd']:.1f} fold-sd of the chosen model")

# ---------------------------------------------------------------- test once
section("5. Test set, evaluated once after all choices")
for name, est in fitted.items():
    pred = est.predict(X_te)
    results[name]["test_mae"] = mean_absolute_error(y_te, pred)
    results[name]["test_rmse"] = root_mean_squared_error(y_te, pred)

print(f"{'Model':34s} | {'hyperparameters':55s} | {'CV MAE (dB)':15s} | test MAE | test RMSE")
for name, r in results.items():
    params = ", ".join(f"{k}={v}" for k, v in r["params"].items()) or "fixed settings"
    print(f"{name:34s} | {params:55s} | {r['cv_mae_mean']:.3f} +/- {r['cv_mae_sd']:.3f} | "
          f"{r['test_mae']:.3f}    | {r['test_rmse']:.3f}")
d = results["Dummy (mean)"]["test_mae"]
c = results[chosen]["test_mae"]
print(f"{chosen} test MAE is {100 * (1 - c / d):.1f} % lower than the dummy "
      f"({c:.3f} vs {d:.3f} dB)")

# ---------------------------------------------------------------- generalisation to unseen distances
section("6. Limitation check: leave-one-distance-out CV (training rows only)")
logo = LeaveOneGroupOut()
for name, est in fitted.items():
    s = -cross_val_score(clone(est), X_tr, y_tr, groups=X_tr.distance_m, cv=logo,
                         scoring="neg_mean_absolute_error")
    results[name]["lodo_mae_mean"] = s.mean()
    results[name]["lodo_mae_sd"] = s.std(ddof=1)
    print(f"{name}: leave-one-distance-out MAE {s.mean():.3f} +/- {s.std(ddof=1):.3f} dB "
          f"over {len(s)} held-out distances (random-split CV: "
          f"{results[name]['cv_mae_mean']:.3f} dB)")

# ---------------------------------------------------------------- diagnostics
section(f"7. Diagnostics for the chosen model: {chosen}")
best_est = fitted[chosen]

# 7a learning curve
sizes, tr_sc, va_sc = learning_curve(
    clone(best_est), X_tr, y_tr, cv=cv, scoring="neg_mean_absolute_error",
    train_sizes=np.linspace(0.1, 1.0, 8), n_jobs=-1, shuffle=True, random_state=SEED)
tr_mae, va_mae = -tr_sc.mean(axis=1), -va_sc.mean(axis=1)
print("Learning curve (training rows | train MAE | validation MAE, dB):")
for s, a, b in zip(sizes, tr_mae, va_mae):
    print(f"  {s:4d} | {a:.3f} | {b:.3f}")
gap = va_mae[-1] - tr_mae[-1]
print(f"At {sizes[-1]} rows: train {tr_mae[-1]:.3f} dB, validation {va_mae[-1]:.3f} dB, "
      f"gap {gap:.3f} dB; validation MAE fell {va_mae[-2] - va_mae[-1]:.3f} dB over the "
      f"last step ({sizes[-2]} -> {sizes[-1]} rows)")
fig, ax = plt.subplots(figsize=(6.4, 4.2))
ax.plot(sizes, tr_mae, "o-", color=figstyle.MUTED, label="Training MAE")
ax.plot(sizes, va_mae, "s-", color=figstyle.TURQUOISE, label="Validation MAE (5-fold CV)")
ax.set_xscale("log")
ax.set_xlabel("Training rows (configurations), log scale")
ax.set_ylabel("MAE (dB)")
ax.set_title(f"Learning curve - {chosen}")
ax.grid(True, which="both")
ax.legend()
fig.tight_layout()
fig.savefig(FIG / "fig2_learning_curve.png", dpi=150)
plt.close(fig)

# 7b residuals on the test set (same single evaluation as section 5)
pred = best_est.predict(X_te)
res = y_te.values - pred
print(f"Test residual y - y_hat: mean {res.mean():.3f} dB, sd {res.std(ddof=1):.3f} dB, "
      f"max |r| {np.abs(res).max():.3f} dB")
band = pd.DataFrame({"distance_m": X_te.distance_m.values, "r": res,
                     "tp_dbm": X_te.tp_dbm.values})
band_mean = band.groupby("distance_m").r.agg(["mean", "count"])
print("Mean test residual per distance (dB, n):")
for dist, row in band_mean.iterrows():
    print(f"  {dist:6.2f} m: {row['mean']:+.3f} (n={int(row['count'])})")
inner = band_mean.drop(index=band_mean.index.max())["mean"].abs()
print(f"Largest |mean residual| excluding {band_mean.index.max()} m: "
      f"{inner.max():.3f} dB at {inner.idxmax()} m")
print("Mean |residual| per transmit power (dB):")
print(band.assign(a=band.r.abs()).groupby("tp_dbm").a.mean().round(3).to_string())
fig, ax = plt.subplots(figsize=(6.4, 4.2))
ax.scatter(band.distance_m, band.r, s=14, alpha=0.6, color=figstyle.TURQUOISE,
           label="Test configuration")
ax.plot(band_mean.index, band_mean["mean"], "_-", ms=14, lw=1.2,
        color=figstyle.MAGENTA, mew=2,
        label="Mean residual per distance")
ax.axhline(0, c=figstyle.MUTED, lw=0.8)
ax.set_xlabel("Distance (m)")
ax.set_ylabel("Residual y - y_hat (dB)")
ax.set_title(f"Test residuals vs distance - {chosen}")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIG / "fig3_residuals.png", dpi=150)
plt.close(fig)

# 7c permutation importance on the test set
N_REPEATS = 30
pi = permutation_importance(best_est, X_te, y_te, n_repeats=N_REPEATS,
                            random_state=SEED, scoring="neg_mean_absolute_error")
print(f"Permutation importance (rise in test MAE when shuffled, dB; "
      f"n_repeats={N_REPEATS}, random_state={SEED}):")
order = np.argsort(-pi.importances_mean)
for j in order:
    print(f"  {FEATURES[j]:11s} {pi.importances_mean[j]:.3f} +/- {pi.importances_std[j]:.3f}")
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.barh([FEATURES[j] for j in order][::-1], pi.importances_mean[order][::-1],
        xerr=pi.importances_std[order][::-1], color=figstyle.TURQUOISE, ecolor=figstyle.INK)
ax.set_xlabel("Rise in test MAE when feature is shuffled (dB)")
ax.set_title(f"Permutation importance - {chosen}")
ax.grid(True, axis="x")
fig.tight_layout()
fig.savefig(FIG / "fig4_permutation_importance.png", dpi=150)
plt.close(fig)

# ---------------------------------------------------------------- save
out = {"seed": SEED, "n_train": len(X_tr), "n_test": len(X_te), "chosen": chosen,
       "path_loss_exponent": n_pl, "results": results,
       "permutation_importance_db": {FEATURES[j]: pi.importances_mean[j] for j in order}}
(ROOT / "code" / "model_results.json").write_text(
    json.dumps(out, indent=2, default=float), encoding="utf-8")
# data for the animated charts on index.md (nothing printed): the curves of figure 1 and the MAEs above
(FIG / "data").mkdir(exist_ok=True)
story = {"distance_m": [float(d) for d in sorted(df.distance_m.unique())],
         "rssi_by_tp": {str(tp): [round(float(v), 2) for v in df[df.tp_dbm == tp].groupby("distance_m")[TARGET].mean()]
                        for tp in [2, 12, 20]},
         "test_mae": {k: round(float(v["test_mae"]), 3) for k, v in results.items()},
         "unseen_distance_mae": {k: round(float(v["lodo_mae_mean"]), 3) for k, v in results.items()},
         "n_configs": len(df), "chosen": chosen}
(FIG / "data" / "lora_story.json").write_text(json.dumps(story, separators=(",", ":")), encoding="utf-8")
# and one row per configuration for the 3D point cloud at the start of the model part
cfg = {"columns": FEATURES + [TARGET],
       "rows": [[float(v) for v in r] for r in df[FEATURES + [TARGET]].round(2).itertuples(index=False)]}
(FIG / "data" / "lora_configs.json").write_text(json.dumps(cfg, separators=(",", ":")), encoding="utf-8")
print("\nSaved figures to figures/ and results to code/model_results.json")
