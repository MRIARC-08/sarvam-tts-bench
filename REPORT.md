# Sarvam Hindi TTS: does the voice keep the words?

A round-trip benchmark for Sarvam's Bulbul text-to-speech models. Text goes into the model, the audio comes back out, speech-to-text transcribes it, and the transcript is compared with the text that went in. Whatever the voice mangles shows up as a specific word, on a specific line, in a specific category.

This report also answers a question the models' own documentation raises but does not settle: **when you ask the expressive model to perform with an emotion or sound tag, does it still say the right words?**

## What was run

- Corpus: 150 Hindi lines in 8 categories (numbers and currency, dates and times, English words inside Hindi, names and places, compounds, casual Hinglish, long sentences, hesitations). Every line is written to be easy for a voice to get wrong.

- Models: three, on identical text, identical voice (a Hindi narration voice), identical settings. bulbul v3, bulbul v4 Flash, and Sarvam's latest TTS model (limited access).

- Per line per model: one text-to-speech request, one speech-to-text request (saaras:v4, transcribe mode, hi-IN). 450 corpus clips, plus probe and tag renders; 488 TTS requests and 482 STT requests in total, all logged.

- Spend: **Rs 133.74 in total, read off the provider's dashboard** on 25 December 2026. The balance fell from 1,100.00 to 966.26, and 966.26 + 133.74 = 1,100.00, so nothing else ran on the account. By run, at the dashboard's own rates:

  | run | what it did | rupees |
  | --- | --- | --- |
  | benchmark | 450 clips, 3 models, 450 transcripts | 58.85 |
  | repeat run | 6 lines x 10 takes | 4.83 |
  | first tag experiment | 32 tagged renders | 3.66 |
  | tag sweep | 64 tag syntaxes, 2 lines, repeats | 34.72 |
  | FLEURS floor | 280 human recordings transcribed | 26.66 |
  | | **sum** | **128.72** |

  The remaining Rs 5.02 is requests the provider billed but the ledger lost when a killed process died: about 590 characters and 8.9 minutes of speech to text, which show in the dashboard totals but in no ledger line.

  Why the ledger used to price this higher: every record in `results/ledger.jsonl` was costed from `TTS_PRICE_PER_KCHAR`, and until 25 December 2026 that table priced bulbul:v4-pro at Rs 2.00 per 1,000 characters, the v4 Flash rate. The dashboard bills v4-pro at Rs 1.00. Of Rs 76.87 of text to speech, v3 accounts for 22.41 (7,469 characters at 3.00) and v4 Flash for 14.99 (7,499 at 2.00), leaving 39.4K v4-pro characters at 39.52, which is 1.00 per 1,000 to the paisa. That one row is the 7.48 gap the benchmark run could not previously account for. The public pricing page (docs.sarvam.ai, 25 December 2026) lists Bulbul v4 Flash at Rs 2.00 and Bulbul v3 at Rs 3.00 per 1,000 characters and does not list bulbul:v4-pro at all; the dashboard figure is the one the balance moved by. Records written before the fix keep the old cost in their `cost_inr` field.

![Indus billing page at the end of the benchmark run, showing 1,034.79 credits left](docs/proof-billing.png)

The provider's billing page, taken at the end of the benchmark run on 25 December 2026, before the repeat run, the tag sweep and the floor: `docs/proof-billing.png`.

![Indus profile page signed in as chauhanadarshrtp29@gmail.com, with 1,034 credits left in the sidebar](docs/proof-account.png)

The account that balance belongs to: name Adarsh Chauhan, email chauhanadarshrtp29@gmail.com, with the credit balance in the sidebar (`docs/proof-account.png`). The two screenshots together tie the balance to the account.

![Indus usage page for the run's date range, showing a total org spend of 65.21 rupees](docs/proof-usage.png)

The provider's usage page at the same moment totals Rs 65.21 (`docs/proof-usage.png`): 25.3K characters of text to speech and 35.6 minutes of speech to text, the same figure as the balance drop. The page now reads Rs 133.74 for the same period, which is the project total above.


## How the score is computed, and why three numbers

A naive word error rate on this data is mostly noise. Speech-to-text writes Hindi number words as digits (`दो हज़ार तीन सौ पचास` comes back as `2350`), writes English words in Devanagari (`account` comes back as `अकाउंट`), and splits or joins compound words. None of that means the voice said the wrong thing. So every line is scored three ways:

| Metric | What counts as an error |
| --- | --- |
| `wer_strict` | Any difference at all after punctuation and tag removal. |
| `wer_literal` | Same, but numbers are normalised to digits on both sides. |
| `wer` (headline) | A word also counts as correct when its consonant skeleton matches, so `account` equals `अकाउंट`. Numbers must still match exactly. |
| `cer` | Character error rate over the whole line's consonant skeleton, which is indifferent to script and to where a word was split. Reported as a corpus ratio, character edits over reference characters, like the word rates above it. |

`normaliser_steps.py` walks the ladder from a raw exact match to the headline: 16.8% raw, 13.2% after script and punctuation, 10.5% once numbers are normalised, 4.3% after consonant matching (bulbul v3). `results/normaliser_steps.json` holds every step for all three models, and the site prints it as a table.


## Headline

| Model | Lines | Words | WER (headline) | 95% CI | WER literal | WER strict | CER |
| --- | --- | --- | --- | --- | --- | --- | --- |
| bulbul v3 | 150 | 1517 | **4.28%** | 3.01-5.80% | 10.48% | 13.20% | 3.12% |
| bulbul v4 Flash | 150 | 1517 | **3.76%** | 2.65-4.99% | 9.69% | 12.42% | 3.06% |
| Sarvam's latest TTS model (limited access) | 150 | 1517 | **3.89%** | 2.76-5.19% | 9.89% | 12.61% | 3.06% |

Read the intervals before reading the ranking: they overlap, and the paired test agrees, so on 150 lines the three models are not reliably different from each other on word accuracy. What the numbers do show is a floor. Every model is above 96% on the headline metric, and most of what remains is measurement, not speech (see the failure section).

The three models ran on the same 150 lines, so the sharper comparison is paired: resample the lines once and score both models on that same draw, which cancels the noise each line contributes to both. No pair separates. bulbul v3 minus v4 Flash is +0.53 points, 95% interval -0.12 to +1.25, p = 0.19. v3 minus the latest model is +0.40, -0.39 to +1.24, p = 0.44. v4 Flash minus the latest model is -0.13, -0.80 to +0.53, p = 0.84. Positive means the second model did better. `compare.py` writes `results/paired.json`, and the site computes the same numbers in the browser from `scores.json`.

CER sits close to the word rate (3.1% against 3.9%). That is what you would see if the errors were whole words rather than near-miss spellings: when this voice loses something it tends to lose all of it.


## Where the words break, by category

| Category | Lines | bulbul v3 | bulbul v4 Flash | Sarvam's latest TTS model (limited access) |
| --- | --- | --- | --- | --- |
| compounds | 13 | 0.0% | 0.0% | 0.0% |
| dates_times | 22 | 8.4% | 7.6% | 8.9% |
| english_in_hindi | 26 | 14.5% | 12.8% | 12.8% |
| hesitation_punctuation | 12 | 2.1% | 2.1% | 2.1% |
| hinglish_casual | 18 | 1.6% | 0.5% | 0.0% |
| long_sentences | 11 | 0.0% | 0.4% | 0.4% |
| names_places | 20 | 0.6% | 0.0% | 0.0% |
| numbers_currency | 28 | 2.7% | 2.7% | 2.7% |

English words inside Hindi is the hardest category by a distance, and it is hard for the same reason in all three models: the voice says the English word correctly and the transcriber writes it back in Devanagari. Dates and numbers come next, mostly from format conversion rather than mispronunciation.


## The tag experiment

The expressive model accepts twelve tags: eight emotions written as `<happy>`, `<sad>`, `<angry>`, `<fear>`, `<confused>`, `<lust>`, `<whisper>`, `<shout>`, and four sounds written as `[LAUGH]`, `[CRY]`, `[SIGH]`, `[COUGH]`. Each of the twelve was applied to two or three corpus lines, 32 tagged renders in all. Every tagged render is compared with the same line rendered untagged on the same voice, so the only difference is the tag.

| Tag | Renders | WER with tag | WER without | Change | API warnings |
| --- | --- | --- | --- | --- | --- |
| `happy` | 3 | 0.0% | 0.0% | +0.0 pp | 0 |
| `sad` | 3 | 0.0% | 0.0% | +0.0 pp | 0 |
| `angry` | 3 | 9.5% | 9.5% | +0.0 pp | 0 |
| `fear` | 3 | 0.0% | 0.0% | +0.0 pp | 0 |
| `confused` | 3 | 2.4% | 2.4% | +0.0 pp | 0 |
| `lust` | 3 | 0.0% | 0.0% | +0.0 pp | 0 |
| `whisper` | 3 | 2.4% | 2.4% | +0.0 pp | 0 |
| `shout` | 3 | 3.7% | 3.7% | +0.0 pp | 0 |
| `LAUGH` | 2 | 0.0% | 0.0% | +0.0 pp | 0 |
| `CRY` | 2 | 0.0% | 0.0% | +0.0 pp | 0 |
| `SIGH` | 2 | 0.0% | 0.0% | +0.0 pp | 0 |
| `COUGH` | 2 | 29.9% | 29.9% | +0.0 pp | 0 |
| **all** | **32** | **3.6%** | **3.6%** | **+0.0 pp** | **0** |

**The tags cost nothing in word accuracy.** Not one tagged render produced a warning from the API, and the word error rate with a tag is identical to the rate without one, line for line. The tags are not spoken aloud: a spoken tag would have appeared in the transcript and pushed the rate up.


### Did the performance actually change?

Nobody can listen to every clip, so each clip is reduced to four numbers: length, median pitch, pitch spread and how much loudness moves. A tag that did nothing would leave these flat.

| Tag | Clips | Length | Median pitch | Pitch spread |
| --- | --- | --- | --- | --- |
| `happy` | 3 | -5% | +11 Hz | +12 Hz |
| `sad` | 3 | +3% | -10 Hz | -11 Hz |
| `angry` | 3 | +4% | +47 Hz | -9 Hz |
| `fear` | 3 | +16% | +10 Hz | -21 Hz |
| `confused` | 3 | -7% | +37 Hz | +28 Hz |
| `lust` | 3 | +25% | -27 Hz | -29 Hz |
| `whisper` | 3 | +18% | +34 Hz | +30 Hz |
| `shout` | 3 | +9% | +96 Hz | +16 Hz |
| `LAUGH` | 2 | +19% | -8 Hz | +44 Hz |
| `CRY` | 2 | +27% | +15 Hz | +10 Hz |
| `SIGH` | 2 | +29% | -2 Hz | +1 Hz |
| `COUGH` | 2 | +26% | -8 Hz | -41 Hz |

The tags move the voice in the direction their names suggest: `shout` raises median pitch by around 96 Hz, `sad` lowers it by about 10 Hz, `whisper` and `confused` raise pitch and widen the spread, `lust` and `sigh` lengthen the clip by a quarter. `[COUGH]` and `[CRY]` add a second or so of audio where the sound was placed. This is a proxy, not a listening test: it shows the delivery changed, not that it changed well.


## What actually failed

Of 150 lines, 40 came back with a difference that survived normalisation on the limited-access model. Almost all of those are format, not speech: English words written in Devanagari (`invoice` heard as `इनवॉइस`), acronyms spelled out (`KYC` heard as `के वाई सी`), ordinals turned into digits (`पहली` heard as `1`), and the rupee word absorbed into the currency symbol. Those are the transcriber's choices, not the voice's mistakes.

Four failures are real, and they are the ones worth a TTS team's attention:

- **date16**: asked for "फ़्लाइट 22:40 पर उड़ान भरेगी और 01:20 पर पहुँचेगी।", heard "फ्लाइट 10:40 पर उड़ान भरेगी और 1:20 पर पहुँचेगी।". A 24-hour time lost its meaning: the line says the flight leaves at 22:40 and the transcript hears 10:40. Whatever the voice said, a listener gets the wrong time.
- **numb26**: asked for "ब्याज दर 0.5 प्रतिशत बढ़ा दी गई है।", heard "बायस दर 0.5% बढ़ा दी गई है।". The word ब्याज (interest) came back as बायस. One word, wrong meaning, in a sentence about a bank rate.
- **date01**: asked for "मीटिंग 3 नवंबर को सुबह 10:30 बजे शुरू होगी।", heard "मीटिंग 3 नवंबर को सुबह 10:30 शुरू होगी।". The word बजे was dropped after 10:30, so a clock reading lost its "o'clock".
- **engl18**: asked for "App का latest version install कर लीजिए।", heard "आपका लेटेस्ट वर्ज़न इंस्टॉल कर लीजिए।". The opening words App का were dropped entirely; the sentence still reads, which is what makes this kind of loss easy to miss.

No line came back with a wrong number in a price, a wrong name, or a sentence that means something else. That is the honest summary: on this corpus the words mostly survive, and the place they stop surviving is where a number carries meaning.

It is also a warning about method. A single raw WER number would have reported 12% here and been wrong about almost all of it. The floor of this measurement is 3.86% (3.20–4.57), measured by running the same recogniser and the same scorer over 280 FLEURS Hindi recordings of human speech, where no text-to-speech is involved at all (`results/fleurs/`). The three models land at 3.76–4.28%, which is the floor. Treat differences smaller than that as noise, and read the headline as a ceiling on what this bench can detect rather than a measure of the voice.


## Limits

- One voice per model, one language, one transcriber. A different voice may break differently.
- The score is text to speech to text. It measures whether the words survived, not whether the audio sounds good.
- The transcriber is itself a model with its own errors. Its mistakes are counted against the voice.
- 150 lines is enough to rank categories, not enough to resolve differences of one percentage point between models.
- The expressive model is in limited access; the name is withheld here on the provider's request. Set `SARVAM_LATEST_MODEL` to its id to reproduce.


## Reproducing

```
pip install -r requirements.txt   # numpy only
cp .env.example .env             # add your key and the latest model id
python run_tts.py                # render every line on every model
python run_stt.py                # round-trip every clip
python score.py                  # word error rates, character error rate
python compare.py                # paired comparison between the three models
python normaliser_steps.py       # what each normalisation step does to the rate
python tags.py && python tag_score.py && python acoustics.py
python build_report.py           # rebuild this file
```

Every request is logged in `results/ledger.jsonl` with the model, characters or audio seconds, HTTP status and what it cost. `results/tts_manifest.jsonl` holds the per-line records including the API's own warnings; `results/stt.jsonl` holds every transcript.


