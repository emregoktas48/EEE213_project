---
title: Code, sources and AI use
---

# Code, sources and AI-use statement

[← Home](index.md)

## Reproducing the numbers

Run every command from the repository folder. Each script prints every number shown on its page.

```
pip install -r requirements.txt
```

| Page | Command | Output log | One line of actual output |
|---|---|---|---|
| [Numerical](numerical.md) | `python code/numerical.py` | [numerical_output.txt](code/numerical_output.txt) | `result (RK4, h = 0.01 s):       v(0.1 s) = 3.1606011279 V` |
| [Model](model.md) | `python code/model.py` | [model_output.txt](code/model_output.txt) | `Random forest test MAE is 72.9 % lower than the dummy (0.949 vs 3.501 nW)` |
| [Week 10 method slides](presentation.md) | `python code/rf.py` | [rf_output.txt](code/rf_output.txt) | `[test]     MAE 2.32 MW  (evaluated once)` |
| [Week 10 evaluation slides](presentation.md) | `python code/w10_eval.py` | [w10_output.txt](code/w10_output.txt) | `[test] MAE 2.26 MW (evaluated once), 85 % below the baseline` |

**What each script does**

| Script | What it does |
|---|---|
| `code/numerical.py` | Solves the RC circuit with Euler and RK4 and checks the result in three ways. Takes a few seconds. |
| `code/model.py` | Reads the packets, converts dBm to real power, averages per configuration, trains the dummy and the five models, and tests them. Takes one to a few minutes. |
| `code/rf.py`, `code/w10_eval.py` | Print the results in the two Week 10 slide decks (power-plant data). |
| `code/figstyle.py` | Only the colours of the figures; not run by itself. |

- `code/model.py` also writes `figures/fig1`–`fig4` and `code/model_results.json`.
- `code/numerical.py` writes `figures/rc_charging.png`.
- Both also write the data of the interactive charts on the [home page](index.md) to `figures/data/` (JSON files), and take their figure colours from `code/figstyle.py`.

**Software.** Python 3.14.4, numpy 2.4.6, pandas 3.0.3, scipy 1.18.1, scikit-learn 1.9.1, matplotlib 3.11.2 (pinned in `requirements.txt`).

**Random seeds.** Only one seed is used: `SEED = 0`.

A seed fixes the "random" choices, so every run gives the same numbers.

- In `code/model.py` it sets `train_test_split(random_state=0)`, `KFold(5, shuffle=True, random_state=0)`, `RandomForestRegressor(random_state=0)`, `GradientBoostingRegressor(random_state=0)`, `learning_curve(random_state=0)` and `permutation_importance(random_state=0)`.
- `code/rf.py` and `code/w10_eval.py` use seed 0 for their folds and forests.
- `code/numerical.py` has no randomness.

## Data

- **Model page:** LoRa Field-Test P2P CAN Telemetry Dataset [1], CC BY 4.0. Source, licence and changes are in [data/README.md](data/README.md).
- **Week 10 slides only:** Combined Cycle Power Plant dataset [2], CC BY 4.0, converted from XLSX to CSV (`code/ccpp.csv`).

## References

[1] R. Croall, "LoRa Field-Test P2P CAN Telemetry Dataset," Kaggle, version 1, 2026. [Online]. Available: https://doi.org/10.34740/kaggle/dsv/15388911

[2] P. Tüfekci and H. Kaya, "Combined Cycle Power Plant," UCI Machine Learning Repository, 2014. [Online]. Available: https://doi.org/10.24432/C5002N

[3] F. Pedregosa *et al.*, "Scikit-learn: Machine learning in Python," *Journal of Machine Learning Research*, vol. 12, pp. 2825–2830, 2011.

[4] P. Virtanen *et al.*, "SciPy 1.0: Fundamental algorithms for scientific computing in Python," *Nature Methods*, vol. 17, pp. 261–272, 2020.

[5] SciPy developers, "scipy.integrate.solve_ivp," SciPy documentation. [Online]. Available: https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html

[6] EEE213 Scientific Programming, lecture slides, Weeks 6–7 (Euler and Runge–Kutta methods) and Weeks 9–14 (machine learning and project), İzmir Kâtip Çelebi University, 2026.

## AI-use statement

- **Tool and date.** Claude (Anthropic), used through Claude Code, in November–December 2026. The model page, model script and site update were done on 10 December 2026. The form answers and the video script were drafted on 17 December 2026, and the site design between 20 and 22 December 2026. On 24 December 2026, after feedback from the course instructor, the model page was changed from dBm to real power (nW, mW) and explanations of the terms were added.
- **Purpose.** To summarise the course slides and form requirements, explain concepts, draft code and page text, and design the site.
- **What was used.**
  - Claude drafted `code/numerical.py`, `code/rf.py`, `code/w10_eval.py` and `code/model.py`.
  - It also drafted the text of `model.md`, `index.md`, `presentation.md`, `code.md` and `data/README.md`.
  - It proposed the modelling choices: received power (RSSI) as the target, averaging to one row per configuration, the models and the leave-one-distance-out check.
  - It wrote the site design: the page layout and styles (`_layouts/`, `assets/css/`), the animated charts, circuit drawing and 3D views (`assets/js/`), and the figure colours (`code/figstyle.py`).
  - It rewrote `code/model.py` for the conversion from dBm to real power, added SVR and gradient boosting at my request, retrained all models, and drafted the new page text and explanations.
  - It also drafted the script of my presentation video and my answers in the submission form.
- **What was not used.**
  - The choice of dataset is my own.
  - No result on the site was invented by the AI. Every result comes from running the scripts on my own computer, and the charts on the home page read the files the scripts write.
- **How it was checked.**
  - I ran every script myself. Running `code/model.py` twice gave identical output.
  - I compared each number on the pages with the output logs.
  - I confirmed that the RK4 result matches the exact solution and `solve_ivp`.
  - I checked that the columns derived from the target (`rssi_corrected`, `kalman_rssi`, `sma_rssi`) are excluded from the features.
  - I opened every reference above to confirm it exists.
