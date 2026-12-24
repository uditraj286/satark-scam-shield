"""Input cleaner: normalise text, guess the language, mask personal details.

Every character of the masked text remembers where it came from in the original
message, so the web page can highlight the right words.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

# Invisible characters that scammers put inside words to dodge filters.
_INVISIBLE = {0x00AD, 0x200B, 0x200C, 0x200D, 0x200E, 0x200F, 0x2060, 0xFEFF}


@dataclass
class Cleaned:
    text: str                       # normalised text (still has personal details)
    index: list[int]                # text[i] came from original[index[i]]
    masked: str                     # safe text for the classifier and the LLM
    language: str                   # "en", "hi" or "hinglish"
    masks: dict[str, int] = field(default_factory=dict)

    def original_span(self, start: int, end: int) -> tuple[int, int]:
        """Map a span of `text` back to the original message."""
        return self.index[start], self.index[end - 1] + 1


def normalise(raw: str) -> tuple[str, list[int]]:
    chars: list[str] = []
    index: list[int] = []
    for i, ch in enumerate(raw):
        if ord(ch) in _INVISIBLE:
            continue
        for out in unicodedata.normalize("NFKC", ch):
            chars.append(" " if out in "\r\n\t\u00a0" else out)
            index.append(i)
    return "".join(chars), index


# ---------------------------------------------------------------- language
_HINGLISH = set("""
aap aapka aapke aapki aapko apna apne apni hai hain hoga hogi honge tha thi ho hua hui
karo kare karein karen karna karke kariye kijiye kar raha rahe rahi rha rhe liye nahi nahin
nhi mat ka ki ke ko se mein mai main par aur ya yeh ye woh wo kya kyun kab kaise kahan abhi
turant jaldi kal aaj warna varna bhai behen beta mummy papa ji namaste paisa paise rupaye
rupay khata bijli gaya gayi gaye jayega jayegi jaega bhej bhejo bhejein bhejna batao batayein
batana dijiye dein diya mil milega mila lag laga bol sirf kisi koi hum humare hamare mera
meri mere tum tumhara tera sath saath ghar kripya dhanyavaad dhanyawad agar toh sab kuch bahut
""".split())
_ENGLISH_CLASH = {"main", "ho", "par", "se", "ye", "ya", "ka", "sab", "lag", "mat", "bol", "ko", "ki", "ke"}


def detect_language(text: str) -> str:
    text = URL_RE.sub(" ", text)
    deva = len(re.findall(r"[\u0900-\u097F]", text))
    latin = len(re.findall(r"[A-Za-z]", text))
    if deva and deva >= 0.3 * (deva + latin):
        return "hi"
    words = re.findall(r"[a-z]+", text.lower())
    hits = [w for w in words if w in _HINGLISH]
    strong = [w for w in hits if w not in _ENGLISH_CLASH]
    if words and strong and len(hits) >= 2 and (len(hits) / len(words) >= 0.08 or len(strong) >= 3):
        return "hinglish"
    if len(words) <= 4 and strong:
        return "hinglish"
    return "en"


# ---------------------------------------------------------------- masking
_TLD = (r"(?:com|in|net|org|info|co|io|xyz|top|online|site|club|shop|store|live|link|click|app|me|"
        r"ly|gl|at|to|cc|biz|ru|tk|ml|cf|ga|gq|pw|icu|vip|win|work|loan|support|help|ink|page|dev|"
        r"cfd|sbs|buzz|fun|space|website|tech|pro|us|uk|gd|gov|edu|bank|ai)")
URL_RE = re.compile(
    rf"(?:https?\s?:\s?//|www\.)[^\s<>\"']+|(?<![@\w.])(?:[a-z0-9-]+\.)+{_TLD}\b(?:/[^\s<>\"']*)?", re.I)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_UPI = re.compile(r"(?<!\w)[\w.-]{2,}@[a-z]{2,}\b(?!\.)", re.I)
_PHONE = re.compile(
    r"(?<![\w.])(?:\+?91[\s-]?|0)?[6-9]\d{4}[\s-]?\d{5}(?!\w)|(?<!\w)\+\d{1,3}[\s-]?\d{6,12}(?!\w)"
    r"|(?<!\w)1[89]00[\s-]?\d{2,4}[\s-]?\d{3,4}(?:[\s-]?\d{1,4})?(?!\w)")
_PAN = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
_AADHAAR = re.compile(r"(?<!\d)\d{4}[\s-]\d{4}[\s-]\d{4}(?![\s-]?\d)")
_CARD = re.compile(r"(?<!\d)\d{4}[\s-]\d{4}[\s-]\d{4}[\s-]\d{4}(?!\d)")
_ACCOUNT = re.compile(r"(?<!\w)(?:[xX*]{2,}[\s-]?\d{2,6}|(?<!\w)\d{9,18}(?!\w))(?!\w)")
_LONG_DIGITS = re.compile(r"\d{9,}")  # safety net for numbers glued to letters
_OTP_WORD = re.compile(r"\botp\b|one[\s-]?time|passcode|password|verification code|\bcode\b|\bpin\b|ओटीपी|पासवर्ड|पिन\b|कोड", re.I)
_CODE = re.compile(r"(?<![\w.,/₹-])\d{4,8}(?![\w/]|[.,]\d)")
_MONEY_BEFORE = re.compile(r"(?:rs\.?|inr|₹|रु\.?|रुपये|\$|£)\s*$", re.I)
_MONEY_AFTER = re.compile(r"^\s*(?:/-|rs\b|rupees|rupaye|rupay|रुपये|रुपए|रु\b|lakh|crore|लाख|करोड़)", re.I)
_NOT_NAME = (r"(?:customer|user|sir|madam|ma'?am|consumer|member|parents?|students?|candidate|applicant|"
             r"winner|friend|all|account|card|valued|subscriber|sbi|hdfc|icici|axis|grahak|upbhokta|"
             r"team|client|citizen|taxpayer|employee|guest|passenger|player|holder|mr|mrs|ms|dr)\b")
_NAME = re.compile(
    rf"(?:\b(?i:dear|mr\.?|mrs\.?|ms\.?|dr\.?|shri|smt\.?|namaste|hello|hi)\s+)(?!(?i:{_NOT_NAME}))([A-Z][a-z]{{2,}}(?:\s[A-Z][a-z]{{2,}})?)(?=\s*(?:,|!|ji\b|जी))"
    r"|(?:प्रिय|श्री|श्रीमती)\s+(?!ग्राहक|उपभोक्ता|अभिभावक|उपयोगकर्ता|सदस्य|छात्र|महोदय|नागरिक|विजेता|खाताधारक)([\u0900-\u097F]{2,})(?=\s*(?:,|जी|!))")


def find_personal(text: str) -> list[tuple[int, int, str]]:
    """Return non-overlapping (start, end, tag) spans, most specific first."""
    spans: list[tuple[int, int, str]] = []

    def add(s: int, e: int, tag: str) -> None:
        if s < e and all(e <= a or s >= b for a, b, _ in spans):
            spans.append((s, e, tag))

    for m in URL_RE.finditer(text):
        end = m.end()
        while end > m.start() and text[end - 1] in ".,;:!?)।":
            end -= 1
        add(m.start(), end, "<URL>")
    for rx, tag in ((_EMAIL, "<EMAIL>"), (_UPI, "<UPI>"), (_CARD, "<ACCOUNT>"), (_AADHAAR, "<ID>"),
                    (_PAN, "<ID>"), (_PHONE, "<PHONE>"), (_ACCOUNT, "<ACCOUNT>"), (_LONG_DIGITS, "<PHONE>")):
        for m in rx.finditer(text):
            add(m.start(), m.end(), tag)
    if _OTP_WORD.search(text):
        for m in _CODE.finditer(text):
            near = text[max(0, m.start() - 60): m.end() + 60]
            if (_OTP_WORD.search(near) and not _MONEY_BEFORE.search(text[: m.start()])
                    and not _MONEY_AFTER.search(text[m.end():])):
                add(m.start(), m.end(), "<OTP>")
    for m in _NAME.finditer(text):
        g = 1 if m.group(1) else 2
        add(m.start(g), m.end(g), "<NAME>")
    return sorted(spans)


def clean(raw: str) -> Cleaned:
    text, index = normalise(raw)
    out, masks, pos = [], {}, 0
    for s, e, tag in find_personal(text):
        out += [text[pos:s], tag]
        masks[tag] = masks.get(tag, 0) + 1
        pos = e
    out.append(text[pos:])
    masked = re.sub(r"\s+", " ", "".join(out)).strip()
    return Cleaned(text, index, masked, detect_language(text), masks)
