import json
import sqlite3
from datetime import datetime, date
from pathlib import Path

import bcrypt

from config import ADMIN_PASSWORD, ADMIN_USERNAME, BASE_DIR, COMPARISON_METRICS_PATH, DB_PATH, SECRET_KEY

DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_database():
    conn = get_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            comment TEXT NOT NULL,
            domain TEXT NOT NULL,
            sentiment TEXT,
            emotion TEXT,
            intensity TEXT,
            issues TEXT,
            category TEXT,
            severity TEXT,
            confidence REAL,
            explanation TEXT,
            response TEXT,
            review_status TEXT DEFAULT 'pending',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            analysis_id INTEGER NOT NULL,
            correct INTEGER,
            admin_action TEXT,
            review_status TEXT,
            corrected_sentiment TEXT,
            corrected_category TEXT,
            reviewed_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (analysis_id) REFERENCES analyses(id)
        )
        """
    )
    analysis_columns = {row["name"] for row in conn.execute("PRAGMA table_info(analyses)")}
    for column, sql_type in [("emotion_confidence", "REAL"), ("uncertain", "INTEGER DEFAULT 0")]:
        if column not in analysis_columns:
            conn.execute(f"ALTER TABLE analyses ADD COLUMN {column} {sql_type}")
    review_columns = {row["name"] for row in conn.execute("PRAGMA table_info(reviews)")}
    for column in ["corrected_sentiment", "corrected_category"]:
        if column not in review_columns:
            conn.execute(f"ALTER TABLE reviews ADD COLUMN {column} TEXT")
    conn.commit()
    conn.close()
    seed_default_admin()


def seed_default_admin():
    conn = get_connection()
    hashed = bcrypt.hashpw(ADMIN_PASSWORD.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    existing = conn.execute("SELECT id FROM admins WHERE username = ?", (ADMIN_USERNAME,)).fetchone()
    if not existing:
        conn.execute(
            "INSERT INTO admins (username, password_hash) VALUES (?, ?)",
            (ADMIN_USERNAME, hashed),
        )
        conn.commit()
    conn.close()


def verify_admin(username: str, password: str):
    conn = get_connection()
    row = conn.execute("SELECT password_hash FROM admins WHERE username = ?", (username,)).fetchone()
    conn.close()
    if not row:
        return False
    return bcrypt.checkpw(password.encode("utf-8"), row["password_hash"].encode("utf-8"))


def save_analysis(payload: dict):
    conn = get_connection()
    cursor = conn.execute(
        """
        INSERT INTO analyses (
            comment, domain, sentiment, emotion, intensity, issues, category, severity,
            confidence, emotion_confidence, uncertain, explanation, response, review_status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            payload["comment"],
            payload["domain"],
            payload["sentiment"],
            payload["emotion"],
            payload["intensity"],
            json.dumps(payload.get("issues", [])) if isinstance(payload.get("issues"), list) else (payload.get("issues") or "[]"),
            payload.get("category"),
            payload.get("severity"),
            payload.get("confidence", 0.0),
            payload.get("emotion_confidence"),
            1 if payload.get("uncertain") else 0,
            payload.get("explanation"),
            payload.get("response"),
            payload.get("review_status", "pending"),
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        ),
    )
    analysis_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return analysis_id


def get_history(filters: dict | None = None):
    conn = get_connection()
    query = "SELECT * FROM analyses WHERE 1=1"
    params = []
    if filters:
        for key in ["domain", "sentiment", "emotion", "severity", "review_status"]:
            if filters.get(key):
                if key == "review_status" and filters[key] == "reviewed":
                    query += " AND review_status IN ('reviewed', 'under_review')"
                else:
                    query += f" AND {key} = ?"
                    params.append(filters[key])
        if filters.get("category"):
            query += " AND (category = ? OR issues LIKE ?)"
            params.extend([filters["category"], f"%{filters['category']}%"])
        if filters.get("search"):
            query += " AND comment LIKE ?"
            params.append(f"%{filters['search']}%")
        if filters.get("date"):
            query += " AND date(created_at) = ?"
            params.append(filters["date"])
    sort = filters.get("sort", "newest") if filters else "newest"
    order = "ASC" if sort == "oldest" else "DESC"
    query += f" ORDER BY created_at {order}, id {order}"
    rows = conn.execute(query, tuple(params)).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_flagged_comments(filters: dict | None = None):
    conn = get_connection()
    query = """
        SELECT a.*,
            r.correct AS review_correct,
            r.admin_action AS last_admin_action,
            r.review_status AS last_review_status,
            r.corrected_sentiment,
            r.corrected_category,
            r.reviewed_at
        FROM analyses a
        LEFT JOIN reviews r ON r.id = (
            SELECT MAX(id) FROM reviews WHERE analysis_id = a.id
        )
        WHERE (a.sentiment = 'Negative' OR a.review_status IN ('pending', 'under_review'))
    """
    params = []
    if filters:
        for key in ["domain", "severity", "review_status"]:
            if filters.get(key):
                if key == "review_status" and filters[key] == "reviewed":
                    query += " AND a.review_status IN ('reviewed', 'under_review')"
                else:
                    query += f" AND a.{key} = ?"
                    params.append(filters[key])
        if filters.get("category"):
            query += " AND (a.category = ? OR a.issues LIKE ?)"
            params.extend([filters["category"], f"%{filters['category']}%"])
    query += " ORDER BY a.created_at DESC, a.id DESC"
    rows = conn.execute(
        query,
        tuple(params),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_dashboard_stats():
    conn = get_connection()
    today = date.today().isoformat()
    counts = {
        "total_comments": conn.execute("SELECT COUNT(*) as c FROM analyses").fetchone()["c"],
        "today_comments": conn.execute("SELECT COUNT(*) as c FROM analyses WHERE date(created_at) = ?", (today,)).fetchone()["c"],
        "negative_comments": conn.execute("SELECT COUNT(*) as c FROM analyses WHERE sentiment = 'Negative'",).fetchone()["c"],
        "non_negative_comments": conn.execute("SELECT COUNT(*) as c FROM analyses WHERE sentiment = 'Non-Negative'",).fetchone()["c"],
        "vulgar_abusive": conn.execute("SELECT COUNT(*) as c FROM analyses WHERE category = 'Vulgar / Abusive'",).fetchone()["c"],
        "high_priority": conn.execute("SELECT COUNT(*) as c FROM analyses WHERE category = 'High Priority / Harmful'",).fetchone()["c"],
        "pending_review": conn.execute("SELECT COUNT(*) as c FROM analyses WHERE review_status IN ('pending', 'under_review')",).fetchone()["c"],
        "resolved": conn.execute("SELECT COUNT(*) as c FROM analyses WHERE review_status = 'resolved'",).fetchone()["c"],
    }

    sentiment_distribution = [dict(row) for row in conn.execute("SELECT sentiment, COUNT(*) as count FROM analyses GROUP BY sentiment")]
    emotion_distribution = [dict(row) for row in conn.execute("SELECT emotion, COUNT(*) as count FROM analyses GROUP BY emotion")]
    severity_distribution = [dict(row) for row in conn.execute("SELECT severity, COUNT(*) as count FROM analyses GROUP BY severity")]
    domain_distribution = [dict(row) for row in conn.execute("SELECT domain, COUNT(*) as count FROM analyses GROUP BY domain")]
    review_status_distribution = [dict(row) for row in conn.execute("SELECT review_status, COUNT(*) as count FROM analyses GROUP BY review_status")]
    category_counts = {}
    for row in conn.execute("SELECT category, issues FROM analyses"):
        try:
            issues = json.loads(row["issues"] or "[]")
        except (TypeError, json.JSONDecodeError):
            issues = []
        categories = issues if isinstance(issues, list) and issues else [row["category"] or "No Specific Issue Detected"]
        for category in set(categories):
            category_counts[category] = category_counts.get(category, 0) + 1
    category_distribution = [{"category": category, "count": count} for category, count in sorted(category_counts.items(), key=lambda item: item[1], reverse=True)]
    daily_trend = [dict(row) for row in conn.execute("SELECT date(created_at) as date, COUNT(*) as count FROM analyses GROUP BY date(created_at) ORDER BY date(created_at) DESC LIMIT 7")]

    conn.close()
    return {
        "counts": counts,
        "sentiment_distribution": sentiment_distribution,
        "emotion_distribution": emotion_distribution,
        "severity_distribution": severity_distribution,
        "domain_distribution": domain_distribution,
        "category_distribution": category_distribution,
        "review_status_distribution": review_status_distribution,
        "daily_trend": daily_trend,
    }


def submit_review(
    analysis_id: int,
    correct: bool | None,
    admin_action: str,
    review_status: str,
    corrected_sentiment: str | None = None,
    corrected_category: str | None = None,
):
    conn = get_connection()
    exists = conn.execute("SELECT 1 FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
    if not exists:
        conn.close()
        return False
    conn.execute(
        "INSERT INTO reviews (analysis_id, correct, admin_action, review_status, corrected_sentiment, corrected_category) VALUES (?, ?, ?, ?, ?, ?)",
        (analysis_id, None if correct is None else 1 if correct else 0, admin_action, review_status, corrected_sentiment, corrected_category),
    )
    conn.execute("UPDATE analyses SET review_status = ? WHERE id = ?", (review_status, analysis_id))
    conn.commit()
    conn.close()
    return True


def get_model_metrics():
    metrics_path = BASE_DIR / "backend" / "data" / "model_metrics.json"
    if metrics_path.exists():
        with open(metrics_path, "r", encoding="utf-8") as file:
            metrics = json.load(file)
        if COMPARISON_METRICS_PATH.exists():
            with open(COMPARISON_METRICS_PATH, "r", encoding="utf-8") as file:
                metrics["comparison"] = json.load(file)
        return metrics
    return {"status": "not-trained", "accuracy": 0.0, "precision": 0.0, "recall": 0.0, "f1": 0.0, "confusion_matrix": [[0, 0], [0, 0]]}


def save_model_metrics(metrics: dict):
    path = BASE_DIR / "backend" / "data" / "model_metrics.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        json.dump(metrics, file, ensure_ascii=False, indent=2)
