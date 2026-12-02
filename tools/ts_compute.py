"""Traitement du signal, TP1 a TP4 : verification numerique et figures.

Jumeau Python des scripts MATLAB de traitement-signal/TPx : memes donnees, memes
algorithmes (fft, freqz, impz, roots, quantificateur...). Les valeurs calculees sont
ecrites dans tools/data/ts.json et reprises telles quelles dans les comptes rendus.

    python tools/ts_compute.py
"""
from __future__ import annotations

import numpy as np
from scipy import signal

from figstyle import (C1, C2, C3, C4, INK, INK2, REF, FIG_DIR, dump, fig, save, stem, zplane)

FIG = FIG_DIR / "ts"
RES: dict = {}


def mround(x):
    """round() de MATLAB (demi-entier arrondi en s'eloignant de zero)."""
    x = np.asarray(x, float)
    return np.sign(x) * np.floor(np.abs(x) + 0.5)


def freqz(b, a=1.0, n=512, fs=None):
    """freqz(b,a,n[,fs]) de MATLAB : n points de 0 a fs/2 (exclu), par FFT de longueur 2n."""
    b = np.atleast_1d(np.asarray(b, float))
    a = np.atleast_1d(np.asarray(a, float))
    nfft = 2 * n
    if max(b.size, a.size) > nfft:
        raise ValueError("vecteur plus long que 2n")
    h = np.fft.fft(b, nfft)[:n] / np.fft.fft(a, nfft)[:n]
    w = np.arange(n) * np.pi / n
    return h, (w if fs is None else w * fs / (2 * np.pi))


def impz(b, a, n):
    d = np.zeros(n)
    d[0] = 1.0
    return signal.lfilter(b, a, d)


# ---------------------------------------------------------------------------- TP1
def tp1():
    r: dict = {}
    out = FIG / "tp1"
    # 1.1 -------------------------------------------------------------------
    t = np.arange(3001) * 0.01
    T1, T2 = 5, 3
    s1 = np.cos(2 * np.pi * t / T1)
    u = np.sin(2 * np.pi * t / T2)
    u[np.abs(u) < 1e-10] = 0
    s2 = np.sign(u)
    s3 = s1 + s2
    T = int(np.lcm(T1, T2))
    r["T_ppcm"] = T
    r["ecarts"] = {}
    for Tk in (T1, T2, T):
        D = int(round(Tk / 0.01))
        r["ecarts"][str(Tk)] = float(np.max(np.abs(s3[D:] - s3[:-D])))
    r["npts_t"] = int(t.size)
    r["n_trans"] = int(np.sum(s2 == 0))

    f, ax = fig()
    ax.plot(t, s1, color=C1)
    ax.axis([0, 30, -1.5, 1.5])
    ax.set_xlabel("Temps t (s)"); ax.set_ylabel("Amplitude")
    ax.set_title(r"Signal cosinus de période $T_1$ = 5 s")
    save(f, out / "fig01.svg")

    f, ax = fig()
    ax.plot(t, s2, color=C2)
    ax.axis([0, 30, -1.5, 1.5])
    ax.set_xlabel("Temps t (s)"); ax.set_ylabel("Amplitude")
    ax.set_title(r"Signal carré de période $T_2$ = 3 s")
    save(f, out / "fig02.svg")

    f, ax = fig()
    ax.plot(t, s3, color=C3)
    ax.axis([0, 30, -2.5, 2.5])
    ax.set_xlabel("Temps t (s)"); ax.set_ylabel("Amplitude")
    ax.set_title(r"Somme $s_1(t) + s_2(t)$, période T = 15 s")
    for k in (15, 30):
        ax.axvline(k, color=INK2, lw=0.8, ls=(0, (3, 3)))
    save(f, out / "fig03.svg")

    f, axs = fig(3, 1, h=6.4)
    for a, y, c, ttl, lim in ((axs[0], s1, C1, r"Cosinus, $T_1$ = 5 s", 1.5),
                              (axs[1], s2, C2, r"Signal carré, $T_2$ = 3 s", 1.5),
                              (axs[2], s3, C3, "Somme, T = 15 s", 2.5)):
        a.plot(t, y, color=c)
        a.axis([0, 30, -lim, lim])
        a.set_xlabel("t (s)"); a.set_ylabel("Amplitude"); a.set_title(ttl)
    save(f, out / "fig04.svg")

    # 1.2 -------------------------------------------------------------------
    f0, tmax, dt = 1000.0, 20e-3, 20e-6
    t = np.arange(1001) * dt
    x = np.sin(2 * np.pi * f0 * t)
    Fe = [4000, 2000, 1100, 900]
    r["Fe"] = Fe
    r["n_ech"] = {}
    f, axs = fig(5, 1, h=8.6)
    axs[0].plot(t * 1000, x, color=C1)
    axs[0].axis([0, 20, -1.2, 1.2]); axs[0].set_xlabel("t (ms)")
    axs[0].set_title(r"x(t), $f_0$ = 1 kHz")
    for k, fe in enumerate(Fe):
        n = np.arange(int(np.floor(tmax * fe + 1e-9)) + 1)
        xn = np.sin(2 * np.pi * f0 * n / fe)
        r["n_ech"][str(fe)] = int(n.size)
        a = axs[k + 1]
        stem(a, n / fe * 1000, xn, color=C1, ms=3.0, lw=0.9)
        a.axis([0, 20, -1.2, 1.2]); a.set_xlabel(r"t = n$T_e$ (ms)")
        a.set_title(f"x[n], $F_e$ = {fe / 1000:g} kHz")
    save(f, out / "fig05.svg")

    fa = np.abs(f0 - np.array(Fe) * mround(f0 / np.array(Fe)))
    r["f_apparente"] = {str(fe): float(v) for fe, v in zip(Fe, fa)}
    f, axs = fig(4, 1, h=7.6)
    for k, fe in enumerate(Fe):
        n = np.arange(int(np.floor(10e-3 * fe + 1e-9)) + 1)
        xn = np.sin(2 * np.pi * f0 * n / fe)
        a = axs[k]
        a.plot(t * 1000, x, color=REF, lw=1.0, ls=(0, (1.5, 1.5)), label="x(t)")
        stem(a, n / fe * 1000, xn, color=C2, ms=3.4, lw=1.0, label="x[n]")
        if fe < 2 * f0:
            sg = np.sign(f0 - fe * mround(f0 / fe))
            a.plot(t * 1000, sg * np.sin(2 * np.pi * fa[k] * t), color=INK, lw=1.2, ls="--",
                   label=f"signal apparent ({fa[k]:.0f} Hz)")
        a.axis([0, 10, -1.2, 1.2]); a.set_xlabel("t (ms)")
        a.set_title(f"$F_e$ = {fe / 1000:g} kHz")
    hd, lb = axs[2].get_legend_handles_labels()
    f.legend(hd, [s.replace(" (100 Hz)", " à 100 Hz") for s in lb], loc="outside upper center", ncol=3)
    save(f, out / "fig06.svg")

    Nf = 4096
    r["spectres"] = []
    f, axs = fig(5, 1, h=8.6)
    H, fr = freqz(x, 1, Nf, 1 / dt)
    S = 2 * np.abs(H) / x.size
    im = int(np.argmax(S))
    r["spectres"].append({"signal": "x(t), 50 kHz", "f": float(fr[im]), "A": float(S[im])})
    axs[0].plot(fr, S, color=C1, lw=1.2)
    axs[0].axis([0, 2000, 0, 1.2]); axs[0].set_xlabel("f (Hz)")
    axs[0].set_title(r"Spectre de x(t) (pas de 20 $\mu$s, soit 50 kHz)")
    axs[0].set_ylabel("|X| normalisé")
    for k, fe in enumerate(Fe):
        n = np.arange(int(np.floor(tmax * fe + 1e-9)) + 1)
        xn = np.sin(2 * np.pi * f0 * n / fe)
        H, fr = freqz(xn, 1, Nf, fe)
        S = 2 * np.abs(H) / xn.size
        im = int(np.argmax(S))
        r["spectres"].append({"signal": f"Fe = {fe}", "f": float(fr[im]), "A": float(S[im])})
        a = axs[k + 1]
        a.plot(fr, S, color=C1, lw=1.2)
        a.axis([0, 2000, 0, 1.2]); a.set_xlabel("f (Hz)"); a.set_ylabel("|X| normalisé")
        a.set_title(f"Spectre de x[n], $F_e$ = {fe / 1000:g} kHz")
    save(f, out / "fig07.svg")

    # 1.3 -------------------------------------------------------------------
    fc = 2 * f0
    Fq = 2 * fc
    n = np.arange(int(np.floor(tmax * Fq + 1e-9)) + 1)
    xn = np.sin(2 * np.pi * f0 * n / Fq)
    xd = np.sin(2 * np.pi * f0 * np.arange(200001) * 1e-7)
    r["quant"] = {"fc": fc, "Fq": Fq, "n_ech": int(n.size),
                  "n_nuls": int(np.sum(np.abs(xn) < 1e-9)), "n_pm1": int(np.sum(np.abs(xn) > 0.5)),
                  "Ps_4k": float(np.mean(xn ** 2))}
    num = 8
    errs = {}
    for N in (64, 256):
        q = 2.0 / N

        def quantif(v, q=q, N=N):
            return (np.clip(np.floor(v / q), -N / 2, N / 2 - 1) + 0.5) * q

        xq = quantif(xn)
        e = xn - xq
        snr_p = 10 * np.log10(np.sum(xn ** 2) / np.sum(e ** 2))
        ed = xd - quantif(xd)
        snr_d = 10 * np.log10(np.sum(xd ** 2) / np.sum(ed ** 2))
        e50 = x - quantif(x)
        snr_50 = 10 * np.log10(np.sum(x ** 2) / np.sum(e50 ** 2))
        snr_t = 10 * np.log10(1.5 * N ** 2)
        snr_4k_th = 10 * np.log10(40 / 81 * N ** 2)
        r["quant"][str(N)] = {"q": q, "snr_4k": snr_p, "snr_50k": snr_50, "snr_dense": snr_d,
                              "snr_th": snr_t, "snr_4k_formule": snr_4k_th,
                              "emax_over_q": float(np.max(np.abs(e)) / q)}
        errs[N] = (e, ed)
        f, axs = fig(2, 1, h=4.6)
        stem(axs[0], n / Fq * 1000, xn, color=C1, filled=False, ms=5, lw=1.0, label="x[n]")
        stem(axs[1 - 1], n / Fq * 1000, xq, color=C2, marker="x", ms=5, lw=1.0, linestyle="--",
             label=r"$x_q$[n]", baseline=False)
        axs[0].axis([0, 5, -1.2, 1.2]); axs[0].set_xlabel("t (ms)")
        axs[0].legend(loc="upper right")
        axs[0].set_title(f"Échantillons et valeurs quantifiées, N = {N}")
        stem(axs[1], n / Fq * 1000, e, color=INK, ms=3.2, lw=0.9)
        axs[1].axis([0, 5, -1.5 * q / 2, 1.5 * q / 2]); axs[1].set_xlabel("t (ms)")
        axs[1].set_title(r"Erreur de quantification e[n] = x[n] $-$ $x_q$[n]")
        save(f, out / f"fig{num:02d}.svg")
        num += 1
    r["quant"]["gain_64_256"] = r["quant"]["256"]["snr_4k"] - r["quant"]["64"]["snr_4k"]
    r["quant"]["ecart_4k_th"] = r["quant"]["64"]["snr_th"] - r["quant"]["64"]["snr_4k"]

    # Complement : distribution de l'erreur (N = 64)
    e4, ed = errs[64]
    q = 2 / 64
    f, axs = fig(1, 2, h=2.7)
    vals, cnt = np.unique(np.round(e4 / q, 6), return_counts=True)
    axs[0].bar(vals, cnt / cnt.sum(), width=0.06, color=C2)
    axs[0].set_xlim(-0.75, 0.75); axs[0].set_ylim(0, 0.65)
    axs[0].set_xlabel(r"e / $\Delta$"); axs[0].set_ylabel("Proportion")
    axs[0].set_title(r"$F_e$ = 4 kHz : 81 échantillons")
    axs[1].hist(ed / q, bins=40, range=(-0.5, 0.5), density=True, color=C1, edgecolor="white", linewidth=0.6)
    axs[1].axhline(1.0, color=INK, lw=1.0, ls="--", label="loi uniforme")
    axs[1].set_xlim(-0.75, 0.75); axs[1].set_ylim(0, 1.6)
    axs[1].set_xlabel(r"e / $\Delta$"); axs[1].set_ylabel("Densité")
    axs[1].set_title(r"Signal dense (pas de 0,1 $\mu$s)")
    axs[1].legend(loc="upper right")
    save(f, out / "fig10.svg")
    r["quant"]["var_dense_over_q2"] = float(np.var(ed) / q ** 2)
    RES["tp1"] = r


# ---------------------------------------------------------------------------- TP2
def conv_lin(x, g):
    N, M = len(x), len(g)
    L = N + M - 1
    x1 = np.concatenate([np.zeros(M - 1), x, np.zeros(M - 1)])
    gg = g[::-1]
    y = np.zeros(L)
    for n in range(L):
        h = np.concatenate([np.zeros(n), gg, np.zeros(L - 1 - n)])
        y[n] = np.sum(x1 * h)
    return y


def conv_lin_fft(x, g):
    x1 = np.concatenate([x, np.zeros(len(g) - 1)])
    g1 = np.concatenate([g, np.zeros(len(x) - 1)])
    return np.real(np.fft.ifft(np.fft.fft(x1) * np.fft.fft(g1)))


def conv_circ(x, g):
    N = len(x)
    gr = np.concatenate([[g[0]], g[:0:-1]])
    return np.array([np.sum(x * np.roll(gr, m)) for m in range(N)])


def conv_circ_fft(x, g):
    return np.real(np.fft.ifft(np.fft.fft(x) * np.fft.fft(g)))


def tp2():
    r: dict = {}
    out = FIG / "tp2"
    # A ---------------------------------------------------------------------
    N, M = 10, 20
    x = np.ones(N)
    g = 0.7 ** np.arange(M)
    y = conv_lin(x, g)
    yf = conv_lin_fft(x, g)
    L = N + M - 1
    ya = np.array([(1 - 0.7 ** (n + 1)) / 0.3 if n <= 9 else
                   (0.7 ** (n - 9) * (1 - 0.7 ** 10) / 0.3 if n <= 19 else
                    (0.7 ** (n - 9) - 0.7 ** 20) / 0.3) for n in range(L)])
    r["A"] = {"L": int(y.size), "y": y.tolist(), "ecart_conv": float(np.max(np.abs(y - np.convolve(x, g)))),
              "ecart_fft": float(np.max(np.abs(y - yf))), "ecart_analytique": float(np.max(np.abs(y - ya))),
              "ymax": float(y.max()), "nmax": int(np.argmax(y))}

    f, axs = fig(3, 1, h=6.0)
    stem(axs[0], np.arange(N), x, color=C1); axs[0].axis([-1, L, 0, 1.2]); axs[0].set_title("x(n)")
    stem(axs[1], np.arange(M), g, color=C1); axs[1].axis([-1, L, 0, 1.2]); axs[1].set_title("g(n)")
    stem(axs[2], np.arange(L), y, color=C1); axs[2].set_xlim(-1, L)
    axs[2].set_title("y(n) = x(n) * g(n)"); axs[2].set_xlabel("n")
    save(f, out / "fig01.svg")

    x1 = np.concatenate([np.zeros(M - 1), x, np.zeros(M - 1)])
    m = np.arange(x1.size) - (M - 1)
    gg = g[::-1]
    f, axs = fig(4, 1, h=7.4)
    r["A"]["illustration"] = {}
    for i, n in enumerate((0, 5, 14, 24)):
        h = np.concatenate([np.zeros(n), gg, np.zeros(L - 1 - n)])
        a = axs[i]
        stem(a, m, x1, color=INK, marker="*", ms=5.5, lw=0.9, label="x(m)")
        stem(a, m, h, color=C2, filled=False, ms=4.2, lw=0.9, label="g(n$-$m)", baseline=False)
        a.axis([-M + 1, N + M - 2, 0, 1.2]); a.set_xlabel("m")
        a.legend(loc="upper right")
        a.set_title(f"n = {n} : y(n) = {np.sum(x1 * h):.4f}")
        r["A"]["illustration"][str(n)] = float(np.sum(x1 * h))
    save(f, out / "fig02.svg")

    f, ax = fig(h=3.2)
    stem(ax, np.arange(L), y, color=C1, filled=False, ms=6.5, lw=1.0, label="Directe")
    stem(ax, np.arange(L), yf, color=C2, marker="s", ms=3.4, lw=1.0, linestyle=":", label="FFT", baseline=False)
    ax.set_xlabel("n"); ax.set_ylabel("y(n)"); ax.legend(loc="upper right")
    ax.set_title("Convolution linéaire : comparaison des deux méthodes")
    save(f, out / "fig03.svg")

    # A (Q5, Q6) : f et h ------------------------------------------------------
    N, M = 3, 6
    fs_ = np.exp(0.1 * np.arange(N))
    hs = np.exp(-0.1 * np.arange(M))
    L = N + M - 1
    y = conv_lin(fs_, hs)
    yf = conv_lin_fft(fs_, hs)
    ya = np.zeros(L)
    for n in range(L):
        k = np.arange(max(0, n - M + 1), min(N - 1, n) + 1)
        ya[n] = np.exp(-0.1 * n) * np.sum(np.exp(0.2 * k))
    r["A_fh"] = {"L": int(y.size), "ya": ya.tolist(), "y": y.tolist(), "yfft": yf.tolist(),
                 "ecart": float(max(np.max(np.abs(y - ya)), np.max(np.abs(yf - ya))))}
    f, axs = fig(3, 1, h=6.0)
    stem(axs[0], np.arange(N), fs_, color=C1); axs[0].axis([-1, L, 0, 1.4]); axs[0].set_title("f(n)")
    stem(axs[1], np.arange(M), hs, color=C1); axs[1].axis([-1, L, 0, 1.4]); axs[1].set_title("h(n)")
    stem(axs[2], np.arange(L), y, color=C1, filled=False, ms=6.5, label="Directe")
    stem(axs[2], np.arange(L), yf, color=C2, marker="s", ms=3.4, linestyle=":", label="FFT", baseline=False)
    axs[2].set_xlim(-1, L); axs[2].legend(loc="upper right")
    axs[2].set_title("y(n) = f(n) * h(n)"); axs[2].set_xlabel("n")
    save(f, out / "fig04.svg")

    # B ---------------------------------------------------------------------
    N = 10
    x = np.ones(N)
    g = 0.7 ** np.arange(N)
    yc = conv_circ(x, g)
    ycf = conv_circ_fft(x, g)
    yl = conv_lin(x, g)
    yrep = yl[:N] + np.concatenate([yl[N:], [0.0]])
    r["B"] = {"L": int(yc.size), "yc": yc.tolist(), "ycfft": ycf.tolist(), "yl": yl.tolist(),
              "yrep": yrep.tolist(), "ecart_fft": float(np.max(np.abs(yc - ycf))),
              "ecart_rep": float(np.max(np.abs(yc - yrep))), "somme_g": float(np.sum(g))}
    f, axs = fig(3, 1, h=6.0)
    stem(axs[0], np.arange(2 * N - 1), yl, color=C1); axs[0].set_xlim(-1, 2 * N - 1)
    axs[0].set_title("Convolution linéaire (longueur 2N$-$1 = 19)")
    stem(axs[1], np.arange(N), yc, color=INK, filled=False, ms=5)
    axs[1].axis([-1, 2 * N - 1, 0, 4]); axs[1].set_title("Convolution circulaire, méthode directe (longueur N = 10)")
    stem(axs[2], np.arange(N), ycf, color=C2, marker="s", ms=4, linestyle=":")
    axs[2].axis([-1, 2 * N - 1, 0, 4]); axs[2].set_title("Convolution circulaire par FFT"); axs[2].set_xlabel("n")
    save(f, out / "fig05.svg")

    # B (Q4, Q6) : f et h, N = 3 -------------------------------------------------
    N = 3
    fs_ = np.exp(0.1 * np.arange(N))
    hs = np.exp(-0.1 * np.arange(N))
    yc = conv_circ(fs_, hs)
    ycf = conv_circ_fft(fs_, hs)
    a_ = 1 + np.exp(0.1) + np.exp(-0.1)
    b_ = 1 + np.exp(0.2) + np.exp(-0.2)
    ya = np.array([a_, a_, b_])
    yl = conv_lin(fs_, hs)
    r["B_fh"] = {"ya": ya.tolist(), "yc": yc.tolist(), "ycfft": ycf.tolist(), "yl": yl.tolist(),
                 "ecart": float(max(np.max(np.abs(yc - ya)), np.max(np.abs(ycf - ya))))}
    f, axs = fig(3, 1, h=6.0)
    stem(axs[0], np.arange(N), fs_, color=C1); axs[0].axis([-0.5, 2.5, 0, 1.5]); axs[0].set_title("f(n)")
    stem(axs[1], np.arange(N), hs, color=C1); axs[1].axis([-0.5, 2.5, 0, 1.5]); axs[1].set_title("h(n)")
    stem(axs[2], np.arange(N), yc, color=C1, filled=False, ms=6.5, label="Directe")
    stem(axs[2], np.arange(N), ycf, color=C2, marker="s", ms=3.4, linestyle=":", label="FFT", baseline=False)
    axs[2].axis([-0.5, 2.5, 0, 4]); axs[2].legend(loc="upper right")
    axs[2].set_title("Convolution circulaire de f et h"); axs[2].set_xlabel("n")
    save(f, out / "fig06.svg")

    # Programmes du fascicule, executes tels quels (audit) ----------------------
    g21 = 0.7 ** np.arange(21)          # n = 0:20 dans le Programme 01
    x10 = np.ones(10)
    gg = g21[::-1]
    rg, rx = g21.size, x10.size
    g1 = np.concatenate([gg, np.zeros(rx)])
    x1 = np.concatenate([np.zeros(rg), x10])
    yp = np.zeros(rg + rx)
    for k in range(rg + rx):
        h = np.concatenate([np.zeros(k + 1), g1[: g1.size - k - 1]])
        yp[k] = np.sum(h * x1)
    ref = np.convolve(x10, g21)
    g1f = np.concatenate([g21, np.zeros(rx)])
    x1f = np.concatenate([x10, np.zeros(rg)])
    y1f = np.real(np.fft.ifft(np.fft.fft(x1f) * np.fft.fft(g1f)))
    # Programme 02 : premiere iteration ecrasee par la suivante
    n = np.arange(10)
    g = 0.7 ** n
    gg = g[::-1]
    yq = np.zeros(10)
    for k in range(0, 11):
        if k == 0:
            yq[0] = np.sum(x10 * gg)
        else:
            h = np.concatenate([gg[gg.size - k:], gg[: gg.size - k]])
            yq[k - 1] = np.sum(x10 * h)
    r["fascicule"] = {"p01_len": int(yp.size), "p01_dernier": float(yp[-1]),
                      "p01_ecart": float(np.max(np.abs(yp[:-1] - ref))), "p01_M": int(g21.size),
                      "p01_fft_len": int(y1f.size), "p01_fft_ecart": float(np.max(np.abs(y1f[:-1] - ref))),
                      "p02_ecart": float(np.max(np.abs(yq - conv_circ(x10, g))))}
    RES["tp2"] = r


# ---------------------------------------------------------------------------- TP3
def spectre(x, Fe, Nfft):
    X = np.fft.fftshift(np.fft.fft(x, Nfft))
    f = np.arange(-(Nfft // 2), -(-Nfft // 2)) * Fe / Nfft
    return f, X


def raies(f, X, seuil=1e-6):
    k = np.where(np.abs(X) > seuil)[0]
    return [{"f": float(f[i]), "re": float(X[i].real), "im": float(X[i].imag), "mod": float(abs(X[i]))} for i in k]


def tracer_re_im(axs, f, X, nom):
    M = 1.1 * np.max(np.abs(X))
    stem(axs[0], f, X.real, color=C1, ms=2.8, lw=0.9); axs[0].set_ylim(-M, M)
    axs[0].set_xlabel("f (Hz)"); axs[0].set_title(f"Partie réelle de {nom}")
    stem(axs[1], f, X.imag, color=C1, ms=2.8, lw=0.9); axs[1].set_ylim(-M, M)
    axs[1].set_xlabel("f (Hz)"); axs[1].set_title(f"Partie imaginaire de {nom}")


def tp3():
    r: dict = {}
    out = FIG / "tp3"
    Fe = 1000.0
    Te = 1 / Fe
    tmax = 0.1
    N = int(round(tmax * Fe))
    n = np.arange(N)
    x1 = 3 * np.cos(2 * np.pi * 100 * n * Te)
    r["N"] = N
    f, ax = fig(h=2.8)
    stem(ax, n * Te, x1, color=C1, ms=3.0, lw=0.9)
    ax.set_xlabel(r"t = n$T_e$ (s)"); ax.set_ylabel(r"$x_1$[n]"); ax.set_title(r"Signal $x_1$[n]")
    save(f, out / "fig01.svg")

    fr, X1 = spectre(x1, Fe, N)
    r["X1_raies_brutes"] = raies(fr, X1, 1e-6 * N)
    r["X1_im_max"] = float(np.max(np.abs(X1.imag)))
    f, axs = fig(2, 1, h=4.6)
    tracer_re_im(axs, fr, X1, r"$X_1$(f)")
    save(f, out / "fig02.svg")

    f, ax = fig(h=2.8)
    stem(ax, fr, np.abs(X1), color=C1, ms=2.8, lw=0.9)
    ax.set_xlabel("f (Hz)"); ax.set_ylabel(r"|$X_1$(f)|"); ax.set_title(r"Spectre d'amplitude de $x_1$[n]")
    save(f, out / "fig03.svg")

    f, ax = fig(h=2.8)
    stem(ax, fr, np.abs(X1) / N, color=C1, ms=2.8, lw=0.9)
    ax.set_xlabel("f (Hz)"); ax.set_ylabel(r"|$X_1$(f)| / N"); ax.set_title(r"Spectre normalisé de $x_1$[n]")
    save(f, out / "fig04.svg")
    r["X1_raies"] = raies(fr, X1 / N)

    x2 = 5 + x1
    fr, X2 = spectre(x2, Fe, N)
    f, ax = fig(h=2.8)
    stem(ax, n * Te, x2, color=C1, ms=3.0, lw=0.9)
    ax.set_xlabel(r"t = n$T_e$ (s)"); ax.set_ylabel(r"$x_2$[n]"); ax.set_title(r"Signal $x_2$[n]")
    save(f, out / "fig05.svg")
    f, axs = fig(2, 1, h=4.6)
    tracer_re_im(axs, fr, X2, r"$X_2$(f)")
    save(f, out / "fig06.svg")
    f, axs = fig(2, 1, h=4.6)
    stem(axs[0], fr, np.abs(X2), color=C1, ms=2.8, lw=0.9); axs[0].set_xlabel("f (Hz)"); axs[0].set_title(r"|$X_2$(f)|")
    stem(axs[1], fr, np.abs(X2) / N, color=C1, ms=2.8, lw=0.9); axs[1].set_xlabel("f (Hz)"); axs[1].set_title(r"|$X_2$(f)| / N")
    save(f, out / "fig07.svg")
    r["X2_raies"] = raies(fr, X2 / N)
    r["X2_dc_brut"] = float(abs(X2[N // 2]))

    x3 = 5 + np.cos(2 * np.pi * 100 * n * Te - np.pi / 3)
    fr, X3 = spectre(x3, Fe, N)
    f, axs = fig(2, 1, h=4.6)
    tracer_re_im(axs, fr, X3 / N, r"$X_3$(f) / N")
    save(f, out / "fig08.svg")
    f, ax = fig(h=2.8)
    stem(ax, fr, np.abs(X3) / N, color=C1, ms=2.8, lw=0.9)
    ax.set_xlabel("f (Hz)"); ax.set_title(r"|$X_3$(f)| / N")
    save(f, out / "fig09.svg")
    r["X3_raies"] = raies(fr, X3 / N)
    fr, Xr = spectre(5 + np.cos(2 * np.pi * 100 * n * Te), Fe, N)
    r["Xr_raies"] = raies(fr, Xr / N)
    r["tau_retard_ms"] = (np.pi / 3) / (2 * np.pi * 100) * 1e3

    x4 = 5 + np.cos(2 * np.pi * 105 * n * Te)
    fr, X4 = spectre(x4, Fe, N)
    A4 = np.abs(X4) / N
    f, ax = fig(h=2.8)
    stem(ax, fr, A4, color=C1, ms=3.0, lw=0.9); ax.set_xlim(-250, 250)
    ax.set_xlabel("f (Hz)"); ax.set_title(r"|$X_4$(f)| / N, $t_{max}$ = 0,1 s")
    save(f, out / "fig10.svg")
    i100, i110 = int(np.where(np.isclose(fr, 100))[0][0]), int(np.where(np.isclose(fr, 110))[0][0])
    r["X4"] = {"A100": float(A4[i100]), "A110": float(A4[i110]), "A90": float(A4[i100 - 1]),
               "A120": float(A4[i110 + 1]), "n_raies_sup_001": int(np.sum((fr > 0) & (A4 > 0.01)))}

    r["durees"] = []
    f, axs = fig(3, 1, h=6.6)
    for k, d in enumerate((0.05, 0.1, 0.2)):
        Nk = int(round(d * Fe))
        xk = 5 + np.cos(2 * np.pi * 105 * np.arange(Nk) * Te)
        fk, Xk = spectre(xk, Fe, Nk)
        Ak = np.abs(Xk) / Nk
        stem(axs[k], fk, Ak, color=C1, ms=3.0, lw=0.9); axs[k].set_xlim(-250, 250); axs[k].set_xlabel("f (Hz)")
        axs[k].set_title(fr"$t_{{max}}$ = {d:g} s, N = {Nk}, $\Delta f$ = {Fe / Nk:g} Hz")
        sel = np.where((fk > 0) & (fk < 200) & (Ak > 0.05))[0]
        im = sel[np.argmax(Ak[sel])]
        r["durees"].append({"tmax": d, "N": Nk, "df": Fe / Nk, "periodes": 105 * d,
                            "raies": [{"f": float(fk[i]), "A": float(Ak[i])} for i in sel],
                            "fmax": float(fk[im]), "Amax": float(Ak[im])})
    save(f, out / "fig11.svg")

    tmax = 0.05
    N = int(round(tmax * Fe))
    p = 0
    while 2 ** p <= N:
        p += 1
    r["p"] = {"N": N, "p": p, "2p": 2 ** p, "p_N64": int(np.floor(np.log2(64))) + 1}

    n = np.arange(N)
    x4 = 5 + np.cos(2 * np.pi * 105 * n * Te)
    x5 = np.concatenate([x4, np.zeros(2 ** p - N)])
    f4, X4 = spectre(x4, Fe, N)
    f5, X5 = spectre(x5, Fe, 2 ** p)
    fd, Xd = spectre(x4, Fe, 4096)
    f, axs = fig(3, 1, h=6.6)
    stem(axs[0], f4, np.abs(X4) / N, color=C1, ms=3.0, lw=0.9); axs[0].set_xlim(-250, 250)
    axs[0].set_title(r"$x_4$[n] : N = 50 points")
    stem(axs[1], f5, np.abs(X5) / N, color=C1, ms=3.0, lw=0.9); axs[1].set_xlim(-250, 250)
    axs[1].set_title(r"$x_5$[n] : 64 points (14 zéros ajoutés)")
    axs[2].plot(fd, np.abs(Xd) / N, color=C2, lw=1.1, label="4096 points")
    stem(axs[2], f5, np.abs(X5) / N, color=C1, ms=3.0, lw=0.9, label="64 points")
    axs[2].set_xlim(-250, 250); axs[2].set_xlabel("f (Hz)"); axs[2].legend(loc="upper right")
    axs[2].set_title("64 points et courbe obtenue avec 4096 points")
    save(f, out / "fig12.svg")
    A5 = np.abs(X5) / N
    sel = np.where((f5 > 80) & (f5 < 130))[0]
    im = sel[np.argmax(A5[sel])]
    r["zp"] = {"df64": Fe / 2 ** p, "f_max": float(f5[im]), "A_max": float(A5[im])}

    xa = x4 - 5
    fa_, Xa = spectre(xa, Fe, N)
    fz, Xz = spectre(xa, Fe, 4096)
    i = np.where(fz > 0)[0]
    im = i[np.argmax(np.abs(Xz[i]))]
    r["zp"]["sans_dc_f"] = float(fz[im])
    r["zp"]["sans_dc_A"] = float(abs(Xz[im]) / N)
    f, ax = fig(h=3.0)
    ax.plot(fz, np.abs(Xz) / N, color=C2, lw=1.2, label="4096 points")
    stem(ax, fa_, np.abs(Xa) / N, color=C1, ms=3.6, lw=1.0, label="50 points")
    ax.set_xlim(0, 250); ax.set_xlabel("f (Hz)"); ax.legend(loc="upper right")
    ax.set_title("Cosinus à 105 Hz seul : effet de l'ajout de zéros")
    save(f, out / "fig13.svg")
    RES["tp3"] = r


# ---------------------------------------------------------------------------- TP4
def invfreqz(h, w, nb, na):
    """Methode de l'erreur d'equation (invfreqz de MATLAB sans iteration, poids unitaires)."""
    e = np.exp(-1j * np.outer(w, np.arange(max(nb, na) + 1)))
    A = np.hstack([e[:, : nb + 1], -h[:, None] * e[:, 1: na + 1]])
    Ar = np.vstack([A.real, A.imag])
    br = np.concatenate([h.real, h.imag])
    sol = np.linalg.lstsq(Ar, br, rcond=None)[0]
    return sol[: nb + 1], np.concatenate([[1.0], sol[nb + 1:]])


def tp4():
    r: dict = {}
    out = FIG / "tp4"
    Te = 0.01
    Fs = 1 / Te
    # Exemple 1 -------------------------------------------------------------
    b1, a1 = np.array([0, 1, -0.3]), np.array([1, -1.3, 0.7])
    z1, p1 = np.roots([1, -0.3]), np.roots(a1)
    r["H1"] = {"zeros": [float(v) for v in z1.real],
               "poles": [[float(v.real), float(v.imag)] for v in p1], "mod": float(abs(p1[0])),
               "theta": float(abs(np.angle(p1[0])))}
    r["H1"]["f_osc"] = r["H1"]["theta"] * Fs / (2 * np.pi)
    f, ax = fig(h=4.0, w=4.4)
    zplane(ax, z1, p1, title=r"$H_1$(z) : zéros et pôles")
    save(f, out / "fig01.svg")

    h1 = impz(b1, a1, 50)
    r["H1"]["h"] = h1[:8].tolist()
    f, ax = fig(h=2.8)
    stem(ax, np.arange(50) * Te, h1, color=C1, ms=3.2, lw=0.9)
    ax.set_xlabel("t (s)"); ax.set_ylabel(r"$h_1$[n]"); ax.set_title(r"Réponse impulsionnelle de $H_1$")
    save(f, out / "fig02.svg")

    G1, fr = freqz(b1, a1, 512, Fs)
    im = int(np.argmax(np.abs(G1)))
    r["H1"].update({"Gmax": float(abs(G1[im])), "fmax": float(fr[im]), "H1_1": float(np.sum(b1) / np.sum(a1)),
                    "H1_m1": float(abs(np.polyval([1, -0.3], -1) / np.polyval(a1, -1))),
                    "phase_fin": float(np.angle(G1[-1]))})
    f, axs = fig(2, 1, h=4.6)
    axs[0].plot(fr, np.abs(G1), color=C1); axs[0].set_xlabel("f (Hz)"); axs[0].set_ylabel("Module")
    axs[0].set_title("Réponse en amplitude")
    axs[1].plot(fr, np.angle(G1), color=C1); axs[1].set_xlabel("f (Hz)"); axs[1].set_ylabel("Phase (rad)")
    axs[1].set_title("Réponse en phase")
    save(f, out / "fig03.svg")
    Gw, w = freqz(b1, a1, 256)
    nb_, na_ = invfreqz(Gw, w, 2, 2)
    r["H1"]["invfreqz"] = {"b": nb_.tolist(), "a": na_.tolist()}

    # Exemple 2 -------------------------------------------------------------
    b2, a2 = np.array([0, 1, 0, -0.3]), np.array([1, -1.3, 0.7, 1.5])
    z2, p2 = np.roots([1, 0, -0.3]), np.roots(a2)
    p2 = p2[np.argsort(-np.abs(p2))]
    r["H2"] = {"zeros": sorted(float(v) for v in z2.real),
               "poles": [[float(v.real), float(v.imag)] for v in p2], "mod": [float(abs(v)) for v in p2]}
    f, ax = fig(h=4.0, w=4.4)
    zplane(ax, z2, p2, lim=1.65, title=r"$H_2$(z) : zéros et pôles")
    save(f, out / "fig04.svg")
    h2 = impz(b2, a2, 30)
    r["H2"]["h"] = h2[:8].tolist()
    r["H2"]["h29"] = float(h2[29])
    f, ax = fig(h=2.8)
    stem(ax, np.arange(30) * Te, h2, color=C1, ms=3.2, lw=0.9)
    ax.set_xlabel("t (s)"); ax.set_ylabel(r"$h_2$[n]"); ax.set_title(r"Réponse impulsionnelle de $H_2$")
    save(f, out / "fig05.svg")
    G2, fr = freqz(b2, a2, 512, Fs)
    f, axs = fig(2, 1, h=4.6)
    axs[0].plot(fr, np.abs(G2), color=C1); axs[0].set_xlabel("f (Hz)"); axs[0].set_ylabel("Module")
    axs[0].set_title(r"$H_2(e^{j\omega})$ : module")
    axs[1].plot(fr, np.angle(G2), color=C1); axs[1].set_xlabel("f (Hz)"); axs[1].set_ylabel("Phase (rad)")
    axs[1].set_title(r"$H_2(e^{j\omega})$ : phase")
    save(f, out / "fig06.svg")

    # Partie II -------------------------------------------------------------
    b = np.array([0.079, 2 * 0.079, 0.079])
    a = np.array([1, -1.2, 0.516])
    N = 32
    h = impz(b, a, N)
    r["RII"] = {"h": h[:8].tolist(), "hmax": float(h.max()), "nmax": int(np.argmax(h)),
                "somme_h": float(np.sum(impz(b, a, 400)))}
    f, ax = fig(h=2.8)
    stem(ax, np.arange(N), h, color=C1, ms=3.4, lw=1.0)
    ax.set_xlabel("n"); ax.set_ylabel("h[n]"); ax.set_title("Réponse impulsionnelle du filtre RII")
    save(f, out / "fig07.svg")

    L = 256
    H, w = freqz(b, a, L)
    mod = np.abs(H)
    H0 = np.sum(b) / np.sum(a)
    k = int(np.where(mod <= H0 / np.sqrt(2))[0][0])
    im = int(np.argmax(mod))
    r["RII"].update({"H0": float(H0), "wc": float(w[k]), "wc_sur_pi": float(w[k] / np.pi),
                     "Gmax_dB": float(20 * np.log10(mod[im])), "wmax": float(w[im]),
                     "G_wc_dB": float(20 * np.log10(mod[k])),
                     "G_pi2_dB": float(20 * np.log10(mod[128])), "G_3pi4_dB": float(20 * np.log10(mod[192])),
                     "G_last_dB": float(20 * np.log10(mod[L - 2]))})
    # coupure exacte (interpolation fine), pour l'interpretation
    wf = np.linspace(0, np.pi, 200001)
    Hf = np.polyval(b[::-1], np.exp(-1j * wf)) / np.polyval(a[::-1], np.exp(-1j * wf))
    kc = int(np.where(np.abs(Hf) <= H0 / np.sqrt(2))[0][0])
    r["RII"]["wc_fin"] = float(wf[kc])
    f, ax = fig(h=2.9)
    ax.plot(w[: L - 1], 20 * np.log10(mod[: L - 1]), color=C1)
    ax.axhline(-3, color=INK2, lw=0.8, ls=(0, (3, 3)))
    ax.set_xlabel(r"$\omega$ (rad/échantillon)"); ax.set_ylabel("Gain (dB)")
    ax.set_title("Réponse en amplitude (échelle logarithmique)")
    save(f, out / "fig08.svg")
    f, ax = fig(h=2.9)
    ax.plot(w[: L - 1], np.angle(H[: L - 1]), color=C1)
    ax.set_xlabel(r"$\omega$ (rad/échantillon)"); ax.set_ylabel("Phase (rad)")
    ax.set_title("Réponse en phase")
    save(f, out / "fig09.svg")

    zr, pr = np.roots(b), np.roots(a)
    r["RII"].update({"zeros": [[float(v.real), float(v.imag)] for v in zr],
                     "poles": [[float(v.real), float(v.imag)] for v in pr], "mod": float(abs(pr[0])),
                     "theta": float(abs(np.angle(pr[0]))),
                     "mod_enonce": float(abs(np.roots([0.516, -1.2, 1])[0]))})
    f, ax = fig(h=4.0, w=4.4)
    zplane(ax, zr, pr, title="Filtre RII : zéros et pôles")
    save(f, out / "fig10.svg")

    # Complement : denominateur ecrit comme dans l'enonce (instable)
    a_lit = np.array([0.516, -1.2, 1.0])
    h_lit = impz(b, a_lit, N)
    r["RII"]["h_lit_31"] = float(h_lit[-1])
    f, ax = fig(h=2.8)
    stem(ax, np.arange(N), h_lit, color=C2, ms=3.4, lw=1.0)
    ax.set_xlabel("n"); ax.set_ylabel("h[n]")
    ax.set_title(r"Dénominateur pris à la lettre : $0{,}516z^2 - 1{,}2z + 1$ (instable)")
    save(f, out / "fig11.svg")
    # Code du fascicule : freqz(Num,Den,1/Te) => 100 points en rad/echantillon
    r["fascicule_freqz_points"] = int(1 / Te)
    RES["tp4"] = r


if __name__ == "__main__":
    tp1()
    tp2()
    tp3()
    tp4()
    dump("ts", RES)
    print("TS : figures et tools/data/ts.json ecrits")
