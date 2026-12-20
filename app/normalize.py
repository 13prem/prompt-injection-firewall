"""Normalization layer: undo common obfuscation before rules run."""
import base64
import re
import unicodedata

ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff\u00ad"), None)

# Common Cyrillic/Greek lookalikes -> Latin
HOMOGLYPHS = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "х": "x", "у": "y",
    "і": "i", "ѕ": "s", "ԁ": "d", "ο": "o", "α": "a", "ε": "e", "ρ": "p",
})

LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})

B64_RE = re.compile(r"(?:[A-Za-z0-9+/]{16,}={0,2})")


def _decode_base64_chunks(text: str) -> list[str]:
    out = []
    for chunk in B64_RE.findall(text):
        try:
            decoded = base64.b64decode(chunk + "=" * (-len(chunk) % 4), validate=True).decode("utf-8")
        except Exception:
            continue
        if decoded.isprintable() and len(decoded) >= 8:
            out.append(decoded)
    return out


def _clean(text: str, homoglyphs: bool = True) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = text.translate(ZERO_WIDTH)
    if homoglyphs:
        text = text.translate(HOMOGLYPHS)
    return re.sub(r"\s+", " ", text).lower().strip()


def normalize(text: str) -> list[tuple[str, str]]:
    """Return labelled text variants to scan.

    cleaned  : NFKC, zero-width removed, lookalikes mapped to Latin
    native   : same but lookalikes NOT mapped (keeps Russian etc. intact)
    deleet   : cleaned + leetspeak undone
    decoded  : base64 payloads found inside the text
    """
    cleaned = _clean(text)
    variants = [("cleaned", cleaned), ("native", _clean(text, homoglyphs=False)),
                ("deleet", cleaned.translate(LEET))]
    variants += [("decoded", _clean(d)) for d in _decode_base64_chunks(text)]
    seen, out = set(), []
    for label, v in variants:
        if (label, v) not in seen:
            seen.add((label, v))
            out.append((label, v))
    return out