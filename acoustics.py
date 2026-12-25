"""A simple acoustic proxy for whether the emotion actually changed the delivery.

Nobody can listen to 300 clips, so each clip is reduced to four numbers: length,
median pitch, pitch spread, and how much loudness moves around. A tag that does
nothing shows no movement; a tag that works moves at least one of them.
"""
import json, wave
import numpy as np

FRAME = 1024
HOP = 512
F0_MIN, F0_MAX = 60, 400


def read(path):
    with wave.open(path, "rb") as w:
        sr = w.getframerate()
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
        if w.getnchannels() > 1:
            data = data.reshape(-1, w.getnchannels()).mean(axis=1)
    return data / 32768.0, sr


def frame_stats(path):
    x, sr = read(path)
    if len(x) < FRAME * 2:
        return None
    n = 1 + (len(x) - FRAME) // HOP
    idx = np.arange(FRAME)[None, :] + HOP * np.arange(n)[:, None]
    frames = x[idx]
    rms = np.sqrt((frames ** 2).mean(axis=1) + 1e-12)
    loud = rms > max(rms.max() * 0.12, 1e-4)
    f0s = []
    for f in frames[loud]:
        f = f - f.mean()
        if np.sqrt((f ** 2).mean()) < 1e-4:
            continue
        ac = np.correlate(f, f, mode="full")[len(f) - 1:]
        lo, hi = int(sr / F0_MAX), min(int(sr / F0_MIN), len(ac) - 1)
        if hi <= lo + 2:
            continue
        seg = ac[lo:hi]
        lag = int(np.argmax(seg)) + lo
        if ac[lag] / (ac[0] + 1e-12) > 0.35:
            f0s.append(sr / lag)
    f0s = np.array(f0s) if f0s else np.array([np.nan])
    return {
        "duration_s": round(len(x) / sr, 3),
        "f0_median_hz": round(float(np.nanmedian(f0s)), 1),
        "f0_iqr_hz": round(float(np.nanpercentile(f0s, 75) - np.nanpercentile(f0s, 25)), 1) if len(f0s) > 3 else None,
        "loudness_cv": round(float(rms[loud].std() / (rms[loud].mean() + 1e-9)), 3),
        "voiced_frames": int(len(f0s)),
    }


def main():
    tags = [json.loads(l) for l in open("results/tags.jsonl", encoding="utf-8")]
    base = {}
    for l in open("results/tts_manifest.jsonl", encoding="utf-8"):
        r = json.loads(l)
        if r.get("status") == "ok" and r["model"] == "latest":
            base[r["line_id"]] = r["path"]
    rows = []
    for t in tags:
        b = base.get(t["line_id"])
        if not b:
            continue
        bt, tt = frame_stats(b), frame_stats(t["path"])
        if not bt or not tt:
            continue
        rows.append({
            "tag": t["tag"], "line_id": t["line_id"],
            "dur_base": bt["duration_s"], "dur_tag": tt["duration_s"],
            "dur_delta_pct": round(100 * (tt["duration_s"] - bt["duration_s"]) / bt["duration_s"], 1),
            "f0_base": bt["f0_median_hz"], "f0_tag": tt["f0_median_hz"],
            "f0_delta_hz": round(tt["f0_median_hz"] - bt["f0_median_hz"], 1),
            "f0iqr_base": bt["f0_iqr_hz"], "f0iqr_tag": tt["f0_iqr_hz"],
            "loud_base": bt["loudness_cv"], "loud_tag": tt["loudness_cv"],
        })
    json.dump(rows, open("results/acoustics.json", "w", encoding="utf-8"), indent=1)
    by = {}
    for r in rows:
        by.setdefault(r["tag"], []).append(r)
    print("%-9s %6s %10s %10s %10s" % ("tag", "n", "dur%", "f0Hz", "f0iqrHz"))
    for tag, rs in by.items():
        print("%-9s %6d %10.1f %10.1f %10.1f" % (
            tag, len(rs),
            np.mean([x["dur_delta_pct"] for x in rs]),
            np.mean([x["f0_delta_hz"] for x in rs]),
            np.mean([(x["f0iqr_tag"] or 0) - (x["f0iqr_base"] or 0) for x in rs])))


if __name__ == "__main__":
    main()
