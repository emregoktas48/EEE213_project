# EEE213 Scientific Programming — Term Project

**Emre Göktaş** · İzmir Kâtip Çelebi University · 2026–27 Fall

## Abstract — numerical problem

**Problem.** Find the capacitor voltage of a series RC circuit (V_S = 5 V, R = 1 kΩ, C = 100 µF) at t = τ = 0.1 s after it is connected to a DC source.
**Method.** I solved the charging ODE with explicit Euler and classical RK4 at four step sizes.
**Result.** v_C(0.1 s) = 3.16060 V (RK4, h = 0.01 s). This is within 1.7 µV of the exact solution and of `solve_ivp`, and step halving gives observed orders 1.02 (Euler) and 4.03 (RK4).
**Limitation.** A ±20 % capacitor tolerance moves the answer between 2.827 V and 3.567 V, far more than the numerical error.

## Abstract — data and model

**Problem.** Predict the mean received signal strength (RSSI, dBm) of a 869.4 MHz LoRa link from distance, spreading factor, bandwidth and transmit power. The data are 1008 measured configurations from an open CC BY 4.0 field-test dataset.
**Method.** I compared a dummy baseline, a linear log-distance path-loss model, k-NN and a random forest. Each model is in a scikit-learn pipeline with 5-fold cross-validated hyperparameters, and the test set was used once.
**Result.** The random forest reached a test MAE of 0.645 dB against 6.831 dB for the dummy (CV MAE 0.816 ± 0.065 dB). The linear model gives a path-loss exponent of 1.76.
**Limitation.** At a distance the model has not seen, its error rises to 3.467 dB, worse than the linear model (2.797 dB).

## Pages

- [Numerical problem](numerical.md)
- [Data and model](model.md)
- [Presentation](presentation.md)
- [Code, sources and AI-use statement](code.md)
