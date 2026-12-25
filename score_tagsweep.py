"""Turn the tag sweep into three verdicts per tag: spoken, applied, or ignored.

Spoken is read off the transcript. Applied versus ignored is read off the
audio, against the spread of untagged renders of the same line, so the model's
own randomness is the yardstick rather than a number we picked.
"""
import json, sys
from collections import defaultdict

import numpy as np
import textnorm as tn
from acoustics import frame_stats

TEMP = sys.argv[1] if len(sys.argv) > 1 else "0.6"


def load(temp):
    rows = [json.loads(l) for l in open("results/tagsweep/records_%s.jsonl" % temp, encoding="utf-8")]
    seen = {}
    for r in rows:
        seen.setdefault((r["line"], r["tag"], r["take"]), r)
    return list(seen.values())


def spoken_hits(tag, transcript):
    if not transcript:
        return []
    hyp = transcript.lower()
    hyptok = [t.strip(".,!?;:\"'()[]") for t in hyp.split()]
    hypskel = [tn.token_skeleton(t) for t in hyptok]
    hits = []
    for word in tag["spoken"]:
        w = word.lower()
        if not w:
            continue
        if w in hyptok:
            hits.append(w)
            continue
        ws = tn.token_skeleton(w)
        for t, s in zip(hyptok, hypskel):
            if not t or not s or not ws:
                continue
            if tn.token_match(w, t) or (len(ws) >= 4 and len(s) >= 4 and tn.edit_distance(ws, s) <= 1):
                hits.append(w)
                break
    return hits


def main():
    rows = load(TEMP)
    from tagset import TAGS
    meta = {t["name"]: t for t in TAGS}

    stats = {}
    for r in rows:
        if r["status"] != "ok":
            continue
        st = frame_stats(r["path"])
        if st:
            stats[(r["line"], r["tag"], r["take"])] = st

    base = defaultdict(list)
    for r in rows:
        if r["tag"] == "__baseline__" and (r["line"], r["tag"], r["take"]) in stats:
            base[r["line"]].append(stats[(r["line"], r["tag"], r["take"])])

    scale = {}
    for line, bs in base.items():
        if len(bs) < 2:
            continue
        d = [abs(a["duration_s"] - b["duration_s"]) for i, a in enumerate(bs) for b in bs[i + 1:]]
        f = [abs((a["f0_median_hz"] or 0) - (b["f0_median_hz"] or 0)) for i, a in enumerate(bs) for b in bs[i + 1:]]
        q = [abs((a["f0_iqr_hz"] or 0) - (b["f0_iqr_hz"] or 0)) for i, a in enumerate(bs) for b in bs[i + 1:]]
        scale[line] = {
            "dur": max(max(d), 0.15), "f0": max(max(f), 3.0), "f0iqr": max(max(q), 3.0),
            "dur_med": float(np.median([b["duration_s"] for b in bs])),
            "f0_med": float(np.median([b["f0_median_hz"] or 0 for b in bs])),
            "f0iqr_med": float(np.median([b["f0_iqr_hz"] or 0 for b in bs])),
        }

    out = []
    for r in rows:
        if r["tag"] == "__baseline__" or r["status"] != "ok":
            continue
        st = stats.get((r["line"], r["tag"], r["take"]))
        sc = scale.get(r["line"])
        if not st or not sc:
            continue
        tag = meta[r["tag"]]
        hits = spoken_hits(tag, r["transcript"])
        dd = st["duration_s"] - sc["dur_med"]
        df = (st["f0_median_hz"] or 0) - sc["f0_med"]
        dq = (st["f0_iqr_hz"] or 0) - sc["f0iqr_med"]
        ratio = max(abs(dd) / sc["dur"], abs(df) / sc["f0"], abs(dq) / sc["f0iqr"])
        out.append({
            "line": r["line"], "tag": r["tag"], "group": tag["group"],
            "warnings": r.get("warnings") or [], "spoken": hits, "transcript": r["transcript"],
            "dur": st["duration_s"], "dur_base": sc["dur_med"], "dur_delta": round(dd, 2),
            "f0": st["f0_median_hz"], "f0_base": sc["f0_med"], "f0_delta": round(df, 1),
            "ratio": round(ratio, 2), "audio_seconds": r["audio_seconds"], "path": r["path"],
        })
    json.dump(out, open("results/tagsweep/scored_%s.json" % TEMP, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    for line in sorted({r["line"] for r in out}):
        print("=" * 110)
        print(line, {k: round(v, 2) for k, v in scale[line].items()})
        print("%-22s %-20s %5s %6s %6s %6s %5s  %s" % ("tag", "group", "dur", "dD", "f0", "f0D", "ratio", "spoken / warning"))
        for r in sorted([x for x in out if x["line"] == line], key=lambda x: -x["ratio"]):
            print("%-22s %-20s %5.2f %+6.2f %6.1f %+6.1f %5.2f  %s%s" % (
                r["tag"], r["group"], r["dur"], r["dur_delta"], r["f0"] or 0, r["f0_delta"], r["ratio"],
                ",".join(r["spoken"]) or "-",
                (" | " + "; ".join(w[:60] for w in r["warnings"])) if r["warnings"] else ""))


if __name__ == "__main__":
    main()
