"""Bring reference and ASR text to one form before word alignment.

Filled pauses that count become the tokens UM and UH below. A backchannel
"uh huh" keeps the plain word "uh", so it can never match a filled pause.
"""

from __future__ import annotations

import re

from num2words import num2words

UM, UH = "<um>", "<uh>"
FILLERS = {UM, UH}

_REFERENCE_FORMS = {"um": UM, "uh": UH, "uhh": UH}
# Long spellings such as "ummm" are reduced to these forms first.
_OUTPUT_FORMS = {"um": UM, "uhm": UM, "erm": UM, "uh": UH, "er": UH}
_BACKCHANNEL_NEXT = {"huh", "oh"}

_IRREGULAR = {
    "won't": "will not", "can't": "can not", "cannot": "can not", "shan't": "shall not",
    "gonna": "going to", "wanna": "want to", "gotta": "got to", "ok": "okay",
    "'cause": "because", "cos": "because", "'em": "them",
}
_SUFFIXES = (("n't", " not"), ("'re", " are"), ("'ve", " have"), ("'ll", " will"), ("'m", " am"))
_CURRENCY = {"$": "dollars", "£": "pounds", "€": "euros"}


def _number(match: re.Match) -> str:
    symbol, digits, ordinal = match.group("symbol"), match.group("digits"), match.group("ordinal")
    plain = digits.replace(",", "")
    if ordinal:
        spoken = num2words(int(float(plain)), to="ordinal")
    elif re.fullmatch(r"(1[1-9]|20)\d\d", digits) and not symbol:
        spoken = num2words(int(plain), to="year")
    elif "." in plain:
        spoken = num2words(float(plain))
    else:
        spoken = num2words(int(plain))
    # num2words writes "one hundred and five"; speech and references vary on "and".
    spoken = spoken.replace(" and ", " ").replace("-", " ").replace(",", "")
    return f" {spoken} {_CURRENCY.get(symbol, '')} "


def _spell_numbers(text: str) -> str:
    text = re.sub(r"(\d{1,2}):(\d{2})\b", lambda m: m[1] if m[2] == "00" else f"{m[1]} {m[2]}", text)
    text = re.sub(r"(\d)\s*%", r"\1 percent", text)
    text = re.sub(r"\b(\d+)s\b", r"\1 s", text)
    return re.sub(
        r"(?P<symbol>[$£€])?(?P<digits>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(?P<ordinal>st|nd|rd|th)?",
        _number, text,
    )


def _split(text: str) -> list[str]:
    text = text.lower().replace("\u2019", "'").replace("\u2018", "'")
    text = _spell_numbers(text)
    text = re.sub(r"[-\u2010-\u2015/\u2026]", " ", text)
    words = []
    for raw in re.sub(r"[^\w' ]", " ", text).split():
        word = _IRREGULAR.get(raw) or _IRREGULAR.get(raw.strip("'")) or raw
        if word == raw:
            for suffix, full in _SUFFIXES:
                if raw.endswith(suffix) and len(raw) > len(suffix):
                    word = raw[: -len(suffix)] + full
                    break
        words += [w for w in (part.replace("'", "") for part in word.split()) if w]
    return words


def _mark_fillers(words: list[str], forms: dict[str, str]) -> list[str]:
    out = []
    for i, word in enumerate(words):
        filler = forms.get(word)
        if filler == UH and i + 1 < len(words) and words[i + 1] in _BACKCHANNEL_NEXT:
            filler = None
        out.append(filler or word)
    return out


def reference_tokens(text: str) -> list[str]:
    """EdAcc transcript to tokens. Tags such as <LAUGH> are dropped."""
    return _mark_fillers(_split(re.sub(r"<[^>]*>", " ", text)), _REFERENCE_FORMS)


def output_tokens(text: str) -> list[str]:
    """Raw ASR output to tokens. [um] and [uh] are kept, other event tags are dropped."""
    text = re.sub(r"\[\s*(u+h*m+|u+h+|e+r+m*)\s*\]", r" \1 ", text, flags=re.IGNORECASE)
    text = re.sub(r"\[[^\]]*\]|\([^)]*\)|<[^>]*>", " ", text)
    words = []
    for word in _split(text):
        short = re.sub(r"(.)\1+", r"\1", word)
        words.append(short if short in _OUTPUT_FORMS and re.fullmatch(r"u+h*m+|u+h+|e+r+m*", word) else word)
    return _mark_fillers(words, _OUTPUT_FORMS)
