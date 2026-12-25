"""Score the human-speech floor with the bench's own scorer.

Reference: the FLEURS sentence the speaker was asked to read.
Hypothesis: what saaras:v4 heard.

The scorer is the one in textnorm.py, unchanged, so the floor and the three
models are on the same footing:

  wer          words after normalisation, a transliterated word still matching
               on its consonant skeleton (the bench's headline metric)
  wer_strict   words after punctuation and tag removal only
  phonetic_cer characters on the consonant skeleton
  cer_plain    characters on the normalised text as written

Intervals resample sentences, not words, because a sentence's words are not
independent of each other: 2,000 resamples, seed 7, the same as build_report.py.

Run after run_fleurs.py: python score_fleurs.py
"""
import json, random, statistics

import textnorm as tn

OUT = "results/fleurs"
ITERS = 2000
SEED = 7


def rows():
    manifest = {json.loads(l)["file"]: json.loads(l)
                for l in open(OUT + "/manifest.jsonl", encoding="utf-8")}
    out = []
    for line in open(OUT + "/stt.jsonl", encoding="utf-8"):
        r = json.loads(line)
        if r.get("status") != "ok" or r["file"] not in manifest:
            continue
        ref, hyp = manifest[r["file"]]["ref"], r["transcript"]
        _, edits, n = tn.semantic_wer(ref, hyp)
        ref_strict, hyp_strict = tn.base_tokens(ref), tn.base_tokens(hyp)
        ref_skel, hyp_skel = tn.skeleton(ref), tn.skeleton(hyp)
        out.append({
            "file": r["file"],
            "ref": ref, "hyp": hyp,
            "audio_seconds": r["audio_seconds"],
            "edits": edits, "ref_words": n,
            "strict_edits": tn.edit_distance(ref_strict, hyp_strict),
            "strict_words": len(ref_strict),
            "cer_edits": tn.edit_distance(ref_skel, hyp_skel),
            "cer_chars": len(ref_skel),
            "plain_edits": tn.edit_distance(tn.normalised_text(ref).split(),
                                            tn.normalised_text(hyp).split()),
            "wer": edits / max(n, 1),
        })
    return out


def ratio(sel, e, n):
    return 100.0 * sum(r[e] for r in sel) / max(sum(r[n] for r in sel), 1)


def boot(sel, e, n, iters=ITERS):
    rnd = random.Random(SEED)
    vals = []
    for _ in range(iters):
        s = [sel[rnd.randrange(len(sel))] for _ in range(len(sel))]
        vals.append(ratio(s, e, n))
    vals.sort()
    return vals[int(0.025 * iters)], vals[int(0.975 * iters)]


def models():
    """The same three numbers for the TTS clips, with the same bootstrap.

    The bench's summary.json carries word and character intervals but no strict
    interval, and this table needs all three side by side, so they are computed
    here from the per-line counts in scores.json.
    """
    by_model = {}
    for r in json.load(open("results/scores.json", encoding="utf-8")):
        by_model.setdefault(r["model"], []).append(r)
    out = {}
    for m, sel in by_model.items():
        w, sl, c = (ratio(sel, "edits", "ref_words"),
                    ratio(sel, "strict_edits", "strict_words"),
                    ratio(sel, "cer_edits", "cer_chars"))
        out[m] = {
            "wer": round(w, 2), "wer_lo": round(boot(sel, "edits", "ref_words")[0], 2),
            "wer_hi": round(boot(sel, "edits", "ref_words")[1], 2),
            "strict": round(sl, 2),
            "strict_lo": round(boot(sel, "strict_edits", "strict_words")[0], 2),
            "strict_hi": round(boot(sel, "strict_edits", "strict_words")[1], 2),
            "cer": round(c, 2),
            "cer_lo": round(boot(sel, "cer_edits", "cer_chars")[0], 2),
            "cer_hi": round(boot(sel, "cer_edits", "cer_chars")[1], 2),
        }
    return out


def main():
    rs = rows()
    wer = ratio(rs, "edits", "ref_words")
    strict = ratio(rs, "strict_edits", "strict_words")
    pcer = ratio(rs, "cer_edits", "cer_chars")
    plain = ratio(rs, "plain_edits", "ref_words")
    wlo, whi = boot(rs, "edits", "ref_words")
    slo, shi = boot(rs, "strict_edits", "strict_words")
    clo, chi = boot(rs, "cer_edits", "cer_chars")
    per_sentence = sorted(r["wer"] for r in rs)
    clean = sum(1 for r in rs if r["edits"] == 0)

    summary = {
        "corpus": "FLEURS hi_in test, human read speech",
        "sentences": len(rs),
        "words": sum(r["ref_words"] for r in rs),
        "audio_minutes": round(sum(r["audio_seconds"] for r in rs) / 60.0, 1),
        "wer": round(wer, 2), "wer_lo": round(wlo, 2), "wer_hi": round(whi, 2),
        "wer_strict": round(strict, 2), "wer_strict_lo": round(slo, 2),
        "wer_strict_hi": round(shi, 2),
        "phonetic_cer": round(pcer, 2), "cer_lo": round(clo, 2), "cer_hi": round(chi, 2),
        "plain_cer_words": round(plain, 2),
        "sentences_without_error": clean,
        "per_sentence_wer_median": round(100.0 * statistics.median(per_sentence), 2),
        "per_sentence_wer_p90": round(100.0 * per_sentence[int(0.9 * len(per_sentence))], 2),
        "iters": ITERS, "seed": SEED,
    }
    json.dump(summary, open(OUT + "/summary.json", "w", encoding="utf-8"), indent=1)
    json.dump(rs, open(OUT + "/scores.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    print("%d sentences, %d words, %.1f minutes of human speech"
          % (len(rs), summary["words"], summary["audio_minutes"]))
    print("wer        %5.2f%%  (%.2f-%.2f)" % (wer, wlo, whi))
    print("wer strict %5.2f%%  (%.2f-%.2f)" % (strict, slo, shi))
    print("phonetic CER %4.2f%% (%.2f-%.2f)" % (pcer, clo, chi))
    print("exact sentences %d/%d, median per-sentence WER %.1f%%"
          % (clean, len(rs), summary["per_sentence_wer_median"]))

    compare = {
        "human": {"sentences": len(rs), "words": summary["words"],
                  "minutes": summary["audio_minutes"],
                  "wer": round(wer, 2), "wer_lo": round(wlo, 2), "wer_hi": round(whi, 2),
                  "strict": round(strict, 2), "strict_lo": round(slo, 2),
                  "strict_hi": round(shi, 2),
                  "cer": round(pcer, 2), "cer_lo": round(clo, 2), "cer_hi": round(chi, 2)},
        "models": models(),
        "iters": ITERS, "seed": SEED,
    }
    json.dump(compare, open(OUT + "/compare.json", "w", encoding="utf-8"), indent=1)

    bench = json.load(open("results/summary.json", encoding="utf-8"))["models"]
    print("\nbeside the bench (same recogniser, same scorer):")
    print("  human speech (FLEURS)   %.2f%%" % wer)
    for m, s in bench.items():
        print("  %-8s TTS round trip    %.2f%%" % (m, s["wer"]))


if __name__ == "__main__":
    main()
