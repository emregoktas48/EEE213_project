---
title: Model — Predicting LoRa received signal strength
channel: 2
---

[← Home](index.md)

# Predicting LoRa received signal strength from link configuration

**Task.** Regression: predict the mean received signal strength (RSSI, dBm) of a point-to-point LoRa link at 869.4 MHz from four configuration settings: distance (m), spreading factor (SF), bandwidth (Hz) and transmit power (dBm).
**Error measure.** Mean absolute error (MAE) in dB.
**Script.** Every number on this page is printed by `python code/model.py` (output: [`code/model_output.txt`](code/model_output.txt)).


## 1. Data card

| Field | Content |
|---|---|
| Creators and purpose | R. Croall, *LoRa Field-Test P2P CAN Telemetry Dataset* (Kaggle, version 1, DOI 10.34740/kaggle/dsv/15388911). Collected to study the reliability, RSSI, airtime and energy trade-offs of LoRa links carrying CAN-bus telemetry. |
| What one row is | Raw file: one transmitted packet (100800 rows, 20 columns). Modelling table: one radio configuration (distance, SF, BW, TP), with the target being the mean RSSI of its received packets (1008 rows). |
| Size and missing values | 1008 configurations = 16 distances (6.25–100 m in 6.25 m steps) × 63 SF/BW/TP combinations. That is not 72 (6 SF × 4 BW × 3 TP) because SF11–12 were not tested at 62.5 kHz and SF12 not at 125 kHz. The only missing values are 978 `airtime_ms` cells, all in lost-packet rows. No duplicated rows. |
| Collection conditions | Line of sight on a straight road, 869.4 MHz (ETSI sub-band P), coding rate 4/6, isotropic antennas, about 100 packets per configuration, measured between 2025-12-11 and 2026-02-22. |
| Known issues | Each distance was measured on its own day(s), so distance is confounded with day-to-day conditions (e.g. 56.25 m reads −71.02 dBm but 62.50 m reads −63.28 dBm). 9 of 16 distances span more than one date. Lost packets carry a filled-in RSSI value. TP = 20 dBm is the effective, clipped power. SF10 / 62.5 kHz / 20 dBm has a high packet error rate, kept on purpose by the creator: at 12.5 m its mean RSSI rests on only 27 received packets (PER 0.73). |
| Licence and citation | CC BY 4.0. Cited as [1] on the [code page](code.md#references). Changes: extracted from the zip archive; lost packets removed; aggregated to one row per configuration. |
| Not suitable for | Non-line-of-sight links, other frequencies or hardware, distances beyond 100 m, the untested SF/BW pairs, and predicting RSSI at distances not in the measured set (see the limitation in §6). |

## 2. EDA decisions

1. The 978 lost packets (0.97 % of rows) have `payload_size_bytes = 0` but a filled RSSI (mean −57.0 dBm), so they were removed; 99822 received packets remain.
2. The packet RSSI range is −84 to −32 dBm. This is physically plausible (above the receiver noise floor and below the 20 dBm transmit power), so no rows were removed as outliers.
3. Within one configuration, RSSI varies by only 0.74 dB (mean sd) against 8.82 dB overall. A packet-level split would therefore put near-identical packets in both train and test, so I averaged to one row per configuration.
4. `rssi_corrected`, `kalman_rssi` and `sma_rssi` are transforms of the target, so they were dropped to avoid leakage. `airtime_ms` was dropped because it is a lookup of SF, BW and payload size. Timing, energy and PER columns were dropped because they are not link settings.
5. Correlation with packet RSSI: distance −0.662, TP +0.641, SF −0.058, BW +0.066. Distance and TP are expected to dominate.

![Mean RSSI vs distance](figures/fig1_rssi_vs_distance.png)

*Figure 1. Mean RSSI (dBm) against distance (m, log scale) for each transmit power, averaged over SF and BW. RSSI falls with distance and rises with TP (mean −69.35, −60.47 and −55.59 dBm at 2, 12 and 20 dBm). The dip at 56.25 m is the same at all three powers, which points to a day- or site-specific effect at that distance.*

## 3. Split and validation

- Random 80/20 split of the 1008 configurations with `random_state=0`: **806 training rows, 202 test rows**.
- All model choices use 5-fold CV on the training rows only: `KFold(n_splits=5, shuffle=True, random_state=0)`, with the same folds for every model.
- The split is random rather than time-ordered because the target depends on the configuration and the task is not forecasting. The cost of this choice is tested separately in §6.
- The test set was evaluated **once**, after all hyperparameters and the final model had been chosen.

## 4. Models and results

Each model is a scikit-learn pipeline. Hyperparameters are chosen by `GridSearchCV` on MAE.

- **Dummy**: predicts the training mean.
- **Linear (log-distance path loss)**: features $$\log_{10} d$$, $$\log_2 \text{BW}$$, SF and TP, then `LinearRegression`, with fixed settings. This is the textbook path-loss model $$\text{RSSI} = A - 10\,n\,\log_{10} d$$.
- **k-NN**: `StandardScaler` + `KNeighborsRegressor`; grid `n_neighbors` ∈ {1, 2, 3, 5, 8, 12, 20, 30} and `weights` ∈ {uniform, distance}.
- **Random forest** (my Week 10 method): 300 trees, `random_state=0`; grid `max_depth` ∈ {4, 8, 16, None}, `min_samples_leaf` ∈ {1, 2, 4, 8} and `max_features` ∈ {0.5, 1.0}. The best `min_samples_leaf` = 1 sits at the grid edge, but 1 is the smallest allowed value.

| Model | Hyperparameters (chosen by CV) | CV MAE, mean ± sd (dB) | Test MAE (dB) | Test RMSE (dB) |
|---|---|---|---|---|
| Dummy (mean) | — | 7.135 ± 0.299 | 6.831 | 8.559 |
| Linear (log-distance) | fixed | 2.500 ± 0.118 | 2.431 | 3.146 |
| k-NN | `n_neighbors` = 5, uniform | 2.209 ± 0.131 | 2.058 | 2.646 |
| **Random forest** | `max_depth` = None, `min_samples_leaf` = 1, `max_features` = 1.0 | **0.816 ± 0.065** | **0.645** | **0.960** |

*Table 1. All models use the same split, folds and metric. CV sd is over the 5 folds (ddof = 1).*

**Chosen model: random forest.** It has the lowest CV MAE, and the gap to the runner-up, k-NN, is 1.39 dB = 21.4 fold-sds. On the test set it is 90.6 % better than the dummy (0.645 vs 6.831 dB).
The linear model fits a path-loss exponent **n = 1.76**, close to the free-space value of 2 for a line-of-sight road. Each extra dB of transmit power raises RSSI by only 0.763 dB.

## 5. Diagnostics for the random forest

![Learning curve](figures/fig2_learning_curve.png)

*Figure 2. Training and 5-fold validation MAE (dB) against training rows (log scale); the dummy's CV MAE is 7.135 dB (Table 1). At 644 rows, training MAE is 0.297 dB and validation MAE is 0.816 dB, a gap of 0.519 dB. Validation MAE was still falling (−0.045 dB over the last step).*

**Learning curve.** The model is **limited by variance**, not bias. Training error is small, there is a clear gap to validation error, and validation error is still falling, so more configurations would help.

![Residuals vs distance](figures/fig3_residuals.png)

*Figure 3. Test residuals y − ŷ (dB) against distance (m), with the mean residual per distance. The overall mean is +0.098 dB and the sd 0.958 dB. Per-distance means are at most 0.291 dB in size (largest at 75 m) except at 100 m (+0.875 dB, n = 16), the edge of the measured range.*

**Residuals.** There is no trend with distance. At the largest distance the model under-predicts RSSI, because a forest cannot extrapolate beyond its training range. Errors are largest at TP = 2 dBm (mean absolute residual 0.761 dB, against 0.554 dB at 12 dBm and 0.621 dB at 20 dBm).

![Permutation importance](figures/fig4_permutation_importance.png)

*Figure 4. Permutation importance: the rise in test MAE (dB) when one feature is shuffled (`n_repeats` = 30, `random_state` = 0). Distance and transmit power dominate.*

| Feature | Rise in test MAE (dB) |
|---|---|
| `distance_m` | 6.645 ± 0.227 |
| `tp_dbm` | 5.782 ± 0.258 |
| `sf` | 0.618 ± 0.052 |
| `bw_hz` | 0.302 ± 0.034 |

*Table 2. Permutation importance on the 202 test rows. This shows what the model relies on, not cause and effect.*

## 6. Claim, evidence and limitation

- **Claim.** A random forest predicts the mean RSSI of an unseen LoRa configuration, at a distance that was measured, with a test MAE of 0.645 dB, against 6.831 dB for the dummy.
- **Evidence.** Table 1 (CV MAE 0.816 ± 0.065 dB, the lowest of the four models) and Figure 3 (no distance trend in the residuals).
- **Limitation.** The accuracy depends on having seen the distance. In leave-one-distance-out CV on the training rows, random-forest MAE rises to **3.467 ± 2.237 dB**, worse than the linear path-loss model (2.797 ± 2.113 dB) and k-NN (2.680 ± 1.845 dB). The forest memorises distance-specific (day-specific) offsets, so for a new distance the simpler physical model is the safer choice.

[← Home](index.md)
