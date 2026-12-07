from __future__ import annotations

import json
import pickle
import re
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.multiclass import OneVsRestClassifier
from sklearn.multioutput import MultiOutputClassifier
from sklearn.preprocessing import MultiLabelBinarizer

from config import DATASET_PATH, METRICS_PATH, MODEL_PATH

MODEL_VERSION = 5
NEGATED_SENTIMENT_PATTERN = re.compile(
    r"\b(?:do not|does not|did not|not|no|never|don['’]?t|don t|doesn['’]?t|doesn t|didn['’]?t|didn t|cannot|can t)\s+(?:(?:a|an|the|very|really|at all)\s+)*(bad|terrible|awful|poor|hate|hateful|dislike|unhappy|disappointed|worthless)\b"
)


def normalize_text(text: str) -> str:
    if not isinstance(text, str):
        text = str(text or "")
    text = text.lower().replace("\n", " ")
    text = "".join(ch if ch.isalnum() or ch.isspace() or ch in "-'_" else " " for ch in text)
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)
    text = NEGATED_SENTIMENT_PATTERN.sub(lambda match: f"negated_{match.group(1)}", text)
    return " ".join(text.split())


def _classification_metrics(actual, predicted, labels):
    return {
        "accuracy": round(float(accuracy_score(actual, predicted)), 4),
        "precision": round(float(precision_score(actual, predicted, average="weighted", zero_division=0)), 4),
        "recall": round(float(recall_score(actual, predicted, average="weighted", zero_division=0)), 4),
        "f1": round(float(f1_score(actual, predicted, average="weighted", zero_division=0)), 4),
        "confusion_matrix": confusion_matrix(actual, predicted, labels=labels).tolist(),
        "labels": labels,
    }


def train_demo_models():
    dataset_path = DATASET_PATH
    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset not found: {dataset_path}")

    df = pd.read_csv(dataset_path)
    df["text"] = df["text"].fillna("").astype(str).apply(normalize_text)
    df["issue"] = df["issue"].fillna("").astype(str)

    sentiment_vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=1, sublinear_tf=True)
    y_sent = df["sentiment"].astype(str)
    sentiment_model = LogisticRegression(max_iter=500, class_weight="balanced", solver="liblinear", C=0.25)
    sentiment_model.fit(sentiment_vectorizer.fit_transform(df["text"]), y_sent)

    test_path = dataset_path.with_name("sentiment_final.csv")
    if not test_path.exists():
        raise FileNotFoundError(f"Held-out sentiment test set not found: {test_path}")
    test_df = pd.read_csv(test_path)
    test_text = test_df["text"].fillna("").astype(str).apply(normalize_text)
    y_test = test_df["sentiment"].astype(str)
    y_pred = sentiment_model.predict(sentiment_vectorizer.transform(test_text))
    sentiment_metrics = _classification_metrics(y_test, y_pred, ["Negative", "Non-Negative"])
    negative_index = sentiment_metrics["labels"].index("Negative")
    matrix = sentiment_metrics["confusion_matrix"]
    true_negative = matrix[negative_index][negative_index]
    predicted_negative = sum(row[negative_index] for row in matrix)
    actual_negative = sum(matrix[negative_index])
    negative_precision = true_negative / predicted_negative if predicted_negative else 0.0
    negative_recall = true_negative / actual_negative if actual_negative else 0.0
    sentiment_metrics["negative_class"] = {
        "precision": round(negative_precision, 4),
        "recall": round(negative_recall, 4),
        "f1": round(2 * negative_precision * negative_recall / (negative_precision + negative_recall), 4) if negative_precision + negative_recall else 0.0,
        "support": int(actual_negative),
    }
    sentiment_metrics["test_size"] = int(len(test_df))
    sentiment_metrics["evaluation"] = "separate held-out dataset; vectorizer fitted on training data only"

    emotion_df = df[df["sentiment"].astype(str) == "Negative"]
    emotion_vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=1, sublinear_tf=True)
    X_emo = emotion_vectorizer.fit_transform(emotion_df["text"])
    y_emo = emotion_df["emotion"].fillna("Disappointment").astype(str)
    emotion_model = LogisticRegression(max_iter=500, class_weight="balanced", solver="liblinear")
    emotion_model.fit(X_emo, y_emo)
    emotion_metrics = {"status": "not independently evaluated", "note": "No separate emotion test set is available."}

    issue_labels = [label.strip() for label in df["issue"].fillna("").astype(str).str.split(";").sum() if label.strip()]
    issue_labels = sorted(set(issue_labels))
    issue_vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
    X_issue = issue_vectorizer.fit_transform(df["text"])
    mlb = MultiLabelBinarizer(classes=issue_labels)
    issue_targets = mlb.fit_transform(
        [[label.strip() for label in issue.split(";") if label.strip()] for issue in df["issue"].fillna("").astype(str)]
    )
    issue_model = OneVsRestClassifier(LogisticRegression(max_iter=500, class_weight="balanced", solver="liblinear"))
    issue_model.fit(X_issue, issue_targets)

    model_bundle = {
        "model_version": MODEL_VERSION,
        "sentiment_vectorizer": sentiment_vectorizer,
        "sentiment_model": sentiment_model,
        "emotion_vectorizer": emotion_vectorizer,
        "emotion_model": emotion_model,
        "issue_vectorizer": issue_vectorizer,
        "issue_model": issue_model,
        "mlb": mlb,
        "sentiment_metrics": sentiment_metrics,
        "emotion_metrics": emotion_metrics,
        "issue_labels": issue_labels,
    }

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model_bundle, MODEL_PATH)

    metrics = {
        "sentiment": sentiment_metrics,
        "emotion": emotion_metrics,
        "issue_labels": issue_labels,
        "status": "demo-trained",
        "note": "Demo dataset; metrics are measured on a separate held-out set and do not establish production performance.",
    }
    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(METRICS_PATH, "w", encoding="utf-8") as file:
        json.dump(metrics, file, ensure_ascii=False, indent=2)

    return model_bundle


def load_demo_models():
    if MODEL_PATH.exists() and MODEL_PATH.stat().st_mtime >= DATASET_PATH.stat().st_mtime:
        bundle = joblib.load(MODEL_PATH)
        if bundle.get("model_version") == MODEL_VERSION:
            return bundle
    return train_demo_models()
