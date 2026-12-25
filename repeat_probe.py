"""Several takes per condition on one line, for the tags where one take cannot
tell 'the tag did nothing' from 'the tag did something subtle'.

Untagged takes set the spread; a tag whose takes sit inside it is reported as
no measurable change, not as working.
"""
import argparse, hashlib, json, os, threading, time, wave
from concurrent.futures import ThreadPoolExecutor

from sarvam_client import Client, load_env, RequestFailed, tts_cost_inr
from tagset import TAGS, apply_tag

LINES = {
    "en1": {"id": "en1", "language_code": "en-IN", "speaker": "aparna_en_companion",
            "text": "The train leaves at seven, and we still have to cross the city."},
    "hi1": {"id": "hi1", "language_code": "hi-IN", "speaker": "roopa_hi_narration",
            "text": "भाई, इतना ट्रैफ़िक था कि मैं एक घंटे लेट हो गया।"},
}
LINE = LINES["en1"]

CONDITIONS = ["__baseline__", "happy", "sad", "angry", "fear", "confused", "lust", "whisper", "shout",
              "<Happy>", "<HAPPY>", "{happy}", "[happy]", "[HAPPY]",
              "<laugh>", "<sigh>", "<cough>", "[LAUGH]", "[SIGH]", "[COUGH]", "[CRY]",
              "<excited>", "[laughs]", "[giggle]", "[sighs]", "(laughs)"]
BY_NAME = {t["name"]: t for t in TAGS}


def dur(p):
    with wave.open(p, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--takes", type=int, default=6)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--max-seconds", type=int, default=90)
    ap.add_argument("--line", default="en1")
    ap.add_argument("--conds", default="")
    args = ap.parse_args()
    global LINE, CONDITIONS
    LINE = LINES[args.line]
    if args.conds:
        CONDITIONS = args.conds.split(",")
    env = load_env()
    model_id = env["SARVAM_LATEST_MODEL"]
    client = Client(env["SARVAM_API_KEY"])
    t0 = time.time()
    c0, s0 = client.counts(), client.spend()
    out_path = "results/tagsweep/repeat_%s.jsonl" % args.line
    audio_dir = "audio/tagsweep/repeat_%s" % args.line
    os.makedirs(audio_dir, exist_ok=True)
    done = set()
    if os.path.exists(out_path):
        for l in open(out_path, encoding="utf-8"):
            r = json.loads(l)
            if r.get("status") == "ok":
                done.add((r["cond"], r["take"]))
    jobs = [(c, k) for c in CONDITIONS for k in range(1, args.takes + 1) if (c, k) not in done]
    print("remaining:", len(jobs))
    lock = threading.Lock()
    stop = threading.Event()

    def work(job):
        cond, take = job
        if stop.is_set():
            return
        tag = BY_NAME.get(cond)
        text = apply_tag(LINE["text"], tag) if tag else LINE["text"]
        path = "%s/%02d_%s__%d.wav" % (audio_dir, CONDITIONS.index(cond), "".join(ch if ch.isalnum() else "_" for ch in cond), take)
        payload = {"text": text, "language_code": LINE["language_code"], "model": model_id,
                   "speaker": LINE["speaker"], "speech_sample_rate": 22050,
                   "output_audio_codec": "wav", "temperature": 0.6}
        rec = {"model": "latest", "speaker": LINE["speaker"], "chars": len(text),
               "cost_inr": tts_cost_inr(model_id, len(text))}
        try:
            out = client._call("tts", lambda: client._post_json("/text-to-speech", payload), rec)
        except RequestFailed as e:
            with lock, open(out_path, "a", encoding="utf-8") as f:
                f.write(json.dumps({"cond": cond, "take": take, "status": "error", "error": str(e)[:300]}) + "\n")
            return
        import base64
        audio = base64.b64decode(out["audios"][0])
        open(path, "wb").write(audio)
        row = {"cond": cond, "take": take, "status": "ok", "text_sent": text, "path": path,
               "audio_seconds": round(dur(path), 3), "audio_sha256": hashlib.sha256(audio).hexdigest(),
               "warnings": out.get("warnings"), "request_id": out.get("request_id")}
        with lock, open(out_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(work, j) for j in jobs]
        for fu in futs:
            fu.result()
            if time.time() - t0 > args.max_seconds:
                stop.set()
    c1, s1 = client.counts(), client.spend()
    print("this pass: tts %d spend Rs %.2f | ledger Rs %.2f" % (c1[0] - c0[0], s1 - s0, s1))


if __name__ == "__main__":
    main()
