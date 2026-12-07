from __future__ import annotations

import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

APP_NAME = os.getenv("APP_NAME", "NEGATIVE COMMENTS DETECTION SYSTEM")
APP_ENV = os.getenv("APP_ENV", "development")
SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_urlsafe(48)
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")
CORS_ORIGINS = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if origin.strip()]
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./backend/data/negative_comments.db")

DB_PATH = BASE_DIR / "backend" / "data" / "negative_comments.db"
DATASET_PATH = BASE_DIR / "datasets" / "demo_comments.csv"
MODEL_DIR = BASE_DIR / "trained_models"
MODEL_PATH = MODEL_DIR / "demo_model_bundle.joblib"
METRICS_PATH = BASE_DIR / "backend" / "data" / "model_metrics.json"
COMPARISON_METRICS_PATH = BASE_DIR / "backend" / "data" / "model_comparison.json"
