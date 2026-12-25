"""Per-feature permutation tests: did the tag change the audio at all?

Six untagged takes and six tagged takes of the same line. For each acoustic
feature we ask how often a random split of the twelve takes is at least as
separated as the real split. Length answers 'did it add a sound'; pitch and
pitch spread answer 'did it change the delivery'; the log-mel vector answers
'is the timbre different'.
"""
import json, sys
from collections import defaultdict

import numpy as np
from acoustics import read, frame_stats

NPERM = 4000


def logmel(path, nbands=24):
    x, sr = read(path)
    n_fft, hop = 1024, 512
    if len(x) < n_fft * 2:
        return None
    frames = np.lib.stride_tricks.sliding_window_view(x, n_fft)[::hop]
    spec = np.abs(np.fft.rfft(frames * np.hanning(n_fft), axis=1)) ** 2
    freqs = np.fft.rfftfreq(n_fft, 1 / sr)
    mel = lambda f: 2595 * np.log10(1 + f / 700.0)
    edges = np.linspace(mel(60), mel(sr / 2), nbands + 1)
    hz = 700 * (10 ** (edges / 2595.0) - 1)
    out = []
    for lo, hi in zip(hz[:-1], hz[1:]):
        sel = (freqs >= lo) & (freqs < hi)
        out.append(np.log(spec[:, sel].mean(axis=1) + 1e-10))
    return np.mean(np.stack(out, axis=1), axis=0)


def features(path):
    st = frame_stats(path)
    lm = logmel(path)
    if not st or lm is None:
        return None
    return {"dur": st["duration_s"], "f0": st["f0_median_hz"] or 0.0,
            "f0iqr": st["f0_iqr_hz"] or 0.0, "lm": lm}


def ptest(a, b, rng, nperm=NPERM):
    a, b = np.asarray(a, float), np.asarray(b, float)
    obs = abs(a.mean() - b.mean())
    pooled = np.concatenate([a, b])
    n = len(a)
    ge = 0
    for _ in range(nperm):
        idx = rng.permutation(len(pooled))
        if abs(pooled[idx[:n]].mean() - pooled[idx[n:]].mean()) >= obs:
            ge += 1
    return (ge + 1) / (nperm + 1)


def main():
    line = sys.argv[1] if len(sys.argv) > 1 else "en1"
    rows = [json.loads(l) for l in open("results/tagsweep/repeat_%s.jsonl" % line, encoding="utf-8")]
    seen = {}
    for r in rows:
        if r["status"] == "ok":
            seen.setdefault((r["cond"], r["take"]), r)
    F = defaultdict(list)
    for (c, k), r in seen.items():
        f = features(r["path"])
        if f:
            F[c].append(f)
    base = F["__baseline__"]
    rng = np.random.default_rng(11)
    out = []
    for cond, fs in F.items():
        if cond == "__baseline__" or len(fs) < 3:
            continue
        rec = {"cond": cond, "n": len(fs)}
        for key in ("dur", "f0", "f0iqr"):
            rec[key] = round(float(np.median([f[key] for f in fs])), 2)
            rec["p_" + key] = round(ptest([f[key] for f in base], [f[key] for f in fs], rng), 4)
        b_lm = np.array([f["lm"] for f in base])
        c_lm = np.array([f["lm"] for f in fs])
        obs = float(np.linalg.norm(b_lm.mean(axis=0) - c_lm.mean(axis=0)))
        pooled = np.vstack([b_lm, c_lm])
        ge = 0
        for _ in range(NPERM):
            idx = rng.permutation(len(pooled))
            stat = float(np.linalg.norm(pooled[idx[:len(b_lm)]].mean(axis=0) - pooled[idx[len(b_lm):]].mean(axis=0)))
            if stat >= obs:
                ge += 1
        rec["lm_dist"] = round(obs, 3)
        rec["p_lm"] = round((ge + 1) / (NPERM + 1), 4)
        out.append(rec)
    out.sort(key=lambda r: min(r["p_dur"], r["p_f0"], r["p_f0iqr"], r["p_lm"]))
    json.dump(out, open("results/tagsweep/repeat_test_%s.json" % line, "w", encoding="utf-8"), indent=1)
    print("%-16s %5s %5s %5s %5s %5s %6s %6s %6s" % ("cond", "p_dur", "p_f0", "p_iqr", "p_lm", "n", "dur", "f0", "iqr"))
    for r in out:
        print("%-16s %5.3f %5.3f %5.3f %5.3f %5d %6.2f %6.1f %6.1f" % (
            r["cond"], r["p_dur"], r["p_f0"], r["p_f0iqr"], r["p_lm"], r["n"], r["dur"], r["f0"], r["f0iqr"]))
    print("baseline: dur %.2f f0 %.1f iqr %.1f" % tuple(np.median([f[k] for f in base]) for k in ("dur", "f0", "f0iqr")))


if __name__ == "__main__":
    main()
