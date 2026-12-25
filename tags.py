"""Does the expressive model keep the words when a tag asks it to perform?

For each of the twelve documented tags, three corpus lines are rendered with the
tag and compared against the same line rendered without one (already in
results/, same voice, same model). We measure word error rate both ways, count
the API's own warnings, and hand the audio to acoustics.py.
"""
import json, os, sys, wave
from concurrent.futures import ThreadPoolExecutor
from sarvam_client import Client, load_env, RequestFailed

PLAN = {
    "happy":     ["hing03", "hing04", "hing07"],
    "sad":       ["long01", "long05", "long03"],
    "angry":     ["hing08", "engl13", "hing09"],
    "fear":      ["long03", "hesi05", "hing01"],
    "confused":  ["hesi01", "hesi03", "hing05"],
    "lust":      ["hing02", "hing10", "date06"],
    "whisper":   ["hesi07", "hesi01", "hing10"],
    "shout":     ["hing08", "hesi04", "engl12"],
    "LAUGH":     ["hing03", "hing02"],
    "CRY":       ["long05", "long01"],
    "SIGH":      ["hesi07", "hing07"],
    "COUGH":     ["engl21", "date14"],
}
EMOTION = {"happy", "sad", "angry", "fear", "confused", "lust", "whisper", "shout"}


def apply_tag(text, tag):
    if tag in EMOTION:
        return "<%s>%s" % (tag, text)
    # sound tags go where the sound would happen: at the first pause, else at the end
    for sep in ["...", ",", "।"]:
        i = text.find(sep)
        if i > 0:
            return text[:i] + " [%s]" % tag + text[i:]
    return text + " [%s]" % tag


def dur(p):
    with wave.open(p, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def main():
    env = load_env()
    client = Client(env["SARVAM_API_KEY"])
    corpus = {c["id"]: c for c in json.load(open("corpus.json", encoding="utf-8"))}
    os.makedirs("audio/tags", exist_ok=True)
    out = "results/tags.jsonl"
    done = set()
    if os.path.exists(out):
        for l in open(out, encoding="utf-8"):
            r = json.loads(l)
            if r.get("status") == "ok":
                done.add((r["tag"], r["line_id"]))
    jobs = [(t, lid) for t, ids in PLAN.items() for lid in ids]
    for t, lid in jobs:
        assert lid in corpus, "unknown line %s" % lid
    jobs = [j for j in jobs if j not in done]
    print("tag jobs:", len(jobs))
    import threading
    lock = threading.Lock()

    def work(job):
        tag, lid = job
        text = apply_tag(corpus[lid]["text"], tag)
        path = "audio/tags/%s__%s.wav" % (tag, lid)
        try:
            audio, warnings = client.tts(text, "latest", env["SARVAM_LATEST_MODEL"],
                                         "roopa_hi_narration", corpus[lid]["language_code"])
            open(path, "wb").write(audio)
            seconds = dur(path)
            transcript, _ = client.stt(path, seconds, "%s__%s" % (tag, lid), "latest")
        except RequestFailed as e:
            return ("error", tag, lid, str(e)[:200])
        rec = {"tag": tag, "line_id": lid, "text": text, "path": path,
               "status": "ok", "warnings": warnings, "audio_seconds": round(seconds, 3),
               "transcript": transcript}
        with lock, open(out, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return ("ok", tag, lid, warnings)

    with ThreadPoolExecutor(max_workers=4) as ex:
        for r in ex.map(work, jobs):
            if r[0] != "ok" or r[3]:
                print(r)
    print("requests so far (tts, stt):", client.counts(), "spend Rs", client.spend())


if __name__ == "__main__":
    main()
