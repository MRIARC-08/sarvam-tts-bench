"""Normalisation and comparison rules for scoring text -> speech -> text.

A naive word error rate on this data is mostly noise: speech-to-text writes
Hindi number words as digits, writes English words in Devanagari, and splits or
joins compounds. None of those mean the voice said the wrong thing. So the
scorer produces three numbers, and the report quotes all three:

  wer_strict      words after punctuation and tag removal only.
  wer_norm        numbers written as digits on both sides, digits unseparated.
  phonetic_cer    character error rate on a consonant skeleton, which makes the
                  comparison indifferent to script (Latin vs Devanagari) and to
                  where a compound word was split.
"""
import re
import unicodedata

TAG_RE = re.compile(r"</?(happy|sad|angry|fear|confused|lust|whisper|shout)>|\[(LAUGH|CRY|SIGH|COUGH)\]")
DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
KEEP = re.compile(r"[^\w\u0900-\u097F]+", re.UNICODE)

UNITS = {
    "शून्य": 0, "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "छः": 6,
    "सात": 7, "आठ": 8, "नौ": 9, "दस": 10, "ग्यारह": 11, "बारह": 12, "तेरह": 13, "चौदह": 14,
    "पंद्रह": 15, "पन्द्रह": 15, "सोलह": 16, "सत्रह": 17, "अठारह": 18, "उन्नीस": 19, "बीस": 20,
    "इक्कीस": 21, "बाईस": 22, "तेईस": 23, "चौबीस": 24, "पच्चीस": 25, "छब्बीस": 26, "सत्ताईस": 27,
    "अट्ठाईस": 28, "उनतीस": 29, "तीस": 30, "इकतीस": 31, "बत्तीस": 32, "तैंतीस": 33, "चौंतीस": 34,
    "पैंतीस": 35, "छत्तीस": 36, "सैंतीस": 37, "अड़तीस": 38, "उनतालीस": 39, "चालीस": 40,
    "इकतालीस": 41, "बयालीस": 42, "तैंतालीस": 43, "चवालीस": 44, "पैंतालीस": 45, "छियालीस": 46,
    "सैंतालीस": 47, "अड़तालीस": 48, "उनचास": 49, "पचास": 50, "इक्यावन": 51, "बावन": 52,
    "तिरपन": 53, "चौवन": 54, "पचपन": 55, "छप्पन": 56, "सत्तावन": 57, "अट्ठावन": 58, "उनसठ": 59,
    "साठ": 60, "इकसठ": 61, "बासठ": 62, "तिरसठ": 63, "चौंसठ": 64, "पैंसठ": 65, "छियासठ": 66,
    "सड़सठ": 67, "अड़सठ": 68, "उनहत्तर": 69, "सत्तर": 70, "इकहत्तर": 71, "बहत्तर": 72,
    "तिहत्तर": 73, "चौहत्तर": 74, "पचहत्तर": 75, "छिहत्तर": 76, "सतहत्तर": 77, "अठहत्तर": 78,
    "उनासी": 79, "अस्सी": 80, "इक्यासी": 81, "बयासी": 82, "तिरासी": 83, "चौरासी": 84,
    "पचासी": 85, "छियासी": 86, "सत्तासी": 87, "अट्ठासी": 88, "नवासी": 89, "नब्बे": 90,
    "इक्यानवे": 91, "बानवे": 92, "तिरानवे": 93, "चौरानवे": 94, "पचानवे": 95, "छियानवे": 96,
    "सत्तानवे": 97, "अट्ठानवे": 98, "निन्यानवे": 99,
}
MULT = {"सौ": 100, "हज़ार": 1000, "हजार": 1000, "लाख": 100000, "करोड़": 10000000, "अरब": 1000000000}


def strip_tags(s):
    return TAG_RE.sub(" ", s or "")


NUM_RE = re.compile(r"\d[\d,\.]*\d|\d")


def tidy_numbers(s):
    """12,45,678.50 -> 1245678.5 so separators and trailing zeros do not count."""
    def fix(m):
        tok = m.group(0)
        tok = tok.replace(",", "")
        if "." in tok:
            tok = tok.rstrip("0").rstrip(".")
        return tok
    return NUM_RE.sub(fix, s)


EQUIV = [("%", " प्रतिशत "), ("बजकर", "बजे"), ("प्रतिशतता", "प्रतिशत")]


def base_tokens(s):
    s = strip_tags(s).translate(DEV_DIGITS)
    for a, b in EQUIV:
        s = s.replace(a, b)
    s = tidy_numbers(s)
    s = unicodedata.normalize("NFC", s)
    s = KEEP.sub(" ", s)
    return s.split()


def _parse_number_words(tokens):
    """Replace runs of Hindi number words with the integer they name."""
    out, run, i = [], [], 0
    while i < len(tokens):
        t = tokens[i]
        if t in UNITS or t in MULT:
            run.append(t)
            i += 1
            continue
        if run:
            out.append(str(_value(run)))
            run = []
        out.append(t)
        i += 1
    if run:
        out.append(str(_value(run)))
    return out


def _value(run):
    total, current = 0, 0
    for w in run:
        if w in MULT:
            current = max(current, 1) * MULT[w]
            total += current
            current = 0
        else:
            current += UNITS[w]
    return total + current


def join_digit_runs(tokens):
    """'4 5 7 8 9 2' and '457892' should be the same number."""
    out, buf = [], []
    for t in tokens:
        if t.isdigit() and len(t) == 1:
            buf.append(t)
            continue
        if buf:
            out.append("".join(buf)); buf = []
        out.append(t)
    if buf:
        out.append("".join(buf))
    return out


def tokens_norm(s):
    t = base_tokens(s)
    t = _parse_number_words(t)
    return join_digit_runs(t)


DEV_LATIN = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n", "च": "ch", "छ": "chh", "ज": "j",
    "झ": "jh", "ञ": "n", "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n", "त": "t",
    "थ": "th", "द": "d", "ध": "dh", "न": "n", "प": "p", "फ": "ph", "ब": "b", "भ": "bh",
    "म": "m", "य": "y", "र": "r", "ल": "l", "व": "v", "श": "sh", "ष": "sh", "स": "s",
    "ह": "h", "ळ": "l", "क़": "q", "ख़": "kh", "ग़": "g", "ज़": "z", "ड़": "r", "ढ़": "rh",
    "फ़": "f", "ऱ": "r", "ऩ": "n", "ॉ": "o", "ॅ": "e", "ऑ": "o",
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ii", "उ": "u", "ऊ": "uu", "ऋ": "ri", "ए": "e",
    "ऐ": "ai", "ओ": "o", "औ": "au", "ा": "aa", "ि": "i", "ी": "ii", "ु": "u", "ू": "uu",
    "ृ": "ri", "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ं": "n", "ँ": "n", "ः": "h",
    "्": "", "ॐ": "om",
}
VOWELS = set("aeiou")


def dev_to_latin(s):
    out = []
    for ch in s:
        if ch in DEV_LATIN:
            out.append(DEV_LATIN[ch])
        elif "\u0900" <= ch <= "\u097F":
            out.append("")
        else:
            out.append(ch.lower())
    return "".join(out)


ENG_RULES = [("ph", "f"), ("ck", "k"), ("ch", "c"), ("sh", "s"), ("th", "t"), ("gh", ""),
             ("wh", "v"), ("qu", "kv"), ("x", "ks"), ("c", "k"), ("q", "k"), ("z", "j"),
             ("w", "v"), ("aa", "a"), ("ee", "i"), ("oo", "u")]


def latin_to_skeleton(s):
    s = s.lower()
    for a, b in ENG_RULES:
        s = s.replace(a, b)
    return s


def skeleton(s):
    """Consonant skeleton: script-independent, insensitive to vowel spelling."""
    out = []
    for tok in tokens_norm(s):
        if tok.isdigit():
            out.append(tok)
            continue
        lat = dev_to_latin(tok) if any("\u0900" <= c <= "\u097F" for c in tok) else tok
        lat = latin_to_skeleton(lat)
        cons = "".join(c for c in lat if c not in VOWELS and c.isalnum())
        cons = re.sub(r"(.)\1+", r"\1", cons)
        if cons:
            out.append(cons)
    return "".join(out)


def edit_distance(a, b):
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def word_wer(ref, hyp):
    r, h = tokens_norm(ref), tokens_norm(hyp)
    if not r:
        return 0.0, 0, 0
    return edit_distance(r, h) / len(r), edit_distance(r, h), len(r)


def strict_wer(ref, hyp):
    r, h = base_tokens(ref), base_tokens(hyp)
    if not r:
        return 0.0
    return edit_distance(r, h) / len(r)



def normalised_text(s):
    """The text after punctuation, tags, digits and number words are normalised,
    but before the consonant skeleton: what a plain character rate would read."""
    return " ".join(tokens_norm(s))

def phonetic_cer(ref, hyp):
    r, h = skeleton(ref), skeleton(hyp)
    if not r:
        return 0.0
    return edit_distance(r, h) / len(r)


def token_skeleton(tok):
    lat = dev_to_latin(tok) if any("\u0900" <= c <= "\u097F" for c in tok) else tok
    lat = latin_to_skeleton(lat)
    cons = "".join(c for c in lat if c not in VOWELS and c.isalnum())
    return re.sub(r"(.)\1+", r"\1", cons)


def token_match(a, b):
    if a == b:
        return True
    if a.isdigit() or b.isdigit():
        return a == b
    sa, sb = token_skeleton(a), token_skeleton(b)
    if not sa or not sb:
        return a == b
    if sa == sb:
        return True
    if len(sa) >= 4 and len(sb) >= 4 and abs(len(sa) - len(sb)) <= 1:
        return edit_distance(sa, sb) <= 1
    return False


def semantic_wer(ref, hyp):
    """Word error rate where a transliterated word still counts as the same word.

    A token counts as correct if it is identical, or if its consonant skeleton
    matches (so 'account' == 'अकाउंट'). Numbers must match exactly.
    """
    r, h = tokens_norm(ref), tokens_norm(hyp)
    if not r:
        return 0.0, 0, 0
    n, m = len(r), len(h)
    D = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        D[i][0] = i
    for j in range(1, m + 1):
        D[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            sub = 0 if token_match(r[i - 1], h[j - 1]) else 1
            D[i][j] = min(D[i - 1][j] + 1, D[i][j - 1] + 1, D[i - 1][j - 1] + sub)
    return D[n][m] / n, D[n][m], n
