"""Thin client for the Sarvam text-to-speech and speech-to-text REST APIs.

Every request is logged to results/ledger.jsonl with what it cost, so the run
can be audited and resumed. Retries are capped at two extra attempts and are
never applied to 402 (out of credits) or 403 (no access): those will not fix
themselves.
"""
import base64, json, os, time, urllib.error, urllib.request

BASE = "https://api.sarvam.ai"
MAX_RETRIES = 2
BACKOFF = (4, 12)
# Rupees. TTS is billed per 1,000 characters rounded to the nearest character.
# bulbul:v4-pro is billed at 1.00: on 25 December 2026 the provider's dashboard
# showed Rs 76.87 for 54.4K characters, which v3 (7,469 at 3.00) and v4 Flash
# (7,499 at 2.00) only explain if the remaining 39.4K v4-pro characters cost
# 39.52. The public pricing page lists v4 Flash at 2.00 and v3 at 3.00 and does
# not list v4-pro at all. Records written before this date carry the old 2.00.
TTS_PRICE_PER_KCHAR = {"bulbul:v3": 3.0, "bulbul:v4-pro": 1.0, "default": 2.0}
STT_PRICE_PER_MINUTE = 0.49
NO_RETRY = {400, 401, 402, 403}


def load_env(path=".env"):
    env = {}
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    return env


def tts_cost_inr(model_id, chars):
    rate = TTS_PRICE_PER_KCHAR.get(model_id, TTS_PRICE_PER_KCHAR["default"])
    return round(chars * rate / 1000.0, 6)


def stt_cost_inr(seconds):
    return round(seconds * STT_PRICE_PER_MINUTE / 60.0, 6)


class BudgetExhausted(Exception):
    pass


class RequestFailed(Exception):
    def __init__(self, msg, status=None):
        super().__init__(msg)
        self.status = status


class Client:
    def __init__(self, key, ledger_path="results/ledger.jsonl", caps=(1200, 1200)):
        self.key = key
        self.ledger_path = ledger_path
        self.caps = caps
        os.makedirs(os.path.dirname(ledger_path), exist_ok=True)

    # ---- ledger -------------------------------------------------------
    def ledger(self):
        if not os.path.exists(self.ledger_path):
            return []
        with open(self.ledger_path, encoding="utf-8") as f:
            return [json.loads(l) for l in f if l.strip()]

    def counts(self):
        recs = self.ledger()
        return (sum(1 for r in recs if r["kind"] == "tts"),
                sum(1 for r in recs if r["kind"] == "stt"))

    def spend(self):
        return round(sum(r.get("cost_inr", 0.0) for r in self.ledger()), 2)

    def _log(self, rec):
        rec["ts"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        with open(self.ledger_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def _guard(self, kind):
        tts_n, stt_n = self.counts()
        if kind == "tts" and tts_n >= self.caps[0]:
            raise BudgetExhausted("TTS request cap reached: %d" % tts_n)
        if kind == "stt" and stt_n >= self.caps[1]:
            raise BudgetExhausted("STT request cap reached: %d" % stt_n)

    # ---- http ---------------------------------------------------------
    def _post_json(self, path, payload):
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            BASE + path, data=body, method="POST",
            headers={"api-subscription-key": self.key, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=180) as r:
            return r.status, json.loads(r.read().decode("utf-8"))

    def _post_multipart(self, path, fields, file_field, file_path):
        boundary = "----sarvambench" + base64.urlsafe_b64encode(os.urandom(12)).decode().strip("=")
        name = os.path.basename(file_path)
        with open(file_path, "rb") as f:
            filedata = f.read()
        parts = []
        for k, v in fields.items():
            parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n"
                          % (boundary, k, v)).encode("utf-8"))
        parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"; filename=\"%s\"\r\n"
                      "Content-Type: audio/wav\r\n\r\n" % (boundary, file_field, name)).encode("utf-8"))
        parts.append(filedata)
        parts.append(("\r\n--%s--\r\n" % boundary).encode("utf-8"))
        body = b"".join(parts)
        req = urllib.request.Request(
            BASE + path, data=body, method="POST",
            headers={"api-subscription-key": self.key,
                     "Content-Type": "multipart/form-data; boundary=" + boundary})
        with urllib.request.urlopen(req, timeout=180) as r:
            return r.status, json.loads(r.read().decode("utf-8"))

    def _scrub(self, text, model_id):
        """Never let the API's error text put a limited-access model name in the ledger."""
        if model_id and text:
            return text.replace(model_id, "<latest-model>")
        return text

    def _call(self, kind, fn, base_rec):
        self._guard(kind)
        last = None
        for attempt in range(MAX_RETRIES + 1):
            t0 = time.time()
            rec = dict(base_rec, kind=kind, attempt=attempt)
            try:
                status, payload = fn()
                rec.update(http_status=status, latency_s=round(time.time() - t0, 2),
                           request_id=payload.get("request_id"))
                self._log(rec)
                return payload
            except urllib.error.HTTPError as e:
                raw = e.read().decode("utf-8", "replace")
                try:
                    detail = json.loads(raw)
                except Exception:
                    detail = raw[:400]
                rec.update(http_status=e.code, latency_s=round(time.time() - t0, 2),
                           error=json.dumps(detail, ensure_ascii=False)[:600])
                self._log(rec)
                last = RequestFailed("%s HTTP %s: %s" % (kind, e.code, rec["error"]), e.code)
                if e.code in NO_RETRY:
                    raise last
                if attempt < MAX_RETRIES:
                    time.sleep(BACKOFF[min(attempt, len(BACKOFF) - 1)])
            except Exception as e:  # network, timeout, JSON
                rec.update(http_status=0, latency_s=round(time.time() - t0, 2), error=repr(e)[:400])
                self._log(rec)
                last = RequestFailed("%s failed: %r" % (kind, e))
                if attempt < MAX_RETRIES:
                    time.sleep(BACKOFF[min(attempt, len(BACKOFF) - 1)])
        raise last

    # ---- endpoints ----------------------------------------------------
    def tts(self, text, model_label, model_id, speaker, language_code="hi-IN", sample_rate=22050):
        payload = {"text": text, "language_code": language_code, "model": model_id,
                   "speaker": speaker, "speech_sample_rate": sample_rate,
                   "output_audio_codec": "wav"}
        rec = {"model": model_label, "speaker": speaker, "chars": len(text),
               "cost_inr": tts_cost_inr(model_id, len(text))}
        out = self._call("tts", lambda: self._post_json("/text-to-speech", payload), rec)
        audio = base64.b64decode(out["audios"][0])
        return audio, out.get("warnings")

    def stt(self, wav_path, audio_seconds, line_ref, model_label, language_code="hi-IN"):
        fields = {"model": "saaras:v4", "mode": "transcribe", "language_code": language_code}
        rec = {"model": model_label, "line_id": line_ref, "audio_seconds": round(audio_seconds, 3),
               "cost_inr": stt_cost_inr(audio_seconds)}
        out = self._call("stt", lambda: self._post_multipart("/speech-to-text", fields, "file", wav_path), rec)
        return out.get("transcript", ""), out
