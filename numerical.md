---
title: Numerical problem
channel: 1
---

# Numerical problem — RC charging (problem 8)

Every number on this page is printed by `python code/numerical.py` (complete log: [code/numerical_output.txt](code/numerical_output.txt)).


## 0. Terms

| Term | Meaning |
|---|---|
| ODE | Ordinary differential equation: it gives the rate of change of a quantity, here how fast the capacitor voltage rises (V/s), instead of the quantity itself. |
| Time constant, $$\tau$$ | $$\tau = RC$$. It sets the speed of charging: a larger resistor or capacitor charges more slowly. |
| Step size, $$h$$ | How far the method jumps forward in time in one step (s). |
| Explicit method | Computes the next voltage only from values that are already known. |
| Order | How fast the error shrinks with $$h$$. Halving $$h$$ divides the error by about $$2^1 = 2$$ for order 1 and by $$2^4 = 16$$ for order 4. |
| `solve_ivp` | SciPy's ready-made ODE solver, used here as an independent check. |

## 1. Problem statement

**Model and assumptions.** A series RC circuit is connected to an ideal DC source at t = 0. The resistor and capacitor are ideal and constant (no leakage current, no series resistance in the capacitor, no tolerance), the source has no internal resistance, the circuit is lumped and the capacitor is empty at t = 0.

**Unknown.** Capacitor voltage $$v_C(t)$$ in V, with $$0 \le v_C \le V_S$$, for $$0 \le t \le 0.1$$ s.

| Parameter | Value | Unit | Source |
|---|---|---|---|
| Source voltage $$V_S$$ | 5 | V | stated assumption (common logic supply) |
| Resistance $$R$$ | 1 000 | Ω | stated assumption (standard E12 value) |
| Capacitance $$C$$ | $$100 \times 10^{-6}$$ | F | stated assumption (standard E12 value) |
| Time constant $$\tau = RC$$ | 0.1 | s | derived |

**Equations.** Kirchhoff's voltage law: $$V_S = R\,i + v_C$$, with capacitor current $$i = C\,dv_C/dt$$ (A). Together:

$$C\,\frac{dv_C}{dt} = \frac{V_S - v_C}{R}, \qquad v_C(0) = 0\ \text{V}$$

Each side is a current in A.

**Question.** The capacitor voltage at t = τ = 0.1 s.

## 2. Derivation

In words: the empty capacitor feels the full source voltage, so it charges fast. As it fills, less voltage is left across the resistor, the current falls, and charging slows down.

Dividing the equation by C gives the form solved by Euler and RK4, with one state variable:

$$\frac{dv_C}{dt} = g(t, v_C) = \frac{V_S - v_C}{RC} \quad (\text{V/s}), \qquad v_C(0) = 0\ \text{V}$$

Derivative of $$g$$ with respect to the state, by hand: $$\partial g/\partial v_C = -1/(RC) = -10\ \text{s}^{-1}$$.

Exact solution, used only as an independent check: $$v_C(t) = V_S\left(1 - e^{-t/RC}\right)$$, so $$v_C(0.1\ \text{s}) = 5\,(1 - e^{-1}) = 3.1606027941$$ V.

## 3. Method

- **Explicit Euler:** $$v_{k+1} = v_k + h\,g(t_k, v_k)$$.
- **Classical RK4:** $$k_1 = g(t_k, v_k)$$, $$k_2 = g(t_k + h/2,\ v_k + h k_1/2)$$, $$k_3 = g(t_k + h/2,\ v_k + h k_2/2)$$ and $$k_4 = g(t_k + h,\ v_k + h k_3)$$, then

  $$v_{k+1} = v_k + \frac{h}{6}(k_1 + 2k_2 + 2k_3 + k_4)$$

- **Start:** $$t = 0$$ s, $$v_C = 0$$ V. **Final time:** 0.1 s.
- **Step sizes:** $$h$$ = 0.02, 0.01, 0.005 and 0.0025 s (5 to 40 steps); each halving shows the order of the method.
- **Reported result:** RK4 with $$h = 0.01$$ s (10 steps).

**Difference between the two.** Euler measures the slope once, at the start of the step, and follows it to the end. The true slope falls during the step, so Euler ends too high. RK4 measures the slope four times (start, twice in the middle, end) and takes a weighted average.

**The first step by hand** ($$h = 0.01$$ s, starting from $$v_C = 0$$ V):

| Method | Slopes (V/s) | $$v_C(0.01\ \text{s})$$ (V) |
|---|---|---|
| Euler | (5 − 0) / 0.1 = 50.0000 | 0.01 × 50 = 0.500000 |
| RK4 | $$k_1$$ = 50.0000, $$k_2$$ = 47.5000, $$k_3$$ = 47.6250, $$k_4$$ = 45.2375 | 0.475813 |
| Exact | – | 0.475813 |

After a single step Euler is already visibly too high, while RK4 agrees with the exact value in all six decimals shown.

## 4. Results

Step-size table, $$v_C$$ at $$t = 0.1$$ s (error = absolute difference between numerical and exact; ratio = previous error / this error):

| $$h$$ (s) | Euler $$v_C$$ (V) | Euler error (V) | ratio | RK4 $$v_C$$ (V) | RK4 error (V) | ratio |
|---|---|---|---|---|---|---|
| 0.0200 | 3.36160000 | 2.01 × 10⁻¹ | – | 3.1605738094 | 2.90 × 10⁻⁵ | – |
| 0.0100 | 3.25660780 | 9.60 × 10⁻² | 2.09 | 3.1606011279 | 1.67 × 10⁻⁶ | 17.40 |
| 0.0050 | 3.20757039 | 4.70 × 10⁻² | 2.04 | 3.1606026943 | 9.99 × 10⁻⁸ | 16.68 |
| 0.0025 | 3.18383780 | 2.32 × 10⁻² | 2.02 | 3.1606027880 | 6.11 × 10⁻⁹ | 16.34 |

**Result:** $$v_C(0.1\ \text{s})$$ = 3.16060 V (RK4, $$h = 0.01$$ s). The charging current at that moment is $$i = (V_S - v_C)/R$$ = 1.8394 mA.

![RC charging results](figures/rc_charging.png)

*Figure 1. (a) Capacitor voltage $$v_C$$ (V) against time $$t$$ (s): exact, Euler and RK4 with $$h = 0.02$$ s; Euler overshoots, RK4 lies on the exact curve. (b) Error in $$v_C$$ at $$t = 0.1$$ s (V) against step size $$h$$ (s), log–log: slopes 1 (Euler) and 4 (RK4).*

## 5. Verification

Three independent checks: does the error shrink as the theory says, is the hand-derived derivative right, and do other methods give the same answer?

**Order check (step halving).** Halving $$h$$ divides the Euler error by 2.09, 2.04, 2.02 (observed order 1.02) and the RK4 error by 17.40, 16.68, 16.34 (observed order 4.03), as expected for orders 1 and 4.

**Finite-difference check of $$\partial g/\partial v_C$$.** The derivative is also estimated by changing $$v_C$$ a little and seeing how much $$g$$ changes ($$h = 10^{-6}$$ V, at $$v_C$$ = 0, 2.5 and 4.9 V): hand value $$-10\ \text{s}^{-1}$$, largest difference $$3.2 \times 10^{-9}\ \text{s}^{-1}$$.

**Independent check.**

| Check | $$v_C(0.1\ \text{s})$$ (V) | Difference from result |
|---|---|---|
| Exact solution $$V_S(1 - e^{-1})$$ | 3.1606027941 | $$1.7 \times 10^{-6}$$ V |
| `scipy.integrate.solve_ivp` (DOP853, rtol $$10^{-12}$$) | 3.1606027941 | $$1.7 \times 10^{-6}$$ V |
| **Result: RK4, $$h = 0.01$$ s** | **3.1606011279** | – |

The result agrees with the exact solution to within 1.7 µV (0.00005 %).

## 6. Interpretation

**Physical meaning.** After one time constant (0.1 s) the capacitor holds 63.2 % of the source voltage, 3.16 V, and the current has fallen from 5.0 mA to 1.84 mA. It reaches 99 % of 5 V after 0.4605 s ($$4.61\,\tau$$), so the capacitor can be treated as charged about 0.5 s after switch-on.

**Limitation.** The model uses the nominal capacitance. A typical 100 µF electrolytic capacitor has a ±20 % tolerance, which changes $$\tau$$ and moves $$v_C(0.1\ \text{s})$$ between 2.827 V (C + 20 %) and 3.567 V (C − 20 %), far more than the numerical error. Leakage current, also ignored, would keep the final voltage slightly below 5 V.

[Back to home](index.md)
