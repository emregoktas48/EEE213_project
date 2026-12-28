---
title: Model — Predicting LoRa received power
channel: 2
---

[← Home](index.md)

# Predicting LoRa received power from link configuration

**Task.** Regression: predict the mean received power (nW) of a point-to-point LoRa link at 869.4 MHz from four configuration settings: distance (m), spreading factor (SF), bandwidth (kHz) and transmit power (mW).
**Error measure.** Mean absolute error (MAE) in nW. Because the power spans four orders of magnitude, the median relative error (%) is given as well.
**Script.** Every number on this page is printed by `python code/model.py` (output: [`code/model_output.txt`](code/model_output.txt)).

## 0. Terms and units

| Term | Meaning |
|---|---|
| Received power, RSSI | Power that arrives at the receiver's antenna. The radio chip reports it as RSSI (received signal strength indicator) in dBm. |
| Transmit power, TP | Power sent out by the transmitter. |
| Spreading factor, SF | LoRa setting from 7 to 12. One step up makes each symbol last twice as long, so a weaker signal can still be decoded, at a lower data rate. |
| Bandwidth, BW | Width of the frequency band used by the signal (kHz). Wider is faster, but lets in more noise. |
| Packet error rate, PER | Share of the sent packets that were lost. |
| Path-loss exponent, *n* | How fast power falls with distance: $$P \propto d^{-n}$$. In free space *n* = 2. |
| MAE | Mean of the absolute differences between prediction and measurement, in nW. |
| RMSE | Root mean squared error, in nW. Like MAE, but large errors count more. |
| Median relative error | Half of the predictions are closer than this percentage of the true power: the "typical" error. |
| Cross-validation (CV) | Train on 4/5 of the training rows, check on the remaining 1/5, five times. Used to choose settings without touching the test set. Each fifth is called a fold; "fold-sd" is the standard deviation of the error over the five folds. |

**Conversion to real power.** dBm is a logarithmic unit relative to 1 mW. The conversion follows from its definition:

$$P\,[\text{mW}] = 10^{\,P[\text{dBm}]/10}, \qquad 1\ \text{mW} = 10^{6}\ \text{nW}$$

| Transmit power (dBm) | Real power (mW) | | Received power (dBm) | Real power (nW) |
|---|---|---|---|---|
| 2 | 1.58 | | −80 | 0.01 |
| 12 | 15.85 | | −70 | 0.1 |
| 20 | 100.00 | | −60 | 1 |
| | | | −50 | 10 |
| | | | −40 | 100 |

Example, the first packet in the file: RSSI = −67 dBm, so $$P = 10^{-6.7}$$ mW = 0.1995 nW.

**Convert first, then average.** Averaging dBm values is not the same as averaging power. The mean of −50 and −60 dBm is −55 dBm = 3.16 nW, but the mean of 10 nW and 1 nW is 5.50 nW. In this dataset, averaging in dBm would make the power too low by 1.7 % on average and by 24.5 % in the worst configuration. An earlier version of this page did that and trained on dBm; all models here are retrained on real power.

## 1. Data card

| Field | Content |
|---|---|
| Creators and purpose | R. Croall, *LoRa Field-Test P2P CAN Telemetry Dataset* (Kaggle, version 1, DOI 10.34740/kaggle/dsv/15388911). Collected to study the reliability, RSSI, airtime and energy trade-offs of LoRa links carrying CAN-bus telemetry. |
| What one row is | Raw file: one transmitted packet (100800 rows, 20 columns). Modelling table: one radio configuration (distance, SF, BW, TP), with the target being the mean received power (nW) of its received packets (1008 rows). |
| Size and missing values | 1008 configurations = 16 distances (6.25–100 m in 6.25 m steps) × 63 SF/BW/TP combinations. That is not 72 (6 SF × 4 BW × 3 TP) because SF11–12 were not tested at 62.5 kHz and SF12 not at 125 kHz. The only missing values are 978 `airtime_ms` cells, all in lost-packet rows. No duplicated rows. |
| Collection conditions | Line of sight on a straight road, 869.4 MHz (ETSI sub-band P), coding rate 4/6, isotropic antennas, about 100 packets per configuration, measured between 2025-12-11 and 2026-02-22. |
| Known issues | Each distance is a single place on the road, so its level includes local effects (the mean is 0.153 nW at 56.25 m but 0.919 nW at 62.50 m). Some distances share a day and 9 of 16 span more than one date, so distance and date are partly mixed. Lost packets carry a filled-in RSSI value. TP = 20 dBm (100 mW) is the effective, clipped power. SF10 / 62.5 kHz / 100 mW has a high packet error rate, kept on purpose by the creator: at 12.5 m its mean power rests on only 27 received packets (PER 0.73). |
| Licence and citation | CC BY 4.0. Cited as [1] on the [code page](code.md#references). Changes: extracted from the zip archive; lost packets removed; dBm converted to nW and mW, Hz to kHz; aggregated to one row per configuration. |
| Not suitable for | Non-line-of-sight links, other frequencies or hardware, distances beyond 100 m, the untested SF/BW pairs, and predicting received power at distances not in the measured set (see the limitation in §6). |

## 2. EDA decisions

1. The 978 lost packets (0.97 % of rows) have `payload_size_bytes = 0` but a filled RSSI (mean −57.0 dBm), so they were removed; 99822 received packets remain.
2. The packet RSSI runs from −84 to −32 dBm, which is 0.0040 to 631.0 nW. This is physically plausible (far below the 100 mW transmitted), so no rows were removed as outliers.
3. Within one configuration the power varies little (sd / mean: median 18.6 %) compared with all packets together (317 %). A packet-level split would therefore put near-identical packets in both train and test, so I averaged to one row per configuration.
4. The target is very uneven: median 0.623 nW, mean 4.647 nW, range 0.010 to 206.7 nW. A few strong, short-range configurations therefore dominate any error in nW, which is why the relative error is reported next to it.
5. `rssi_corrected`, `kalman_rssi` and `sma_rssi` are transforms of the target, so they were dropped to avoid leakage. `airtime_ms` was dropped because it is a lookup of SF, BW and payload size. Timing, energy and PER columns were dropped because they are not link settings.
6. Rank correlation (Spearman) with received power: distance −0.659, TP +0.632, SF −0.055, BW +0.068. Distance and TP are expected to dominate.

![Mean received power vs distance](figures/fig1_rssi_vs_distance.png)

*Figure 1. Mean received power (nW) against distance (m), log scales, for each transmit power, averaged over SF and BW. Overall it falls with distance and rises with transmit power (mean 0.392, 2.748 and 10.802 nW at 1.58, 15.85 and 100 mW), but not smoothly: it rises from 3.226 nW at 18.75 m to 12.624 nW at 25 m and dips at 56.25 m.*

**Is the dip caused by the day or by the place?** 56.25 m was measured on two days and 62.5 m on one of them (31 December). With the same radio settings, 62.5 m receives 5.76 times more power on that same day (median of 39 settings), and 6.05 times more than 56.25 m did the day before (25 settings). The dip is there on both days, so it belongs to the place. A reflection from the ground or a nearby object is a possible cause, but the data cannot show this.

## 3. Split and validation

The question is how well the model predicts settings it has never seen, so some rows must be kept away from training.

- Random 80/20 split of the 1008 configurations with `random_state=0`: **806 training rows, 202 test rows**.
- All model choices use 5-fold CV on the training rows only: `KFold(n_splits=5, shuffle=True, random_state=0)`, with the same folds for every model.
- The split is random rather than time-ordered because the target depends on the configuration and the task is not forecasting. The cost of this choice is tested separately in §6.
- The test rows were **not used for any choice**: hyperparameters and the final model come from cross-validation only. The same 202 rows were also scored in the earlier dBm version of this page and in a trial of the unit conversion, which compared a mean with a median dummy and models trained on nW with models trained on its logarithm. They are therefore not completely fresh. The choices made after that trial have reasons that do not depend on its scores: the median is the constant with the smallest MAE, a power law becomes linear in logarithms, and the other models are trained on real power because that is the purpose of this version.

## 4. Models and results

Each model is a scikit-learn pipeline: the preparation of the features and the model are fitted together, so nothing leaks from the validation rows into training. Hyperparameters are the settings that a model does not learn by itself, such as the depth of a tree. `GridSearchCV` tries every combination in a list (the grid) and keeps the one with the lowest CV MAE.

- **Dummy**: predicts the training median, the constant with the smallest MAE.
- **Linear (path-loss power law)**: $$P_{rx} = K\, d^{-n}\, P_{tx}^{a}\, \text{BW}^{b}\, 10^{c\,\text{SF}}$$, the textbook path-loss law, where *K*, *n*, *a*, *b* and *c* are fitted to the data. Taking $$\log_{10}$$ of both sides makes it linear, so `LinearRegression` can fit it; its predictions are converted back to nW before the error is computed.
- **k-NN** (k-nearest neighbours): averages the most similar training rows. `StandardScaler` + `KNeighborsRegressor`; grid `n_neighbors` ∈ {1, 2, 3, 5, 8, 12, 20, 30} and `weights` ∈ {uniform, distance}.
- **Random forest** (my Week 10 method): averages many decision trees, each trained on a random sample of the rows. 300 trees, `random_state=0`; grid `max_depth` ∈ {4, 8, 16, None}, `min_samples_leaf` ∈ {1, 2, 4, 8} and `max_features` ∈ {0.5, 1.0}.

- **SVR** (support vector regression, RBF kernel): a smooth curve that ignores errors smaller than `epsilon`. `StandardScaler` + `SVR`; grid `C` ∈ {10, 100, 1000, 3000}, `gamma` ∈ {0.03, 0.1, 0.3} and `epsilon` ∈ {0.01, 0.1}.
- **Gradient boosting**: trees added one after another, each fitted to the errors left by the previous ones, `random_state=0`; grid `n_estimators` ∈ {100, 300, 600}, `learning_rate` ∈ {0.03, 0.1, 0.3} and `max_depth` ∈ {3, 5, 7, 9}. The best `n_estimators` sits at the grid edge, but the CV MAE no longer changes from 300 to 600 trees (1.705 nW).

All models except the linear one are trained directly on the power in nW.

| Model | Hyperparameters (chosen by CV) | CV MAE, mean ± sd (nW) | Test MAE (nW) | Test RMSE (nW) | Test median relative error |
|---|---|---|---|---|---|
| Dummy (median) | — | 4.666 ± 1.004 | 3.501 | 9.354 | 88.7 % |
| Linear (power law) | fixed | 2.561 ± 0.488 | 2.235 | 6.399 | 40.0 % |
| k-NN | `n_neighbors` = 8, uniform | 2.998 ± 0.870 | 1.932 | 4.532 | 66.2 % |
| SVR | `C` = 1000, `gamma` = 0.1, `epsilon` = 0.01 | 2.515 ± 0.630 | 1.138 | 2.795 | 34.7 % |
| **Random forest** | `max_depth` = 16, `min_samples_leaf` = 4, `max_features` = 1.0 | **1.677 ± 0.517** | **0.949** | **2.775** | **16.2 %** |
| Gradient boosting | `max_depth` = 7, `learning_rate` = 0.1, `n_estimators` = 600 | 1.705 ± 1.129 | 0.433 | 1.372 | 7.8 % |

*Table 1. Bold: the chosen model. All models use the same split, folds and metric. CV sd is over the 5 folds (ddof = 1). It is large because a few very strong signals fall into different folds.*

**Why is the test MAE lower than the CV MAE?** The test rows happen to contain fewer extreme signals: the strongest is 64.1 nW, against 206.7 nW in training. The dummy shows the same drop (4.666 to 3.501 nW), so the test set is simply easier. Compare models within one column, not across columns.

**Chosen model: random forest.** The rule is the lowest CV MAE; no test score was used. On the test set its MAE is 72.9 % lower than the dummy's (0.949 vs 3.501 nW).

**The choice is a close one.** Gradient boosting is only 0.029 nW behind (0.1 fold-sds), and it is better in 3 of the 5 folds; its folds vary more (sd 1.129 against 0.517 nW). It also scores better on the test set (0.433 nW). I did not switch to it for that reason: a model picked by its test score no longer has an honest test score. Gradient boosting also predicts a negative power, which is impossible, for 4 of the 202 test rows (SVR: 4, random forest: 0).

The linear model fits a path-loss exponent **n = 1.76**, close to the free-space value of 2 for a line-of-sight road: doubling the distance divides the received power by 3.39. Doubling the transmit power multiplies the received power by only 1.70, not by the ideal 2.

## 5. Diagnostics for the random forest

Three plots answer three questions: would more data help, where is the model wrong, and which settings does it use?

**How to read Figure 2.** A large gap between the curves means the model memorises the training rows (variance). Two high curves close together mean it is too simple for the pattern (bias).

![Learning curve](figures/fig2_learning_curve.png)

*Figure 2. Training and 5-fold validation MAE (nW) against training rows (log scale). At 644 rows, training MAE is 1.434 nW and validation MAE is 1.683 nW, a gap of 0.249 nW. Validation MAE was still falling (−0.077 nW over the last step).*

**Learning curve.** The validation error is still falling, so more configurations would help a little. The training error is high mainly because each leaf averages at least 4 configurations. Table 2 shows that this is the best balance: smaller leaves memorise the training rows (variance), larger ones smooth too much (bias).

| Minimum leaf size | Training MAE (nW) | Validation MAE (nW) |
|---|---|---|
| 1 | 0.570 | 1.705 |
| 2 | 1.022 | 1.688 |
| **4 (chosen)** | **1.435** | **1.677** |
| 8 | 1.792 | 1.930 |

*Table 2. Effect of the leaf size, 5-fold CV on all training rows. A more flexible forest has a much lower training error but no lower validation error.*

**How to read Figure 3.** A residual is the true value minus the prediction. Points above zero were predicted too low, points below zero too high.

![Residuals vs distance](figures/fig3_residuals.png)

*Figure 3. Test residuals, true − predicted (nW, symmetric log scale), against distance (m), with the mean residual per distance. Errors are largest close to the transmitter, where the signal is strongest: mean absolute residual 3.874 nW up to 25 m, against 0.272 nW beyond.*

**Residuals.** The overall mean is −0.264 nW and the sd 2.769 nW. At 6.25 m the model over-predicts, by 4.479 nW on average. The 10 largest residuals make up 54 % of the total test error. In relative terms the error is more even: the median relative error is 16.7 %, 16.3 % and 15.5 % at 1.58, 15.85 and 100 mW. The largest relative errors are at 6.25 m (45.1 %) and 56.25 m (38.4 %).

**How to read Figure 4.** One column of the test set is shuffled, so its information is lost. The more the error rises, the more the model needed that setting.

![Permutation importance](figures/fig4_permutation_importance.png)

*Figure 4. Permutation importance: the rise in test MAE (nW) when one feature is shuffled (`n_repeats` = 30, `random_state` = 0). Distance and transmit power dominate.*

| Feature | Rise in test MAE (nW) |
|---|---|
| `distance_m` | 5.169 ± 0.584 |
| `tp_mw` | 3.468 ± 0.546 |
| `sf` | 0.265 ± 0.104 |
| `bw_khz` | 0.105 ± 0.048 |

*Table 3. Permutation importance on the 202 test rows. This shows what the model relies on, not cause and effect.*

## 6. Claim, evidence and limitation

- **Claim.** A random forest predicts the mean received power of an unseen LoRa configuration, at a distance that was measured, with a test MAE of 0.949 nW, against 3.501 nW for the dummy. Its typical (median) error is 16.2 % of the true power.
- **Evidence.** Table 1: CV MAE 1.677 ± 0.517 nW, the lowest of the five models, although gradient boosting (1.705 ± 1.129 nW) is practically tied with it.
- **Limitation.** The accuracy depends on having seen the distance. In leave-one-distance-out CV on the training rows, the random forest's median relative error rises from 19.3 % to **76.6 %**, against 44.0 % for the linear model, 48.7 % for SVR and 72.3 % for gradient boosting. Its MAE rises to 4.686 ± 6.945 nW, no better than the dummy (4.644 ± 8.453 nW); the linear model has 4.071 ± 10.001 nW and SVR 3.077 ± 5.730 nW. The forest memorises the level measured at each place instead of a general law. For a new distance the linear model has the lowest typical error (44.0 %) and SVR the lowest MAE, but errors of this size mean that no model here is reliable at a new distance. Measuring more distances would be the real remedy.

[← Home](index.md)
