"""Paired comparison between the three models, and a character error rate.

Two models were run on the same 150 lines, so the right test is a paired one:
resample the lines once and score both models on the same resample, then look at
the difference. The per-model intervals in summary.json are resampled
independently, which is much noisier and can only tell you whether two intervals
overlap, not whether the models differ.

  diff        WER(A) - WER(B) in percentage points, positive means B is better
  lo, hi      95% interval on that difference, from 2,000 paired resamples
  p           two-sided paired permutation p-value (approximate randomisation):
              on each resample the two models' line scores are swapped at random,
              which is what the world would look like if the two were the same
              model. p is the share of those shuffles at least as extreme as the
              real difference.

The browser recomputes both from results/scores.json at page load (site/boot.js
ports CPython's Mersenne Twister with the same seeds), so the page and this file
agree number for number. Run: python compare.py
"""
import json, random

MODELS = ["v3", "flash", "latest"]
ITER = 2000
SEED_BOOT = 7
SEED_PERM = 11


def load():
    rows = json.load(open("results/scores.json", encoding="utf-8"))
    lines = sorted({r["line_id"] for r in rows})
    cell = {}
    for r in rows:
        cell[(r["line_id"], r["model"])] = (r["edits"], r["ref_words"])
    return lines, cell


def wer(sel, cell, model):
    e = n = 0
    for lid in sel:
        edits, words = cell[(lid, model)]
        e += edits
        n += words
    return 100.0 * e / max(n, 1)


def paired(a, b, lines, cell, iters=ITER):
    obs = wer(lines, cell, a) - wer(lines, cell, b)

    rnd = random.Random(SEED_BOOT)
    diffs = []
    for _ in range(iters):
        sel = [lines[rnd.randrange(len(lines))] for _ in range(len(lines))]
        diffs.append(wer(sel, cell, a) - wer(sel, cell, b))
    diffs.sort()
    lo, hi = diffs[int(0.025 * iters)], diffs[int(0.975 * iters)]

    rnd = random.Random(SEED_PERM)
    count = 0
    for _ in range(iters):
        ea = na = eb = nb = 0
        for lid in lines:
            xa, xna = cell[(lid, a)]
            xb, xnb = cell[(lid, b)]
            if rnd.getrandbits(1):
                xa, xb = xb, xa
                xna, xnb = xnb, xna
            ea += xa; na += xna; eb += xb; nb += xnb
        d = 100.0 * ea / max(na, 1) - 100.0 * eb / max(nb, 1)
        if abs(d) >= abs(obs):
            count += 1
    p = (count + 1) / (iters + 1)
    return {"a": a, "b": b, "diff": round(obs, 2), "lo": round(lo, 2), "hi": round(hi, 2),
            "p": round(p, 3), "iters": iters}


def cer(lines, cell, rows, phonetic=True):
    """Character error rate: total character edits / total reference characters.

    phonetic=True scores the consonant skeleton (script-independent, vowel
    spelling ignored); phonetic=False scores the normalised Devanagari/Latin
    text as written, so a transliterated word counts as many character errors.
    """
    import textnorm as tn
    out = {}
    for m in MODELS:
        edits = chars = 0
        macro = 0.0
        k = 0
        for r in rows:
            if r["model"] != m:
                continue
            if phonetic:
                a, b = tn.skeleton(r["ref"]), tn.skeleton(r["hyp"])
            else:
                a, b = tn.normalised_text(r["ref"]), tn.normalised_text(r["hyp"])
            if not a:
                continue
            edits += tn.edit_distance(a, b)
            chars += len(a)
            macro += tn.edit_distance(a, b) / len(a)
            k += 1
        out[m] = {"cer": round(100.0 * edits / max(chars, 1), 2),
                  "chars": chars, "macro": round(100.0 * macro / max(k, 1), 2)}
    return out


def main():
    lines, cell = load()
    rows = json.load(open("results/scores.json", encoding="utf-8"))
    pairs = [("v3", "flash"), ("v3", "latest"), ("flash", "latest")]
    res = [paired(a, b, lines, cell) for a, b in pairs]
    out = {"lines": len(lines), "iters": ITER,
           "wer": {m: round(wer(lines, cell, m), 2) for m in MODELS},
           "pairs": res,
           "cer_phonetic": cer(lines, cell, rows, True),
           "cer_plain": cer(lines, cell, rows, False)}
    json.dump(out, open("results/paired.json", "w", encoding="utf-8"), indent=1)

    print("%-6s %-6s %8s  %-18s %6s" % ("A", "B", "A-B", "95% CI", "p"))
    for r in res:
        print("%-6s %-6s %+7.2f  [%+6.2f, %+6.2f]   %5.3f%s"
              % (r["a"], r["b"], r["diff"], r["lo"], r["hi"], r["p"],
                 "" if not (r["lo"] <= 0 <= r["hi"]) else "  (spans zero)"))
    print()
    for m in MODELS:
        ph, pl = out["cer_phonetic"][m], out["cer_plain"][m]
        print("%-7s CER(skeleton) %5.2f%% on %d chars (macro %.2f)   CER(plain) %6.2f%%"
              % (m, ph["cer"], ph["chars"], ph["macro"], pl["cer"]))


if __name__ == "__main__":
    main()
