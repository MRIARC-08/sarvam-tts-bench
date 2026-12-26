# Sarvam Hindi TTS: does the voice keep the words?

A round-trip benchmark for Sarvam's Hindi text-to-speech models. Text goes in, the audio comes back out, speech to text transcribes it, and the transcript is compared with the text that went in. Whatever the voice mangled shows up as a specific word on a specific line.

Written as a beta-test report for the Sarvam year-end hackathon, Beta Testers track.

## What was tested

- **150 Hindi lines in eight categories**, each written to be easy for a voice to get wrong: numbers and currency, dates and times, English words inside Hindi, names and places, compounds, casual Hinglish, long sentences, hesitations.
- **Three models on identical text, one voice, identical settings**: bulbul v3, bulbul v4 Flash, and Sarvam's latest TTS model.
- **Every clip round-tripped** through speech to text (`saaras:v4`, hi-IN, transcribe mode) and scored word by word against the line that was sent.
- **450 corpus clips**, plus tag and probe renders: 488 text-to-speech requests and 482 speech-to-text requests, all logged in `results/`.

## Results

Word error rate, 150 lines per model:

| Model | WER | 95% CI |
| --- | --- | --- |
| bulbul v3 | 4.28% | 3.01-5.80% |
| bulbul v4 Flash | 3.76% | 2.65-4.99% |
| Sarvam's latest TTS model | 3.89% | 2.76-5.19% |

**The confidence intervals overlap.** On 150 lines these three are not reliably different from each other on word accuracy. This table is not a ranking.

## Three findings

### 1. A plain word error rate on Hindi is mostly transcription noise

Scored literally, the same clips come out at about 12%. Scored so that a word also counts as correct when its consonants match, they come out at 3.9%. Almost all of that gap is the transcriber's choices, not the voice's mistakes: it writes `account` as `अकाउंट`, `2350` for `दो हज़ार तीन सौ पचास`, `KYC` as `के वाई सी`, and splits compounds differently.

The floor of this measurement is 3.86% (3.20–4.57). It is measured, not assumed: the same recogniser and the same scorer over 280 FLEURS Hindi recordings of real people reading aloud, with no text-to-speech anywhere in the loop (`results/fleurs/`). The three models land at 3.76–4.28%, on top of it. A leaderboard built on plain word error is measuring the transcriber.

### 2. The twelve documented tags are not spoken. They cost no word accuracy, and they do change the delivery

32 tagged renders covering all twelve documented tags, each compared with the same line rendered untagged on the same voice:

- Word error rate with a tag is **identical to the rate without it, line for line** (3.6% either way).
- The API returned **zero warnings** across all 32 renders of the twelve documented tags.
- The twelve documented tags are not read aloud. A spoken tag would have appeared in the transcript and pushed the rate up.

A wider test of 64 tag syntaxes lives in `results/tagsweep/`.

The delivery does move, measured on the audio itself:

| Tag | Length | Median pitch | Pitch spread |
| --- | --- | --- | --- |
| `shout` | +9% | +96 Hz | +16 Hz |
| `sad` | +3% | -10 Hz | -11 Hz |
| `whisper` | +18% | +34 Hz | +30 Hz |
| `confused` | -7% | +37 Hz | +28 Hz |
| `lust` | +25% | -27 Hz | -29 Hz |
| `[SIGH]` | +29% | -2 Hz | +1 Hz |
| `[COUGH]` | +26% | -8 Hz | -41 Hz |

`[COUGH]` and `[CRY]` add about a second of audio where the sound was placed. This is a measurement of the signal, not a listening test: it shows the delivery changed, not that it changed well.

### 3. Four failures are real, and all four are on Sarvam's latest TTS model

Of 150 lines, 40 came back with a difference that survived normalisation. Almost all of those are format, not speech. These four are not:

- **A 24-hour time lost its meaning.** Asked for `फ़्लाइट 22:40 पर उड़ान भरेगी और 01:20 पर पहुँचेगी।`, heard `फ्लाइट 10:40 पर उड़ान भरेगी और 1:20 पर पहुँचेगी।` The line says the flight leaves at 22:40. A listener hears 10:40.
- **One word, wrong meaning.** Asked for `ब्याज दर 0.5 प्रतिशत बढ़ा दी गई है।`, heard `बायस दर 0.5% बढ़ा दी गई है।` ब्याज (interest) came back as बायस, in a sentence about a bank rate.
- **A clock reading lost its "o'clock".** Asked for `मीटिंग 3 नवंबर को सुबह 10:30 बजे शुरू होगी।`, heard `मीटिंग 3 नवंबर को सुबह 10:30 शुरू होगी।` The word बजे was dropped after 10:30.
- **The front of a sentence vanished.** Asked for `App का latest version install कर लीजिए।`, heard `आपका लेटेस्ट वर्ज़न इंस्टॉल कर लीजिए।` The words App का were dropped entirely, and the sentence still reads cleanly, which is what makes this kind of loss easy to miss.

No line came back with a wrong price, a wrong name, or a sentence that means something else. The words mostly survive, and the place they stop surviving is where a number carries meaning.

## What we would fix first

1. **Clock times and numbers.** A wrong time is the one error a listener acts on, and two of the four real failures sit here. 24-hour times are the specific case: `22:40` has to stay 22:40.
2. **Single content words that change meaning.** `ब्याज` heard as `बायस` is a small edit with a large effect, and it is invisible to a metric that averages over 1,517 words.
3. **Words dropped at the start of a sentence.** `App का` disappeared and the sentence still parsed. Nothing in the audio sounds broken, so only a transcript check catches it.
4. **The measurement.** Ship a Hindi-normalised scorer with the model. Plain word error reports 12% here and is wrong about most of it, and the two figures lead to opposite conclusions about whether the voice is ready.

## Cost

The whole project - the benchmark, the repeat run, the first tag experiment, the tag sweep and the FLEURS floor - cost **Rs 133.74**, read off the provider's dashboard on 25 December 2026: 54.4K characters of speech generated (Rs 76.87) and 116.1 minutes of speech recognised (Rs 56.87). The balance fell from 1,100.00 to 966.26, and 966.26 + 133.74 = 1,100.00, so nothing else ran on the account. The screenshots in `docs/` show the benchmark run at Rs 65.21 of that; [REPORT.md](REPORT.md) breaks the total down by run and explains why the ledger in `results/ledger.jsonl` used to price it higher.

## Reproduce it

```bash
git clone https://github.com/MRIARC-08/sarvam-tts-bench && cd sarvam-tts-bench
pip install -r requirements.txt && cp .env.example .env   # add your API key
python run_tts.py && python run_stt.py && python score.py # resumable, safe to restart
```

The tag experiment and the acoustic measurements are `python tags.py && python tag_score.py && python acoustics.py`. `python build_report.py` rebuilds [REPORT.md](REPORT.md) from the results.

## Where the evidence is

Everything below is in this repo, not summarised elsewhere.

| Path | What it holds |
| --- | --- |
| `corpus.json` | the 150 lines, with category and language code |
| `audio/<model>/<line>.wav` | every corpus clip, one per line per model |
| `audio/tags/<tag>__<line>.wav` | the 32 tagged renders |
| `results/tts_manifest.jsonl` | every render request, including the API's own warnings |
| `results/stt.jsonl` | every transcript that came back |
| `results/scores.csv`, `results/scores.json` | per-line scores under all four metrics |
| `results/tags_scores.json` | tagged against untagged, per tag |
| `results/acoustics.json` | length, median pitch, pitch spread and loudness per clip |
| `results/ledger.jsonl` | every request with model, characters or seconds, HTTP status and cost |
| `results/summary.json` | the headline table |
| `docs/proof-billing.png`, `docs/proof-account.png`, `docs/proof-usage.png` | the billing page, the account it belongs to, and the usage total behind the cost figure |
| `textnorm.py`, `score.py` | the normalisation and the four metrics, so the scoring can be checked |
| `REPORT.md` | the long version: every category, every tag, the limits |

## Limits

One voice per model, one language, one transcriber. A different voice may break differently. The score measures whether the words survived, not whether the audio sounds good, and the transcriber's own errors count against the voice. 150 lines is enough to rank categories, not to resolve a one-point difference between models. The third model is in limited access, so its name is withheld here at the provider's request; its id is read from the `SARVAM_LATEST_MODEL` environment variable.
