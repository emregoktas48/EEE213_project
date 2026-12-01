# Numerical problem — RC charging (problem 8)

*In progress — sections 1–5 to be completed in Week 11.*

## Governing equation

Series RC circuit charged from a DC source through a resistor (Kirchhoff's voltage law, ideal components):

C·dv_C/dt = (V_S − v_C)/R,   v_C(0) = 0 V

- v_C: capacitor voltage, V (unknown, function of time t in s)
- V_S: source voltage, V
- R: resistance, Ω
- C: capacitance, F
- Each side is a current in A; τ = R·C is the time constant in s.

Methods: Euler and fourth-order Runge–Kutta. Independent check: exact solution v_C(t) = V_S·(1 − exp(−t/(R·C))).

[Back to home](index.md)
