import re
from difflib import get_close_matches
from .models import Shop, MenuItem
from .nlp import nlp

FIXES = {   # add every mistake you notice during testing
    r"\b(dosai|dhosa|thosai)\b": "dosa",
    r"\bidly\b": "idli",
    r"\b(briyani|biriyani|biriani)\b": "biryani",
    r"\bpanner\b": "paneer",
    r"\b(my|show) (card|kart)\b": r"\1 cart",
    r"\badd (to|too)\b(?! (my |the )?cart)": "add two",
    r"\badd for\b": "add four",
}
SHORT = {"dosa": "masala dosa", "biryani": "chicken biryani", "kulcha": "butter kulcha"}
COMMANDS = ("add order show menu price cost cart total clear empty shop shops find "
            "nearby restaurant bakery under below veg vegetarian help hello thanks").split()

def names():
    return {n.lower() for model in (Shop, MenuItem)
            for n in model.objects.values_list("name", flat=True)}

def correct(text, vocab):
    text = text.lower().strip()
    for pattern, fixed in FIXES.items():
        text = re.sub(pattern, fixed, text)
    words = []
    for word in text.split():
        if len(word) >= 4 and word not in vocab and not nlp.vocab[word].is_stop:
            word = next(iter(get_close_matches(word, vocab, n=1, cutoff=0.8)), word)
        words.append(word)
    text = " ".join(words)
    return re.sub(r"(^|\b(?:add|order|buy|of|one|two|three|four|five|\d+) )"
                  r"(dosa|biryani|kulcha)s?\b",
                  lambda m: m[1] + SHORT[m[2]], text)

def best_transcript(options):
    known = names()
    vocab = sorted(set(COMMANDS) | {w for n in known for w in n.split()})

    def score(text):
        return (sum(w in vocab for w in text.split())
                + 3 * sum(n in text for n in known))

    return max((correct(o, vocab) for o in options), key=score)