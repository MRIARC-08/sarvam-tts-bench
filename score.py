"""Score the round trip: what was asked for, against what speech-to-text heard."""
import csv, json
from collections import defaultdict

import textnorm as tn

MODELS = ["v3", "flash", "latest"]


def load():
    corpus = {c["id"]: c for c in json.load(open("corpus.json", encoding="utf-8"))}
    tts, stt = {}, {}
    for l in open("results/tts_manifest.jsonl", encoding="utf-8"):
        r = json.loads(l)
        if r.get("status") == "ok":
            tts[(r["line_id"], r["model"])] = r
    for l in open("results/stt.jsonl", encoding="utf-8"):
        r = json.loads(l)
        if r.get("status") == "ok":
            stt[(r["line_id"], r["model"])] = r
    return corpus, tts, stt


def main():
    corpus, tts, stt = load()
    rows = []
    for (lid, model), rec in sorted(tts.items()):
        s = stt.get((lid, model))
        if not s:
            continue
        ref, hyp = corpus[lid]["text"], s["transcript"]
        w, edits, n = tn.semantic_wer(ref, hyp)
        # Strict and character counts are kept as counts as well as rates, so the
        # corpus figure can be summed over lines instead of averaging per-line
        # rates that have different denominators (which made the old strict
        # figure a weighted mean rather than a corpus ratio).
        ref_strict, hyp_strict = tn.base_tokens(ref), tn.base_tokens(hyp)
        strict_edits = tn.edit_distance(ref_strict, hyp_strict)
        ref_skel, hyp_skel = tn.skeleton(ref), tn.skeleton(hyp)
        cer_edits = tn.edit_distance(ref_skel, hyp_skel)
        rows.append({
            "line_id": lid, "model": model, "category": corpus[lid]["category"],
            "wer_strict": round(strict_edits / max(len(ref_strict), 1), 4),
            "strict_edits": strict_edits, "strict_words": len(ref_strict),
            "wer": round(w, 4), "edits": edits, "ref_words": n,
            "wer_literal": round(tn.word_wer(ref, hyp)[0], 4),
            "phonetic_cer": round(cer_edits / max(len(ref_skel), 1), 4),
            "cer_edits": cer_edits, "cer_chars": len(ref_skel),
            "ref": ref, "hyp": hyp,
            "audio_seconds": s.get("audio_seconds"), "warnings": rec.get("warnings"),
        })
    json.dump(rows, open("results/scores.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with open("results/scores.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["line_id", "model", "category", "wer", "wer_strict", "phonetic_cer",
                     "strict_edits", "strict_words", "cer_edits", "cer_chars", "ref", "hyp"])
        for r in rows:
            wr.writerow([r["line_id"], r["model"], r["category"], r["wer"], r["wer_strict"],
                         r["phonetic_cer"], r["strict_edits"], r["strict_words"],
                         r["cer_edits"], r["cer_chars"], r["ref"], r["hyp"]])

    def agg(sel):
        e = sum(r["edits"] for r in sel); n = sum(r["ref_words"] for r in sel)
        st = sum(r["strict_edits"] for r in sel) / max(sum(r["strict_words"] for r in sel), 1)
        ph = sum(r["cer_edits"] for r in sel) / max(sum(r["cer_chars"] for r in sel), 1)
        return (100.0 * e / max(n, 1), 100.0 * st, 100.0 * ph, len(sel), n)

    print("model     lines  words  WER(sem)  WER(lit)  WER(strict)  phCER")
    summary = {}
    for m in MODELS:
        sel = [r for r in rows if r["model"] == m]
        if not sel:
            continue
        w, st, ph, k, n = agg(sel)
        summary[m] = {"lines": k, "words": n, "wer": round(w, 2), "wer_strict": round(st, 2),
                      "cer": round(ph, 2),
                      "phonetic_cer_macro": round(
                          sum(r["phonetic_cer"] for r in sel) / max(len(sel), 1) * 100.0, 2)}
        lit = sum(r["wer_literal"] * r["ref_words"] for r in sel) / max(n, 1)
        summary[m]["wer_literal"] = round(100.0 * lit, 2)
        print("%-9s %5d %6d %8.2f%% %8.2f%% %10.2f%% %6.2f%%" % (m, k, n, w, 100 * lit, st, ph))
    print()
    cats = sorted({r["category"] for r in rows})
    print("WER by category (normalised)")
    print("%-24s %7s %7s %7s" % ("category", "v3", "flash", "latest"))
    cat_table = {}
    for c in cats:
        cells = []
        for m in MODELS:
            sel = [r for r in rows if r["category"] == c and r["model"] == m]
            cells.append(round(agg(sel)[0], 1) if sel else None)
        cat_table[c] = cells
        print("%-24s %6s%% %6s%% %6s%%" % (c, cells[0], cells[1], cells[2]))
    json.dump({"models": summary, "categories": cat_table},
              open("results/summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print()
    print("worst lines by normalised WER (latest model first)")
    worst = sorted([r for r in rows if r["model"] == "latest"], key=lambda r: -r["wer"])[:8]
    for r in worst:
        print("%-7s %5.0f%%  %s" % (r["line_id"], 100 * r["wer"], r["ref"][:56]))
        print("            heard: %s" % r["hyp"][:90])
    return rows


if __name__ == "__main__":
    main()
