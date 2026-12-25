"""One-shot reminder calls. Sandbox targets must be explicitly approved in config."""

import os, re
import httpx
from .agent import log

SCRIPT = {
    "en": (
        "en-IN",
        "Hello. This is Relay delivery support. We missed you. Please reply in your delivery chat to choose another delivery time. We will never ask for a password or payment code. Thank you.",
    ),
    "hi": (
        "hi-IN",
        "नमस्ते। आपकी डिलीवरी पूरी नहीं हो सकी। नया समय चुनने के लिए डिलीवरी चैट में जवाब दें। हम कभी भी पासवर्ड या ओटीपी नहीं माँगते। धन्यवाद।",
    ),
    "hinglish": (
        "hi-IN",
        "नमस्ते। आपकी डिलीवरी मिस हो गई। नया टाइम चुनने के लिए डिलीवरी चैट में रिप्लाई करें। अपना ओटीपी शेयर न करें। धन्यवाद।",
    ),
    "ta": (
        "ta-IN",
        "வணக்கம். உங்கள் பொருளை வழங்க முடியவில்லை. வேறு நேரம் தேர்வு செய்ய உங்கள் டெலிவரி உரையாடலில் பதிலளிக்கவும். உங்கள் ரகசிய எண்ணைப் பகிர வேண்டாம். நன்றி.",
    ),
}


def script(lang):
    locale, text = SCRIPT.get(lang, SCRIPT["en"])
    return {"locale": locale, "text": text}


def destination(c):
    raw = str(c["event"]["customer"].get("phone", ""))
    digits = re.sub(r"\D", "", raw)
    phone = "+91" + digits if len(digits) == 10 else "+" + digits
    approved = os.getenv("VOICE_CONSENTED_NUMBERS", "").split(",")
    if re.fullmatch(r"\+[1-9]\d{7,14}", phone) and phone in {
        n.strip() for n in approved
    }:
        return phone


def mode():
    return os.getenv("VOICE_MODE", "preview").lower()


async def fallback(c, save, transport=None):
    if (
        c.get("voice")
        or c["blocked"]
        or c["replied"]
        or c["decision"] != "no_reply"
        or c["source"] == "Eval"
        or mode() == "off"
    ):
        return
    if c["source"] != "Sandbox" or mode() != "twilio":
        c["voice"] = "Simulated"
        log(c, "Voice fallback simulated")
        save(c)
        return
    sid = os.getenv("TWILIO_ACCOUNT_SID", "")
    token = os.getenv("TWILIO_AUTH_TOKEN", "")
    source = os.getenv("TWILIO_FROM", "")
    target = destination(c)
    if not target or not (
        re.fullmatch(r"AC[a-fA-F0-9]{32}", sid)
        and token
        and re.fullmatch(r"\+\d{8,15}", source)
    ):
        c["voice"] = "Skipped"
        log(c, "Call skipped · check consent and setup")
        save(c)
        return
    # A crash after reservation must never dial the number a second time.
    c["voice"] = "Unverified"
    log(c, "Call reserved")
    save(c)
    prompt = script(c["lang"])
    voice = {
        "en-IN": "Google.en-IN-Wavenet-A",
        "hi-IN": "Google.hi-IN-Wavenet-A",
        "ta-IN": "Google.ta-IN-Wavenet-A",
    }[prompt["locale"]]
    xml = f'<Response><Say voice="{voice}" language="{prompt["locale"]}">{prompt["text"]}</Say><Hangup/></Response>'
    async with httpx.AsyncClient(timeout=8, transport=transport) as client:
        try:
            r = await client.post(
                f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Calls.json",
                auth=(sid, token),
                data={"To": target, "From": source, "Twiml": xml, "Timeout": "20"},
            )
            if r.is_success:
                c["voice"] = "Requested"
            elif r.status_code < 500:
                c["voice"] = "Rejected"
        except httpx.TransportError:
            pass
    log(c, "Voice call · " + c["voice"].lower())
    save(c)
