"""EEE213 numerical problem 8: charging of a series RC circuit.

Run from the repository folder:  python code/numerical.py
Prints the step-size table on numerical.md and saves figures/rc_charging.png.

Model (Kirchhoff's voltage law, ideal components, capacitor empty at t = 0):
    C dv/dt = (V_S - v)/R   ->   dv/dt = g(t, v) = (V_S - v)/(R C),   v(0) = 0 V
Question: capacitor voltage v at t = tau = R C (= 0.1 s).
Methods: explicit Euler and classical fourth-order Runge-Kutta (RK4).
Checks: order from step halving, finite-difference check of dg/dv,
exact solution v(t) = V_S (1 - exp(-t/(R C))) and scipy solve_ivp (rtol 1e-12).
"""
import json
import sys
from pathlib import Path
import numpy as np
import scipy
from scipy.integrate import solve_ivp
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import figstyle   # site colours for the figure (code/figstyle.py)

# ---- parameters (all in one place) ----
V_S = 5.0        # source voltage, V
R = 1.0e3        # resistance, ohm
C = 100e-6       # capacitance, F
TAU = R * C      # time constant, s
T_END = TAU      # final time of the question, s
STEPS = [0.02, 0.01, 0.005, 0.0025]   # step sizes h, s


def g(t, v):
    """Rate of change of the capacitor voltage, V/s."""
    return (V_S - v) / (R * C)


def dg_dv(t, v):
    """Derivative of g with respect to v, derived by hand, 1/s."""
    return -1.0 / (R * C)


def exact(t):
    return V_S * (1.0 - np.exp(-t / (R * C)))


def exact_c(t, c):
    """Exact solution for another capacitance c (tolerance study), V."""
    return V_S * (1.0 - np.exp(-t / (R * c)))


def euler(h, t_end=T_END):
    n = round(t_end / h)
    t, v = 0.0, 0.0
    ts, vs = [t], [v]
    for _ in range(n):
        v = v + h * g(t, v)
        t = t + h
        ts.append(t); vs.append(v)
    return np.array(ts), np.array(vs)


def rk4(h, t_end=T_END):
    n = round(t_end / h)
    t, v = 0.0, 0.0
    ts, vs = [t], [v]
    for _ in range(n):
        k1 = g(t, v)
        k2 = g(t + h / 2, v + h / 2 * k1)
        k3 = g(t + h / 2, v + h / 2 * k2)
        k4 = g(t + h, v + h * k3)
        v = v + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        t = t + h
        ts.append(t); vs.append(v)
    return np.array(ts), np.array(vs)


def main():
    print(f"Python {sys.version.split()[0]}, NumPy {np.__version__}, "
          f"SciPy {scipy.__version__}, Matplotlib {matplotlib.__version__}")
    print(f"V_S = {V_S} V, R = {R:.0f} ohm, C = {C*1e6:.0f} uF, tau = R*C = {TAU} s, final time t = {T_END} s")
    v_exact = exact(T_END)
    print(f"exact v({T_END} s) = V_S*(1 - e^-1) = {v_exact:.10f} V")

    # 1. finite-difference check of the hand-derived derivative dg/dv
    print("\n== finite-difference check of dg/dv (h_fd = 1e-6 V) ==")
    h_fd = 1e-6
    worst = 0.0
    for v in [0.0, 2.5, 4.9]:
        fd = (g(0.0, v + h_fd) - g(0.0, v)) / h_fd
        diff = abs(fd - dg_dv(0.0, v))
        worst = max(worst, diff)
        print(f"v = {v:3.1f} V: hand {dg_dv(0.0, v):.6f} 1/s, finite difference {fd:.6f} 1/s, difference {diff:.1e} 1/s")
    print(f"largest difference: {worst:.1e} 1/s")

    # 1b. the first step written out, so that it can be followed by hand
    h1 = 0.01
    k1 = g(0.0, 0.0); k2 = g(h1 / 2, h1 / 2 * k1); k3 = g(h1 / 2, h1 / 2 * k2); k4 = g(h1, h1 * k3)
    print(f"\n== first step by hand, h = {h1} s, from v = 0 V ==")
    print(f"Euler: slope {k1:.4f} V/s -> v({h1} s) = {h1 * k1:.6f} V")
    print(f"RK4: k1 = {k1:.4f}, k2 = {k2:.4f}, k3 = {k3:.4f}, k4 = {k4:.4f} V/s -> "
          f"v({h1} s) = {h1 / 6 * (k1 + 2 * k2 + 2 * k3 + k4):.6f} V")
    print(f"exact: v({h1} s) = {exact(h1):.6f} V")

    # 2. step-size table
    print(f"\n== step-size table: v at t = {T_END} s ==")
    print(f"{'h (s)':>8} | {'Euler v (V)':>13} {'error (V)':>10} {'ratio':>6} | {'RK4 v (V)':>13} {'error (V)':>10} {'ratio':>6}")
    prev_e = prev_r = None
    rows = []
    for h in STEPS:
        ve = euler(h)[1][-1]; vr = rk4(h)[1][-1]
        ee = abs(ve - v_exact); er = abs(vr - v_exact)
        re = f"{prev_e/ee:6.2f}" if prev_e else "     -"
        rr = f"{prev_r/er:6.2f}" if prev_r else "     -"
        print(f"{h:8.4f} | {ve:13.8f} {ee:10.2e} {re} | {vr:13.10f} {er:10.2e} {rr}")
        rows.append((h, ve, ee, vr, er))
        prev_e, prev_r = ee, er
    pe = np.log2(rows[-2][2] / rows[-1][2]); pr = np.log2(rows[-2][4] / rows[-1][4])
    print(f"observed order (last halving): Euler p = {pe:.2f}, RK4 p = {pr:.2f}")

    # 3. independent check: solve_ivp with tight tolerance (and the exact solution above)
    sol = solve_ivp(g, (0.0, T_END), [0.0], method="DOP853", rtol=1e-12, atol=1e-14)
    v_ivp = sol.y[0, -1]
    h_res = 0.01
    v_res = rk4(h_res)[1][-1]
    print("\n== independent check ==")
    print(f"solve_ivp (DOP853, rtol 1e-12): v({T_END} s) = {v_ivp:.10f} V")
    print(f"result (RK4, h = {h_res} s):       v({T_END} s) = {v_res:.10f} V")
    print(f"difference RK4 - exact: {v_res - v_exact:.1e} V; RK4 - solve_ivp: {v_res - v_ivp:.1e} V")
    print(f"relative difference RK4 - exact: {abs(v_res - v_exact) / v_exact * 100:.5f} %")
    print(f"v(tau) / V_S = {v_res / V_S * 100:.1f} % of the source voltage")
    print(f"initial current at t = 0: i = V_S/R = {V_S / R * 1e3:.1f} mA")
    print(f"charging current at t = tau: i = (V_S - v)/R = {(V_S - v_res)/R*1e3:.4f} mA")
    t99 = -TAU * np.log(0.01)
    print(f"time to reach 99 % of V_S (exact): {t99:.4f} s = {t99/TAU:.2f} tau")
    lo, hi = exact_c(T_END, 0.8 * C), exact_c(T_END, 1.2 * C)
    print(f"limitation, C tolerance +-20 %: v({T_END} s) between {hi:.3f} V (C + 20 %) and {lo:.3f} V (C - 20 %)")

    # 4. figure
    out = Path(__file__).resolve().parent.parent / "figures" / "rc_charging.png"
    out.parent.mkdir(exist_ok=True)
    figstyle.use()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4))
    tt = np.linspace(0, 5 * TAU, 400)
    a1.plot(tt, exact(tt), "-", color=figstyle.INK, lw=1.5, label="exact")
    te, ve = euler(0.02, 5 * TAU); a1.plot(te, ve, "o--", color=figstyle.ORANGE, lw=1.2, ms=4, label="Euler, h = 0.02 s")
    tr, vr = rk4(0.02, 5 * TAU); a1.plot(tr, vr, "s", color=figstyle.YELLOW, ms=5, mfc="none", label="RK4, h = 0.02 s")
    a1.axvline(TAU, color=figstyle.MUTED, lw=0.8, ls=":")
    a1.set_xlabel("time t (s)"); a1.set_ylabel("capacitor voltage $v_C$ (V)")
    a1.set_title(r"(a) RC charging, $V_S$ = 5 V, $\tau$ = 0.1 s"); a1.legend(); a1.grid()
    hs = np.array([r[0] for r in rows])
    a2.loglog(hs, [r[2] for r in rows], "o-", color=figstyle.ORANGE, label="Euler (slope 1)")
    a2.loglog(hs, [r[4] for r in rows], "s-", color=figstyle.YELLOW, mfc="none", label="RK4 (slope 4)")
    a2.set_xticks(hs, [f"{h:g}" for h in hs]); a2.set_xticks([], minor=True)
    a2.set_xlabel("step size h (s)"); a2.set_ylabel("|error| in $v_C$ at t = 0.1 s (V)")
    a2.set_title("(b) error against step size"); a2.legend(); a2.grid(which="major")
    fig.tight_layout(); fig.savefig(out, dpi=150)
    print(f"\nfigure saved: figures/{out.name}")

    # 5. data for the interactive 3D view on numerical.md (written to a file, nothing printed):
    #    exact v_C(t) for capacitances across the +-20 % tolerance band
    c_uf = np.linspace(80, 120, 21)                       # capacitance, uF
    t_s = np.linspace(0, 5 * TAU, 51)                     # time, s
    surface = [[round(float(exact_c(t, c * 1e-6)), 4) for t in t_s] for c in c_uf]
    data = {"t_s": [round(float(t), 3) for t in t_s], "c_uf": [round(float(c), 1) for c in c_uf],
            "v_c": surface, "t_question_s": T_END, "result_v": round(v_res, 5),
            "band_v": [round(float(hi), 3), round(float(lo), 3)]}
    jpath = out.parent / "data" / "rc_surface.json"
    jpath.parent.mkdir(exist_ok=True)
    jpath.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")

    # 6. data for the animated 2D charts on index.md (written to a file, nothing printed):
    #    the same curves and errors as figure 1, plus the tolerance band
    r = lambda a, n=5: [round(float(x), n) for x in a]
    story = {"t_exact": r(tt[::4], 4), "v_exact": r(exact(tt[::4])),
             "t_euler": r(te, 4), "v_euler": r(ve), "t_rk4": r(tr, 4), "v_rk4": r(vr),
             "v_c_plus20": r(exact_c(tt[::4], 1.2 * C)), "v_c_minus20": r(exact_c(tt[::4], 0.8 * C)),
             "h": [r_[0] for r_ in rows], "err_euler": [float(r_[2]) for r_ in rows],
             "err_rk4": [float(r_[4]) for r_ in rows], "order": [round(float(pe), 2), round(float(pr), 2)],
             "t_question_s": T_END, "result_v": round(v_res, 5), "band_v": [round(float(hi), 3), round(float(lo), 3)]}
    (out.parent / "data" / "rc_story.json").write_text(json.dumps(story, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
