"""What the normaliser actually does to the number, one step at a time.

The headline word error rate is not a plain word error rate. It is what you get
after six cumulative steps, each of which was added because the transcriber,
not the voice, caused the difference. This script walks the ladder and reports
the word error rate after each step, so a reader can see where the drop comes
from instead of taking "3.9%" on trust.

Every step is applied to the same 450 transcripts in results/scores.json, so the
last two rows reproduce wer_literal and wer in results/summary.json exactly.

Run: python normaliser_steps.py
"""
import json
import unicodedata

import textnorm as tn

MODELS = ["v3", "flash", "latest"]

STEPS = [
    ("0. Raw", "whitespace split, exact match. No normalisation at all: a trailing "
               "danda or a digit against a number word both count as errors."),
    ("1. Script and punctuation", "Tags and punctuation removed, Devanagari digits "
               "(०-९) read as ASCII, Unicode composed (NFC)."),
    ("2. Stated equivalences", "% read as प्रतिशत, बजकर as बजे, प्रतिशतता as प्रतिशत."),
    ("3. Number separators", "12,45,678.50 tidied to 1245678.5, so grouping commas and "
               "trailing zeros are not errors."),
    ("4. Number words", "Runs of Hindi number words read as the number they name, so "
               "दो हज़ार तीन सौ पचास and 2350 are one token."),
    ("5. Split digits", "A number the transcriber split into single digits is joined "
               "back: 4 5 7 8 9 2 and 457892 are the same number."),
    ("6. Consonant skeleton", "A word also counts as correct when its consonant skeleton "
               "matches, so account and अकाउंट are one word. Numbers must still match "
               "exactly."),
]


def tokens_at(s, step):
    s = s or ""
    if step == 0:
        return s.split()
    s = tn.strip_tags(s).translate(tn.DEV_DIGITS)
    if step >= 2:
        for a, b in tn.EQUIV:
            s = s.replace(a, b)
    if step >= 3:
        s = tn.tidy_numbers(s)
    s = unicodedata.normalize("NFC", s)
    t = tn.KEEP.sub(" ", s).split()
    if step >= 4:
        t = tn._parse_number_words(t)
    if step >= 5:
        t = tn.join_digit_runs(t)
    return t


def plain_wer(ref, hyp, step):
    r, h = tokens_at(ref, step), tokens_at(hyp, step)
    if not r:
        return 0.0, 0, 0
    return tn.edit_distance(r, h) / len(r), tn.edit_distance(r, h), len(r)


def main():
    rows = json.load(open("results/scores.json", encoding="utf-8"))
    out = {"steps": [], "models": MODELS}

    prev = {}
    for step, (name, note) in enumerate(STEPS):
        per = {}
        for m in MODELS:
            e = n = 0
            for r in rows:
                if r["model"] != m:
                    continue
                if step == 6:
                    w, edits, k = tn.semantic_wer(r["ref"], r["hyp"])
                else:
                    w, edits, k = plain_wer(r["ref"], r["hyp"], step)
                e += edits
                n += k
            per[m] = round(100.0 * e / max(n, 1), 2)
        delta = {m: round(per[m] - prev[m], 2) if m in prev else None for m in MODELS}
        out["steps"].append({"step": step, "name": name, "note": note,
                             "wer": per, "delta": delta})
        prev = per
        print("%-26s %7.2f%% %7.2f%% %7.2f%%   %s" % (
            name, per["v3"], per["flash"], per["latest"],
            "" if delta["v3"] is None else "(%+.2f / %+.2f / %+.2f)" % (
                delta["v3"], delta["flash"], delta["latest"])))

    summary = json.load(open("results/summary.json", encoding="utf-8"))
    print()
    for m in MODELS:
        lit, sem = out["steps"][5]["wer"][m], out["steps"][6]["wer"][m]
        print("%-7s step5 %.2f vs summary wer_literal %.2f | step6 %.2f vs summary wer %.2f"
              % (m, lit, summary["models"][m]["wer_literal"], sem, summary["models"][m]["wer"]))
        assert abs(lit - summary["models"][m]["wer_literal"]) < 0.02, m
        assert abs(sem - summary["models"][m]["wer"]) < 0.02, m
    assert abs(out["steps"][3]["wer"]["v3"] - summary["models"]["v3"]["wer_strict"]) < 0.02

    json.dump(out, open("results/normaliser_steps.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("\nwrote results/normaliser_steps.json")


if __name__ == "__main__":
    main()
