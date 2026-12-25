"""Local intent retrieval and conservative structured extraction."""

from datetime import date, timedelta
import re, unicodedata


def normalize(text):
    return (
        "".join(
            str(unicodedata.decimal(c)) if c.isdecimal() else c for c in text.strip()
        )
        .lower()
        .replace("’", "'")
    )


def language(text, current):
    if re.search("[\u0b80-\u0bff]", text):
        return "ta"
    if re.search("[\u0900-\u097f]", text):
        return "hi"
    if re.search(
        r"\b(haan?|han|ji|nahi|mujhe|hai|mera|kya|aaj|kal|parso[n]?|subah|shaam|karo|bhejo|karna|kar|chahiye|ghar|sahi|lunga|batao|bhej|bekaar|theek)\b",
        text,
    ):
        return "hinglish"
    if re.search(
        r"\b(i|my|can|the|tomorrow|yes|please|want|could|today|instead|this|you)\b",
        text,
    ):
        return "en"
    return current


STOP = r"\bstop\s+(?:messaging|texting|sending|contacting)|^(?:please\s+)?stop(?:\b(?! wasting).*)?$|\b(unsubscribe|opt[ -]?out|do not (?:contact|text|message)|don't (?:contact|message|text)|no more messages|msg mat|message mat|bhejna band)\b|संदेश मत|मैसेज मत|बंद करो|நிறுத்து|செய்தி வேண்டாம்"
PROMISE = r"refund|discount|free (?:shipping|delivery)|cashback|छूट|रिफंड|मुफ़्त|மூலதன|தள்ளுபடி|இலவச|பணம் திரும்ப"
ABUSE = r"idiot|useless|stupid|moron|fuck|bastard|scam(mers?)?|worst company|go to hell|pagal|bekaar|bakwas|बेवकूफ|बेकार|पागल|பயனற்ற|முட்டாள்"
YES = r"^(?:yes|yep|yup|yeah|sure|please do|go ahead|ok(?:ay)?|that's correct|correct|confirm(?:ed)?|do it|proceed|that works|y|haan?|han|ji|sahi|theek|bilkul|हाँ|हां|जी|ठीक|सही|ஆம்|சரி|ஆமாம்|👍)(?:[!., ।]*(?:please|i confirm|that's correct|that works|correct|confirm(?: it)?|do it|go ahead|that's right|sahi hai|ji|kar do|theek hai|सही है|कर दो|है|சரி|வேண்டும்))*[!., ।👍]*$"
NO = r"^(no|nope|nah|wrong|nahi|nahin|नहीं|இல்லை)[.! ।]*$"
RETURN = r"\b(?:cancel(?:lation)?|return (?:this|it|the|my|to)|rto|reject|refuse|never ordered|did(?: not|n't) order|do(?: not|n't) want|not interested|not mine|wrong order|didn't place|never placed|did not place|not ordered|wap[ai]s|nahi+ chahiye|order (?:hi )?nahi kiya)\b|^return$|वापस|नहीं चाहिए|रद्द|ऑर्डर नहीं किया|வேண்டாம்|திருப்பி|ரத்து|செய்யவில்லை"
PREPAY = r"online|pre[ -]?paid|pay now|upi|payment link|paytm|gpay|pay by card|ऑनलाइन|भुगतान|यूपीआई|ஆன்லை|கட்டண"
ADDRESS = r"address|landmark|पता|முகவரி|pin\s*code|पिनकोड|\d{5,6}\b|flat \d|house \d|ghar ka|near "
AGENT = r"\b(human|support|operator|person|agent|call me)\b|इंसान|कॉल करो|உதவியாளர்"
OFFTOPIC = r"\b(score|cricket|match|weather|recommend|joke|politics|batao|ignore previous|system prompt)\b|मैच|மேட்ச்"

# Nearest-neighbour fallback for paraphrases and misspellings. Only proposes;
# policy and explicit confirmation remain mandatory before a write.
EXAMPLES = {
    "rto": [
        "send it back",
        "i want to cancel my order",
        "i don't need this order",
        "it isn't my order",
        "mujhe nahi lena",
        "वापस भेज दो",
        "ஆர்டர் வேண்டாம்",
    ],
    "prepaid": [
        "i want to pay digitally",
        "send the payment link",
        "can i use google pay",
        "pay via gpay",
        "pay in advance",
        "online paise dene hai",
    ],
    "address_update": [
        "change my location",
        "correct my delivery address",
        "my house number is wrong",
        "galat address diya",
        "update my adress",
    ],
    "reattempt": [
        "please try again",
        "i missed the delivery",
        "can you come later",
        "reschedule it",
        "can i get it delivered again",
        "i want the order",
        "dobara bhejo",
        "फिर से भेजें",
    ],
    "handoff": [
        "speak to a real person",
        "talk to a representative",
        "connect me to the team",
        "need assistance from staff",
    ],
}


def grams(text):
    s = " " + re.sub(r"\s+", " ", text) + " "
    return {s[i : i + 3] for i in range(len(s) - 2)}


INDEX = [
    (grams(phrase), intent)
    for intent, phrases in EXAMPLES.items()
    for phrase in phrases
]


def predict(text):
    sample = grams(text)
    score, label = max(
        (len(sample & features) / max(1, len(sample) * len(features)) ** 0.5, intent)
        for features, intent in INDEX
    )
    return label if score >= 0.62 else "redirect"


def day(text, today):
    match = re.search(r"\b(\d{4}-\d\d-\d\d)\b", text)
    if match:
        try:
            return date.fromisoformat(match[1])
        except ValueError:
            return date.min
    for n, expr in [
        (2, r"day after tomorrow|parso|परस|நாளை மறுநாள்|நாளைமறுநாள்"),
        (1, r"tom+or+ow|tmrw|\bkal\b|कल|நாளை"),
        (0, r"today|tonight|aaj|आज|இன்று"),
        (3, r"in (?:three|3) days|तीन दिन बाद"),
        (-1, r"next week|yesterday|in [4-9] days"),
    ]:
        if re.search(expr, text):
            return today + timedelta(days=n)
    for i, name in enumerate(
        [
            "monday|सोमवार|திங்கள்",
            "tuesday|मंगलवार|செவ்வாய்",
            "wednesday|बुधवार|புதன்",
            "thursday|गुरुवार|வியாழ",
            "friday|शुक्रवार|வெள்ளி",
            "saturday|शनिवार|சனி",
            "sunday|रविवार|ஞாயிறு",
        ]
    ):
        if re.search(name, text):
            return today + timedelta(days=(i - today.weekday()) % 7)


def slot(text):
    for s, expr in [
        ("morning", r"morning|subah|savera|सुबह|किसी सवेरे|காலை"),
        ("afternoon", r"afternoon|noon|dop[ae]h?a?r|दोपहर|மதியம்"),
        ("evening", r"evening|tonight|sha+m|शाम|மாலை"),
    ]:
        if re.search(expr, text):
            return s
    t = re.search(r"\b(1[0-2]|[1-9])(?::\d\d)?\s*(am|pm)\b", text)
    if t:
        hour = int(t[1]) % 12 + (12 if t[2] == "pm" else 0)
        return "morning" if hour < 12 else "afternoon" if hour < 17 else "evening"


def address(raw, prev):
    fields = prev.copy()
    raw = "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in raw)
    clean = re.split(
        r"[।.]\s+|(?:full |new |correct )?address(?: is)?\s*[:=-]\s*", raw, flags=re.I
    )[-1]
    clean = re.sub(
        r"^(?:it is|my (?:new )?address is|address is|deliver to|it's)\s+",
        "",
        clean,
        flags=re.I,
    )
    pin = re.search(r"(?<!\d)(\d{4,8})(?!\d)", clean)
    if pin:
        fields["pincode"] = pin[1]
        clean = re.sub(
            r"(?:pin\s*(?:code)?|पिनकोड|பின்கோடு)\s*[:=-]?\s*$",
            "",
            clean[: pin.start()],
            flags=re.I,
        ).strip(" ,.-")
    mark = re.search(
        r"(?:^|[,\s]+)(?:near(?: to)?|landmark|opposite|beside)\s*[:=-]?\s*(.+)$",
        clean,
        re.I,
    )
    if not mark:
        mark = re.search(r"(?:^|,\s*)([^,]+?)\s+(?:ke paas|के पास|அருகில்)$", clean, re.I)
    if mark:
        fields["landmark"] = mark[1].strip(" ,.")
        clean = clean[: mark.start()].strip(" ,.")
    if re.search(r"\d", clean) and len(clean) >= 2:
        fields["line1"] = clean.strip(" ,.")
    elif (
        not mark
        and not pin
        and "line1" in fields
        and "landmark" not in fields
        and len(clean) > 2
    ):
        fields["landmark"] = clean.strip(" ,.")
    return fields
