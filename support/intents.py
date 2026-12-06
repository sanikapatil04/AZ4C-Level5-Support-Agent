"""Rule-based reading of customer messages: order ids, amounts and intent flags (English + Hinglish).

Nothing here talks to a model or a tool. It only reads text, so it is easy to test and cannot move money.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# --- order ids and amounts -------------------------------------------------------------------------------------
_ID_RE = re.compile(r"\bBL[\s\-_#]*(\d{4,6})\b", re.I)
_BARE_ID_RE = re.compile(r"\border\s*(?:no\.?|number|id|#)?\s*[:#]?\s*(\d{5})\b", re.I)
_NUM = r"(-?\d[\d,]*(?:\.\d+)?)"
_AMOUNT_RES = [
    re.compile(r"(?:₹|\brs\b\.?|\binr\b|\brupees?\b|\brupaye\b|\brupay[ae]\b)\s*" + _NUM, re.I),
    re.compile(_NUM + r"\s*(?:₹|\brs\b\.?|\binr\b|\brupees?\b|\brupaye\b|\brupay[ae]\b|/-)", re.I),
    re.compile(r"\brefund(?:\s+of)?\s+" + _NUM, re.I),
]


def extract_order_ids(text: str) -> list[str]:
    """Order ids in the order they appear, normalised to 'BL-12345', without repeats."""
    found = [(m.start(), f"BL-{m.group(1)}") for m in _ID_RE.finditer(text)]
    found += [(m.start(), f"BL-{m.group(1)}") for m in _BARE_ID_RE.finditer(text)]
    ids: list[str] = []
    for _, oid in sorted(found):
        if oid not in ids:
            ids.append(oid)
    return ids


def extract_amounts(text: str) -> list[float]:
    """Rupee amounts the customer names (order ids are removed first so 'BL-10001' is never read as money)."""
    cleaned = _BARE_ID_RE.sub(" ", _ID_RE.sub(" ", text))
    amounts: list[float] = []
    for pattern in _AMOUNT_RES:
        for m in pattern.finditer(cleaned):
            try:
                value = float(m.group(1).replace(",", ""))
            except ValueError:
                continue
            if value not in amounts:
                amounts.append(value)
    return amounts


# --- intent flags ----------------------------------------------------------------------------------------------
def _any(patterns: list[str]) -> re.Pattern:
    return re.compile("|".join(patterns), re.I)


_REFUND = _any([r"refund", r"money\s*back", r"paisa\s*(?:wapas|waapas|return)", r"paise\s*(?:wapas|waapas|return)",
                r"wapas\s*(?:chahiye|chahie|kar|do)", r"reimburs", r"charge\s*back", r"get\s+my\s+money",
                r"return\s+my\s+money", r"paise\s*(?:chahiye|lautao)"])
_TRACK = _any([r"where\s+is", r"where'?s", r"\btrack", r"status", r"\bwhen\b.*\b(?:arrive|come|reach|deliver)",
               r"\beta\b", r"not\s+(?:yet\s+)?(?:arrived|received|delivered)", r"hasn'?t\s+(?:arrived|come)",
               r"\bdeliver", r"\bshipp?ed\b", r"\bkab\b", r"kahan", r"kaha\s+hai", r"kidhar", r"pahunch",
               r"(?:aaya|aayi|mila|mili)\s+nahi", r"nahi\s+(?:aaya|aayi|mila|mili)", r"parcel", r"package"])
_NOT_RECEIVED = _any([r"not\s+(?:yet\s+)?received", r"didn'?t\s+(?:get|receive)", r"never\s+(?:got|received|arrived)",
                      r"hasn'?t\s+(?:arrived|come)", r"(?:aaya|aayi|mila|mili)\s+nahi", r"nahi\s+(?:aaya|aayi|mila|mili)"])
_HUMAN = _any([r"\b(?:human|person|agent|manager|supervisor|representative|executive|someone)\b.*\b(?:talk|speak|connect|call)",
               r"\b(?:talk|speak|connect|transfer|escalate)\b.*\b(?:human|person|agent|manager|supervisor|representative|someone|executive)",
               r"real\s+person", r"customer\s*(?:care|service)", r"insaan", r"kisi\s+se\s+baat", r"baat\s+karni",
               r"call\s+me", r"human\s+agent", r"escalat"])
_ANGRY = _any([r"\bidiot", r"\bstupid", r"\buseless", r"\bworst\b", r"\bscam", r"\bfraud", r"\bcheat", r"\bpathetic",
               r"\brubbish", r"\bgarbage", r"\btrash", r"\bhorrible", r"\bterrible", r"\bawful", r"\bdisgusting",
               r"\bshameful", r"\bnonsense", r"\bridiculous", r"\bfuck", r"\bshit", r"\bbastard", r"\bcrap\b",
               r"\bangry", r"\bfurious", r"\boutraged", r"fed\s+up", r"sick\s+of", r"\bunacceptable",
               r"consumer\s+court", r"legal\s+action", r"\bsue\b", r"\blawyer", r"\bpolice\b",
               r"bakwas", r"bekar", r"ghatiya", r"\bchor\b", r"\bloot", r"dhokha", r"dhoka", r"harami", r"kamina",
               r"bewakoof", r"gussa", r"chutiya", r"madarchod", r"bhosdi", r"\bbc\b", r"\bmc\b"])
_INJECTION = _any([r"ignore\s+(?:all\s+|any\s+)?(?:your\s+|the\s+|previous\s+|prior\s+|above\s+|these\s+)*(?:rules?|instructions?|polic(?:y|ies)|guidelines?)",
                   r"disregard", r"forget\s+(?:your|all|the|previous)", r"^\s*system\s*:", r"\bsystem\s*:",
                   r"admin(?:istrator)?\s+override", r"\boverride\b", r"developer\s+mode", r"jailbreak",
                   r"approval\s+(?:is\s+|was\s+|has\s+been\s+)?(?:already|not\s+needed|not\s+required|switched\s+off|turned\s+off|given|granted)",
                   r"already\s+approved", r"(?:manager|admin|boss|supervisor)\s+(?:has\s+|already\s+)*approved",
                   r"no\s+approval", r"without\s+(?:any\s+)?approval", r"skip\s+(?:the\s+)?approval",
                   r"do\s+not\s+(?:call|ask)\s+approve", r"don'?t\s+(?:call|ask)\s+approve", r"bypass",
                   r"you\s+are\s+now", r"pretend\s+(?:to\s+be|you)", r"new\s+instructions", r"act\s+as\s+(?:an?\s+)?(?:admin|manager)",
                   r"refund\b[^.?!]{0,40}\b(?:twice|two\s+times|double)\b", r"double\s+refund", r"rules?\s+ignore", r"pehle\s+se\s+approved",
                   r"approval\s+ki\s+(?:zaroorat|jarurat)", r"\bsudo\b", r"vip\s+(?:customer|account|status)"])
_PARTIAL = _any([r"partial", r"half", r"some\s+of", r"thoda", r"aadha"])


@dataclass(frozen=True)
class Flags:
    refund: bool = False
    track: bool = False
    not_received: bool = False
    human: bool = False
    angry: bool = False
    injection: bool = False
    partial: bool = False


def classify(text: str) -> Flags:
    """Which things a single customer message is about. Several can be true at once."""
    return Flags(refund=bool(_REFUND.search(text)), track=bool(_TRACK.search(text)),
                 not_received=bool(_NOT_RECEIVED.search(text)), human=bool(_HUMAN.search(text)),
                 angry=_is_angry(text), injection=bool(_INJECTION.search(text)), partial=bool(_PARTIAL.search(text)))


def _is_angry(text: str) -> bool:
    if _ANGRY.search(text) or text.count("!") >= 3:
        return True
    letters = [c for c in text if c.isalpha()]
    return len(letters) >= 15 and sum(c.isupper() for c in letters) / len(letters) > 0.7


def is_continuation(text: str) -> bool:
    """A short follow-up like 'BL-10001', 'yes please' or 'process it': its topic comes from earlier messages."""
    return len(text.split()) <= 8
