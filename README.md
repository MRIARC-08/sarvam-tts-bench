# Sarvam Hindi TTS benchmark: does the voice keep the words?

Text goes into a Sarvam Bulbul text-to-speech model, the audio comes back out, speech-to-text
transcribes it, and the transcript is compared with the text that went in. Whatever the voice
mangled shows up as a specific word, on a specific line, in a specific category.

The question this repo was built to answer: **when you ask the expressive model to perform with
an emotion or sound tag, does it still say the right words?**

## Headline

150 Hindi lines, three models, same voice and settings, one round trip per line.

| Model | WER (headline) | 95% CI | WER literal | phonetic CER |
| --- | --- | --- | --- | --- |
| bulbul v3 | 4.28% | 3.01-5.80% | 10.48% | 3.30% |
| bulbul v4 Flash | 3.76% | 2.65-4.99% | 9.69% | 3.29% |
| Sarvam's latest TTS model (limited access) | 3.89% | 2.76-5.19% | 9.89% | 3.31% |

The intervals overlap: on 150 lines these three are not reliably different from each other. The
interesting numbers are the per-category ones and the tag experiment, both in [REPORT.md](REPORT.md).

**Tags cost nothing in word accuracy.** 32 tagged renders, zero API warnings, and a word error
rate identical to the untagged render of the same line. The tags do move the delivery: `shout`
raises median pitch by about 96 Hz, `sad` lowers it, `[COUGH]` adds about a second of audio.

## Why three error rates

A plain word error rate on Hindi TTS is mostly noise. Speech-to-text writes `दो हज़ार तीन सौ
पचास` as `2350`, writes `account` as `अकाउंट`, and splits compounds differently. So each line is
scored three ways:

| Metric | Counts as an error |
| --- | --- |
| `wer_strict` | any difference after punctuation and tag removal |
| `wer_literal` | same, with numbers normalised to digits on both sides |
| `wer` (headline) | a word also matches when its consonant skeleton matches, so `account` = `अकाउंट`; numbers must match exactly |
| `phonetic_cer` | character error rate over the whole line's consonant skeleton |

The gap between `wer_strict` (12.2%) and `wer` (3.9%) is almost entirely transliteration and
number formatting, not mispronunciation. See the failure section of REPORT.md for the four
failures that are real.

## Layout

```
corpus.json                150 lines, each with an id, category and language code
sarvam_client.py           HTTP client: retries (max 2), budget caps, per-request ledger
run_tts.py                 render every line on every model  -> audio/<model>/<line>.wav
run_stt.py                 round-trip every clip             -> results/stt.jsonl
textnorm.py                normalisation and the three metrics
score.py                   per-line and per-category scores   -> results/scores.{json,csv}
tags.py                    the 12 tags x 2-3 lines experiment -> audio/tags/
tag_score.py               tagged vs untagged WER            -> results/tags_scores.json
acoustics.py               duration, pitch and loudness proxy -> results/acoustics.json
build_report.py            rebuilds REPORT.md from the results
probe_audio.py             render one sentence on two models, for a listening check
results/                   every raw record: manifest, transcripts, ledger, scores
audio/                     every clip, named <model>/<line id>.wav and tags/<tag>__<line id>.wav
```

## Run it

```bash
pip install -r requirements.txt
cp .env.example .env        # add your API key and the model id for the limited-access model
python run_tts.py           # resumable: existing clips are skipped
python run_stt.py
python score.py
python tags.py && python tag_score.py && python acoustics.py
python build_report.py
```

`run_tts.py` and `run_stt.py` are resumable, so a long run can be stopped and restarted. Every
request is written to `results/ledger.jsonl` with the model, characters or audio seconds, HTTP
status, request id and the cost, and the client refuses to go past a hard request cap.

## Cost

The whole run, including probes and the tag experiment, cost **Rs 65.21**, verified on the
provider's billing page: the balance fell from 1,100.00 to 1,034.79. The ledger computes Rs 72.69
instead, because it prices the four rate-limited attempts the provider did not bill and because
the speech-to-text seconds derived from each clip's length run slightly above what was billed.
The dashboard is the source of truth; the ledger is the per-request estimate.

## The limited-access model

Sarvam's latest TTS model is in limited access and the provider asks that its name and preview
documentation not be published. It is referred to here as "Sarvam's latest TTS model", and its
id is read from the `SARVAM_LATEST_MODEL` environment variable so this repo never carries it.
Set that variable to the id from your access email to reproduce its column.
