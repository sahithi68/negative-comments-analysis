from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC

from config import COMPARISON_METRICS_PATH
from ml.model_registry import normalize_text

KAGGLE_DATASET = "nicapotato/womens-ecommerce-clothing-reviews"
OUTPUT_PATH = COMPARISON_METRICS_PATH


def clean_text(text: str) -> str:
    normalized = normalize_text(text)
    return " ".join(
        "".join(character if character.isalnum() or character.isspace() else " " for character in normalized).split()
    )


def _find_kaggle_csv(dataset_directory: Path) -> Path:
    for csv_path in dataset_directory.rglob("*.csv"):
        columns = {column.strip().lower() for column in pd.read_csv(csv_path, nrows=0).columns}
        if "rating" in columns and "review text" in columns:
            return csv_path
    raise FileNotFoundError("The downloaded Kaggle dataset did not contain Review Text and Rating columns.")


def _load_dataset(csv_path: Path | None) -> tuple[pd.Series, pd.Series, dict]:
    if csv_path is None:
        import kagglehub

        dataset_directory = Path(kagglehub.dataset_download(KAGGLE_DATASET))
        csv_path = _find_kaggle_csv(dataset_directory)
        source = f"Kaggle: {KAGGLE_DATASET}"
    else:
        if not csv_path.exists():
            raise FileNotFoundError(f"Dataset CSV not found: {csv_path}")
        source = str(csv_path)

    frame = pd.read_csv(csv_path)
    original_shape = list(frame.shape)
    original_columns = frame.columns.tolist()
    sample_records = frame.head(5).fillna("").to_dict(orient="records")
    columns = {column.strip().lower(): column for column in frame.columns}
    if "rating" in columns and "review text" in columns:
        text_column = columns["review text"]
        rating_column = columns["rating"]
        ratings = pd.to_numeric(frame[rating_column], errors="coerce")
        valid_ratings = ratings.between(1, 5)
        frame = frame.loc[valid_ratings].copy()
        frame["sentiment"] = ratings.loc[valid_ratings].map(
            lambda rating: "Negative" if rating <= 2 else "Non-Negative"
        )
    elif "text" in columns and "sentiment" in columns:
        text_column = columns["text"]
        sentiment_column = columns["sentiment"]
        frame["sentiment"] = frame[sentiment_column].astype(str).str.strip()
        frame = frame[frame["sentiment"].isin(["Negative", "Non-Negative"])].copy()
    else:
        raise ValueError("CSV must contain Kaggle Review Text/Rating columns or text/sentiment columns.")

    frame = frame.dropna(subset=[text_column]).copy()
    frame[text_column] = frame[text_column].astype(str).str.strip()
    frame = frame[frame[text_column].ne("")]
    frame[text_column] = frame[text_column].map(clean_text)
    frame = frame[frame[text_column].ne("")]
    frame = frame.drop_duplicates(subset=[text_column])
    texts = frame[text_column]
    labels = frame["sentiment"].map({"Negative": 1, "Non-Negative": 0})
    if labels.isna().any() or labels.nunique() != 2:
        raise ValueError("The dataset must contain both Negative and Non-Negative examples.")
    dataset_info = {
        "source": source,
        "shape": original_shape,
        "columns": original_columns,
        "sample_records": sample_records,
        "text_column": text_column,
        "target_column": rating_column if "rating" in columns and "review text" in columns else sentiment_column,
        "cleaned_rows": int(len(frame)),
        "class_distribution": frame["sentiment"].value_counts().to_dict(),
        "rating_mapping": (
            "Ratings 1-2 are Negative; ratings 3-5 are Non-Negative."
            if "rating" in columns and "review text" in columns
            else "Labels are used as provided: Negative maps to 1 and Non-Negative maps to 0."
        ),
    }
    return texts, labels.astype(int), dataset_info


def train_and_compare(csv_path: Path | None = None, output_path: Path = OUTPUT_PATH):
    texts, labels, dataset_info = _load_dataset(csv_path)
    train_texts, test_texts, y_train, y_test = train_test_split(
        texts,
        labels,
        test_size=0.2,
        random_state=42,
        stratify=labels,
    )

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        min_df=2,
        max_features=50000,
        sublinear_tf=True,
        strip_accents="unicode",
    )
    X_train = vectorizer.fit_transform(train_texts)
    X_test = vectorizer.transform(test_texts)

    models = {
        "Logistic Regression": LogisticRegression(
            max_iter=1000,
            class_weight="balanced",
            solver="liblinear",
            random_state=42,
        ),
        "Linear SVM": LinearSVC(
            class_weight="balanced",
            random_state=42,
            max_iter=5000,
        ),
        "Multinomial Naive Bayes": MultinomialNB(),
    }

    results = []
    fitted_models = {}
    for model_name, model in models.items():
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)
        matrix = confusion_matrix(y_test, y_pred, labels=[0, 1])
        true_negative, false_positive, false_negative, true_positive = matrix.ravel()
        metrics = {
            "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
            "precision": round(float(precision_score(y_test, y_pred, average="binary", pos_label=1, zero_division=0)), 4),
            "recall": round(float(recall_score(y_test, y_pred, average="binary", pos_label=1, zero_division=0)), 4),
            "f1_score": round(float(f1_score(y_test, y_pred, average="binary", pos_label=1, zero_division=0)), 4),
            "confusion_matrix": matrix.tolist(),
            "confusion_counts": {
                "true_negative": int(true_negative),
                "false_positive": int(false_positive),
                "false_negative": int(false_negative),
                "true_positive": int(true_positive),
            },
            "labels": ["Non-Negative", "Negative"],
        }
        results.append(
            {
                "model": model_name,
                **metrics,
                "negative_f1": metrics["f1_score"],
            }
        )
        fitted_models[model_name] = model

    best_result = max(results, key=lambda result: result["f1_score"])
    comparison = {
        **dataset_info,
        "dataset_size": int(len(texts)),
        "test_size": int(len(test_texts)),
        "test_fraction": 0.2,
        "random_state": 42,
        "feature_count": int(X_train.shape[1]),
        "evaluation": "All models use the same stratified 20% holdout; TF-IDF is fit on training rows only. Precision, recall, and F1 are for the Negative class.",
        "selection_metric": "f1_score",
        "recommended_model": best_result["model"],
        "best_model_metrics": {key: best_result[key] for key in ("accuracy", "precision", "recall", "f1_score")},
        "recommendation_reason": "Automatically selected for the highest Negative-class F1, which balances finding negative reviews with avoiding false alarms.",
        "results": results,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(comparison, indent=2), encoding="utf-8")
    return comparison, vectorizer, fitted_models[best_result["model"]]


def compare_models(csv_path: Path | None = None, output_path: Path = OUTPUT_PATH) -> dict:
    comparison, _, _ = train_and_compare(csv_path, output_path)
    return comparison


def predict_comment(comment: str, vectorizer, model) -> tuple[str, str]:
    cleaned_comment = clean_text(comment)
    prediction = int(model.predict(vectorizer.transform([cleaned_comment]))[0])
    label = "Negative" if prediction == 1 else "Non-Negative"
    message = "Negative Comment Detected" if prediction == 1 else "Non-Negative Comment"
    return label, message


def _print_summary(comparison: dict) -> None:
    print(f"Dataset shape: {tuple(comparison['shape'])}")
    print(f"Columns: {comparison['columns']}")
    print(f"Text column: {comparison['text_column']}; target column: {comparison['target_column']}")
    print("Sample records:")
    print(pd.DataFrame(comparison["sample_records"]).to_string(index=False))
    print(f"Rows after cleaning and deduplication: {comparison['cleaned_rows']}")
    print(f"Class distribution: {comparison['class_distribution']}")
    print("\nModel comparison (Negative class):")
    table = pd.DataFrame(comparison["results"])[["model", "accuracy", "precision", "recall", "f1_score"]]
    print(table.to_string(index=False, float_format=lambda value: f"{value * 100:.2f}%"))
    for result in comparison["results"]:
        print(f"\n{result['model']} confusion matrix (actual rows, predicted columns; {result['labels']}):")
        print(pd.DataFrame(
            result["confusion_matrix"],
            index=["Actual Non-Negative", "Actual Negative"],
            columns=["Predicted Non-Negative", "Predicted Negative"],
        ))
        print("TN={true_negative}, FP={false_positive}, FN={false_negative}, TP={true_positive}".format(**result["confusion_counts"]))
    best = comparison["best_model_metrics"]
    print(f"\nBest Performing Model: {comparison['recommended_model']}")
    print(f"Accuracy: {best['accuracy']:.2%}; Precision: {best['precision']:.2%}; Recall: {best['recall']:.2%}; F1-Score: {best['f1_score']:.2%}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare sentiment classifiers on Kaggle review data.")
    parser.add_argument("--csv", type=Path, help="Local Kaggle CSV; defaults to downloading the public dataset.")
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH, help="Path for comparison metrics JSON.")
    parser.add_argument("--comment", help="Comment to classify with the automatically selected best model.")
    args = parser.parse_args()
    comparison, vectorizer, model = train_and_compare(args.csv, args.output)
    _print_summary(comparison)
    comment = args.comment if args.comment is not None else input("\nEnter a comment to classify: ")
    label, message = predict_comment(comment, vectorizer, model)
    print(f"\nComment: {comment}\nPrediction: {message} ({label})")
    print(f"\nDetailed results saved to {args.output}")


if __name__ == "__main__":
    main()