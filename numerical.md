# Numerical problem — RC charging (problem 8)

Every number on this page is printed by `python code/numerical.py` (complete log: [code/numerical_output.txt](code/numerical_output.txt)).

## 1. Problem statement

**Model and assumptions.** A series RC circuit is connected to an ideal DC source at t = 0. The resistor and capacitor are ideal and constant (no leakage current, no series resistance in the capacitor, no tolerance), the source has no internal resistance, the circuit is lumped and the capacitor is empty at t = 0.

**Unknown.** Capacitor voltage v_C(t) in V, with 0 ≤ v_C ≤ V_S, for 0 ≤ t ≤ 0.1 s.

| Parameter | Value | Unit | Source |
|---|---|---|---|
| Source voltage V_S | 5 | V | stated assumption (common logic supply) |
| Resistance R | 1 000 | Ω | stated assumption (standard E12 value) |
| Capacitance C | 100 × 10⁻⁶ | F | stated assumption (standard E12 value) |
| Time constant τ = R·C | 0.1 | s | derived |

**Equations.** Kirchhoff's voltage law: V_S = R·i + v_C, with capacitor current i = C·dv_C/dt (A). Together:

C·dv_C/dt = (V_S − v_C)/R,   v_C(0) = 0 V

Each side is a current in A.

**Question.** The capacitor voltage at t = τ = 0.1 s.

## 2. Derivation

Dividing the equation by C gives the form solved by Euler and RK4, with one state variable:

dv_C/dt = g(t, v_C) = (V_S − v_C)/(R·C)   (V/s),   v_C(0) = 0 V

Derivative of g with respect to the state, by hand: ∂g/∂v_C = −1/(R·C) = −10 s⁻¹.

Exact solution, used only as an independent check: v_C(t) = V_S·(1 − exp(−t/(R·C))), so v_C(0.1 s) = 5·(1 − e⁻¹) = 3.1606027941 V.

## 3. Method

- **Explicit Euler:** v_{k+1} = v_k + h·g(t_k, v_k).
- **Classical RK4:** k₁ = g(t_k, v_k), k₂ = g(t_k + h/2, v_k + h·k₁/2), k₃ = g(t_k + h/2, v_k + h·k₂/2), k₄ = g(t_k + h, v_k + h·k₃), v_{k+1} = v_k + h·(k₁ + 2k₂ + 2k₃ + k₄)/6.
- **Start:** t = 0 s, v_C = 0 V. **Final time:** 0.1 s.
- **Step sizes:** h = 0.02, 0.01, 0.005 and 0.0025 s (5 to 40 steps); each halving shows the order of the method.
- **Reported result:** RK4 with h = 0.01 s (10 steps).

## 4. Results

Step-size table, v_C at t = 0.1 s (error = |numerical − exact|; ratio = previous error / this error):

| h (s) | Euler v_C (V) | Euler error (V) | ratio | RK4 v_C (V) | RK4 error (V) | ratio |
|---|---|---|---|---|---|---|
| 0.0200 | 3.36160000 | 2.01 × 10⁻¹ | – | 3.1605738094 | 2.90 × 10⁻⁵ | – |
| 0.0100 | 3.25660780 | 9.60 × 10⁻² | 2.09 | 3.1606011279 | 1.67 × 10⁻⁶ | 17.40 |
| 0.0050 | 3.20757039 | 4.70 × 10⁻² | 2.04 | 3.1606026943 | 9.99 × 10⁻⁸ | 16.68 |
| 0.0025 | 3.18383780 | 2.32 × 10⁻² | 2.02 | 3.1606027880 | 6.11 × 10⁻⁹ | 16.34 |

**Result:** v_C(0.1 s) = 3.16060 V (RK4, h = 0.01 s). The charging current at that moment is i = (V_S − v_C)/R = 1.8394 mA.

![RC charging results](figures/rc_charging.png)

*Figure 1. (a) Capacitor voltage v_C (V) against time t (s): exact, Euler and RK4 with h = 0.02 s; Euler overshoots, RK4 lies on the exact curve. (b) Error in v_C at t = 0.1 s (V) against step size h (s), log–log: slopes 1 (Euler) and 4 (RK4).*

## 5. Verification

**Order check (step halving).** Halving h divides the Euler error by 2.09, 2.04, 2.02 (observed order 1.02) and the RK4 error by 17.40, 16.68, 16.34 (observed order 4.03), as expected for orders 1 and 4.

**Finite-difference check of ∂g/∂v_C** (h = 10⁻⁶ V, at v_C = 0, 2.5 and 4.9 V): hand value −10 s⁻¹, largest difference 3.2 × 10⁻⁹ s⁻¹.

**Independent check.**

| Check | v_C(0.1 s) (V) | Difference from result |
|---|---|---|
| Exact solution V_S·(1 − e⁻¹) | 3.1606027941 | 1.7 × 10⁻⁶ V |
| scipy.integrate.solve_ivp (DOP853, rtol 10⁻¹²) | 3.1606027941 | 1.7 × 10⁻⁶ V |
| **Result: RK4, h = 0.01 s** | **3.1606011279** | – |

The result agrees with the exact solution to within 1.7 µV (0.00005 %).

## 6. Interpretation

**Physical meaning.** After one time constant (0.1 s) the capacitor holds 63.2 % of the source voltage, 3.16 V, and the current has fallen from 5.0 mA to 1.84 mA. It reaches 99 % of 5 V after 0.4605 s (4.61 τ), so the capacitor can be treated as charged about 0.5 s after switch-on.

**Limitation.** The model uses the nominal capacitance. A typical 100 µF electrolytic capacitor has a ±20 % tolerance, which changes τ and moves v_C(0.1 s) between 2.827 V (C + 20 %) and 3.567 V (C − 20 %), far more than the numerical error. Leakage current, also ignored, would keep the final voltage slightly below 5 V.

[Back to home](index.md)
