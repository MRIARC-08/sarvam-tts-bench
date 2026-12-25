"""Round-trip every rendered clip through speech-to-text. Resumable."""
import json, os, sys, threading, wave
from concurrent.futures import ThreadPoolExecutor
from sarvam_client import Client, load_env, RequestFailed, BudgetExhausted

env = load_env()
client = Client(env["SARVAM_API_KEY"])
manifest = [json.loads(l) for l in open("results/tts_manifest.jsonl", encoding="utf-8")]
manifest = [r for r in manifest if r.get("status") == "ok"]
out_path = "results/stt.jsonl"
done = set()
if os.path.exists(out_path):
    for l in open(out_path, encoding="utf-8"):
        r = json.loads(l)
        if r.get("status") == "ok":
            done.add((r["line_id"], r["model"]))
jobs = [r for r in manifest if (r["line_id"], r["model"]) not in done]
print("stt jobs:", len(jobs))
lock = threading.Lock()


def dur(path):
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def work(rec):
    try:
        seconds = dur(rec["path"])
        transcript, raw = client.stt(rec["path"], seconds, rec["line_id"], rec["model"])
    except BudgetExhausted as e:
        return ("stop", str(e))
    except RequestFailed as e:
        with lock, open(out_path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"line_id": rec["line_id"], "model": rec["model"],
                                "status": "error", "error": str(e)[:400]}, ensure_ascii=False) + "\n")
        return ("error", rec["line_id"], rec["model"], str(e)[:200])
    out = {"line_id": rec["line_id"], "model": rec["model"], "status": "ok",
           "transcript": transcript, "audio_seconds": round(seconds, 3),
           "request_id": raw.get("request_id")}
    with lock, open(out_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(out, ensure_ascii=False) + "\n")
    return ("ok",)


with ThreadPoolExecutor(max_workers=5) as ex:
    for res in ex.map(work, jobs):
        if res[0] != "ok":
            print(res)
print("requests so far (tts, stt):", client.counts(), "spend Rs", client.spend())
