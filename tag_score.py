"""Score the tagged renders against the untagged baseline of the same line."""
import json
import textnorm as tn

corpus = {c["id"]: c for c in json.load(open("corpus.json", encoding="utf-8"))}
base_rows = {(r["line_id"]): r for r in json.load(open("results/scores.json", encoding="utf-8"))
             if r["model"] == "latest"}
tags = [json.loads(l) for l in open("results/tags.jsonl", encoding="utf-8")]
rows = []
for t in tags:
    ref = corpus[t["line_id"]]["text"]
    w, edits, n = tn.semantic_wer(ref, t["transcript"])
    b = base_rows.get(t["line_id"])
    rows.append({
        "tag": t["tag"], "line_id": t["line_id"],
        "wer_tag": round(w, 4), "wer_base": b["wer"] if b else None,
        "delta": round(w - b["wer"], 4) if b else None,
        "warnings": t.get("warnings"), "ref": ref, "hyp": t["transcript"],
        "audio_seconds": t.get("audio_seconds"),
        "base_seconds": b.get("audio_seconds") if b else None,
    })
json.dump(rows, open("results/tags_scores.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
by = {}
for r in rows:
    by.setdefault(r["tag"], []).append(r)
print("%-9s %3s %8s %8s %8s %8s" % ("tag", "n", "wer_tag", "wer_base", "delta", "warn"))
tot_t = tot_b = tot_n = 0
for tag, rs in by.items():
    n = len(rs)
    wt = sum(r["wer_tag"] for r in rs) / n
    wb = sum((r["wer_base"] or 0) for r in rs) / n
    warn = sum(1 for r in rs if r["warnings"])
    tot_t += wt * n; tot_b += wb * n; tot_n += n
    print("%-9s %3d %7.1f%% %7.1f%% %+7.1f%% %8d" % (tag, n, 100 * wt, 100 * wb, 100 * (wt - wb), warn))
print("%-9s %3d %7.1f%% %7.1f%% %+7.1f%%" % ("ALL", tot_n, 100 * tot_t / tot_n, 100 * tot_b / tot_n,
                                             100 * (tot_t - tot_b) / tot_n))
print()
print("worst tagged lines")
for r in sorted(rows, key=lambda r: -(r["delta"] or 0))[:6]:
    print("%-8s %-8s base %.0f%% tag %.0f%% | %s" % (r["line_id"], r["tag"], 100 * (r["wer_base"] or 0), 100 * r["wer_tag"], r["hyp"][:80]))
print()
print("all warnings:", [(r["tag"], r["line_id"], r["warnings"]) for r in rows if r["warnings"]])
