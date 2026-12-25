"""Render every corpus line on every model. Resumable: existing clips are skipped."""
import json, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
from sarvam_client import Client, load_env, RequestFailed, BudgetExhausted

env = load_env()
LATEST = env.get("SARVAM_LATEST_MODEL")
if not LATEST:
    sys.exit("SARVAM_LATEST_MODEL is not set in .env (see README)")
MODELS = {
    "v3":     {"id": "bulbul:v3",       "speaker": "roopa"},
    "flash":  {"id": "bulbul:v4-flash", "speaker": "roopa_hi_narration"},
    "latest": {"id": LATEST,            "speaker": "roopa_hi_narration"},
}
client = Client(env["SARVAM_API_KEY"])
corpus = json.load(open("corpus.json", encoding="utf-8"))
limit = int(sys.argv[1]) if len(sys.argv) > 1 else None
if limit:
    corpus = corpus[:limit]
manifest_path = "results/tts_manifest.jsonl"
done = set()
if os.path.exists(manifest_path):
    for l in open(manifest_path, encoding="utf-8"):
        r = json.loads(l)
        done.add((r["line_id"], r["model"]))
lock = threading.Lock()
jobs = [(line, label) for label in MODELS for line in corpus if (line["id"], label) not in done]
print("jobs:", len(jobs))


def work(job):
    line, label = job
    cfg = MODELS[label]
    d = os.path.join("audio", label)
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, line["id"] + ".wav")
    try:
        audio, warnings = client.tts(line["text"], label, cfg["id"], cfg["speaker"], line["language_code"])
    except BudgetExhausted as e:
        return ("stop", str(e))
    except RequestFailed as e:
        rec = {"line_id": line["id"], "model": label, "status": "error", "error": str(e)[:400]}
        with lock, open(manifest_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return ("error", line["id"], label, str(e)[:200])
    open(path, "wb").write(audio)
    rec = {"line_id": line["id"], "model": label, "category": line["category"],
           "status": "ok", "path": path, "chars": len(line["text"]),
           "warnings": warnings, "bytes": len(audio)}
    with lock, open(manifest_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return ("ok", line["id"], label, len(audio), warnings)


with ThreadPoolExecutor(max_workers=5) as ex:
    for res in ex.map(work, jobs):
        if res[0] != "ok":
            print(res)
        elif res[4]:
            print("warnings:", res[1], res[2], res[4])
print("tts requests so far:", client.counts(), "spend Rs", client.spend())
