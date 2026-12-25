"""Small, local multiclass logistic model. No network, no user-derived training data."""

import math
import re
from collections import Counter
from functools import lru_cache

# Hand-authored examples. Keep tests and pilot conversations out of this corpus.
EXTRA = {
    "reattempt": [
        "another attempt please",
        "wasn't home can you visit again",
        "move the drop to another day",
        "i need a redelivery",
        "missed your call come back later",
        "retry delivery",
        "postpone the drop",
        "can we push back the delivery",
        "dobara aa jana",
        "phir se bhej do",
        "ghar par nahi tha",
        "फिर आना",
        "दोबारा डिलीवरी चाहिए",
        "बाद में पहुंचा देना",
        "फिर से भेज दीजिए",
        "மீண்டும் வரவும்",
        "திரும்ப வந்து கொடுங்கள்",
        "பிறகு கொண்டு வாருங்கள்",
    ],
    "address_update": [
        "wrong building",
        "can you change where it goes",
        "update the destination",
        "add the gate number",
        "edit my location",
        "the driver went to another street",
        "wrong apartment number",
        "i moved house",
        "ghar badal gaya",
        "jagah galat hai",
        "gali ka naam badalna",
        "दूसरे घर भेजना है",
        "मकान नंबर गलत है",
        "जगह बदलनी है",
        "தவறான இடம்",
        "வீட்டு எண்ணை மாற்றவும்",
    ],
    "prepaid": [
        "switch to digital payment",
        "let me settle by card",
        "can i pay in advance",
        "send a qr code",
        "can i use phonepe",
        "how about google pay",
        "pay electronically",
        "i prefer a cashless option",
        "pay using a wallet",
        "paise pehle dene hain",
        "card se paise de du",
        "qr bhej do",
        "कार्ड से पैसे दूँ",
        "पहले ही पैसे दे दूँ",
        "கார்டு மூலம் பணம்",
        "முன்பணம் செலுத்த வேண்டும்",
    ],
    "rto": [
        "take it back",
        "i don't need the parcel",
        "not my purchase",
        "i didn't buy anything",
        "send back to the seller",
        "i will not accept it",
        "i refuse this parcel",
        "keep it i changed my mind",
        "mujhe ye nahi lena",
        "maine kuch nahi mangaya",
        "lene se mana kar diya",
        "मुझे नहीं लेना",
        "मैंने कुछ नहीं मंगाया",
        "मेरी खरीद नहीं है",
        "நான் வாங்கவில்லை",
        "எனக்கானது இல்லை",
    ],
    "handoff": [
        "connect me with someone",
        "please transfer me to a supervisor",
        "speak to a manager",
        "talk to your team",
        "customer care please",
        "staff se baat karao",
        "kisi se baat karni hai",
        "किसी से बात करनी है",
        "मैनेजर से बात कराओ",
        "உங்கள் குழுவுடன் பேச வேண்டும்",
        "மேலாளரிடம் பேச வேண்டும்",
    ],
    "redirect": [
        "where is it",
        "what is this",
        "what is the status",
        "how much is the order",
        "hello",
        "thank you",
        "who are you",
        "is this a joke",
        "what is the price",
        "i have a question",
        "which company",
        "kya hai ye",
        "kaun ho",
        "क्या है",
        "क्या कीमत है",
        "இது என்ன",
        "யார்",
    ],
}


def mask(text):
    """Discard contact fields and address-bearing segments before feature extraction."""
    text = re.sub(
        r"\S+@\S+|https?://\S+|\b(?:awb|dlv|ndr)[\w-]+", " ", text, flags=re.I
    )
    text = re.sub(
        r"\b(?:flat|plot|house|sector|door|building|pin(?:code)?|landmark|near)\s*[:#-]?\s*\d.*|(?:address|पता|முகவரி)\s*[:=].*",
        " ",
        text,
        flags=re.I,
    )
    return " ".join(re.sub(r"[\d+()-]+", " ", text).split())


def features(text):
    tokens = text.split()
    keys = Counter("word:" + x for x in tokens)
    for word in tokens:
        s = "^" + word + "$"
        for n in (3, 4):
            keys.update(s[i : i + n] for i in range(len(s) - n + 1))
    norm = math.sqrt(sum(x * x for x in keys.values())) or 1
    return {k: v / norm for k, v in keys.items()}


def probabilities(x, weights):
    logits = {k: sum(v * w.get(t, 0) for t, v in x.items()) for k, w in weights.items()}
    top = max(logits.values())
    probs = {k: math.exp(v - top) for k, v in logits.items()}
    total = sum(probs.values())
    return {k: v / total for k, v in probs.items()}


@lru_cache(maxsize=1)
def fit():
    from .nlu import EXAMPLES

    samples = [
        (features(mask(t)), k)
        for k, lines in EXTRA.items()
        for t in lines + EXAMPLES.get(k, [])
    ]
    weights = {k: {} for k in EXTRA}
    for epoch in range(22):
        for x, target in samples:
            for label, p in probabilities(x, weights).items():
                scale = ((label == target) - p) * 0.95 / (1 + 0.035 * epoch)
                w = weights[label]
                for t, v in x.items():
                    w[t] = w.get(t, 0) + v * scale
    return weights


def classify(text):
    x = features(mask(text))
    scores = probabilities(x, fit())
    choice = max(scores, key=scores.get)
    # No model path can authorize a write. Abstain on insufficient evidence.
    return choice if scores[choice] >= 0.54 else "redirect"
