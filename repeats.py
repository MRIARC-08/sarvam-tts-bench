"""Are the failures systematic or occasional?

Ten fresh renders of each failing line, and ten of two lines that came back
clean, every take hashed and round-tripped. A failure that reproduces 10/10 with
identical bytes is a deterministic property of the input; a failure that comes
and goes is sampling variance.
"""
import hashlib, json, os, sys, threading, wave
from concurrent.futures import ThreadPoolExecutor
from sarvam_client import Client, load_env, RequestFailed

TAKES = 10
FAILING = {
    "date16": lambda hyp: ("22" not in hyp and "10:40" in hyp),
    "numb26": lambda hyp: "बायस" in hyp,
    "date01": lambda hyp: "बजे" not in hyp,
    "engl18": lambda hyp: "App" not in hyp and "ऐप" not in hyp,
}
CONTROLS = {"date09": None, "engl17": None}


def dur(p):
    with wave.open(p, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def main():
    env = load_env()
    client = Client(env["SARVAM_API_KEY"])
    corpus = {c["id"]: c for c in json.load(open("corpus.json", encoding="utf-8"))}
    os.makedirs("audio/repeats", exist_ok=True)
    out = "results/repeats.jsonl"
    done = set()
    if os.path.exists(out):
        for l in open(out, encoding="utf-8"):
            r = json.loads(l)
            done.add((r["line_id"], r["take"]))
    plan = [(lid, t) for lid in list(FAILING) + list(CONTROLS) for t in range(1, TAKES + 1)]
    plan = [p for p in plan if p not in done]
    print("jobs:", len(plan))
    lock = threading.Lock()

    def work(job):
        lid, take = job
        text = corpus[lid]["text"]
        path = "audio/repeats/%s__t%02d.wav" % (lid, take)
        try:
            audio, warnings = client.tts(text, "latest", env["SARVAM_LATEST_MODEL"],
                                         "roopa_hi_narration", corpus[lid]["language_code"])
            open(path, "wb").write(audio)
            seconds = dur(path)
            transcript, _ = client.stt(path, seconds, "%s__t%02d" % (lid, take), "latest")
        except RequestFailed as e:
            return ("error", lid, take, str(e)[:160])
        rec = {"line_id": lid, "take": take, "role": "failing" if lid in FAILING else "control",
               "text": text, "path": path, "sha256": hashlib.sha256(audio).hexdigest(),
               "bytes": len(audio), "audio_seconds": round(seconds, 3),
               "transcript": transcript, "warnings": warnings}
        with lock, open(out, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return ("ok", lid, take)

    with ThreadPoolExecutor(max_workers=4) as ex:
        for r in ex.map(work, plan):
            if r[0] != "ok":
                print(r)
    print("requests so far (tts, stt):", client.counts(), "ledger Rs", client.spend())


def summarise():
    import textnorm as tn
    corpus = {c["id"]: c for c in json.load(open("corpus.json", encoding="utf-8"))}
    recs = [json.loads(l) for l in open("results/repeats.jsonl", encoding="utf-8")]
    by = {}
    for r in recs:
        by.setdefault(r["line_id"], []).append(r)
    print("%-8s %-7s %4s %6s %8s %s" % ("line", "role", "n", "repro", "hashes", "wer range"))
    summary = {}
    for lid, rs in by.items():
        rs.sort(key=lambda r: r["take"])
        hashes = len({r["sha256"] for r in rs})
        wers = [tn.semantic_wer(corpus[lid]["text"], r["transcript"])[0] for r in rs]
        repro = 0
        if lid in FAILING:
            repro = sum(1 for r in rs if FAILING[lid](r["transcript"]))
        summary[lid] = {"n": len(rs), "distinct_hashes": hashes,
                        "reproduced": repro, "wer_min": min(wers), "wer_max": max(wers),
                        "transcripts": [r["transcript"] for r in rs]}
        print("%-8s %-7s %4d %6s %8d %.0f-%.0f%%" % (
            lid, rs[0]["role"], len(rs),
            ("%d/%d" % (repro, len(rs))) if lid in FAILING else "-",
            hashes, 100 * min(wers), 100 * max(wers)))
    json.dump(summary, open("results/repeats_summary.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "summarise":
        summarise()
    else:
        main()
