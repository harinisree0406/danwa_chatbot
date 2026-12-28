import re
import spacy
from spacy.matcher import PhraseMatcher
from spacy.util import filter_spans

nlp = spacy.load("en_core_web_md")

EXAMPLES = {   # used only when no keyword matches
    "find_shops": ["where can I eat", "places to get food around here"],
    "menu": ["what do they serve", "what can I eat there"],
    "greeting": ["good morning", "good evening"],
}
NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}

def preprocess(text):
    doc = nlp(text.lower())
    return [t for t in doc if not (t.is_punct or t.is_space)]

def content(text):
    return nlp(" ".join(t.lemma_ for t in preprocess(text) if not t.is_stop))

def find_names(doc, names, short=False):
    matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
    for name in names:
        variants = [name, name + "s"] + ([name.split()[0]] if short else [])
        matcher.add(name, [nlp.make_doc(v) for v in variants])
    spans = filter_spans(matcher(doc, as_spans=True))
    return spans[0].label_ if spans else None

def detect_intent(text, words):
    has = lambda *keys: any(k in words for k in keys)
    if has("add"): return "add_to_cart"
    if has("cart") and has("clear", "empty"): return "clear_cart"
    if has("cart", "total", "bill"): return "view_cart"
    if has("order", "buy"): return "add_to_cart"
    if has("price", "cost", "rate") or "how much" in text: return "price"
    if has("menu", "item", "food", "dish", "veg", "vegetarian"): return "menu"
    if has("shop", "restaurant", "bakery", "hotel", "near", "nearby", "find"):
        return "find_shops"
    if has("help") or "what can you do" in text: return "help"
    if has("thank", "thanks"): return "thanks"
    if has("bye", "goodbye"): return "goodbye"
    if has("hi", "hello", "hey", "vanakkam"): return "greeting"
    return None

def similar_intent(text):
    query = content(text)
    if not query.vector_norm:
        return "unknown"
    score, intent = max(
        (query.similarity(content(example)), name)
        for name, examples in EXAMPLES.items() for example in examples
    )
    return intent if score >= 0.8 else "unknown"

def understand(text, shop_names, item_names):
    text = text.lower().strip()
    doc = nlp(text)
    words = {t.text for t in doc} | {t.lemma_ for t in doc}

    price_pattern = r"(?:under|below|less than)\s*(?:rs\.?|₹)?\s*(\d+)"
    price = re.search(price_pattern, text)

    quantity = 1
    for t in nlp(re.sub(price_pattern, "", text)):
        if t.text.isdigit() or t.text in NUMBERS:
            quantity = NUMBERS.get(t.text) or int(t.text)
            break

    veg = None
    if re.search(r"non[\s-]?veg", text):
        veg = False
    elif re.search(r"\bveg(etarian)?\b", text):
        veg = True

    shop = find_names(doc, shop_names, short=True)
    item = find_names(doc, item_names)
    intent = detect_intent(text, words)

    if intent is None:
        if item: intent = "price"
        elif shop or price or veg is not None: intent = "menu"
        else: intent = similar_intent(text)
    elif intent == "find_shops" and item:
        intent = "price"

    return {"intent": intent, "shop": shop, "item": item, "veg": veg,
            "quantity": max(quantity, 1),
            "max_price": int(price.group(1)) if price else None}