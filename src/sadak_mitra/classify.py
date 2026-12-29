"""Transparent keyword/rule classification for Hindi, Odia and English.

This is deliberately *not* a black-box model. Every decision can be traced to
the matched keywords listed in the result, which matters when a complaint may
be forwarded to a municipal body: a human can see *why* a report was labelled
"pothole, high severity" and correct it.

Input is text. Voice notes plug in one step earlier: run any speech-to-text
(ASR) engine over the audio and pass the transcript here. See README,
"Where ASR plugs in".
"""

from __future__ import annotations

import re
import unicodedata

from .models import Classification

# category -> list of (phrase, weight). Phrases cover English, Hindi in
# Devanagari, Hinglish (Hindi in Latin script), Odia script, and common Odia
# transliteration. Longer, more specific phrases carry more weight.
KEYWORDS: dict[str, list[tuple[str, int]]] = {
    "pothole": [
        ("pothole", 5), ("pot hole", 5), ("crater in the road", 4),
        ("गड्ढा", 5), ("गड्ढे", 5), ("सड़क पर गड्ढा", 6),
        ("gaddha", 5), ("gadha hai", 4), ("sadak par gaddha", 6),
        ("ଗାତ", 5), ("ଖାଲ", 4), ("ରାସ୍ତାରେ ଗାତ", 6),
        ("gata achi", 5), ("rasta re gata", 6), ("khala padichi", 4),
    ],
    "broken_road": [
        ("broken road", 5), ("road is broken", 5), ("damaged road", 4),
        ("road caved in", 5), ("sunken road", 4),
        ("टूटी सड़क", 5), ("सड़क टूट गई", 5), ("सड़क खराब है", 4),
        ("tooti sadak", 5), ("sadak toot gayi", 5), ("sadak kharab hai", 4),
        ("ଭଙ୍ଗା ରାସ୍ତା", 5), ("ରାସ୍ତା ଭାଙ୍ଗିଛି", 5),
        ("bhanga rasta", 5), ("rasta bhangichi", 5), ("rasta kharap", 4),
    ],
    "waterlogging": [
        ("waterlogging", 5), ("water logged", 5), ("flooded road", 5),
        ("water on the road", 4), ("drain overflow", 4),
        ("पानी भरा है", 5), ("जलभराव", 5), ("सड़क पर पानी", 5),
        ("नाला उफन", 4),
        ("pani bhara hai", 5), ("sadak par pani", 5), ("jal bharav", 5),
        ("ପାଣି ଜମିଛି", 5), ("ଜଳ ଜମିଛି", 5), ("ନାଳ ଉପୁଡ଼ିଛି", 4),
        ("pani jamichi", 5), ("jala jamichi", 5), ("nala upudichi", 4),
    ],
    "streetlight": [
        ("street light", 5), ("streetlight", 5), ("light not working", 4),
        ("dark street", 4), ("lamp post", 4),
        ("स्ट्रीट लाइट", 5), ("लाइट नहीं जल रही", 5), ("अंधेरा है", 3),
        ("street light nahi jal rahi", 6), ("light nahi jal rahi", 5),
        ("andhera hai", 3),
        ("ଷ୍ଟ୍ରିଟ୍ ଲାଇଟ୍", 5), ("ଲାଇଟ୍ ଜଳୁନି", 5), ("ଅନ୍ଧାର", 3),
        ("street light jaluni", 6), ("light jaluni", 5), ("andhara achi", 3),
    ],
    "dangerous_crossing": [
        ("dangerous crossing", 6), ("unsafe crossing", 5),
        ("no zebra crossing", 5), ("crossing is dangerous", 6),
        ("खतरनाक क्रॉसिंग", 6), ("क्रॉसिंग खतरनाक", 6),
        ("ज़ेब्रा क्रॉसिंग नहीं", 5),
        ("khatarnak crossing", 6), ("crossing khatarnak hai", 6),
        ("zebra crossing nahi hai", 5),
        ("ବିପଦଜନକ କ୍ରସିଂ", 6), ("କ୍ରସିଂ ବିପଦ", 5),
        ("bipadajanaka crossing", 6), ("crossing bipadajanaka", 6),
    ],
    "wrong_side_driving": [
        ("wrong side driving", 6), ("driving on the wrong side", 6),
        ("wrong side", 4), ("vehicles come from opposite side", 5),
        ("उल्टी दिशा में गाड़ी", 6), ("गलत दिशा", 4), ("रॉन्ग साइड", 5),
        ("wrong side se gaadi", 6), ("ulti disha me gaadi", 6),
        ("galat disha", 4),
        ("ଭୁଲ ପାର୍ଶ୍ୱରେ ଗାଡ଼ି", 6), ("ଭୁଲ ସାଇଡ୍", 5),
        ("bhul side re gadi", 6), ("bhul side", 5),
    ],
    "traffic_jam": [
        ("traffic jam", 5), ("traffic is stuck", 5), ("jammed traffic", 5),
        ("vehicles stuck", 4),
        ("ट्रैफिक जाम", 5), ("जाम लगा है", 5), ("गाड़ियाँ फँसी", 4),
        ("traffic jam hai", 5), ("jam laga hai", 5), ("gaadiyan phansi", 4),
        ("ଟ୍ରାଫିକ୍ ଜାମ୍", 5), ("ଗାଡ଼ି ଅଟକିଛି", 5),
        ("traffic jam achi", 5), ("gadi atakichi", 5),
    ],
    "broken_signal": [
        ("signal not working", 6), ("broken signal", 5),
        ("traffic signal is off", 5), ("signal is broken", 5),
        ("सिग्नल खराब", 5), ("सिग्नल काम नहीं कर रहा", 6),
        ("signal kharab hai", 5), ("signal kaam nahi kar raha", 6),
        ("ସିଗନାଲ ଖରାପ", 5), ("ସିଗନାଲ କାମ କରୁନି", 6),
        ("signal kharap", 5), ("signal kama karuni", 6),
    ],
    "garbage_blocking_road": [
        ("garbage on the road", 6), ("garbage blocking", 6),
        ("waste dumped on road", 5), ("trash heap", 4),
        ("सड़क पर कचरा", 6), ("कचरा फैला है", 4), ("कूड़े का ढेर", 5),
        ("sadak par kachra", 6), ("kachra phaila hai", 4),
        ("koode ka dher", 5),
        ("ରାସ୍ତାରେ ଅଳିଆ", 6), ("ଆବର୍ଜନା", 4), ("ଅଳିଆ ଗଦା", 5),
        ("rasta re alia", 6), ("alia gada", 5), ("abardhana", 4),
    ],
}

BASE_SEVERITY: dict[str, int] = {
    "dangerous_crossing": 55,
    "wrong_side_driving": 55,
    "pothole": 45,
    "broken_signal": 45,
    "broken_road": 40,
    "waterlogging": 40,
    "traffic_jam": 30,
    "streetlight": 30,
    "garbage_blocking_road": 25,
    "other": 20,
}

# Urgency boosters: (phrase, points, reason)
URGENCY: list[tuple[str, int, str]] = [
    ("accident", 25, "accident mentioned"),
    ("दुर्घटना", 25, "accident mentioned"),
    ("ଦୁର୍ଘଟଣା", 25, "accident mentioned"),
    ("durghatana", 25, "accident mentioned"),
    ("gir gaya", 20, "someone fell"),
    ("गिर गया", 20, "someone fell"),
    ("पड़िଗଲା", 20, "someone fell"),
    ("padigala", 20, "someone fell"),
    ("injured", 20, "injury mentioned"),
    ("घायल", 20, "injury mentioned"),
    ("ଆହତ", 20, "injury mentioned"),
    ("khatarnak", 15, "described as dangerous"),
    ("खतरनाक", 15, "described as dangerous"),
    ("dangerous", 15, "described as dangerous"),
    ("ବିପଦ", 15, "described as dangerous"),
    ("bipada", 15, "described as dangerous"),
    ("turant", 10, "urgent wording"),
    ("तुरंत", 10, "urgent wording"),
    ("urgent", 10, "urgent wording"),
    ("immediately", 10, "urgent wording"),
    ("ତୁରନ୍ତ", 10, "urgent wording"),
    ("andhera", 10, "darkness increases risk"),
    ("अंधेरा", 10, "darkness increases risk"),
    ("ଅନ୍ଧାର", 10, "darkness increases risk"),
    ("barish", 8, "rain makes it worse"),
    ("बारिश", 8, "rain makes it worse"),
    ("rain", 8, "rain makes it worse"),
    ("ବର୍ଷା", 8, "rain makes it worse"),
    ("barsa", 8, "rain makes it worse"),
    ("roz", 8, "happens daily"),
    ("रोज़", 8, "happens daily"),
    ("every day", 8, "happens daily"),
    ("daily", 8, "happens daily"),
    ("ପ୍ରତିଦିନ", 8, "happens daily"),
    ("pratidina", 8, "happens daily"),
    ("bahut bada", 10, "described as very large"),
    ("बहुत बड़ा", 10, "described as very large"),
    ("very big", 10, "described as very large"),
    ("bahut bada gata", 10, "described as very large"),
]

VULNERABLE_KEYWORDS: list[str] = [
    "school", "स्कूल", "ସ୍କୁଲ", "bidyalaya", "विद्यालय",
    "hospital", "अस्पताल", "ଡାକ୍ତରଖାନା", "daktarakhana",
    "bacche", "बच्चे", "children", "ପିଲା", "pila mane",
    "buzurg", "बुज़ुर्ग", "elderly", "ବୃଦ୍ଧ",
    "bus stand", "बस स्टैंड", "ବସ୍ ଷ୍ଟାଣ୍ଡ",
]

HINGLISH_MARKERS = {
    "hai", "nahi", "mein", "me", "par", "ke", "ka", "ki", "se", "aur",
    "bahut", "gaadi", "sadak", "paas", "saamne", "roz", "turant",
}
ODIA_TRANSLIT_MARKERS = {
    "achi", "nahin", "re", "paakhare", "saamna re", "jamichi", "jaluni",
    "bhangichi", "atakichi", "karuni", "gadi", "rasta", "pani",
}

_LOCATION_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\bnear\s+([A-Za-z][\w' -]{2,40})", re.IGNORECASE),
    re.compile(r"\bopposite\s+([A-Za-z][\w' -]{2,40})", re.IGNORECASE),
    re.compile(r"([\w' -]{2,40}?)\s+ke\s+(?:paas|samne|saamne)\b", re.IGNORECASE),
    re.compile(r"([\w' -]{2,40}?)\s+(?:paakhare|pakha re|saamna re)\b", re.IGNORECASE),
    re.compile(r"([\u0900-\u097F ]{2,40}?)\s+के\s+(?:पास|सामने)"),
    re.compile(r"([\u0B00-\u0B7F ]{2,40}?)\s+(?:ପାଖରେ|ସାମ୍ନାରେ)"),
    re.compile(
        r"\b([\w' -]{2,40}?(?:chowk|chauraha|crossing|bus stand|market|"
        r"school|hospital|mandir|temple|bridge|pul))\b",
        re.IGNORECASE,
    ),
]

_TIME_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\b\d{1,2}(?::\d{2})?\s*(?:am|pm|baje)\b", re.IGNORECASE),
    re.compile(
        r"\b(?:subah|shaam|sham|raat|dopahar|aaj|kal|morning|evening|night|"
        r"today|yesterday|sakalu|sandhya|rati|aji|kali)\b",
        re.IGNORECASE,
    ),
    re.compile(r"(?:सुबह|शाम|रात|दोपहर|आज|कल)"),
    re.compile(r"(?:ସକାଳ|ସନ୍ଧ୍ୟା|ରାତି|ଆଜି|କାଲି)"),
]


def normalize(text: str) -> str:
    """Lowercase + NFC-normalise so script variants match consistently."""
    return unicodedata.normalize("NFC", text).strip().lower()


def detect_language(text: str) -> str:
    devanagari = sum(1 for ch in text if "\u0900" <= ch <= "\u097F")
    odia = sum(1 for ch in text if "\u0B00" <= ch <= "\u0B7F")
    latin_words = set(re.findall(r"[a-z']+", normalize(text)))
    if devanagari and odia:
        return "mixed"
    if devanagari:
        return "hi"
    if odia:
        return "or"
    hinglish = len(latin_words & HINGLISH_MARKERS)
    odia_translit = len(latin_words & ODIA_TRANSLIT_MARKERS)
    if hinglish and odia_translit:
        return "mixed"
    if hinglish >= 2:
        return "hinglish"
    if odia_translit >= 2:
        return "odia_translit"
    if latin_words:
        return "en"
    return "unknown"


def extract_location_hints(text: str) -> list[str]:
    hints: list[str] = []
    for pattern in _LOCATION_PATTERNS:
        for match in pattern.finditer(text):
            hint = match.group(1).strip(" ,.-")
            # Drop leading filler words captured from sentence starts.
            hint = re.sub(
                r"^(?:there is|there are|a|an|the|yeh|ye|is|us)\s+",
                "",
                hint,
                flags=re.IGNORECASE,
            ).strip()
            if len(hint) >= 3 and hint.lower() not in {h.lower() for h in hints}:
                hints.append(hint)
    return hints[:5]


def extract_time_hints(text: str) -> list[str]:
    hints: list[str] = []
    for pattern in _TIME_PATTERNS:
        for match in pattern.finditer(text):
            value = match.group(0).strip()
            if value.lower() not in {h.lower() for h in hints}:
                hints.append(value)
    return hints[:5]


def severity_label(score: int) -> str:
    if score >= 80:
        return "critical"
    if score >= 60:
        return "high"
    if score >= 40:
        return "medium"
    return "low"


def classify(text: str) -> Classification:
    """Classify one report text (typed or a voice-note transcript)."""
    if not text or not text.strip():
        raise ValueError("report text must not be empty")
    norm = normalize(text)

    scores: dict[str, int] = {}
    matched: dict[str, list[str]] = {}
    for category, phrases in KEYWORDS.items():
        total = 0
        hits: list[str] = []
        for phrase, weight in phrases:
            if normalize(phrase) in norm:
                total += weight
                hits.append(phrase)
        if total:
            scores[category] = total
            matched[category] = hits

    explanation: list[str] = []
    if scores:
        category = max(scores, key=lambda c: scores[c])
        total_weight = sum(scores.values())
        confidence = round(scores[category] / total_weight, 3)
        matched_keywords = matched[category]
        explanation.append(
            f"category '{category}' from keywords: {', '.join(matched_keywords)}"
        )
        others = {c: s for c, s in scores.items() if c != category}
        if others:
            explanation.append(
                "also matched: "
                + ", ".join(f"{c} ({s})" for c, s in sorted(others.items()))
            )
    else:
        category = "other"
        confidence = 0.0
        matched_keywords = []
        explanation.append("no known road-problem keywords matched; labelled 'other'")

    severity = BASE_SEVERITY[category]
    explanation.append(f"base severity {severity} for '{category}'")

    seen_reasons: set[str] = set()
    for phrase, points, reason in URGENCY:
        if normalize(phrase) in norm and reason not in seen_reasons:
            severity += points
            seen_reasons.add(reason)
            explanation.append(f"+{points}: {reason} ('{phrase}')")

    vulnerable = any(normalize(k) in norm for k in VULNERABLE_KEYWORDS)
    if vulnerable:
        severity += 12
        explanation.append("+12: near school/hospital/children/elderly or bus stand")

    severity = max(0, min(100, severity))
    return Classification(
        category=category,
        confidence=confidence,
        language=detect_language(text),
        severity_score=severity,
        severity_label=severity_label(severity),
        matched_keywords=matched_keywords,
        location_hints=extract_location_hints(text),
        time_hints=extract_time_hints(text),
        vulnerable_location=vulnerable,
        explanation=explanation,
    )
