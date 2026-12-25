"""சொந்த இசை: கணக்கு மூலம் உருவாகுது (யாருடைய பாட்டும் இல்ல -> copyright claim வராது)."""
import numpy as np
SR = 44100
MOOD = {"comedy": (132, [0, 2, 4, 7, 9], 60, "pluck"), "moral": (84, [0, 2, 4, 7, 9], 57, "soft"), "making": (112, [0, 2, 4, 7, 9], 55, "pluck"), "evolve": (96, [0, 2, 3, 7, 9], 55, "soft"), "nature": (78, [0, 2, 4, 7, 11], 60, "soft"), "ghost": (52, [0, 1, 5, 7, 8], 45, "dark")}


def _env(n, a, d):
    t = np.arange(n) / SR; return np.minimum(t / a, 1) * np.exp(-t / d)


def _note(f, dur, kind):
    n = int(dur * SR); t = np.arange(n) / SR
    if kind == "pluck": return _env(n, .003, .22) * (np.sin(2 * np.pi * f * t) + .45 * np.sin(4 * np.pi * f * t) * np.exp(-t / .08) + .2 * np.sin(6 * np.pi * f * t) * np.exp(-t / .04))
    if kind == "soft": return _env(n, .02, .75) * (np.sin(2 * np.pi * f * t) + .25 * np.sin(4 * np.pi * f * t + .3) + .1 * np.sin(2 * np.pi * f * 3.01 * t))
    return _env(n, .5, 1.8) * (np.sin(2 * np.pi * f * t + 1.5 * np.sin(2 * np.pi * .8 * t)) + .5 * np.sin(2 * np.pi * f * 1.006 * t))


def track(secs, kind, seed=0):
    bpm, sc, root, inst = MOOD.get(kind, MOOD["moral"]); R = np.random.RandomState(seed); root = root + int(R.randint(-3, 4)); beat = 60 / bpm; N = int((secs + 3) * SR); L, Rr = np.zeros(N), np.zeros(N); hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    def add(x, at, g, pan):
        i = int(at * SR); e = min(N, i + len(x))
        if i < N: L[i:e] += x[:e - i] * g * (1 - pan); Rr[i:e] += x[:e - i] * g * pan
    prog = [[0, -3, 5, 7], [0, 5, -3, 7], [0, 7, 5, 0]][R.randint(3)] if kind != "ghost" else [0, 1, 0, -2]; motif = [int(R.randint(0, 5)) for _ in range(8)]; rh = [R.rand() < (.8 if kind in ("comedy", "making") else .55) for _ in range(8)]; rh[0] = True; bar = 0; t = 0.0
    while t < secs:
        ch = prog[bar % 4]
        for iv in (0, 7, 12): n = int(beat * 4.4 * SR); tt = np.arange(n) / SR; f = hz(root - 12 + ch + iv); pad = np.sin(2 * np.pi * f * tt) + .3 * np.sin(2 * np.pi * f * 2.003 * tt); pad *= np.minimum(tt / .5, 1) * np.minimum((beat * 4.4 - tt) / .5, 1); add(pad, t, .055 if kind != "ghost" else .10, .35 + .1 * iv / 12 * 3)
        for k in range(8):
            if rh[k] and not (bar % 4 == 3 and k > 5): m = motif[k] if bar % 2 == 0 else motif[(k * 3 + bar) % 8]; add(_note(hz(root + 12 + ch * 0 + sc[m % 5] + (12 if m == 4 and bar % 4 == 2 else 0)), 1.6, inst), t + k * beat / 2, .13 if inst != "dark" else .06, .3 + .4 * ((k * 5) % 8) / 8)
        if kind in ("comedy", "making", "evolve"):
            for k in range(4):
                n = int(.16 * SR); tt = np.arange(n) / SR; add(np.sin(2 * np.pi * (95 * tt - 190 * tt * tt)) * np.exp(-tt / .05), t + k * beat, .20 if k % 2 == 0 else .09, .5); n = int(.05 * SR); add(R.randn(n) * np.exp(-np.arange(n) / SR / .012), t + (k + .5) * beat, .03, .62)
        bar += 1; t = bar * 4 * beat
    x = np.stack([L, Rr], 1); d = int(.21 * SR); y = x.copy(); y[d:] += .28 * x[:-d, ::-1]; y[2 * d:] += .12 * x[:-2 * d]; n = int(secs * SR); y = y[:n]; f = int(1.5 * SR); y[-f:] *= np.linspace(1, 0, f)[:, None]; return y / (np.abs(y).max() + 1e-9) * .8
