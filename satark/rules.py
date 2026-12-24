"""Red-flag rules. Patterns and weights live in config/rules.yaml."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .cleaner import URL_RE, Cleaned, clean

CONFIG = Path(__file__).resolve().parents[1] / "config"

_NEG = r"(?:\bnot\b|n['’]t\b|\bnever\b|\bno\b|\bna\b|\bnahi?n?\b|\bmat\b|\bnhi\b|(?<!\S)न(?!\S)|(?<!\S)ना(?!\S)|नहीं|(?<!\S)मत(?!\S)|कभी न)"
_NEG_INSIDE = re.compile(_NEG, re.I)
# No comma allowed in between: in "kisi ko mat batana, OTP bhejo" the "mat" is not about the OTP.
_NEG_BEFORE = re.compile(_NEG + r"[^,.;:!?।]{0,20}$", re.I)
# "OTP bhejo, nahi to khata band" means "or else", so it is not a "do not".
_NEG_AFTER = re.compile(r"^\s*(?:\w+\s|करने (?:के लिए|को) )?" + _NEG + r"(?!\s+(?:to|toh|तो)(?!\S))", re.I)


@dataclass
class Flag:
    id: str
    weight: float
    label: dict[str, str]
    why: dict[str, str]
    type: str | None = None
    spans: list[tuple[int, int]] = field(default_factory=list)  # in the original message


class Rules:
    def __init__(self, path: Path = CONFIG / "rules.yaml"):
        cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
        self.links = cfg["links"]
        macros = cfg["macros"]

        def compile_(p: str) -> re.Pattern:
            for name, value in macros.items():
                p = p.replace("{" + name + "}", value)
            return re.compile(p, re.I)

        self.rules = [dict(r, patterns=[compile_(p) for p in r["patterns"]],
                           not_near=compile_(r["not_near"]) if "not_near" in r else None) for r in cfg["rules"]]
        h = cfg["hand_over"]
        self.hand_over = {k: compile_(h[k]) for k in ("secret", "in_person", "only_code")}
        self.only_to_me = [compile_(p) for p in h["only_to_me"]]
        self.hand_over_score = h["score_at_least"]
        b = cfg["money_and_identity"]
        self.money, self.identity, self.both_score = compile_(b["money"]), compile_(b["identity"]), b["score_at_least"]
        self.advice = {k: [compile_(p) for p in cfg["advice"][k]] for k in ("says", "spoiled_by")}

    def check(self, msg: Cleaned) -> list[Flag]:
        text, flags = msg.text, []
        for r in self.rules:
            spans = [m.span() for p in r["patterns"] for m in p.finditer(text) if self._keep(r, text, m)]
            if r["id"] == "secret_ask":
                spans += self._only_to_me(text)
            if spans:
                flags.append(self._flag(r["id"], r, spans, msg))
        good_links, bad_links = [], []
        for m in URL_RE.finditer(text):
            (bad_links if self.is_bad_link(m.group()) else good_links).append(m.span())
        if bad_links:
            flags.append(self._flag("bad_link", self.links["bad_link"], bad_links, msg))
        elif good_links:
            flags.append(self._flag("plain_link", self.links["plain_link"], good_links, msg))
        return sorted(flags, key=lambda f: -f.weight)

    def _only_to_me(self, text: str) -> list[tuple[int, int]]:
        """ "Tell nobody your OTP, only me": still a request, so the "do not" must not switch it off."""
        if self.hand_over["in_person"].search(text):
            return []
        return [m.span() for p in self.only_to_me for m in p.finditer(text)]

    def asks_for_secret(self, msg: Cleaned) -> bool:
        """It tells the reader to hand over a password, PIN, CVV or one-time code (not a code given at the door)."""
        if self._only_to_me(msg.text):
            return True
        rule, h = next(r for r in self.rules if r["id"] == "secret_ask"), self.hand_over
        for p in rule["patterns"]:
            for m in p.finditer(msg.text):
                if h["secret"].search(m.group()) and self._keep(rule, msg.text, m):
                    beyond_code = h["secret"].search(h["only_code"].sub(" ", msg.text[m.start(): m.end() + 40]))
                    if beyond_code or not h["in_person"].search(msg.text):
                        return True
        return False

    def asks_for_money_and_identity(self, msg: Cleaned) -> bool:
        """One sentence asks for a bank or card number together with PAN, Aadhaar, birth date or phone number."""
        rule = next(r for r in self.rules if r["id"] == "personal_info")
        for p in rule["patterns"]:
            for m in p.finditer(msg.text):
                if self._keep(rule, msg.text, m):
                    start = max(msg.text.rfind(c, 0, m.start()) for c in ".!?।\n") + 1
                    sentence = re.split(r"[.!?।\n]", msg.text[start:], maxsplit=1)[0]
                    if self.money.search(sentence) and self.identity.search(sentence):
                        return True
        return False

    def least_score(self, msg: Cleaned) -> int:
        """Some requests are a scam whatever the classifier thinks. 0 means no such request."""
        if self.asks_for_secret(msg):
            return self.hand_over_score
        return self.both_score if self.asks_for_money_and_identity(msg) else 0

    def without_advice(self, msg: Cleaned) -> str | None:
        """The message without its safety advice. None if there is none, or if it gives a link, phone or email."""
        if URL_RE.search(msg.text) or any(t in msg.masked for t in ("<PHONE>", "<EMAIL>", "<UPI>")):
            return None
        parts = re.split(r"(?<=[.!?।;])\s+", msg.text)
        rest = [p for p in parts if not self._is_advice(p)]
        return " ".join(rest) if len(rest) < len(parts) else None

    def _is_advice(self, sentence: str) -> bool:
        return (any(p.search(sentence) for p in self.advice["says"])
                and not any(p.search(sentence) for p in self.advice["spoiled_by"])
                and not self.check(clean(sentence)))

    @staticmethod
    def never_safe(flags: list[Flag]) -> bool:
        """A vague "verification pending" story: not proof of a scam, but we must not say "nothing to do"."""
        return any(f.id == "verify_story" for f in flags)

    @staticmethod
    def _keep(rule: dict, text: str, m: re.Match) -> bool:
        s, e = m.span()
        if rule.get("negatable") and (_NEG_INSIDE.search(m.group()) or _NEG_BEFORE.search(text[max(0, s - 30): s])
                                      or _NEG_AFTER.search(text[e: e + 20])):
            return False
        return not (rule["not_near"] and rule["not_near"].search(text[max(0, s - 50): e + 50]))

    @staticmethod
    def _flag(id_: str, r: dict, spans, msg: Cleaned) -> Flag:
        out = []
        for s, e in sorted(set(spans)):
            while e < len(msg.text) and unicodedata.category(msg.text[e]).startswith("M"):
                e += 1  # do not cut a Hindi letter in half
            while e > s and msg.text[e - 1] in " .,!?।":
                e -= 1
            s, e = msg.original_span(s, e)
            if out and s <= out[-1][1]:
                out[-1] = (out[-1][0], max(e, out[-1][1]))
            else:
                out.append((s, e))
        return Flag(id_, r["weight"], r["label"], r["why"], r.get("type"), out)

    def only_wording(self, msg: Cleaned, flags: list[Flag]) -> bool:
        """Every link is official, there is no phone or email to contact, and no strong red flag."""
        contact = any(tag in msg.masked for tag in ("<PHONE>", "<EMAIL>"))
        return self.only_official_links(msg) and not contact and all(f.weight < 0.5 for f in flags)

    def only_official_links(self, msg: Cleaned) -> bool:
        """True if there is a link and every link is on a site that only the real company controls."""
        urls = [m.group() for m in URL_RE.finditer(msg.text)]
        return bool(urls) and all(
            not self.is_bad_link(u) and _under(_host(u), self.links["official"])
            and not _under(_host(u), self.links["open_to_anyone"]) for u in urls)

    def is_bad_link(self, url: str) -> bool:
        host = _host(url)
        if "@" in host:  # http://sbi.co.in@evil.com really opens evil.com
            return True

        def under(domains) -> bool:
            return _under(host, domains)

        if under(self.links["shorteners"]) or re.fullmatch(r"[\d.]+", host) or "xn--" in host:
            return True
        if under(self.links["official"]):
            return False
        if host.rsplit(".", 1)[-1] in self.links["risky_endings"]:
            return True
        words = re.split(r"[.-]", host)
        return any(w.startswith(b) or (len(b) > 4 and b in w) for b in self.links["brands"] for w in words)


def level(weight: float) -> str:
    """How much one flag says on its own. Shown to the reader next to the flag."""
    return "strong" if weight >= 0.55 else "medium" if weight >= 0.3 else "small"


def guide() -> list[dict]:
    """Every red flag with its meaning, strongest first."""
    rules = Rules()
    more = yaml.safe_load((CONFIG / "flag_guide.yaml").read_text(encoding="utf-8"))
    every = rules.rules + [dict(rules.links[k], id=k) for k in ("bad_link", "plain_link")]
    return [dict(id=r["id"], level=level(r["weight"]), label=r["label"], why=r["why"], **more[r["id"]])
            for r in sorted(every, key=lambda r: -r["weight"])]


def _host(url: str) -> str:
    host = re.sub(r"^https?\s?:\s?//", "", url.lower())
    host = re.split(r"[/\\?#]", host)[0]  # browsers read "\" as "/"
    return host if "@" in host else host.split(":")[0].strip(".").removeprefix("www.")


def _under(host: str, domains) -> bool:
    return any(host == d or host.endswith("." + d) for d in domains)


def strength(flags: list[Flag]) -> float:
    """Combine weights so that more flags push it up, but never above 1."""
    left = 1.0
    for f in flags:
        left *= 1 - f.weight
    return 1 - left
