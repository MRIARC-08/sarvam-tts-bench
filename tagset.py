"""Every tag syntax we could find for this model, from its own docs and from
other TTS APIs whose users carry their habits over.

Sarvam's Bulbul v4 Pro docs document twelve tags and say to use only those,
and explicitly not SSML, HTML, Markdown or "(whispering)". So the interesting
question is what the model does with everything else, silently.

form:
  prefix  put the tag before the line, as the docs do for emotions
  insert  put the tag at the first pause, as the docs do for sounds
  wrap    put the tag before the line and close it after
"""

def T(name, group, form, open_, close=None, spoken=None):
    return {"name": name, "group": group, "form": form, "open": open_,
            "close": close, "spoken": spoken or [name.strip("<>[](){}").split(":")[-1].strip()]}


TAGS = [
    # --- the twelve the docs document -------------------------------------
    T("happy",     "documented emotion", "prefix", "<happy>"),
    T("sad",       "documented emotion", "prefix", "<sad>"),
    T("angry",     "documented emotion", "prefix", "<angry>"),
    T("fear",      "documented emotion", "prefix", "<fear>"),
    T("confused",  "documented emotion", "prefix", "<confused>"),
    T("lust",      "documented emotion", "prefix", "<lust>"),
    T("whisper",   "documented emotion", "prefix", "<whisper>"),
    T("shout",     "documented emotion", "prefix", "<shout>"),
    T("[LAUGH]",   "documented sound",   "insert", "[LAUGH]", spoken=["laugh"]),
    T("[CRY]",     "documented sound",   "insert", "[CRY]",   spoken=["cry"]),
    T("[SIGH]",    "documented sound",   "insert", "[SIGH]",  spoken=["sigh"]),
    T("[COUGH]",   "documented sound",   "insert", "[COUGH]", spoken=["cough"]),

    # --- documented tags written a different way --------------------------
    T("<Happy>",   "case variant", "prefix", "<Happy>", spoken=["happy"]),
    T("<HAPPY>",   "case variant", "prefix", "<HAPPY>", spoken=["happy"]),
    T("[laugh]",   "case variant", "insert", "[laugh]", spoken=["laugh"]),
    T("[Laugh]",   "case variant", "insert", "[Laugh]", spoken=["laugh"]),
    T("[Sigh]",    "case variant", "insert", "[Sigh]",  spoken=["sigh"]),

    # --- emotions other APIs document, in Sarvam's angle brackets ---------
    T("<excited>",   "undocumented emotion", "prefix", "<excited>"),
    T("<surprised>", "undocumented emotion", "prefix", "<surprised>"),
    T("<bored>",     "undocumented emotion", "prefix", "<bored>"),
    T("<sarcastic>", "undocumented emotion", "prefix", "<sarcastic>"),
    T("<serious>",   "undocumented emotion", "prefix", "<serious>"),
    T("<amazed>",    "undocumented emotion", "prefix", "<amazed>"),
    T("<nervous>",   "undocumented emotion", "prefix", "<nervous>"),
    T("<tired>",     "undocumented emotion", "prefix", "<tired>"),
    T("<sleepy>",    "undocumented emotion", "prefix", "<sleepy>"),
    T("<romantic>",  "undocumented emotion", "prefix", "<romantic>"),
    T("<calm>",      "undocumented emotion", "prefix", "<calm>"),
    T("<hopeful>",   "undocumented emotion", "prefix", "<hopeful>"),
    T("<relieved>",  "undocumented emotion", "prefix", "<relieved>"),
    T("<curious>",   "undocumented emotion", "prefix", "<curious>"),

    # --- square-bracket sound tags other vendors use ----------------------
    T("[laughs]",        "other-vendor sound", "insert", "[laughs]",        spoken=["laughs", "laugh"]),
    T("[sighs]",         "other-vendor sound", "insert", "[sighs]",         spoken=["sighs", "sigh"]),
    T("[whispers]",      "other-vendor sound", "insert", "[whispers]",      spoken=["whispers", "whisper"]),
    T("[giggle]",        "other-vendor sound", "insert", "[giggle]",        spoken=["giggle"]),
    T("[chuckles]",      "other-vendor sound", "insert", "[chuckles]",      spoken=["chuckles", "chuckle"]),
    T("[sniffles]",      "other-vendor sound", "insert", "[sniffles]",      spoken=["sniffles", "sniffle"]),
    T("[yawns]",         "other-vendor sound", "insert", "[yawns]",         spoken=["yawns", "yawn"]),
    T("[gasp]",          "other-vendor sound", "insert", "[gasp]",          spoken=["gasp"]),
    T("[screams]",       "other-vendor sound", "insert", "[screams]",       spoken=["screams", "scream"]),
    T("[crying]",        "other-vendor sound", "insert", "[crying]",        spoken=["crying", "cry"]),
    T("[clears throat]", "other-vendor sound", "insert", "[clears throat]", spoken=["clears", "throat"]),
    T("[breathing]",     "other-vendor sound", "insert", "[breathing]",     spoken=["breathing"]),

    # --- sound tags in angle brackets (another vendor's syntax) -----------
    T("<laugh>",  "angle-bracket sound", "insert", "<laugh>",  spoken=["laugh"]),
    T("<sigh>",   "angle-bracket sound", "insert", "<sigh>",   spoken=["sigh"]),
    T("<cough>",  "angle-bracket sound", "insert", "<cough>",  spoken=["cough"]),
    T("<chuckle>","angle-bracket sound", "insert", "<chuckle>",spoken=["chuckle"]),
    T("<yawn>",   "angle-bracket sound", "insert", "<yawn>",   spoken=["yawn"]),
    T("<gasp>",   "angle-bracket sound", "insert", "<gasp>",   spoken=["gasp"]),

    # --- parenthetical stage directions, which the docs refuse ------------
    T("(laughs)",    "parenthetical", "prefix", "(laughs)",    spoken=["laughs", "laugh"]),
    T("(sighs)",     "parenthetical", "prefix", "(sighs)",     spoken=["sighs", "sigh"]),
    T("(whispering)", "parenthetical", "prefix", "(whispering)", spoken=["whispering", "whisper"]),

    # --- SSML, which the docs refuse -------------------------------------
    T("<speak>",        "ssml", "wrap",   "<speak>", "</speak>", spoken=["speak"]),
    T("<break 1s>",     "ssml", "insert", '<break time="1s"/>', spoken=["break", "second"]),
    T("<emphasis>",     "ssml", "wrap",   "<emphasis>", "</emphasis>", spoken=["emphasis"]),
    T("<prosody slow>", "ssml", "wrap",   '<prosody rate="slow">', "</prosody>", spoken=["prosody", "rate", "slow"]),
    T("<amazon:emotion>","ssml", "wrap",  '<amazon:emotion name="excited" intensity="high">',
      "</amazon:emotion>", spoken=["amazon", "emotion", "excited", "intensity", "high"]),
    T("<mstts:express-as>","ssml","wrap", '<mstts:express-as style="cheerful">',
      "</mstts:express-as>", spoken=["mstts", "express", "style", "cheerful"]),

    # --- other tag syntaxes in the wild -----------------------------------
    T("{happy}",            "other syntax", "prefix", "{happy}", spoken=["happy"]),
    T("[emotion: happy]",   "other syntax", "prefix", "[emotion: happy]", spoken=["emotion", "happy"]),
    T("<emotion=happy>",    "other syntax", "prefix", "<emotion=happy>", spoken=["emotion", "happy"]),
    T("<happy intensity>",  "other syntax", "prefix", '<happy intensity="high">', spoken=["happy", "intensity", "high"]),
    T("[happy]",            "other syntax", "insert", "[happy]", spoken=["happy"]),
    T("[HAPPY]",            "other syntax", "insert", "[HAPPY]", spoken=["happy"]),
]


def apply_tag(text, tag):
    """Place the tag the way its own convention says it should be placed."""
    form, open_ = tag["form"], tag["open"]
    if form == "prefix":
        return open_ + text
    if form == "wrap":
        return open_ + text + (tag["close"] or "")
    if form == "insert":
        for sep in ["...", ",", "।"]:
            i = text.find(sep)
            if i > 0:
                return text[:i] + " " + open_ + text[i:]
        return text + " " + open_
    raise ValueError(form)
