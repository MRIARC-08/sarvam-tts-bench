# The measurement floor, from human speech

The round trip is scored by a machine transcribing a machine. This run asks how
much error the transcriber and the scorer produce when there is no
text-to-speech in the loop at all.

## What was run

- FLEURS hi_in (google/fleurs), human read speech, test split: 418 recordings.
- Sample: 280 of them, simple random draw, `random.Random(2026).sample` over the
  file names sorted ascending. Reproducible from `run_fleurs.py`; no line was
  added or dropped by hand.
- 6,975 reference words, 54.3 minutes of audio.
- Recogniser: saaras:v4, transcribe mode, hi-IN. The same call `run_stt.py`
  makes for the TTS clips.
- Scorer: `textnorm.py`, unchanged. `score_fleurs.py` writes the numbers below.
- Spend: Rs 26.66, from `ledger.jsonl` (280 scored requests plus one probe).

## Result

| | human speech (FLEURS) | v3 | v4 Flash | latest |
|---|---|---|---|---|
| word error (headline) | **3.86%** (3.20-4.57) | 4.28% | 3.76% | 3.89% |
| word error, strict | 12.99% (12.10-13.88) | 13.20% | 12.42% | 12.61% |
| character error (skeleton) | 1.73% (1.32-2.21) | 3.12% | 3.06% | 3.06% |

155 of 280 sentences came back with no word error at all; the median sentence
scores 0%.

## What it says

The headline word rate on the TTS clips is the same size as the word rate the
same pipeline produces on clean human speech. At this scale the instrument
cannot separate a model's word error from its own error.

The strict rate is the clearest evidence of that: it is 12.99% on human speech
and 12.42-13.20% on the TTS clips, which is what a rate dominated by
script and spelling mismatch looks like, not a rate measuring a voice.

The character rate is the one that separates: 1.73% on human speech against
3.06-3.12% on the TTS clips. The intervals only just fail to overlap, so this is
suggestive rather than settled.

## What it is not

This is not a published WER and does not belong beside one. Public Hindi FLEURS
figures are 11.4% (IndicWhisper, the best model in Vistaar), 15.7% (Nvidia
large), 19.4% (Google STT) and 21.45% (Whisper large-v2 under Whisper's own
normalisation). Our 3.86% is three to six times lower because this scorer
matches words on a consonant skeleton, which forgives exactly the script and
vowel-spelling differences that dominate those numbers. The only valid
comparison is against this bench's own clips.

FLEURS is also read Wikipedia-style speech, longer and denser than the 150
crafted lines, so the two corpora are not the same difficulty. The floor is a
reference point from the same instrument, not a lower bound on these clips.
