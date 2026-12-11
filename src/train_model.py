from pathlib import Path
import json
import joblib
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "training_requests.csv"
MODEL_DIR = ROOT / "models"
MODEL_PATH = MODEL_DIR / "banking_classifier.joblib"
PREDICTIONS_PATH = ROOT / "evaluation" / "holdout_predictions.csv"
METADATA_PATH = MODEL_DIR / "model_metadata.json"

def main():
    MODEL_DIR.mkdir(exist_ok=True)
    PREDICTIONS_PATH.parent.mkdir(exist_ok=True)

    df = pd.read_csv(DATA_PATH)
    required = {"request_text", "category"}

    if not required.issubset(df.columns):
        raise ValueError(f"Dataset must contain: {required}")

    df = df.dropna(subset=["request_text", "category"])
    df["request_text"] = df["request_text"].astype(str).str.strip()
    df = df[df["request_text"] != ""]

    if df["category"].nunique() < 2:
        raise ValueError("At least two categories are required.")

    X_train, X_test, y_train, y_test = train_test_split(
        df["request_text"],
        df["category"],
        test_size=0.25,
        random_state=42,
        stratify=df["category"]
    )

    model = Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                lowercase=True,
                strip_accents="unicode",
                ngram_range=(1, 2),
                min_df=1,
                sublinear_tf=True
            )
        ),
        (
            "classifier",
            LogisticRegression(
                max_iter=2000,
                class_weight="balanced",
                random_state=42
            )
        )
    ])

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)
    probabilities = model.predict_proba(X_test)
    confidence = probabilities.max(axis=1)

    holdout = pd.DataFrame({
        "request_text": X_test.values,
        "actual_category": y_test.values,
        "predicted_category": predictions,
        "confidence": confidence
    })

    holdout.to_csv(PREDICTIONS_PATH, index=False, encoding="utf-8")

    joblib.dump(model, MODEL_PATH)

    metadata = {
        "model": "TF-IDF + Logistic Regression",
        "training_examples": int(len(X_train)),
        "holdout_examples": int(len(X_test)),
        "categories": sorted(df["category"].unique().tolist()),
        "random_state": 42,
        "test_size": 0.25,
        "dataset_type": "Manually authored synthetic examples",
        "accuracy": float(accuracy_score(y_test, predictions))
    }

    METADATA_PATH.write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8"
    )

    print("MODEL TRAINING COMPLETED")
    print("------------------------")
    print("Training examples:", len(X_train))
    print("Holdout examples:", len(X_test))
    print("Categories:", df["category"].nunique())
    print("Holdout accuracy:", round(accuracy_score(y_test, predictions), 4))
    print("Model saved:", MODEL_PATH)
    print("Holdout predictions saved:", PREDICTIONS_PATH)

if __name__ == "__main__":
    main()
