import json
import urllib.error
import urllib.request
from urllib.parse import urlencode

from services.analysis_service import analyze_comment

BASE_URL = "http://127.0.0.1:8000"


def check_model_examples():
    cases = [
        ("shopping", "The product quality is very bad and I am extremely disappointed.", "Negative"),
        ("shopping", "The product arrived damaged and the delivery was five days late.", "Negative"),
        ("shopping", "Worst experience ever. I will never buy this again.", "Negative"),
        ("social", "This video is disgusting and the content is offensive.", "Negative"),
        ("shopping", "I hate this product. It is a complete waste of money.", "Negative"),
        ("shopping", "The product is excellent. I love it.", "Non-Negative"),
        ("shopping", "The delivery was fast and the packaging was good.", "Non-Negative"),
        ("social", "This video is amazing and very informative.", "Non-Negative"),
        ("shopping", "I am happy with my purchase.", "Non-Negative"),
        ("shopping", "The product is okay and works as expected.", "Non-Negative"),
        ("shopping", "I thought this would be bad, but it is actually amazing.", "Non-Negative"),
        ("shopping", "The product is not bad.", "Non-Negative"),
        ("shopping", "The product is good, but the delivery was terrible.", "Negative"),
        ("social", "This content is vulgar.", "Negative"),
        ("shopping", "I do not hate this product.", "Non-Negative"),
    ]
    for domain, comment, expected in cases:
        result = analyze_comment(domain, comment)
        assert result["sentiment"] == expected, f"{comment!r}: expected {expected}, got {result['sentiment']}"
    mixed_delivery = analyze_comment("shopping", cases[12][1])
    assert "Delivery Delay" in mixed_delivery["issues"]
    vulgar = analyze_comment("social", cases[13][1])
    assert "Vulgar or Offensive Content" in vulgar["issues"]
    negated = analyze_comment("shopping", cases[14][1])
    assert negated["sentiment"] == "Non-Negative"
    assert negated["emotion"] == "No negative emotion detected"


def request(path, method="GET", body=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(f"{BASE_URL}{path}", data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def main():
    check_model_examples()
    assert request("/api/health")["status"] == "ok"

    try:
        request("/api/dashboard/stats")
    except urllib.error.HTTPError as error:
        assert error.code == 401
    else:
        raise AssertionError("Dashboard data was accessible without admin login")

    login = request("/api/admin/login", "POST", {"username": "admin", "password": "admin123"})
    token = login["token"]
    assert login["role"] == "admin"

    shopping = request(
        "/api/analyze/shopping",
        "POST",
        {"comment": "The product arrived damaged and delivery was 5 days late. I am extremely disappointed."},
    )
    assert shopping["sentiment"] == "Negative"
    assert "Damaged Product" in shopping["issues"]
    assert "Delivery Delay" in shopping["issues"]
    assert shopping["severity"] == "High"
    assert 0 <= shopping["confidence"] <= 100

    social = request(
        "/api/analyze/social",
        "POST",
        {"comment": "This idiot is spreading hate and shouting nonsense online."},
    )
    assert "Insulting Comments" in social["issues"]
    assert social["severity"] == "High"
    assert social["review_status"] == "pending"

    ordinary_criticism = request(
        "/api/analyze/social",
        "POST",
        {"comment": "This is a terrible video."},
    )
    assert ordinary_criticism["sentiment"] == "Negative"
    assert ordinary_criticism["category"] == "No Specific Issue Detected"

    positive_social = request(
        "/api/analyze/social",
        "POST",
        {"comment": "This video is great and the content is useful."},
    )
    assert positive_social["sentiment"] == "Non-Negative"
    assert positive_social["category"] == "Non-Negative"
    assert positive_social["review_status"] == "resolved"
    assert positive_social["emotion"] == "No negative emotion detected"
    assert positive_social["emotion_confidence"] is None

    positive_shopping = request(
        "/api/analyze/shopping",
        "POST",
        {"comment": "This product is great and works perfectly."},
    )
    assert positive_shopping["sentiment"] == "Non-Negative"
    assert positive_shopping["category"] == "No issue detected"
    assert positive_shopping["severity"] == "Low"
    assert positive_shopping["category"] == "No Specific Issue Detected"

    negated_risk = request(
        "/api/analyze/social",
        "POST",
        {"comment": "This is not harmful content, just criticism."},
    )
    assert negated_risk["category"] != "High Priority / Harmful"

    stats = request("/api/dashboard/stats", token=token)
    assert stats["counts"]["negative_comments"] >= 2
    flagged = request("/api/flagged-comments", token=token)
    assert any(item["id"] == social["id"] for item in flagged)

    request(
        "/api/review",
        "POST",
        {"analysis_id": social["id"], "correct": False, "admin_action": "Review", "review_status": "under_review"},
        token,
    )
    assert any(item["id"] == social["id"] and item["review_status"] == "under_review" for item in request("/api/flagged-comments", token=token))

    reviewed = request(
        "/api/review",
        "POST",
        {"analysis_id": social["id"], "correct": True, "admin_action": "Mark Correct", "review_status": "resolved"},
        token,
    )
    assert reviewed["success"]
    resolved_social = next(item for item in request("/api/flagged-comments", token=token) if item["id"] == social["id"])
    assert resolved_social["review_status"] == "resolved"
    history = request("/api/history")
    assert any(item["id"] == social["id"] for item in history)
    assert any(item["id"] == shopping["id"] for item in request("/api/history?" + urlencode({"category": "Damaged Product"})))
    assert any(item["id"] == shopping["id"] for item in request("/api/history?" + urlencode({"search": "product arrived damaged"})))

    metrics = request("/api/model/metrics", token=token)
    assert metrics["status"] == "demo-trained"
    assert 0 <= metrics["sentiment"]["accuracy"] <= 1
    assert 0 <= metrics["sentiment"]["negative_class"]["precision"] <= 1
    assert 0 <= metrics["sentiment"]["negative_class"]["recall"] <= 1

    print("PASS: health, authentication, shopping, social moderation, dashboard, review, history, and metrics")


if __name__ == "__main__":
    main()
