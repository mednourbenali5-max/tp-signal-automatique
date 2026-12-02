"""Automatique echantillonnee, TP1 a TP4 : calculs, simulations et figures.

Jumeau Python des scripts MATLAB/Simulink de automatique-echantillonnee/TPx.
Les modeles Simulink (Step, Sum, Transfer Fcn, Zero-Order Hold, Gain, PID Controller)
sont simules ici par les memes equations : fonctions de transfert continues, bloqueur
d'ordre zero exact (exponentielle de matrice sur chaque periode), filtre derive N = 100
du bloc PID Controller. Resultats -> tools/data/ae.json.

    python tools/ae_compute.py
"""
from __future__ import annotations

import numpy as np
import control as ct
from scipy.linalg import expm

from figstyle import (C1, C2, C3, C4, INK, INK2, REF, SERIES, FIG_DIR, dump, fig, save, stem, unit_circle, zplane)

FIG = FIG_DIR / "ae"
RES: dict = {}
LS = ["-", "--", "-.", ":"]


# ----------------------------------------------------------------------------- outils
def stepinfo(t, y, yfinal, thr=0.02, yinit=0.0):
    """Indicateurs de stepinfo (MATLAB) : montee 10-90 %, etablissement, depassement, pic."""
    t = np.asarray(t, float)
    y = np.asarray(y, float)
    span = yfinal - yinit

    def cross(level):
        s = np.sign(span)
        idx = np.where(s * (y - level) >= 0)[0]
        if idx.size == 0:
            return np.nan
        i = idx[0]
        if i == 0:
            return t[0]
        return t[i - 1] + (level - y[i - 1]) * (t[i] - t[i - 1]) / (y[i] - y[i - 1])

    tr = cross(yinit + 0.9 * span) - cross(yinit + 0.1 * span)
    err = np.abs(y - yfinal)
    out = np.where(err > thr * abs(span))[0]
    if out.size == 0:
        ts = t[0]
    elif out[-1] + 1 >= t.size:
        ts = np.nan
    else:
        k = out[-1]
        e0, e1 = err[k], err[k + 1]
        lev = thr * abs(span)
        ts = t[k] + (e0 - lev) * (t[k + 1] - t[k]) / (e0 - e1) if e0 != e1 else t[k + 1]
    ipk = int(np.argmax(np.sign(span) * (y - yinit)))
    os_ = max(0.0, 100 * (y[ipk] - yfinal) / span)
    return {"RiseTime": float(tr), "SettlingTime": float(ts), "Overshoot": float(os_),
            "Peak": float(y[ipk]), "PeakTime": float(t[ipk])}


def sim_step(sys, t, amp=1.0):
    r = ct.step_response(sys * amp, T=t)
    return np.squeeze(r.outputs)


def pid(kp, ki, kd, N=100.0):
    """Bloc PID Controller de Simulink (forme parallele, derivee filtree N)."""
    C = ct.tf([kp], [1])
    if ki:
        C = C + ct.tf([ki], [1, 0])
    if kd:
        C = C + ct.tf([kd * N, 0], [1, N])
    return C


def zoh_response(sysc, u_samples, T, sub=60):
    """Sortie continue d'un systeme LTI attaque par un BOZ (entree constante par periode)."""
    ss = ct.ss(sysc)
    A, B, Cm, D = (np.asarray(m, float) for m in (ss.A, ss.B, ss.C, ss.D))
    n = A.shape[0]
    tau = np.linspace(0, T, sub, endpoint=False)
    # propagation exacte : x(kT + s) = e^{As} x + int_0^s e^{Av} dv B u
    M = [expm(np.block([[A, B], [np.zeros((1, n + 1))]]) * s) for s in tau]
    Phi = [m[:n, :n] for m in M]
    Gam = [m[:n, n:] for m in M]
    Mt = expm(np.block([[A, B], [np.zeros((1, n + 1))]]) * T)
    PhiT, GamT = Mt[:n, :n], Mt[:n, n:]
    x = np.zeros((n, 1))
    tt, yy = [], []
    for k, u in enumerate(u_samples):
        for s, P, G in zip(tau, Phi, Gam):
            xs = P @ x + G * u
            tt.append(k * T + s)
            yy.append(float((Cm @ xs + D * u)[0, 0]))
        x = PhiT @ x + GamT * u
    return np.array(tt), np.array(yy)


def sampled_loop_first_order(Kdc, tau, K, T, r, t_end, sub=40):
    """Boucle de la figure 3.1 : echantillonneur + K + BOZ + Kdc/(tau s + 1), retour unitaire."""
    a = np.exp(-T / tau)
    nk = int(round(t_end / T))
    loc = np.linspace(0, T, sub, endpoint=False)
    yk = 0.0
    tt, yy, tk, ykk, uk = [], [], [], [], []
    for k in range(nk):
        u = K * (r - yk)
        tt.append(k * T + loc)
        yy.append(yk * np.exp(-loc / tau) + Kdc * u * (1 - np.exp(-loc / tau)))
        tk.append(k * T); ykk.append(yk); uk.append(u)
        yk = a * yk + Kdc * (1 - a) * u
    return np.concatenate(tt), np.concatenate(yy), np.array(tk), np.array(ykk), np.array(uk)


def vec(x):
    return np.atleast_1d(np.squeeze(np.asarray(x, float)))


def fmt_tf(num, den, var="z"):
    return {"num": [float(v) for v in np.atleast_1d(num)], "den": [float(v) for v in np.atleast_1d(den)], "var": var}


# ----------------------------------------------------------------------------- TP1
def tp1():
    r: dict = {}
    out = FIG / "tp1"
    G = ct.tf([9], [1, 9])
    F = ct.feedback(G, 1)
    r["G"] = {"K": 1.0, "tau": 1 / 9, "t5": 3 / 9, "t5_exact": -np.log(0.05) / 9}
    r["F"] = {"num": [9.0], "den": [1.0, 18.0], "K": float(ct.dcgain(F)), "tau": 1 / 18,
              "t5_exact": -np.log(0.05) / 18, "t5_3tau": 3 / 18, "tr": np.log(9) / 18, "ts2": np.log(50) / 18,
              "pole": float(np.real(ct.poles(F)[0]))}
    t0 = 1.0                                 # instant de l'echelon (bloc Step de Simulink)
    t = np.linspace(0, 10, 20001)
    tl = t - t0
    resp = lambda sys, A: np.where(tl >= 0, A * np.interp(tl, t, sim_step(sys, t)), 0.0)
    y1 = resp(F, 1.0)
    i1 = stepinfo(t[t >= t0] - t0, y1[t >= t0], 0.5)
    r["F"]["stepinfo"] = i1

    f, axs = fig(1, 2, h=2.9, w=7.4)
    for a, lim in ((axs[0], (0, 10)), (axs[1], (0.9, 1.45))):
        a.plot(t, np.where(t >= t0, 1.0, 0.0), color=C2, lw=1.3, label="Step (consigne)")
        a.plot(t, y1, color=C1, lw=1.6, label="Transfer Fcn (sortie)")
        a.set_xlim(*lim); a.set_ylim(-0.05, 1.1); a.set_xlabel("t (s)")
    axs[0].set_title("Scope : A = 1, échelon à t = 1 s")
    axs[0].legend(loc="center right")
    tau = 1 / 18
    for frac, lab in ((0.632, r"63 % : $t_0+\tau$"), (0.95, r"95 % : $t_0+3\tau$")):
        tx = t0 - np.log(1 - frac) / 18
        axs[1].plot([tx, tx], [0, 0.5 * frac], color=INK2, lw=0.8, ls=(0, (3, 2)))
        axs[1].plot([0.9, tx], [0.5 * frac] * 2, color=INK2, lw=0.8, ls=(0, (3, 2)))
        axs[1].annotate(lab, (tx, 0.5 * frac), xytext=(6, -14), textcoords="offset points", fontsize=8.6, color=INK)
    axs[1].set_title(r"Zoom : $\tau$ = 1/18 s = 55,6 ms")
    save(f, out / "fig01.svg")

    amps = [0.5, 1.0, 2.0, 5.0]
    r["amplitudes"] = []
    f, axs = fig(1, 2, h=2.9)
    for k, A in enumerate(amps):
        y = resp(F, A)
        sel = t >= t0
        info = stepinfo(t[sel] - t0, y[sel], A / 2)
        r["amplitudes"].append({"A": A, "yfinal": float(y[-1]), "erreur": float(A - y[-1]),
                                "tr": info["RiseTime"], "ts2": info["SettlingTime"],
                                "t5": stepinfo(t[sel] - t0, y[sel], A / 2, thr=0.05)["SettlingTime"]})
        axs[0].plot(t, y, color=SERIES[k], ls=LS[k], label=f"A = {A:g}")
        axs[1].plot(t, y / A, color=SERIES[k], ls=LS[k], label=f"A = {A:g}")
    for a in axs:
        a.set_xlim(0.9, 1.45); a.set_xlabel("t (s)")
    axs[0].set_title("Sortie y(t)"); axs[0].legend(loc="upper left")
    axs[1].set_title("Sortie normalisée y(t) / A"); axs[1].set_ylim(-0.03, 0.6)
    save(f, out / "fig02.svg")

    yG = resp(G, 1.0)
    f, ax = fig(h=2.9)
    ax.plot(t, np.where(t >= t0, 1.0, 0.0), color=REF, lw=1.1, ls=(0, (3, 2)), label="consigne")
    ax.plot(t, yG, color=C2, ls="--", label=r"boucle ouverte G(s) = 9/(s+9)")
    ax.plot(t, y1, color=C1, label=r"boucle fermée F(s) = 9/(s+18)")
    ax.set_xlim(0.9, 1.8); ax.set_ylim(-0.03, 1.1); ax.set_xlabel("t (s)"); ax.legend(loc="center right")
    ax.set_title("Effet du retour unitaire : plus rapide, mais erreur statique de 50 %")
    save(f, out / "fig03.svg")
    RES["tp1"] = r


# ----------------------------------------------------------------------------- TP2
def tp2():
    r: dict = {}
    out = FIG / "tp2"
    # II. BOZ sur une sinusoide de pulsation 1 rad/s ------------------------------------
    t = np.linspace(0, 20, 8001)
    Ts = [0.1, 0.5, 2.0, 4.0]
    r["II"] = []
    f, axs = fig(4, 1, h=7.8)
    for k, T in enumerate(Ts):
        held = np.sin(np.floor(t / T + 1e-12) * T)
        a = axs[k]
        a.plot(t, np.sin(t), color=REF, lw=1.1, ls=(0, (3, 2)), label="sinusoïde (1 rad/s)")
        a.plot(t, held, color=C1, lw=1.4, label="sortie du Zero-Order Hold", drawstyle="default")
        tk = np.arange(0, 20 + 1e-9, T)
        if T >= 0.5:
            a.plot(tk, np.sin(tk), "o", ms=3.4, color=C1)
        w_e = 2 * np.pi / T
        info = {"T": T, "we": w_e, "shannon": bool(w_e > 2), "gain": float(np.sin(T / 2) / (T / 2)),
                "retard": T / 2, "phase_deg": float(np.degrees(T / 2)),
                "err_rms": float(np.sqrt(np.mean((held - np.sin(t)) ** 2)))}
        if w_e < 2:
            wa = abs(1 - w_e * round(1 / w_e))
            info["w_apparente"] = wa
            a.plot(t, np.sin(wa * t * np.sign(1 - w_e * round(1 / w_e))), color=C2, lw=1.2, ls="--",
                   label=f"sinusoïde apparente ({wa:.3f} rad/s)")
        r["II"].append(info)
        a.set_xlim(0, 20); a.set_ylim(-1.25, 1.25); a.set_xlabel("t (s)")
        title = f"T = {T:g} s"
        a.set_title(title + ("" if w_e > 2 else r" ($\omega_e$ < 2 rad/s : condition de Shannon violée)"))
    hd, lb = axs[3].get_legend_handles_labels()
    f.legend(hd, lb, loc="outside upper center", ncol=3)
    save(f, out / "fig01.svg")

    # III. G(s) = 9/(s+9) ---------------------------------------------------------------
    G = ct.tf([9], [1, 9])
    r["III"] = {"poles": [float(np.real(v)) for v in ct.poles(G)], "zeros": [], "tau": 1 / 9}
    f, ax = fig(h=2.9, w=6.4)
    K = np.concatenate([np.linspace(0, 3, 300)])
    ax.plot(-9 - 9 * K, np.zeros_like(K), color=C1, lw=2.0, label="lieu des racines (K de 0 à +∞)")
    ax.annotate("", xy=(-36, 0), xytext=(-30, 0), arrowprops=dict(arrowstyle="-|>", color=C1, lw=1.4))
    ax.plot([-9], [0], "x", ms=9, mew=1.8, color=C2, label="pôle de G(s) : s = −9")
    ax.plot([-18], [0], "s", ms=6, color=C3, label="pôle en boucle fermée pour K = 1 : s = −18")
    ax.axvline(0, color=AXISC, lw=0.8)
    ax.set_xlim(-40, 4); ax.set_ylim(-6, 6); ax.set_xlabel("Partie réelle (rad/s)"); ax.set_ylabel("Partie imaginaire")
    ax.set_title("rlocus(G) : lieu des racines de 1 + K·G(s) = 0")
    ax.legend(loc="upper left", fontsize=8.2)
    save(f, out / "fig02.svg")

    f, ax = fig(h=2.6, w=6.4)
    ax.plot([-9], [0], "x", ms=10, mew=2.0, color=C2, label="pôle : −9")
    ax.axvline(0, color=AXISC, lw=0.8); ax.axhline(0, color=AXISC, lw=0.8)
    ax.set_xlim(-12, 2); ax.set_ylim(-3, 3); ax.set_xlabel(r"Partie réelle (s$^{-1}$)"); ax.set_ylabel("Partie imaginaire")
    ax.set_title("pzmap du bloc Zero-Pole : zéros [ ], pôles [−9], gain 9")
    ax.legend(loc="upper left")
    save(f, out / "fig03.svg")

    r["III"]["c2d"] = []
    for T in (0.01, 0.05, 0.1, 0.2):
        a_ = np.exp(-9 * T)
        Gz = ct.sample_system(G, T, method="zoh")
        Gi = ct.sample_system(G, T, method="impulse")
        r["III"]["c2d"].append({"T": T, "a": float(a_), "b": float(1 - a_),
                                "num_zoh": [float(v) for v in vec(Gz.num[0][0])],
                                "den": [float(v) for v in vec(Gz.den[0][0])],
                                "num_imp": [float(v) for v in vec(Gi.num[0][0])],
                                "dc_zoh": float(ct.dcgain(Gz)), "dc_imp": float(ct.dcgain(Gi)),
                                "T_sur_tau": T * 9})
    T = 0.05
    a_ = np.exp(-9 * T)
    r["III"]["T"] = T
    tc = np.linspace(0, 0.8, 4001)
    yc = 1 - np.exp(-9 * tc)
    f, axs = fig(1, 2, h=2.9)
    for a, Tk in zip(axs, (0.05, 0.1)):
        ak = np.exp(-9 * Tk)
        k = np.arange(int(0.8 / Tk) + 1)
        yk = 1 - ak ** k
        a.plot(tc, yc, color=REF, lw=1.2, ls=(0, (3, 2)), label="continu G(s)")
        a.step(k * Tk, yk, where="post", color=C1, lw=1.0, alpha=0.55)
        stem(a, k * Tk, yk, color=C1, ms=4, lw=0.0, label="G(z) avec BOZ", baseline=False)
        a.set_xlabel("t (s)"); a.set_ylim(0, 1.1); a.legend(loc="lower right")
        a.set_title(f"T = {Tk:g} s : G(z) = {1 - ak:.4f} / (z − {ak:.4f})")
    save(f, out / "fig04.svg")

    # comparaison BOZ / invariance impulsionnelle ('imp')
    k = np.arange(int(0.8 / T) + 1)
    y_zoh = 1 - a_ ** k
    y_imp = 9 * T * (1 - a_ ** (k + 1)) / (1 - a_)
    r["III"]["imp"] = {"dc_imp": float(9 * T / (1 - a_)), "dc_approx": 1 + 9 * T / 2,
                       "y_imp0": float(y_imp[0]), "h_zoh0": 0.0, "h_imp0": 9 * T}
    f, axs = fig(1, 2, h=3.0)
    axs[0].plot(tc, yc, color=REF, lw=1.2, ls=(0, (3, 2)), label="continu")
    stem(axs[0], k * T, y_zoh, color=C1, ms=4.2, lw=0.9, label="c2d 'zoh'")
    stem(axs[0], k * T + 0.012, y_imp, color=C2, marker="s", ms=3.6, lw=0.9, label="c2d 'impulse'", baseline=False)
    axs[0].set_xlabel("t (s)"); axs[0].set_title("Réponses indicielles (T = 0,05 s)")
    axs[0].legend(loc="lower right"); axs[0].set_ylim(0, 1.35)
    g = 9 * np.exp(-9 * tc)
    h_zoh = np.concatenate([[0.0], (1 - a_) * a_ ** (k[1:] - 1)])
    h_imp = 9 * T * a_ ** k
    axs[1].plot(tc, g, color=REF, lw=1.2, ls=(0, (3, 2)), label="g(t) = 9 e$^{-9t}$")
    stem(axs[1], k * T, h_zoh / T, color=C1, ms=4.2, lw=0.9, label="h$_{zoh}$[k] / T")
    stem(axs[1], k * T + 0.012, h_imp / T, color=C2, marker="s", ms=3.6, lw=0.9, label="h$_{imp}$[k] / T", baseline=False)
    axs[1].set_xlabel("t (s)"); axs[1].set_title("Réponses impulsionnelles (divisées par T)")
    axs[1].legend(loc="upper right")
    save(f, out / "fig05.svg")

    # IV. MCC ---------------------------------------------------------------------------
    L, R, J, fr, kem, kc, U = 0.011, 0.8, 0.2, 1e-2, 1.91, 1.91, 200.0
    den = np.polyadd(np.polymul([L, R], [J, fr]), [kc * kem])
    Gm = ct.tf([kc], den)
    p = ct.poles(Gm)
    wn = np.sqrt(den[2] / den[0])
    zeta = den[1] / (2 * np.sqrt(den[0] * den[2]))
    r["IV"] = {"den": den.tolist(), "num": kc, "K": float(ct.dcgain(Gm)), "Omega_inf": float(U * ct.dcgain(Gm)),
               "poles": [[float(v.real), float(v.imag)] for v in p], "wn": float(wn), "zeta": float(zeta),
               "tau_e": L / R, "tau_m": J / fr, "tau_em": R * J / (kc * kem),
               "num_norm": kc / den[0], "den_norm": (den / den[0]).tolist(),
               "Omega_tr_min": float(U * ct.dcgain(Gm) * 60 / (2 * np.pi))}
    # courant : I/U = (Js + f)/den
    Gi_ = ct.tf([J, fr], den)
    tm = np.linspace(0, 0.3, 6001)
    Om = sim_step(Gm, tm, U)
    Ic = sim_step(Gi_, tm, U)
    info = stepinfo(tm, Om, r["IV"]["Omega_inf"])
    r["IV"]["stepinfo"] = info
    r["IV"]["t5"] = stepinfo(tm, Om, r["IV"]["Omega_inf"], thr=0.05)["SettlingTime"]
    r["IV"]["I_max"] = float(Ic.max()); r["IV"]["t_Imax"] = float(tm[np.argmax(Ic)])
    r["IV"]["I_inf"] = float(U * fr / den[2])
    f, axs = fig(2, 1, h=4.8)
    axs[0].plot(tm, Om, color=C1); axs[0].axhline(r["IV"]["Omega_inf"], color=INK2, lw=0.8, ls=(0, (3, 3)))
    axs[0].set_ylabel(r"$\Omega$ (rad/s)"); axs[0].set_title(r"Vitesse $\Omega$(t) pour U = 200 V (sans BOZ, Cr = 0)")
    axs[1].plot(tm, Ic, color=C2); axs[1].set_ylabel("i (A)"); axs[1].set_xlabel("t (s)")
    axs[1].set_title("Courant d'induit i(t)")
    for a in axs:
        a.set_xlim(0, 0.3)
    save(f, out / "fig06.svg")

    T = 0.01
    Gmz = ct.sample_system(Gm, T, method="zoh")
    Gmi = ct.sample_system(Gm, T, method="impulse")
    sig, wd = -p[0].real, abs(p[0].imag)
    a1 = -2 * np.exp(-sig * T) * np.cos(wd * T)
    a0 = np.exp(-2 * sig * T)
    numz = vec(Gmz.num[0][0]); denz = vec(Gmz.den[0][0])
    pz = np.roots(denz)
    zz = np.roots(numz)
    r["IV"]["z"] = {"T": T, "num": numz.tolist(), "den": denz.tolist(), "a1_th": float(a1), "a0_th": float(a0),
                    "poles": [[float(v.real), float(v.imag)] for v in pz], "zeros": [float(v.real) for v in zz],
                    "mod_p": float(abs(pz[0])), "dc": float(ct.dcgain(Gmz)),
                    "num_imp": vec(Gmi.num[0][0]).tolist(), "den_imp": vec(Gmi.den[0][0]).tolist(),
                    "dc_imp": float(ct.dcgain(Gmi)), "exp_sT": [float(abs(np.exp(p[0] * T)))]}
    f, ax = fig(h=4.0, w=4.6)
    zplane(ax, zz, pz, lim=1.25, title="G(z) du MCC (BOZ, T = 0,01 s)")
    save(f, out / "fig07.svg")

    # Q3 : avec BOZ (echelon puis rampe), Q4 : sans BOZ
    nk = int(0.3 / T)
    tz, yz = zoh_response(Gm, np.full(nk, U), T)
    k = np.arange(nk + 1)
    yd = np.squeeze(ct.forced_response(Gmz, T=k * T, U=np.full(k.size, U)).outputs)
    yi = np.squeeze(ct.forced_response(Gmi, T=k * T, U=np.full(k.size, U)).outputs)
    Omk = np.interp(k * T, tm, Om)
    r["IV"]["ecart_zoh_samples"] = float(np.max(np.abs(yd - Omk)))
    r["IV"]["ecart_zoh_cont"] = float(np.max(np.abs(yz - np.interp(tz, tm, Om))))
    r["IV"]["ecart_imp_samples"] = float(np.max(np.abs(yi - Omk)))
    f, axs = fig(1, 2, h=3.0)
    axs[0].plot(tm, Om, color=REF, lw=1.2, ls=(0, (3, 2)), label="sans BOZ (continu)")
    axs[0].plot(tz, yz, color=C1, lw=1.0, alpha=0.9, label="avec BOZ, T = 0,01 s")
    stem(axs[0], k * T, yd, color=C1, ms=3.2, lw=0.0, label="G(z) : échantillons", baseline=False)
    axs[0].set_xlim(0, 0.3); axs[0].set_xlabel("t (s)"); axs[0].set_ylabel(r"$\Omega$ (rad/s)")
    axs[0].set_title("Échelon U = 200 V"); axs[0].legend(loc="lower right")
    # rampe de demarrage 0 -> 200 V en 0,2 s, BOZ T = 0,05 s
    T2 = 0.05
    tr_ = np.linspace(0, 0.5, 10001)
    ur = U * np.clip(tr_ / 0.2, 0, 1)
    yr = np.squeeze(ct.forced_response(Gm, T=tr_, U=ur).outputs)
    nk2 = int(0.5 / T2)
    uk = U * np.clip(np.arange(nk2) * T2 / 0.2, 0, 1)
    tz2, yz2 = zoh_response(Gm, uk, T2, sub=200)
    axs[1].plot(tr_, ur / 2, color=REF, lw=1.0, ls=(0, (1, 1.5)), label="U(t)/2 rampe")
    axs[1].step(np.arange(nk2 + 1) * T2, np.concatenate([uk, [uk[-1]]]) / 2, where="post", color=C2, lw=1.0,
                label="U$_{BOZ}$(t)/2")
    axs[1].plot(tr_, yr, color=INK, lw=1.3, ls="--", label=r"$\Omega$ sans BOZ")
    axs[1].plot(tz2, yz2, color=C1, lw=1.5, label=r"$\Omega$ avec BOZ")
    axs[1].set_xlim(0, 0.5); axs[1].set_xlabel("t (s)")
    axs[1].set_title("Rampe de 0 à 200 V en 0,2 s, T = 0,05 s"); axs[1].legend(loc="lower right", fontsize=8)
    lag = []
    for lvl in (40, 60, 80):
        t_a = np.interp(lvl, yr, tr_)
        t_b = np.interp(lvl, yz2, tz2)
        lag.append(t_b - t_a)
    r["IV"]["rampe_retard_ms"] = float(np.mean(lag) * 1e3)
    save(f, out / "fig08.svg")

    f, ax = fig(h=3.0)
    ax.plot(tm, Om, color=REF, lw=1.2, ls=(0, (3, 2)), label="continu")
    stem(ax, k * T, yd, color=C1, ms=3.8, lw=0.9, label="c2d 'zoh' (avec BOZ)")
    stem(ax, k * T + 0.0025, yi, color=C2, marker="s", ms=3.2, lw=0.9, label="c2d 'impulse' (sans BOZ)", baseline=False)
    ax.set_xlim(0, 0.3); ax.set_xlabel("t (s)"); ax.set_ylabel(r"$\Omega$ (rad/s)"); ax.legend(loc="lower right")
    ax.set_title("MCC : modèle avec et sans BOZ (T = 0,01 s)")
    save(f, out / "fig09.svg")
    RES["tp2"] = r


# ----------------------------------------------------------------------------- TP3
def tp3():
    r: dict = {}
    out = FIG / "tp3"
    # II. G1 = 1/(s+1) -------------------------------------------------------------------
    T = 0.5
    a = np.exp(-T)
    Klim = (1 + a) / (1 - a)
    r["II"] = {"T": T, "a": float(a), "b": float(1 - a), "Klim": float(Klim), "Kdb": float(a / (1 - a))}
    r["II"]["Klim_T"] = [{"T": Tk, "a": float(np.exp(-Tk)), "Klim": float(1 / np.tanh(Tk / 2)),
                          "emin": float(1 / (1 + 1 / np.tanh(Tk / 2)))} for Tk in (0.1, 0.2, 0.5, 1.0, 2.0)]
    G1 = ct.tf([1], [1, 1])
    Gz = ct.sample_system(G1, T, method="zoh")
    r["II"]["Gz"] = fmt_tf(vec(Gz.num[0][0]), vec(Gz.den[0][0]))
    Ks = [1.0, 3.0, float(Klim), 4.5]
    r["II"]["cas"] = []
    f, axs = fig(4, 1, h=8.2)
    for ax, K in zip(axs, Ks):
        Fz = ct.feedback(K * Gz, 1)
        pole = a - K * (1 - a)
        tt, yy, tk, yk, uk = sampled_loop_first_order(1.0, 1.0, K, T, 1.0, 10.0)
        yfin = K / (1 + K)
        st = "stable" if abs(pole) < 1 - 1e-9 else ("limite" if abs(abs(pole) - 1) < 1e-6 else "instable")
        case = {"K": K, "pole": float(pole), "statut": st, "yfinal": float(yfin), "erreur": float(1 / (1 + K)),
                "Fz": fmt_tf(vec(Fz.num[0][0]), vec(Fz.den[0][0]))}
        if st == "stable":
            nk = 200
            tkk = np.arange(nk) * T
            ykk = np.squeeze(ct.forced_response(Fz, T=tkk, U=np.ones(nk)).outputs)
            info = stepinfo(tkk, ykk, yfin)
            case.update({"Overshoot": info["Overshoot"], "ts2": info["SettlingTime"]})
        r["II"]["cas"].append(case)
        ax.plot([0, 10], [1, 1], color=REF, lw=1.0, ls=(0, (3, 2)), label="consigne e(t) = 1")
        ax.plot(tt, yy, color=C1, lw=1.3, label="sortie continue s(t)")
        stem(ax, tk, yk, color=C2, ms=3.2, lw=0.0, label="échantillons s(kT)", baseline=False)
        ax.axhline(yfin, color=INK2, lw=0.8, ls=(0, (1, 2)))
        ax.set_xlim(0, 10); ax.set_xlabel("t (s)")
        lim = 2.6 if st != "instable" else 3.2
        ax.set_ylim(-1.2, lim)
        lab = f"K = {K:.3f} (limite)" if st == "limite" else f"K = {K:g}"
        ax.set_title(f"{lab} : pôle z = {pole:.3f}, {st}")
        ax.legend(loc="upper right", ncol=3, fontsize=8)
    save(f, out / "fig01.svg")

    # Q6 : reponse du systeme pour K = 1 (modele Simulink TP3_II)
    tt, yy, tk, yk, uk = sampled_loop_first_order(1.0, 1.0, 1.0, T, 1.0, 6.0)
    f, ax = fig(h=2.9)
    ax.plot([0, 6], [1, 1], color=REF, lw=1.0, ls=(0, (3, 2)), label="consigne e(t) = 1")
    ax.plot(tt, yy, color=C1, lw=1.5, label="sortie continue s(t)")
    stem(ax, tk, yk, color=C2, ms=3.6, lw=0.0, label="échantillons s(kT)", baseline=False)
    ax.step(np.append(tk, 6.0), np.append(uk, uk[-1]), where="post", color=C3, lw=1.1, ls="--",
            label=r"commande bloquée u(t) = K $\varepsilon$(kT)")
    ax.axhline(0.5, color=INK2, lw=0.8, ls=(0, (1, 2)))
    ax.annotate("erreur statique 1/(1+K) = 0,5", (4.2, 0.5), xytext=(0, 8), textcoords="offset points", fontsize=8.6)
    ax.set_xlim(0, 6); ax.set_ylim(0, 1.15); ax.set_xlabel("t (s)")
    ax.set_title("K = 1, T = 0,5 s : pôle z = 0,213, réponse sans oscillation")
    ax.legend(loc="center right", fontsize=8.2)
    save(f, out / "fig06.svg")

    f, axs = fig(1, 2, h=3.5, w=7.4)
    ax = axs[0]
    unit_circle(ax, 1.6)
    Kl = np.linspace(0, 6, 400)
    ax.plot(a - Kl * (1 - a), 0 * Kl, color=C1, lw=2.2, label="lieu de z = a − K(1 − a)")
    ax.plot([a], [0], "x", ms=9, mew=1.8, color=C2, label=f"pôle BO : z = {a:.3f}")
    ax.plot([-1], [0], "o", ms=7, mfc="white", mec=INK, mew=1.4, label=f"z = −1 pour K = {Klim:.3f}")
    ax.annotate("", xy=(-1.45, 0.08), xytext=(-0.6, 0.08), arrowprops=dict(arrowstyle="-|>", color=C1, lw=1.2))
    ax.set_title("rlocus(G(z)), T = 0,5 s"); ax.legend(loc="upper left", fontsize=7.8)
    Tg = np.linspace(0.05, 3, 400)
    axs[1].plot(Tg, 1 / np.tanh(Tg / 2), color=C1)
    axs[1].fill_between(Tg, 0, 1 / np.tanh(Tg / 2), color=C1, alpha=0.08)
    axs[1].plot([T], [Klim], "o", color=C2, ms=6)
    axs[1].annotate(f"T = 0,5 s : K$_{{lim}}$ = {Klim:.3f}", (T, Klim), xytext=(12, 8), textcoords="offset points", fontsize=8.6)
    axs[1].set_ylim(0, 25); axs[1].set_xlim(0, 3)
    axs[1].set_xlabel("Période d'échantillonnage T (s)"); axs[1].set_ylabel(r"$K_{lim}$")
    axs[1].set_title(r"$K_{lim}$ = (1 + e$^{-T}$)/(1 − e$^{-T}$) : zone stable sous la courbe")
    save(f, out / "fig02.svg")

    # III. Reservoir --------------------------------------------------------------------
    Kp, tau, cons = 12.5, 50.0, 2.0
    G1 = ct.tf([Kp], [tau, 1])
    r["III"] = {"cons": cons}
    K = 0.5
    Ts = [1.0, 5.0, 10.0, 25.0]
    r["III"]["K_Q3"] = K
    r["III"]["T_cas"] = []
    f, axs = fig(2, 2, h=5.4)
    Fc = ct.feedback(K * G1, 1)
    tc = np.linspace(0, 150, 6001)
    yc = sim_step(Fc, tc, cons)
    r["III"]["continu"] = {"tau": float(tau / (1 + Kp * K)), "yfinal": float(cons * Kp * K / (1 + Kp * K))}
    for ax, T in zip(axs.flat, Ts):
        b = np.exp(-T / tau)
        pole = b - Kp * K * (1 - b)
        Klim = (1 + b) / (Kp * (1 - b))
        tt, yy, tk, yk, uk = sampled_loop_first_order(Kp, tau, K, T, cons, 150.0, sub=max(20, int(T * 4)))
        st = "stable" if abs(pole) < 1 else "instable"
        Gz = ct.sample_system(G1, T, method="zoh")
        case = {"T": T, "b": float(b), "num": float(Kp * (1 - b)), "pole": float(pole), "Klim": float(Klim),
                "statut": st, "Gz": fmt_tf(vec(Gz.num[0][0]), vec(Gz.den[0][0]))}
        if st == "stable":
            nk = int(400 / T)
            Fz = ct.feedback(K * Gz, 1)
            tkk = np.arange(nk) * T
            ykk = np.squeeze(ct.forced_response(Fz * cons, T=tkk, U=np.ones(nk)).outputs)
            info = stepinfo(tkk, ykk, cons * Kp * K / (1 + Kp * K))
            case.update({"Overshoot": info["Overshoot"], "ts2": info["SettlingTime"]})
        r["III"]["T_cas"].append(case)
        ax.plot(tc, yc, color=REF, lw=1.1, ls=(0, (3, 2)), label="sans échantillonnage")
        ax.plot(tt, yy, color=C1, lw=1.3, label="H(t) avec BOZ")
        if T >= 5:
            stem(ax, tk, yk, color=C2, ms=3.0, lw=0.0, label="H(kT)", baseline=False)
        ax.set_xlim(0, 150 if T < 25 else 150); ax.set_ylim(-1, 4.5 if st == "stable" else 5)
        ax.set_xlabel("t (s)"); ax.set_ylabel("H (m)")
        ax.set_title(f"T = {T:g} s : pôle z = {pole:.3f} ({st})")
        ax.legend(loc="upper right", fontsize=7.8)
    save(f, out / "fig03.svg")

    # Q4 : K pour la consigne de 2 m
    r["III"]["tolerances"] = []
    for tol in (0.05, 0.02, 0.01):
        Kmin = (1 / tol - 1) / Kp
        r["III"]["tolerances"].append({"tol": tol, "Kmin": float(Kmin),
                                       "Klim": {str(T): float((1 + np.exp(-T / tau)) / (Kp * (1 - np.exp(-T / tau)))) for T in Ts}})
    T = 1.0
    b = np.exp(-T / tau)
    r["III"]["T_choisi"] = T
    r["III"]["Kdb"] = float(b / (Kp * (1 - b)))
    r["III"]["Klim_T1"] = float((1 + b) / (Kp * (1 - b)))
    Kc = [round((1 / 0.05 - 1) / Kp, 3), 4.0, round((1 / 0.01 - 1) / Kp, 3)]
    r["III"]["K_cas"] = []
    f, axs = fig(1, 2, h=3.2)
    for i, K in enumerate(Kc):
        tt, yy, tk, yk, uk = sampled_loop_first_order(Kp, tau, K, T, cons, 30.0, sub=20)
        pole = b - Kp * K * (1 - b)
        yfin = cons * Kp * K / (1 + Kp * K)
        Fz = ct.feedback(K * ct.sample_system(G1, T, method="zoh"), 1)
        tkk = np.arange(400) * T
        ykk = np.squeeze(ct.forced_response(Fz * cons, T=tkk, U=np.ones(400)).outputs)
        info = stepinfo(tkk, ykk, yfin)
        r["III"]["K_cas"].append({"K": K, "pole": float(pole), "yfinal": float(yfin), "erreur": float(cons - yfin),
                                  "erreur_pct": float(100 * (cons - yfin) / cons), "Overshoot": info["Overshoot"],
                                  "ts2": info["SettlingTime"], "u0": float(K * cons)})
        ax = axs[0] if i < 2 else axs[1]
        if i == 2:
            tt, yy, tk, yk, uk = sampled_loop_first_order(Kp, tau, K, T, cons, 120.0, sub=20)
        ax.plot(tt, yy, color=SERIES[i], ls=LS[i] if i < 2 else "-", lw=1.4 if i < 2 else 1.0,
                label=f"K = {K:g} : H∞ = {yfin:.3f} m, pôle z = {pole:.3f}")
    for ax, xm, ttl in ((axs[0], 30, "K = 1,52 (5 %) et K = 4 (2 %)"), (axs[1], 120, "K = 7,92 (1 %) : stable mais très oscillant")):
        ax.axhline(cons, color=REF, lw=1.0, ls=(0, (3, 2)))
        ax.set_xlim(0, xm); ax.set_xlabel("t (s)"); ax.set_ylabel("H (m)")
        ax.set_title(ttl); ax.legend(loc="lower right", fontsize=8)
    axs[0].set_ylim(0, 2.4); axs[1].set_ylim(-0.5, 4.5)
    save(f, out / "fig04.svg")

    f, axs = fig(1, 2, h=3.5)
    ax = axs[0]
    unit_circle(ax, 1.6)
    Kl = np.linspace(0, 10, 400)
    ax.plot(b - Kp * Kl * (1 - b), 0 * Kl, color=C1, lw=2.2, label="lieu du pôle (T = 1 s)")
    ax.plot([b], [0], "x", ms=9, mew=1.8, color=C2, label=f"pôle BO : z = {b:.4f}")
    ax.plot([-1], [0], "o", ms=7, mfc="white", mec=INK, mew=1.4, label=f"K$_{{lim}}$ = {r['III']['Klim_T1']:.3f}")
    ax.set_title("rlocus(G(z)), réservoir, T = 1 s"); ax.legend(loc="upper left", fontsize=7.8)
    Kg = np.linspace(0, 10, 400)
    axs[1].plot(Kg, cons / (1 + Kp * Kg), color=C1, label=r"erreur statique 2/(1 + 12,5K)")
    for i, T in enumerate(Ts):
        bb = np.exp(-T / tau)
        kl = (1 + bb) / (Kp * (1 - bb))
        axs[1].axvline(kl, color=SERIES[(i + 1) % 4], lw=1.0, ls=LS[i], label=f"K$_{{lim}}$ (T = {T:g} s) = {kl:.2f}")
    axs[1].set_xlim(0, 10); axs[1].set_ylim(0, 0.5); axs[1].set_xlabel("K"); axs[1].set_ylabel("erreur (m)")
    axs[1].set_title("Précision contre stabilité")
    axs[1].legend(loc="upper center", bbox_to_anchor=(0.6, 1.0), fontsize=7.8)
    save(f, out / "fig05.svg")
    RES["tp3"] = r


# ----------------------------------------------------------------------------- TP4
def study(G, configs, cons, t, out_png, title, ylab, ref_label, pid_N=100.0, extra=None, xmax=None):
    """Balayage de reglages PID : indicateurs stepinfo calcules sur t, trace jusqu'a xmax."""
    rows = []
    f, ax = (fig(h=3.1) if out_png else (None, None))
    for i, (kp, ki, kd) in enumerate(configs):
        C = pid(kp, ki, kd, pid_N)
        F = ct.feedback(C * G, 1)
        y = sim_step(F, t, cons)
        yf = float(cons * ct.dcgain(F))
        info = stepinfo(t, y, yf)
        t5 = stepinfo(t, y, yf, thr=0.05)["SettlingTime"]
        U = ct.feedback(C, G)
        u = sim_step(U, t, cons)
        poles = ct.poles(F)
        rows.append({"kp": kp, "ki": ki, "kd": kd, "yfinal": yf, "erreur": cons - yf,
                     "erreur_pct": 100 * (cons - yf) / cons, "tr": info["RiseTime"], "ts2": info["SettlingTime"],
                     "t5": t5, "Overshoot": info["Overshoot"], "Peak": info["Peak"], "umax": float(np.max(np.abs(u))),
                     "stable": bool(np.all(np.real(poles) < 0))})
        if ax is not None:
            lab = f"kp = {kp:g}, ki = {ki:g}, kd = {kd:g}"
            ax.plot(t, y, color=SERIES[i % 4], ls=LS[i % 4], lw=1.5, label=lab)
    if ax is None:
        return rows
    ax.axhline(cons, color=REF, lw=1.0, ls=(0, (3, 2)))
    ax.set_xlim(t[0], xmax or t[-1]); ax.set_xlabel("t (s)"); ax.set_ylabel(ylab)
    ax.set_title(title); ax.legend(loc="lower right", fontsize=8.2)
    if extra:
        extra(ax)
    save(f, out_png)
    return rows


def tp4():
    r: dict = {}
    out = FIG / "tp4"
    # III. Reservoir ---------------------------------------------------------------------
    G = ct.tf([12.5], [50, 1])
    cons = 2.0
    t = np.linspace(0, 40, 8001)
    F0 = ct.feedback(G, 1)
    y0 = sim_step(F0, t, cons)
    yf0 = float(cons * ct.dcgain(F0))
    i0 = stepinfo(t, y0, yf0)
    tol = np.linspace(0, 400, 8001)
    yol = sim_step(G, tol, cons)
    r["III"] = {"sans": {"yfinal": yf0, "erreur": cons - yf0, "erreur_pct": 100 * (cons - yf0) / cons,
                         "tau": 50 / 13.5, "tr": i0["RiseTime"], "ts2": i0["SettlingTime"],
                         "t5": stepinfo(t, y0, yf0, thr=0.05)["SettlingTime"], "Overshoot": i0["Overshoot"]},
                "bo": {"yfinal": 25.0, "tau": 50.0, "t5": float(-50 * np.log(0.05)),
                       "t_20m": float(-50 * np.log(1 - 20 / 25))}}
    r["III"]["P"] = study(G, [(0.5, 0, 0), (1, 0, 0), (4, 0, 0), (10, 0, 0)], cons, t, out / "fig02.svg",
                          "Action proportionnelle seule (ki = kd = 0)", "H (m)", "consigne")
    r["III"]["PI"] = study(G, [(4, 0.02, 0), (4, 0.08, 0), (4, 0.5, 0), (4, 2, 0)], cons, t, out / "fig03.svg",
                           "Action intégrale (kp = 4, kd = 0)", "H (m)", "consigne")
    r["III"]["PID"] = study(G, [(4, 0.08, 0), (4, 0.08, 1), (4, 0.08, 5), (4, 0.08, 20)], cons, t, out / "fig04.svg",
                            "Action dérivée (kp = 4, ki = 0,08)", "H (m)", "consigne")
    kp, ki, kd = 4.0, 0.08, 0.0
    C = pid(kp, ki, kd)
    F = ct.feedback(C * G, 1)
    y = sim_step(F, t, cons)
    u = sim_step(ct.feedback(C, G), t, cons)
    info = stepinfo(t, y, cons)
    r["III"]["final"] = {"kp": kp, "ki": ki, "kd": kd, "tr": info["RiseTime"], "ts2": info["SettlingTime"],
                         "t5": stepinfo(t, y, cons, thr=0.05)["SettlingTime"], "Overshoot": info["Overshoot"],
                         "erreur": float(cons - y[-1]), "u0": float(u[0]), "uinf": float(u[-1]),
                         "poles": [float(np.real(v)) for v in ct.poles(ct.minreal(F, verbose=False))]}
    f, axs = fig(1, 2, h=3.0)
    axs[0].axhline(cons, color=REF, lw=1.0, ls=(0, (3, 2)), label="consigne 2 m")
    axs[0].plot(t, y0, color=C2, ls="--", label="sans PID (retour unitaire)")
    axs[0].plot(t, y, color=C1, label="avec PI : kp = 4, ki = 0,08")
    axs[0].set_xlim(0, 40); axs[0].set_ylim(0, 2.3); axs[0].set_xlabel("t (s)"); axs[0].set_ylabel("H (m)")
    axs[0].set_title("Hauteur d'eau H(t)"); axs[0].legend(loc="lower right")
    axs[1].plot(t, sim_step(ct.feedback(1, G), t, cons), color=C2, ls="--", label="sans PID")
    axs[1].plot(t, u, color=C1, label="avec PI")
    axs[1].set_xlim(0, 40); axs[1].set_xlabel("t (s)"); axs[1].set_ylabel("Qe (commande)")
    axs[1].set_title("Débit de commande Qe(t)"); axs[1].legend(loc="upper right")
    save(f, out / "fig01.svg")
    f, ax = fig(h=2.7)
    ax.plot(tol, yol, color=C2, label="boucle ouverte, Qe = 2")
    ax.axhline(20, color=INK, lw=1.0, ls="--", label="hauteur du réservoir : 20 m")
    ax.axhline(2, color=REF, lw=1.0, ls=(0, (3, 2)), label="consigne 2 m")
    ax.set_xlim(0, 400); ax.set_ylim(0, 27); ax.set_xlabel("t (s)"); ax.set_ylabel("H (m)")
    ax.set_title("Sans aucune boucle : H tend vers 25 m, le réservoir déborde")
    ax.legend(loc="lower right")
    save(f, out / "fig05.svg")

    # IV. MCC ----------------------------------------------------------------------------
    R_, J, fr, kem, kc = 0.8, 0.2, 1e-2, 1.91, 1.91
    def mcc(L):
        return ct.tf([kc], np.polyadd(np.polymul([L, R_], [J, fr]), [kc * kem]))
    Gm = mcc(0.011)
    Gmh = mcc(0.011e-3)
    cons = 10.0
    t = np.linspace(0, 2.0, 40001)
    F0 = ct.feedback(Gm, 1)
    y0 = sim_step(F0, t, cons)
    yf0 = float(cons * ct.dcgain(F0))
    i0 = stepinfo(t, y0, yf0)
    r["IV"] = {"poles_H": [[float(v.real), float(v.imag)] for v in ct.poles(Gm)],
               "poles_mH": [float(np.real(v)) for v in ct.poles(Gmh)],
               "K": float(ct.dcgain(Gm)), "tau_mH": float(0.16 / 3.6561),
               "sans": {"yfinal": yf0, "erreur": cons - yf0, "erreur_pct": 100 * (cons - yf0) / cons,
                        "tr": i0["RiseTime"], "ts2": i0["SettlingTime"], "Overshoot": i0["Overshoot"],
                        "t5": stepinfo(t, y0, yf0, thr=0.05)["SettlingTime"]},
               "bo": {"yfinal": float(cons * ct.dcgain(Gm)), "U_necessaire": float(cons / ct.dcgain(Gm))}}
    r["IV"]["P"] = study(Gm, [(1, 0, 0), (2, 0, 0), (5, 0, 0), (10, 0, 0)], cons, t, out / "fig07.svg",
                         "Action proportionnelle seule", r"$\Omega$ (rad/s)", "consigne", xmax=0.6)
    r["IV"]["PI"] = study(Gm, [(2, 20, 0), (2, 45, 0), (2, 100, 0), (2, 200, 0)], cons, t, out / "fig08.svg",
                          "Action intégrale (kp = 2, kd = 0)", r"$\Omega$ (rad/s)", "consigne", xmax=0.6)
    r["IV"]["PID"] = study(Gm, [(2, 60, 0), (2, 60, 0.01), (2, 60, 0.02), (2, 60, 0.05)], cons, t, out / "fig09.svg",
                           "Action dérivée (kp = 2, ki = 60, N = 100)", r"$\Omega$ (rad/s)", "consigne", xmax=0.6)
    kp, ki, kd = 2.0, 60.0, 0.02
    C = pid(kp, ki, kd)
    fin = {}
    f, axs = fig(1, 2, h=3.0)
    axs[0].axhline(cons, color=REF, lw=1.0, ls=(0, (3, 2)), label="consigne 10 rad/s")
    axs[0].plot(t, y0, color=C2, ls="--", label="sans PID")
    for (lab, Gx, c, ls) in (("PID, L = 0,011 H", Gm, C1, "-"), ("PID, L = 0,011 mH", Gmh, C3, ":")):
        F = ct.feedback(C * Gx, 1)
        y = sim_step(F, t, cons)
        u = sim_step(ct.feedback(C, Gx), t, cons)
        info = stepinfo(t, y, cons)
        fin[lab] = {"tr": info["RiseTime"], "ts2": info["SettlingTime"], "Overshoot": info["Overshoot"],
                    "t5": stepinfo(t, y, cons, thr=0.05)["SettlingTime"], "erreur": float(cons - y[-1]),
                    "umax": float(np.max(np.abs(u))), "uinf": float(u[-1])}
        axs[0].plot(t, y, color=c, ls=ls, lw=1.6, label=lab)
        axs[1].plot(t, u, color=c, ls=ls, lw=1.4, label=lab)
    axs[0].set_xlim(0, 0.4); axs[0].set_ylim(0, 11.5); axs[0].set_xlabel("t (s)"); axs[0].set_ylabel(r"$\Omega$ (rad/s)")
    axs[0].set_title(r"Vitesse $\Omega$(t)"); axs[0].legend(loc="lower right", fontsize=8)
    axs[1].set_xlim(0, 0.4); axs[1].set_xlabel("t (s)"); axs[1].set_ylabel("U (V)")
    axs[1].set_title("Tension de commande U(t)"); axs[1].legend(loc="upper right", fontsize=8)
    save(f, out / "fig06.svg")
    r["IV"]["final"] = {"kp": kp, "ki": ki, "kd": kd, "N": 100, "cas": fin}
    # robustesse : P seul et PI aussi sur le modele mH
    r["IV"]["P_mH"] = study(Gmh, [(10, 0, 0)], cons, t, None, "", "", "")

    # complement : couple resistant Cr = 10 N.m a t = 0,3 s
    L = 0.011
    s = ct.tf("s")
    Gu = kc / ((L * s + R_) * (J * s + fr) + kc * kem)
    Gc = -(L * s + R_) / ((L * s + R_) * (J * s + fr) + kc * kem)
    t = np.linspace(0, 0.8, 16001)
    rr = np.full(t.size, cons)
    cr = np.where(t >= 0.4, 10.0, 0.0)
    dist = {}
    f, ax = fig(h=3.0)
    ax.axhline(cons, color=REF, lw=1.0, ls=(0, (3, 2)))
    for lab, Cx, c, ls in (("sans PID (retour unitaire)", ct.tf(1, 1), C2, "--"), ("avec PID (2 ; 60 ; 0,02)", C, C1, "-")):
        S = ct.feedback(1, Cx * Gu)
        Hr = ct.minreal(Cx * Gu * S, verbose=False)
        Hc = ct.minreal(Gc * S, verbose=False)
        y = (np.squeeze(ct.forced_response(Hr, T=t, U=rr).outputs)
             + np.squeeze(ct.forced_response(Hc, T=t, U=cr).outputs))
        i_before = np.searchsorted(t, 0.399)
        dist[lab] = {"avant": float(y[i_before]), "apres": float(y[-1]), "chute": float(y[i_before] - y[-1]),
                     "creux": float(np.min(y[t >= 0.4]))}
        ax.plot(t, y, color=c, ls=ls, lw=1.6, label=lab)
    ax.axvline(0.4, color=INK2, lw=0.8, ls=(0, (1, 2)))
    ax.annotate("Cr = 10 N·m appliqué à t = 0,4 s", (0.4, 6.2), xytext=(8, 0), textcoords="offset points", fontsize=8.6)
    ax.set_xlim(0, 0.8); ax.set_ylim(0, 11.5); ax.set_xlabel("t (s)"); ax.set_ylabel(r"$\Omega$ (rad/s)")
    ax.set_title("Rejet d'un couple résistant (L = 0,011 H)"); ax.legend(loc="center right")
    save(f, out / "fig10.svg")
    r["IV"]["perturbation"] = dist
    RES["tp4"] = r


AXISC = "#C2C2C2"

if __name__ == "__main__":
    tp1()
    tp2()
    tp3()
    tp4()
    dump("ae", RES)
    print("AE : figures et tools/data/ae.json ecrits")
