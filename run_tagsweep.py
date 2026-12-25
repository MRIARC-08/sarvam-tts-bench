"""One base line, every tag, once with and once without, on bulbul:v4-pro.

The point is not word error. It is what the API does with a tag a developer
might reasonably send: perform it, ignore it in silence, or read it out loud.

Resumable and time-boxed, because the box kills detached children: run it
repeatedly with --max-seconds and it picks up where it stopped.
"""
import argparse, hashlib, json, os, sys, threading, time, wave
from concurrent.futures import ThreadPoolExecutor

from sarvam_client import Client, load_env, RequestFailed, tts_cost_inr, stt_cost_inr
from tagset import TAGS, apply_tag

LINES = [
    {"id": "hi1", "language_code": "hi-IN", "speaker": "roopa_hi_narration",
     "text": "भाई, इतना ट्रैफ़िक था कि मैं एक घंटे लेट हो गया।"},
    {"id": "en1", "language_code": "en-IN", "speaker": "aparna_en_companion",
     "text": "The train leaves at seven, and we still have to cross the city."},
]
BASELINES = 3


IDX = {t["name"]: i for i, t in enumerate(TAGS)}


def slug(s):
    """Unique per tag: two tag names can differ only in punctuation."""
    return "%02d_%s" % (IDX.get(s, 99), "".join(c if c.isalnum() else "_" for c in s)[:40])


def dur(path):
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--temp", type=float, default=0.6)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--max-seconds", type=int, default=100)
    ap.add_argument("--repeat-baselines", type=int, default=BASELINES)
    ap.add_argument("--no-stt", action="store_true")
    ap.add_argument("--only-baselines", action="store_true")
    args = ap.parse_args()

    env = load_env()
    model_id = env["SARVAM_LATEST_MODEL"]
    client = Client(env["SARVAM_API_KEY"])
    t0 = time.time()
    spend0, counts0 = client.spend(), client.counts()

    tag = "t%s" % args.temp
    out_path = "results/tagsweep/records_%s.jsonl" % tag
    audio_dir = "audio/tagsweep/%s" % tag
    os.makedirs(audio_dir, exist_ok=True)
    os.makedirs("results/tagsweep", exist_ok=True)

    done = set()
    if os.path.exists(out_path):
        for l in open(out_path, encoding="utf-8"):
            r = json.loads(l)
            if r.get("status") == "ok":
                done.add((r["line"], r["tag"], r["take"]))

    jobs = []
    for line in LINES:
        for i in range(args.repeat_baselines):
            jobs.append((line, None, i + 1))
        if not args.only_baselines:
            for t in TAGS:
                jobs.append((line, t, 1))
    jobs = [j for j in jobs if (j[0]["id"], j[1]["name"] if j[1] else "__baseline__", j[2]) not in done]
    print("remaining jobs:", len(jobs), "of", len(LINES) * (args.repeat_baselines + len(TAGS)))

    lock = threading.Lock()
    stop = threading.Event()

    def work(job):
        line, t, take = job
        if stop.is_set():
            return ("skip",)
        name = t["name"] if t else "__baseline__"
        text = apply_tag(line["text"], t) if t else line["text"]
        path = "%s/%s__%s__%d.wav" % (audio_dir, line["id"], slug(name), take)
        payload = {"text": text, "language_code": line["language_code"], "model": model_id,
                   "speaker": line["speaker"], "speech_sample_rate": 22050,
                   "output_audio_codec": "wav", "temperature": args.temp}
        rec = {"model": "latest", "speaker": line["speaker"], "chars": len(text),
               "cost_inr": tts_cost_inr(model_id, len(text))}
        base = {"line": line["id"], "tag": name, "group": t["group"] if t else "baseline",
                "form": t["form"] if t else None, "take": take, "temp": args.temp,
                "text_sent": text, "payload": payload}
        try:
            out = client._call("tts", lambda: client._post_json("/text-to-speech", payload), rec)
        except RequestFailed as e:
            row = dict(base, status="error", error=str(e)[:400],
                       http_status=getattr(e, "status", None))
            with lock, open(out_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            return ("error", name, line["id"], str(e)[:160])
        audios = out.get("audios") or []
        if not audios:
            row = dict(base, status="empty", warnings=out.get("warnings"),
                       request_id=out.get("request_id"), raw_keys=sorted(out.keys()))
            with lock, open(out_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            return ("empty", name, line["id"], json.dumps(out)[:200])
        import base64
        audio = base64.b64decode(audios[0])
        with open(path, "wb") as f:
            f.write(audio)
        seconds = dur(path)
        transcript, stt_raw = None, None
        if not args.no_stt:
            try:
                transcript, stt_raw = client.stt(path, seconds, "%s__%s__%d" % (line["id"], name, take),
                                                 "latest", line["language_code"])
            except RequestFailed as e:
                transcript, stt_raw = None, {"error": str(e)[:300]}
        row = dict(base, status="ok", path=path, audio_seconds=round(seconds, 3),
                   audio_bytes=len(audio), audio_sha256=hashlib.sha256(audio).hexdigest(),
                   warnings=out.get("warnings"), request_id=out.get("request_id"),
                   transcript=transcript, stt=stt_raw if not isinstance(stt_raw, dict) or "error" in stt_raw else None)
        with lock, open(out_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        return ("ok", name, line["id"], bool(out.get("warnings")))

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(work, j) for j in jobs]
        for fu in futs:
            try:
                r = fu.result()
            except Exception as e:
                print("job crashed:", repr(e))
                continue
            if r[0] in ("error", "empty"):
                print("PROBLEM", r)
            if time.time() - t0 > args.max_seconds:
                stop.set()
    spend1, counts1 = client.spend(), client.counts()
    print("this pass: tts %d stt %d spend Rs %.2f | ledger total Rs %.2f"
          % (counts1[0] - counts0[0], counts1[1] - counts0[1], spend1 - spend0, spend1))


if __name__ == "__main__":
    main()
