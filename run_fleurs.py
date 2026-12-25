"""The floor: run the same recogniser over human speech, and score it the same way.

Why this exists
---------------
The round trip's word error rate is measured by a machine transcribing a
machine. Before the number can be read as "the voice got these words wrong", we
need to know how much error the transcriber and the scorer add when there is no
text-to-speech in the loop at all.

Corpus
------
FLEURS hi_in, the public Hindi read-speech set (google/fleurs on Hugging Face),
test split: 418 human recordings, each with the sentence the speaker was asked
to read. We take a simple random sample of 280 of them, drawn with
random.Random(2026).sample from the file names sorted ascending, so the draw is
reproducible from this file alone. Nothing is chosen by hand: no line was
dropped for being hard, and no line was added for being easy.

Download and prepare (public, no account):
  curl -L -o test.tsv https://huggingface.co/datasets/google/fleurs/resolve/main/data/hi_in/test.tsv
  curl -L -o test.tar.gz https://huggingface.co/datasets/google/fleurs/resolve/main/data/hi_in/audio/test.tar.gz
  tar -xzf test.tar.gz -C wav                      # 16 kHz wav, 32-bit float
  ffmpeg -i wav/test/X.wav -ac 1 -ar 16000 -c:a pcm_s16le pcm16/X.wav

FLEURS ships 32-bit float wav and the API wants PCM, so every file is converted
once; the conversion does not resample (FLEURS is already 16 kHz).

Recogniser
----------
Identical to run_stt.py, which is the point: saaras:v4, transcribe mode, hi-IN,
same endpoint, same client. A different recogniser here would measure a
different pipeline.

Run: python run_fleurs.py [--dry-run]
"""
import json, os, random, sys, wave
from concurrent.futures import ThreadPoolExecutor

from sarvam_client import Client, load_env, RequestFailed, BudgetExhausted

SRC = os.environ.get("FLEURS_DIR", "/tmp/fleurs")
N_SAMPLE = 280
SEED = 2026
OUT = "results/fleurs"


def duration(path):
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def load_refs():
    """test.tsv has no header: id, filename, raw_transcription, transcription, ..."""
    refs = {}
    with open(os.path.join(SRC, "test.tsv"), encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 4:
                continue
            refs[parts[1]] = {"id": parts[0], "raw": parts[2], "text": parts[3]}
    return refs


def sample():
    refs = load_refs()
    files = sorted(refs)
    rnd = random.Random(SEED)
    picked = rnd.sample(files, min(N_SAMPLE, len(files)))
    rows = []
    for name in picked:
        path = os.path.join(SRC, "pcm16", name)
        if not os.path.exists(path):
            raise SystemExit("missing audio for %s" % name)
        rows.append({"file": name, "id": refs[name]["id"],
                     "ref": refs[name]["text"], "ref_raw": refs[name]["raw"],
                     "audio_seconds": round(duration(path), 3), "path": path})
    return rows, len(files)


def main():
    rows, pool = sample()
    total_min = sum(r["audio_seconds"] for r in rows) / 60.0
    print("sample: %d of %d FLEURS hi_in test recordings, seed %d" % (len(rows), pool, SEED))
    print("audio: %.1f minutes, about Rs %.2f at 0.49/minute"
          % (total_min, total_min * 0.49))
    if "--dry-run" in sys.argv:
        return
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "manifest.jsonl"), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps({k: v for k, v in r.items() if k != "path"},
                               ensure_ascii=False) + "\n")

    env = load_env()
    client = Client(env["SARVAM_API_KEY"],
                    ledger_path=os.path.join(OUT, "ledger.jsonl"), caps=(0, 1200))
    out_path = os.path.join(OUT, "stt.jsonl")
    done = set()
    if os.path.exists(out_path):
        for line in open(out_path, encoding="utf-8"):
            r = json.loads(line)
            if r.get("status") == "ok":
                done.add(r["file"])

    jobs = [r for r in rows if r["file"] not in done]
    print("stt jobs:", len(jobs))

    def work(rec):
        try:
            transcript, raw = client.stt(rec["path"], rec["audio_seconds"], rec["file"], "saaras-v4")
        except BudgetExhausted as e:
            return ("stop", str(e))
        except RequestFailed as e:
            with open(out_path, "a", encoding="utf-8") as f:
                f.write(json.dumps({"file": rec["file"], "status": "error",
                                    "error": str(e)[:400]}, ensure_ascii=False) + "\n")
            return ("error", rec["file"], str(e)[:200])
        with open(out_path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"file": rec["file"], "status": "ok",
                                "transcript": transcript,
                                "audio_seconds": rec["audio_seconds"],
                                "request_id": raw.get("request_id")},
                               ensure_ascii=False) + "\n")
        return ("ok",)

    with ThreadPoolExecutor(max_workers=5) as ex:
        for res in ex.map(work, jobs):
            if res[0] != "ok":
                print(res)
    print("stt requests:", client.counts()[1], "spend Rs", client.spend())


if __name__ == "__main__":
    main()
