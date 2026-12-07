import re

from ml.model_registry import load_demo_models, normalize_text

NEGATIONS = {"not", "no", "never", "without", "isn't", "isnt", "aren't", "arent", "don't", "dont", "doesn't", "doesnt", "cannot", "can't"}
SHOPPING_PATTERNS = {
    "Product Quality": [r"\b(?:poor|bad|terrible|low) quality\b", r"\bquality (?:is|was) (?:very |extremely )?(?:poor|bad|terrible)\b", r"\b(?:defective|stopped working|does not work|doesn't work|worthless|waste of money)\b"],
    "Damaged Product": [r"\b(?:damaged|broken|cracked|shattered|arrived in pieces)\b"],
    "Delivery Delay": [r"\b(?:late delivery|delivery (?:was|is|arrived|came) (?:(?:very|extremely|slightly) )?(?:late|terrible|awful)|delivered late|(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten) days? late|delivery took too long|shipping delay|delivery delay|waiting too long)\b"],
    "Packaging Issue": [r"\b(?:packaging|package|parcel|box) (?:was |is )?(?:damaged|crushed|soaked|open|poor|bad)\b", r"\bseal was open\b"],
    "Payment Issue": [r"\b(?:charged twice|double charged|payment (?:failed|issue)|billed twice|money was deducted|billing error|card was charged)\b"],
    "Refund Issue": [r"\b(?:refund|reimburse(?:ment)?)\b.{0,35}\b(?:missing|not received|never arrived|pending|delayed|denied|not issued)\b", r"\bno refund\b"],
    "Customer Service": [r"\b(?:customer service|support team|support agent|representative)\b.{0,45}\b(?:ignored|never replied|did not reply|no response|rude|unhelpful|ended the chat)\b", r"\b(?:support|customer service) (?:ignored|never replied|failed to respond)\b"],
    "Wrong Product": [r"\b(?:wrong item|wrong product|wrong size|different model|received the wrong|sent the wrong)\b"],
    "Return or Replacement Issue": [r"\b(?:return|replacement|replace)\b.{0,45}\b(?:rejected|denied|never arrived|not received|same defect|no label|failed|refused)\b", r"\b(?:return was rejected|replacement never arrived)\b"],
    "Pricing Issue": [r"\b(?:overpriced|too expensive|price is too high|costs too much|not worth the price)\b"],
    "Order Issue": [r"\b(?:order was cancelled|order cancelled|never received my order|missing order|order was missing)\b"],
}
SOCIAL_PATTERNS = {
    "Abusive Language": [r"\b(?:abusive language|abusive comments|profane language|profanity)\b"],
    "Vulgar or Offensive Content": [r"\b(?:vulgar|obscene|offensive|explicit language)\b", r"\bdisgusting\b.{0,50}\b(?:content|video|post|comment)\b", r"\b(?:content|video|post|comment)\b.{0,50}\bdisgusting\b"],
    "Insulting Comments": [r"\b(?:idiot|stupid|worthless|moron|dumbass|piece of garbage)\b"],
    "Harassment": [r"\b(?:keeps targeting|repeatedly (?:contacting|messaging|attacking)|stop contacting|unwanted repeated messages)\b"],
    "Cyberbullying": [r"\b(?:cyberbully|cyberbullying|online bullying|repeated cruel messages|humiliat(?:e|ing) (?:them|this person))\b"],
    "Hate Speech": [r"\b(?:hate speech|racial slur|ethnic slur|slur against)\b", r"\bpeople (?:from|like) (?:that|your|their) group\b.{0,45}\b(?:attack|drive out|expel|remove)\b"],
    "Threats": [r"\b(?:i will|i'm going to|im going to|i am going to|i'll) (?:find|track down|hurt|kill|attack) you\b", r"\b(?:death threat|threatened to (?:hurt|kill|attack)|make you pay)\b"],
    "Spam": [r"\b(?:click this link|guaranteed prize|limited time offer|buy now|unrelated promotion|repeated spam)\b"],
    "Potentially Harmful Content": [r"\b(?:unsafe challenge|dangerous (?:stunt|challenge)|could (?:seriously )?injure|risk of injury|promoting harmful activity|dangerous instruction)\b"],
}
SOCIAL_REVIEW_ISSUES = {"Abusive Language", "Vulgar or Offensive Content", "Insulting Comments", "Harassment", "Cyberbullying", "Hate Speech", "Threats", "Potentially Harmful Content"}


def extract_important_phrases(comment: str):
    phrases = []
    for clause in re.split(r"\b(?:and|but|also)\b|[.!?,;:\n]+", comment, flags=re.IGNORECASE):
        cleaned = clause.strip()
        if cleaned and len(cleaned.split()) >= 2 and len(cleaned) <= 140:
            phrases.append(cleaned)
    return phrases[:3]


def infer_intensity(comment: str, emotion: str):
    text = normalize_text(comment)
    if any(re.search(rf"\b{re.escape(word)}\b", text) for word in ["extremely", "absolutely", "unacceptable", "completely", "furious", "hate", "disgusting", "threat", "kill"]):
        return "High"
    if any(word in text for word in ["slightly", "a bit", "little", "somewhat", "minor"]):
        return "Low"
    if any(word in text for word in ["very", "really", "so much", "never again", "terrible", "awful", "extremely"]):
        return "High"
    if emotion in {"Anger", "Fear"}:
        return "Medium"
    return "Low"


def determine_severity(comment: str, issues: list):
    if not issues:
        return "Low"
    text = normalize_text(comment)
    if "Threats" in issues or "Potentially Harmful Content" in issues or any(signal in text for signal in ["charged twice", "billed twice", "money was deducted", "fraudulent charge"]):
        return "Critical"
    if any(issue in issues for issue in ["Hate Speech", "Cyberbullying", "Harassment", "Abusive Language", "Insulting Comments"]):
        return "High"
    if "Vulgar or Offensive Content" in issues:
        return "Medium"
    if any(signal in text for signal in ["slightly late", "a little late", "minor delay"]):
        return "Low"
    if "Damaged Product" in issues and "Delivery Delay" in issues:
        return "High"
    return "Medium" if any(issue in issues for issue in ["Product Quality", "Damaged Product", "Delivery Delay", "Packaging Issue", "Payment Issue", "Refund Issue", "Customer Service", "Wrong Product", "Return or Replacement Issue"]) else "Low"


def _is_negated(text: str, match_start: int):
    before = text[:match_start].split()[-4:]
    return bool(NEGATIONS.intersection(before))


def detect_issue_labels(domain: str, comment: str):
    if not comment or not comment.strip():
        return []
    text = normalize_text(comment)
    patterns = SHOPPING_PATTERNS if domain == "shopping" else SOCIAL_PATTERNS
    labels = []
    for label, expressions in patterns.items():
        if any((match := re.search(expression, text)) and not _is_negated(text, match.start()) for expression in expressions):
            labels.append(label)
    return labels


def detect_social_category(issues: list[str]):
    return ", ".join(issues) if issues else "No Specific Issue Detected"


def predict_emotion(comment: str, bundle: dict):
    text = normalize_text(comment)
    vector = bundle["emotion_vectorizer"].transform([text])
    probabilities = bundle["emotion_model"].predict_proba(vector)[0]
    classes = list(bundle["emotion_model"].classes_)
    index = int(probabilities.argmax())
    confidence = float(probabilities[index]) * 100
    return classes[index], round(confidence, 2)


def predict_sentiment(comment: str, bundle: dict):
    text = normalize_text(comment)
    vector = bundle["sentiment_vectorizer"].transform([text])
    probabilities = bundle["sentiment_model"].predict_proba(vector)[0]
    classes = list(bundle["sentiment_model"].classes_)
    index = int(probabilities.argmax())
    return classes[index], round(float(probabilities[index]) * 100, 2)


def build_explanation(domain: str, issues: list, sentiment: str):
    if domain == "shopping":
        if issues:
            return f"The model classified the overall comment as {sentiment.lower()}; detected shopping issues: {', '.join(issues)}."
        return f"The model classified the overall comment as {sentiment.lower()}; no specific shopping issue pattern was detected."
    if issues:
        return f"The model classified the overall comment as {sentiment.lower()}; content review signals: {', '.join(issues)}."
    return f"The model classified the overall comment as {sentiment.lower()}; no specific moderation issue was detected."


def shopping_response(issues: list):
    if not issues:
        return "Thank you for the feedback. Please contact the retailer's support team if you need help with this order."
    if "Delivery Delay" in issues:
        return "We apologize for the delay in delivering your order. We understand the inconvenience caused and appreciate your patience."
    if any(issue in issues for issue in ["Product Quality", "Damaged Product"]):
        return "We're sorry that the product did not meet your expectations. Please contact our support team for assistance with a replacement or return."
    if any(issue in issues for issue in ["Payment Issue", "Refund Issue"]):
        return "We apologize for the payment-related inconvenience. Please contact our support team with your transaction details so the issue can be investigated."
    if "Customer Service" in issues:
        return "We are sorry for the poor support experience. Our team will review the complaint and respond with a follow-up as soon as possible."
    if "Pricing Issue" in issues:
        return "Thank you for highlighting the pricing concern. We understand your frustration and will review the matter with our team."
    if "Wrong Product" in issues or "Order Issue" in issues:
        return "We regret the issue with your order. Please share your order details with our support team so we can investigate and assist."
    if "Return or Replacement Issue" in issues:
        return "We are sorry the return or replacement process has been difficult. Please contact support so the case can be reviewed."
    return "We appreciate your feedback and are reviewing the concern. Our support team will contact you to resolve it."


def social_response(issues: list[str]):
    if not issues:
        return "No moderation alert is required. This comment can remain visible."
    if "Threats" in issues or "Potentially Harmful Content" in issues:
        return "Potentially harmful content was detected. Human moderation review is recommended."
    return "A content issue was detected. Review the comment in context before taking moderation action."


def analyze_comment(domain: str, comment: str):
    bundle = load_demo_models()
    sentiment_label, sentiment_conf = predict_sentiment(comment, bundle)
    sentiment = "Negative" if sentiment_label == "Negative" else "Non-Negative"
    uncertain = sentiment_conf < 60
    issues = detect_issue_labels(domain, comment)
    if sentiment == "Negative":
        emotion_label, emotion_conf = predict_emotion(comment, bundle)
        emotion = {"Dissatisfaction": "Disappointment"}.get(emotion_label, emotion_label) if emotion_conf >= 40 else "Not reliably detected"
        intensity = infer_intensity(comment, emotion)
    else:
        emotion = "No negative emotion detected"
        emotion_conf = None
        intensity = "Low"
    if domain == "social":
        category = detect_social_category(issues)
    else:
        category = ", ".join(issues) if issues else "No Specific Issue Detected"

    severity = determine_severity(comment, issues)
    phrases = extract_important_phrases(comment) if sentiment == "Negative" else []
    explanation = build_explanation(domain, issues, sentiment)

    if domain == "shopping":
        response = shopping_response(issues) if sentiment == "Negative" else "Thank you for sharing your feedback."
        review_status = "pending" if uncertain or (sentiment == "Negative" and severity in {"High", "Critical"}) else "resolved"
    else:
        response = social_response(issues)
        review_status = "pending" if uncertain or any(issue in SOCIAL_REVIEW_ISSUES for issue in issues) else "resolved"

    result = {
        "comment": comment,
        "domain": domain,
        "sentiment": sentiment,
        "emotion": emotion,
        "intensity": intensity,
        "issues": issues,
        "category": category,
        "severity": severity,
        "confidence": sentiment_conf,
        "uncertain": uncertain,
        "emotion_confidence": emotion_conf,
        "explanation": explanation,
        "response": response,
        "important_phrases": phrases,
        "review_status": review_status,
    }
    return result
