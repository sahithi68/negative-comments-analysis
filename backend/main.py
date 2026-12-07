from __future__ import annotations

import hashlib
import hmac
import time
from base64 import urlsafe_b64encode
from datetime import datetime

from fastapi import FastAPI, Header, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config import APP_NAME, CORS_ORIGINS, SECRET_KEY
from database import (
    ensure_database,
    get_dashboard_stats,
    get_flagged_comments,
    get_history,
    get_model_metrics,
    save_analysis,
    submit_review,
    verify_admin,
)
from ml.model_registry import load_demo_models
from services.analysis_service import analyze_comment

app = FastAPI(title=APP_NAME)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalysisRequest(BaseModel):
    comment: str = Field(..., min_length=1, max_length=5000)


class ReviewRequest(BaseModel):
    analysis_id: int
    correct: bool | None = None
    admin_action: str
    review_status: str = Field(default="resolved", pattern="^(pending|under_review|reviewed|correct|incorrect|resolved)$")
    corrected_sentiment: str | None = Field(default=None, pattern="^(Negative|Non-Negative)$")
    corrected_category: str | None = Field(default=None, max_length=120)


class AdminLoginRequest(BaseModel):
    username: str
    password: str


@app.on_event("startup")
def startup_event():
    ensure_database()
    load_demo_models()


@app.get("/api/health")
def health_check():
    return {"status": "ok", "message": "NEGATIVE COMMENTS DETECTION SYSTEM API is running"}


def require_admin(authorization: str | None):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin authentication required")
    token = authorization.split(" ", 1)[1]
    try:
        encoded_expiry, signature = token.split(".", 1)
        expiry = int(encoded_expiry)
    except (ValueError, TypeError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin token")
    expected = urlsafe_b64encode(
        hmac.new(SECRET_KEY.encode("utf-8"), encoded_expiry.encode("ascii"), hashlib.sha256).digest()
    ).decode("ascii").rstrip("=")
    if expiry < int(time.time()) or not hmac.compare_digest(signature, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin token")


def create_admin_token():
    encoded_expiry = str(int(time.time()) + 60 * 60 * 8)
    signature = urlsafe_b64encode(
        hmac.new(SECRET_KEY.encode("utf-8"), encoded_expiry.encode("ascii"), hashlib.sha256).digest()
    ).decode("ascii").rstrip("=")
    return f"{encoded_expiry}.{signature}"


@app.post("/api/admin/login")
def admin_login(payload: AdminLoginRequest):
    if not verify_admin(payload.username, payload.password):
        raise HTTPException(status_code=401, detail="Invalid admin credentials")
    return {"token": create_admin_token(), "username": payload.username, "role": "admin"}


@app.post("/api/analyze/shopping")
def analyze_shopping(payload: AnalysisRequest):
    result = analyze_comment("shopping", payload.comment)
    result["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    analysis_id = save_analysis(result)
    result["id"] = analysis_id
    return result


@app.post("/api/analyze/social")
def analyze_social(payload: AnalysisRequest):
    result = analyze_comment("social", payload.comment)
    result["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    analysis_id = save_analysis(result)
    result["id"] = analysis_id
    return result


@app.get("/api/history")
def history(
    domain: str | None = None,
    sentiment: str | None = None,
    emotion: str | None = None,
    severity: str | None = None,
    category: str | None = None,
    date: str | None = None,
    search: str | None = None,
    sort: str = "newest",
    review_status: str | None = None,
):
    if sort not in {"newest", "oldest"}:
        raise HTTPException(status_code=400, detail="Sort must be newest or oldest")
    filters = {"domain": domain, "sentiment": sentiment, "emotion": emotion, "severity": severity, "category": category, "date": date, "search": search, "sort": sort, "review_status": review_status}
    return get_history(filters)


@app.get("/api/flagged-comments")
def flagged_comments(
    domain: str | None = None,
    severity: str | None = None,
    category: str | None = None,
    review_status: str | None = None,
    authorization: str | None = Header(default=None),
):
    require_admin(authorization)
    return get_flagged_comments({"domain": domain, "severity": severity, "category": category, "review_status": review_status})


@app.get("/api/dashboard/stats")
def dashboard_stats(authorization: str | None = Header(default=None)):
    require_admin(authorization)
    return get_dashboard_stats()


@app.get("/api/model/metrics")
def model_metrics(authorization: str | None = Header(default=None)):
    require_admin(authorization)
    return get_model_metrics()


@app.post("/api/review")
def review(payload: ReviewRequest, authorization: str | None = Header(default=None)):
    require_admin(authorization)
    if not submit_review(
        payload.analysis_id,
        payload.correct,
        payload.admin_action,
        payload.review_status,
        payload.corrected_sentiment,
        payload.corrected_category,
    ):
        raise HTTPException(status_code=404, detail="Analysis record not found")
    return {"success": True, "message": "Review saved successfully"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
