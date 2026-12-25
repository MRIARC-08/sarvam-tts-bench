"""One verdict per tag: spoken aloud, silently ignored, applied, or remapped.

Spoken aloud is read off the transcript, including the markup itself being read
("less than ... greater than"). Applied versus ignored is the permutation test
on six tagged against six untagged takes; where a tag was only rendered once,
a length change of more than a second on both lines is the fallback.
"""
import json
from collections import Counter, defaultdict

import textnorm as tn
from tagset import TAGS

MARKUP = ["less than", "greater than", "equals", "लेस देन", "ग्रेटर देन", "इक्वल्स", "इक्वल"]


def spoken_reason(tag, transcript):
    if not transcript:
        return None
    low = " " + transcript.lower() + " "
    if any(m in low for m in MARKUP):
        return "markup read out loud"
    toks = [t.strip(".,!?;:\"'()[]") for t in transcript.lower().split()]
    skel = [tn.token_skeleton(t) for t in toks]
    for word in tag["spoken"]:
        w = word.lower()
        if w in toks:
            return "tag word heard: %s" % w
        ws = tn.token_skeleton(w)
        if len(ws) >= 4 and len(w) >= 4:
            for t, s in zip(toks, skel):
                if len(s) >= 4 and tn.edit_distance(ws, s) <= 1:
                    return "tag word heard: %s" % t
    return None


def main():
    def load(path):
        rows = [json.loads(l) for l in open(path, encoding="utf-8")]
        seen = {}
        for r in rows:
            if r.get("status") == "ok":
                seen.setdefault((r.get("line"), r["tag"], r.get("take")), r)
        return list(seen.values())

    sweep = load("results/tagsweep/records_t0.6.jsonl")
    tests = {}
    for line in ("en1", "hi1"):
        for r in json.load(open("results/tagsweep/repeat_test_%s.json" % line, encoding="utf-8")):
            tests[(line, r["cond"])] = r

    by_tag = defaultdict(dict)
    for r in sweep:
        if r["tag"] != "__baseline__":
            by_tag[r["tag"]][r["line"]] = r

    rows = []
    for t in TAGS:
        lines = by_tag.get(t["name"], {})
        spoken = {l: spoken_reason(t, r.get("transcript")) for l, r in lines.items()}
        spoken = {l: v for l, v in spoken.items() if v}
        warns = sorted({w for r in lines.values() for w in (r.get("warnings") or [])})
        remap = [w for w in warns if "resolved to" in w]
        moved, evidence = False, []
        for line, r in lines.items():
            tt = tests.get((line, t["name"]))
            if tt:
                p = min(tt["p_dur"], tt["p_f0"], tt["p_f0iqr"], tt["p_lm"])
                evidence.append("%s p=%.3f" % (line, p))
                moved = moved or p < 0.01
            else:
                evidence.append("%s %+.2fs" % (line, r["audio_seconds"] - (4.24 if line == "en1" else 3.36)))
        if not any((line, t["name"]) in tests for line in lines):
            deltas = [r["audio_seconds"] - (4.24 if line == "en1" else 3.36) for line, r in lines.items()]
            moved = any(d > 1.5 for d in deltas) or (len(deltas) > 1 and all(d > 0.8 for d in deltas))
        if remap:
            # the API named the tag it mapped to, so the effect is that tag's effect
            target = remap[0].split("resolved to")[-1].strip().strip("'\"")
            moved = moved or any(x["tag"] == target and x["verdict"].startswith("applied") for x in rows)
        if spoken:
            verdict = "spoken aloud"
        elif remap and moved:
            verdict = "applied, remapped with a warning"
        elif remap:
            verdict = "remapped with a warning, no audible change"
        elif moved:
            verdict = "applied"
        else:
            verdict = "silently ignored"
        rows.append({"tag": t["name"], "group": t["group"], "verdict": verdict,
                     "spoken": spoken, "warnings": warns, "audio": evidence,
                     "transcript": {l: lines[l].get("transcript") for l in lines}})

    # two readings the automatic rules get wrong, checked by eye
    for r in rows:
        if r["tag"] == "<emphasis>":
            r["verdict"] = "unclear"
            r["warnings"] = r["warnings"] + ["English line 1.28 s longer and the transcript gains 'L. M.'; Hindi line unchanged"]
        if r["tag"] == "[gasp]" and r["verdict"] == "spoken aloud":
            r["warnings"] = r["warnings"] + ["transcript shows an extra word ('Gulp') where the tag sat"]

    counts = Counter(r["verdict"] for r in rows)
    json.dump(rows, open("results/tagsweep/verdicts.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    md = ["# What bulbul:v4-pro does with each tag", "",
          "64 tag syntaxes, two base lines (Hindi and English), one voice per line, the same settings",
          "for tagged and untagged renders. Audio compared against six untagged takes of the same line",
          "with a permutation test on length, pitch, pitch spread and a 24-band log-mel vector.", "",
          "| tag | group | verdict | evidence |", "| --- | --- | --- | --- |"]
    for r in sorted(rows, key=lambda r: (r["verdict"], r["group"], r["tag"])):
        ev = []
        if r["spoken"]:
            ev.append("; ".join("%s: %s" % (l, v) for l, v in r["spoken"].items()))
        if r["warnings"]:
            ev.append("; ".join(r["warnings"])[:110])
        ev.append(", ".join(r["audio"]))
        name = r["tag"].replace("<", "&lt;").replace(">", "&gt;")
        md.append("| `%s` | %s | %s | %s |" % (name, r["group"], r["verdict"], "; ".join(ev)))
    open("results/tagsweep/verdicts.md", "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(counts)
    for v in sorted(counts):
        print("\n## %s (%d)" % (v, counts[v]))
        print("   " + ", ".join(r["tag"] for r in rows if r["verdict"] == v))


if __name__ == "__main__":
    main()
