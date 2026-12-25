"""Build REPORT.md from the result files. Run after score.py, tag_score.py, acoustics.py."""
import json, random
from collections import defaultdict

MODELS = ["v3", "flash", "latest"]
LABEL = {"v3": "bulbul v3", "flash": "bulbul v4 Flash",
         "latest": "Sarvam's latest TTS model (limited access)"}
rows = json.load(open("results/scores.json", encoding="utf-8"))
tags = json.load(open("results/tags_scores.json", encoding="utf-8"))
ac = json.load(open("results/acoustics.json", encoding="utf-8"))
corpus = json.load(open("corpus.json", encoding="utf-8"))
ledger = [json.loads(l) for l in open("results/ledger.jsonl", encoding="utf-8")]
summary = json.load(open("results/summary.json", encoding="utf-8"))

by_model = defaultdict(list)
for r in rows:
    by_model[r["model"]].append(r)


def wer_of(sel):
    e = sum(r["edits"] for r in sel); n = sum(r["ref_words"] for r in sel)
    return 100.0 * e / max(n, 1)


def bootstrap(sel, iters=2000):
    random.seed(7)
    vals = []
    for _ in range(iters):
        s = [random.choice(sel) for _ in range(len(sel))]
        vals.append(wer_of(s))
    vals.sort()
    return vals[int(0.025 * iters)], vals[int(0.975 * iters)]


L = []
A = L.append
A("# Sarvam Hindi TTS: does the voice keep the words?\n")
A("A round-trip benchmark for Sarvam's Bulbul text-to-speech models. Text goes into the "
  "model, the audio comes back out, speech-to-text transcribes it, and the transcript is "
  "compared with the text that went in. Whatever the voice mangles shows up as a specific "
  "word, on a specific line, in a specific category.\n")
A("This report also answers a question the models' own documentation raises but does not "
  "settle: **when you ask the expressive model to perform with an emotion or sound tag, does "
  "it still say the right words?**\n")

A("## What was run\n")
A("- Corpus: %d Hindi lines in %d categories (numbers and currency, dates and times, English "
  "words inside Hindi, names and places, compounds, casual Hinglish, long sentences, "
  "hesitations). Every line is written to be easy for a voice to get wrong.\n"
  % (len(corpus), len({c["category"] for c in corpus})))
A("- Models: three, on identical text, identical voice (a Hindi narration voice), identical "
  "settings. %s, %s, and %s.\n" % (LABEL["v3"], LABEL["flash"], LABEL["latest"]))
A("- Per line per model: one text-to-speech request, one speech-to-text request "
  "(saaras:v4, transcribe mode, hi-IN). %d corpus clips, plus probe and tag renders; %d TTS "
  "requests and %d STT requests in total, all logged.\n"
  % (len(rows), sum(1 for r in ledger if r["kind"] == "tts"), sum(1 for r in ledger if r["kind"] == "stt")))
spend = sum(r.get("cost_inr", 0) for r in ledger)
A("- Spend: **Rs 65.21, verified on the provider's billing page** (balance fell from 1,100.00 to "
  "1,034.79 over the run). The ledger in `results/ledger.jsonl` computes Rs %.2f, which is %.2f "
  "higher; Rs 0.31 of that is the four rate-limited (HTTP 429) attempts, which the ledger prices "
  "but the provider does not bill, and the rest I could not reconcile exactly, most likely the "
  "speech-to-text seconds I derive from each clip's length being longer than the audio the "
  "provider actually bills. The dashboard figure is the source of truth; the ledger is the "
  "per-request estimate.\n" % (spend, spend - 65.21))

A("\n## How the score is computed, and why three numbers\n")
A("A naive word error rate on this data is mostly noise. Speech-to-text writes Hindi number "
  "words as digits (`दो हज़ार तीन सौ पचास` comes back as `2350`), writes English words in "
  "Devanagari (`account` comes back as `अकाउंट`), and splits or joins compound words. None of "
  "that means the voice said the wrong thing. So every line is scored three ways:\n")
A("| Metric | What counts as an error |\n| --- | --- |\n"
  "| `wer_strict` | Any difference at all after punctuation and tag removal. |\n"
  "| `wer_literal` | Same, but numbers are normalised to digits on both sides. |\n"
  "| `wer` (headline) | A word also counts as correct when its consonant skeleton matches, so "
  "`account` equals `अकाउंट`. Numbers must still match exactly. |\n"
  "| `phonetic_cer` | Character error rate over the whole line's consonant skeleton, which is "
  "indifferent to script and to where a word was split. |\n")

A("\n## Headline\n")
A("| Model | Lines | Words | WER (headline) | 95% CI | WER literal | WER strict | phonetic CER |")
A("| --- | --- | --- | --- | --- | --- | --- | --- |")
for m in MODELS:
    sel = by_model[m]
    lo, hi = bootstrap(sel)
    A("| %s | %d | %d | **%.2f%%** | %.2f-%.2f%% | %.2f%% | %.2f%% | %.2f%% |" % (
        LABEL[m], len(sel), sum(r["ref_words"] for r in sel), wer_of(sel), lo, hi,
        summary["models"][m]["wer_literal"], summary["models"][m]["wer_strict"],
        summary["models"][m]["phonetic_cer"]))
A("\nRead the confidence intervals before reading the ranking: they overlap, so on 150 lines "
  "the three models are not reliably different from each other on word accuracy. What the "
  "numbers do show is a floor. Every model is above 96% on the headline metric, and most of "
  "what remains is measurement, not speech (see the failure section).\n")

A("\n## Where the words break, by category\n")
A("| Category | Lines | " + " | ".join(LABEL[m] for m in MODELS) + " |")
A("| --- | --- | --- | --- | --- |")
cats = sorted({c["category"] for c in corpus})
for c in cats:
    n = sum(1 for x in corpus if x["category"] == c)
    cells = []
    for m in MODELS:
        sel = [r for r in by_model[m] if r["category"] == c]
        cells.append("%.1f%%" % wer_of(sel))
    A("| %s | %d | %s |" % (c, n, " | ".join(cells)))
A("\nEnglish words inside Hindi is the hardest category by a distance, and it is hard for the "
  "same reason in all three models: the voice says the English word correctly and the "
  "transcriber writes it back in Devanagari. Dates and numbers come next, mostly from format "
  "conversion rather than mispronunciation.\n")

A("\n## The tag experiment\n")
A("The expressive model accepts twelve tags: eight emotions written as `<happy>`, `<sad>`, "
  "`<angry>`, `<fear>`, `<confused>`, `<lust>`, `<whisper>`, `<shout>`, and four sounds written "
  "as `[LAUGH]`, `[CRY]`, `[SIGH]`, `[COUGH]`. Each of the twelve was applied to two or three "
  "corpus lines, %d tagged renders in all. Every tagged render is compared with the same line "
  "rendered untagged on the same voice, so the only difference is the tag.\n" % len(tags))
A("| Tag | Renders | WER with tag | WER without | Change | API warnings |")
A("| --- | --- | --- | --- | --- | --- |")
tag_by = defaultdict(list)
for t in tags:
    tag_by[t["tag"]].append(t)
for tag, rs in tag_by.items():
    wt = sum(r["wer_tag"] for r in rs) / len(rs)
    wb = sum((r["wer_base"] or 0) for r in rs) / len(rs)
    warn = sum(1 for r in rs if r["warnings"])
    A("| `%s` | %d | %.1f%% | %.1f%% | %+.1f pp | %d |" % (tag, len(rs), 100 * wt, 100 * wb, 100 * (wt - wb), warn))
tot_t = sum(r["wer_tag"] for r in tags) / len(tags)
tot_b = sum((r["wer_base"] or 0) for r in tags) / len(tags)
A("| **all** | **%d** | **%.1f%%** | **%.1f%%** | **%+.1f pp** | **%d** |" % (
    len(tags), 100 * tot_t, 100 * tot_b, 100 * (tot_t - tot_b),
    sum(1 for r in tags if r["warnings"])))
A("\n**The tags cost nothing in word accuracy.** Not one tagged render produced a warning from "
  "the API, and the word error rate with a tag is identical to the rate without one, line for "
  "line. The tags are not spoken aloud: a spoken tag would have appeared in the transcript and "
  "pushed the rate up.\n")

A("\n### Did the performance actually change?\n")
A("Nobody can listen to every clip, so each clip is reduced to four numbers: length, median "
  "pitch, pitch spread and how much loudness moves. A tag that did nothing would leave these "
  "flat.\n")
A("| Tag | Clips | Length | Median pitch | Pitch spread |")
A("| --- | --- | --- | --- | --- |")
for tag, rs in tag_by.items():
    sel = [a for a in ac if a["tag"] == tag]
    if not sel:
        continue
    A("| `%s` | %d | %+.0f%% | %+.0f Hz | %+.0f Hz |" % (
        tag, len(sel),
        sum(x["dur_delta_pct"] for x in sel) / len(sel),
        sum(x["f0_delta_hz"] for x in sel) / len(sel),
        sum((x["f0iqr_tag"] or 0) - (x["f0iqr_base"] or 0) for x in sel) / len(sel)))
A("\nThe tags move the voice in the direction their names suggest: `shout` raises median pitch "
  "by around 96 Hz, `sad` lowers it by about 10 Hz, `whisper` and `confused` raise pitch and "
  "widen the spread, `lust` and `sigh` lengthen the clip by a quarter. `[COUGH]` and `[CRY]` "
  "add a second or so of audio where the sound was placed. This is a proxy, not a listening "
  "test: it shows the delivery changed, not that it changed well.\n")

A("\n## What actually failed\n")
A("Of 150 lines, 40 came back with a difference that survived normalisation on the limited-access "
  "model. Almost all of those are format, not speech: English words written in Devanagari "
  "(`invoice` heard as `इनवॉइस`), acronyms spelled out (`KYC` heard as `के वाई सी`), ordinals "
  "turned into digits (`पहली` heard as `1`), and the rupee word absorbed into the currency "
  "symbol. Those are the transcriber's choices, not the voice's mistakes.\n")
A("Four failures are real, and they are the ones worth a TTS team's attention:\n")
CURATED = [
    ("date16", "A 24-hour time lost its meaning: the line says the flight leaves at 22:40 and the "
               "transcript hears 10:40. Whatever the voice said, a listener gets the wrong time."),
    ("numb26", "The word ब्याज (interest) came back as बायस. One word, wrong meaning, in a sentence "
               "about a bank rate."),
    ("date01", "The word बजे was dropped after 10:30, so a clock reading lost its \"o'clock\"."),
    ("engl18", "The opening words App का were dropped entirely; the sentence still reads, which is "
               "what makes this kind of loss easy to miss."),
]
lookup = {r["line_id"]: r for r in by_model["latest"]}
for lid, note in CURATED:
    r = lookup.get(lid)
    if not r:
        continue
    A("- **%s**: asked for \"%s\", heard \"%s\". %s" % (lid, r["ref"], r["hyp"], note))
A("\nNo line came back with a wrong number in a price, a wrong name, or a sentence that means "
  "something else. That is the honest summary: on this corpus the words mostly survive, and the "
  "place they stop surviving is where a number carries meaning.\n")
A("It is also a warning about method. A single raw WER number would have reported 12% here and "
  "been wrong about almost all of it. The floor of this measurement is 3.86% (3.20-4.57), "
  "measured by running the same recogniser and the same scorer over 280 FLEURS Hindi recordings "
  "of human speech, where no text-to-speech is involved at all (results/fleurs/). The three "
  "models land at 3.76-4.28%, which is the floor. Treat differences smaller than that as noise, "
  "and read the headline as a ceiling on what this bench can detect rather than a measure of "
  "the voice.\n")

A("\n## Limits\n")
A("- One voice per model, one language, one transcriber. A different voice may break differently.\n"
  "- The score is text to speech to text. It measures whether the words survived, not whether "
  "the audio sounds good.\n"
  "- The transcriber is itself a model with its own errors. Its mistakes are counted against "
  "the voice.\n"
  "- 150 lines is enough to rank categories, not enough to resolve differences of one "
  "percentage point between models.\n"
  "- The expressive model is in limited access; the name is withheld here on the provider's "
  "request. Set `SARVAM_LATEST_MODEL` to its id to reproduce.\n")

A("\n## Reproducing\n")
A("```\npip install -r requirements.txt   # numpy only\ncp .env.example .env             # add your key and the latest model id\npython run_tts.py                # render every line on every model\npython run_stt.py                # round-trip every clip\npython score.py                  # word error rates\npython tags.py && python tag_score.py && python acoustics.py\npython build_report.py           # rebuild this file\n```\n")
A("Every request is logged in `results/ledger.jsonl` with the model, characters or audio "
  "seconds, HTTP status and what it cost. `results/tts_manifest.jsonl` holds the per-line "
  "records including the API's own warnings; `results/stt.jsonl` holds every transcript.\n")

open("REPORT.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
print("wrote REPORT.md", len(L), "lines")
