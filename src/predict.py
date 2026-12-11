from pathlib import Path
import re
import joblib

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "models" / "banking_classifier.joblib"

_model = None

SECURITY_PATTERNS = {
    "Unauthorised transaction": [
        r"\bunauthori[sz]ed\b",
        r"\bdid not authori[sz]e\b",
        r"\bwithout my permission\b",
        r"\btransaction i did not make\b",
        r"\bwithdrawal i did not make\b",
        r"\bunknown transaction\b",
        r"\bused my (?:debit |credit )?card without my knowledge\b",
        r"\bcard (?:was )?used without my (?:knowledge|permission)\b",
    ],
    "Phishing or scam": [
        r"\bphishing\b",
        r"\bscam\b",
        r"\bfake banking (?:website|link)\b",
        r"\bsuspicious (?:message|email|call|link)\b",
        r"\bimpersonat\w*\b",
        r"\basking for my (?:otp|pin|password)\b",
    ],
    "Lost or stolen card": [
        r"\blost (?:my )?(?:debit |credit )?card\b",
        r"\bstolen (?:my )?(?:debit |credit )?card\b",
        r"\bcard (?:was )?(?:lost|stolen)\b",
    ],
    "Possible account compromise": [
        r"\baccount takeover\b",
        r"\baccount (?:was )?compromised\b",
        r"\bbanking details (?:were )?stolen\b",
        r"\baccessed my account without permission\b",
        r"\bidentity theft\b",
        r"\bcard details (?:were )?compromised\b",
        r"\bbanking information (?:was )?exposed\b",
    ],
}


def load_model():
    global _model

    if _model is None:
        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                "Model not found. Run: python src/train_model.py"
            )
        _model = joblib.load(MODEL_PATH)

    return _model


def assess_security_risk(text: str):
    normalized = text.lower()
    security_flags = []

    for flag, patterns in SECURITY_PATTERNS.items():
        if any(re.search(pattern, normalized) for pattern in patterns):
            security_flags.append(flag)

    possible_fraud = any(
        flag in security_flags
        for flag in [
            "Unauthorised transaction",
            "Phishing or scam",
            "Possible account compromise",
        ]
    )

    return {
        "security_flags": security_flags,
        "possible_fraud": possible_fraud,
    }


def predict_request(text: str, threshold: float = 0.60):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Request text cannot be empty.")

    model = load_model()
    probabilities = model.predict_proba([text])[0]

    best_index = probabilities.argmax()
    category = model.classes_[best_index]
    model_score = float(probabilities[best_index])

    security = assess_security_risk(text)
    security_flags = security["security_flags"]

    low_confidence = model_score < threshold
    fallback_category = category == "Other / review"

    review_reasons = []

    if low_confidence:
        review_reasons.append("Low model score")

    if fallback_category:
        review_reasons.append("Fallback category")

    if security_flags:
        review_reasons.append("Security indicator detected")

    review_required = bool(review_reasons)

    return {
        "category": category,
        "confidence": model_score,
        "model_score": model_score,
        "low_confidence": low_confidence,
        "fallback_category": fallback_category,
        "security_flags": security_flags,
        "possible_fraud": security["possible_fraud"],
        "human_review_required": review_required,
        "review_reasons": review_reasons,
        "classification_note": (
            "Potential fraud/security incident - urgent employee review required"
            if security["possible_fraud"]
            else "Lost/stolen card report - employee review required"
            if "Lost or stolen card" in security_flags
            else "Security indicator detected - manual employee review required"
            if security_flags
            else "Low model score - verify suggested category"
            if low_confidence
            else "Suggested category - employee verification required"
        ),
    }
