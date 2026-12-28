import io
import re
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path
import cv2
import numpy as np
import pillow_avif  # enables .avif images saved as .jpg
import pytesseract
from PIL import Image, ImageOps
from .models import Shop

PHOTOS = Path(__file__).parent / "shop_photos"
orb = cv2.ORB_create(2000)


def load(file):
    if hasattr(file, "read"):
        file.seek(0)
        source = io.BytesIO(file.read())
    else:
        source = file
    image = ImageOps.exif_transpose(Image.open(source)).convert("L")
    image.thumbnail((1600, 1600))
    return image


def features(image):
    small = image.copy()
    small.thumbnail((1000, 1000))
    return orb.detectAndCompute(np.array(small), None)


@lru_cache(maxsize=500)
def reference(path, modified):
    return features(load(path))


def read_words(image):
    if image.width < 1200:
        image = image.resize((image.width * 2, image.height * 2))
    contrast = ImageOps.autocontrast(image, cutoff=2)
    try:
        text = " ".join(
            pytesseract.image_to_string(v, config="--psm 11")
            for v in (contrast, ImageOps.invert(contrast))
        )
    except Exception:
        return set()
    return set(re.findall(r"[a-z]{3,}", text.lower()))


def text_score(name, words):
    if not words:
        return 0.0
    parts = name.lower().split()
    return sum(
        max((SequenceMatcher(None, p, w).ratio() for w in words), default=0)
        for p in parts
    ) / len(parts)


def visual_score(query, shop_name):
    points, desc = query
    folder = PHOTOS / shop_name
    if not folder.is_dir():
        return 0
    best = 0
    for path in folder.iterdir():
        if path.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp", ".avif"}:
            continue
        try:
            ref_points, ref_desc = reference(str(path), path.stat().st_mtime)
        except Exception:
            continue
        if desc is None or ref_desc is None or len(ref_desc) < 2:
            continue
        pairs = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(desc, ref_desc, k=2)
        good = [
            p[0]
            for p in pairs
            if len(p) == 2 and p[0].distance < 0.75 * p[1].distance
        ]
        if len(good) < 12:
            continue
        src = np.float32([points[m.queryIdx].pt for m in good])
        dst = np.float32([ref_points[m.trainIdx].pt for m in good])
        _, mask = cv2.findHomography(src, dst, cv2.RANSAC, 5.0)
        if mask is not None:
            best = max(best, int(mask.sum()))
    return best


def winner(scores, minimum, margin):
    ranked = sorted(scores, key=scores.get, reverse=True)
    if not ranked or scores[ranked[0]] < minimum:
        return None
    if len(ranked) > 1 and scores[ranked[0]] - scores[ranked[1]] < margin:
        return None
    return ranked[0]


def identify(file):
    image = load(file)
    words, query = read_words(image), features(image)
    shops = list(Shop.objects.all())
    text = {s: text_score(s.name, words) for s in shops}
    visual = {s: visual_score(query, s.name) for s in shops}
    picks = {winner(text, 0.8, 0.08), winner(visual, 25, 10)} - {None}
    if len(picks) == 1:
        return picks.pop(), []
    likely = [s for s in shops if text[s] >= 0.55 or visual[s] >= 15]
    likely.sort(key=lambda s: (visual[s], text[s]), reverse=True)
    return None, [s.name for s in likely[:3]]