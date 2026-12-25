"""Render one fixed sentence on two models and save it, for a listening check."""
import os
from sarvam_client import Client, load_env
env = load_env()
c = Client(env["SARVAM_API_KEY"])
TEXT = "नमस्ते, यह एक छोटा परीक्षण है।"
os.makedirs("audio/probe", exist_ok=True)
for label, mid in [("latest", env["SARVAM_LATEST_MODEL"]), ("flash", "bulbul:v4-flash")]:
    audio, warn = c.tts(TEXT, label, mid, "roopa_hi_narration", "hi-IN")
    p = "audio/probe/probe__%s.wav" % label
    open(p, "wb").write(audio)
    print(label, mid, len(audio), "warnings:", warn, "->", p)
