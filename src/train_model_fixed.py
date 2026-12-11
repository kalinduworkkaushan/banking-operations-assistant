from pathlib import Path
import json
import joblib
import pandas as pd

from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score
)

ROOT = Path(__file__).resolve().parents[1]

BASELINE_PATH = ROOT / "data" / "baseline_train.csv"
ADDITIONAL_PATH = ROOT / "data" / "additional_training_requests.csv"
HOLDOUT_PATH = ROOT / "evaluation" / "fixed_holdout.csv"

MODEL_PATH = ROOT / "models" / "banking_classifier.joblib"
PREDICTIONS_PATH = ROOT / "evaluation" / "holdout_predictions.csv"
METADATA_PATH = ROOT / "models" / "model_metadata.json"

def main():
    baseline = pd.read_csv(BASELINE_PATH)
    additional = pd.read_csv(ADDITIONAL_PATH)
    holdout = pd.read_csv(HOLDOUT_PATH)

    train = pd.concat([baseline, additional], ignore_index=True)

    required = {"request_text", "category"}
    if not required.issubset(train.columns):
        raise ValueError("Training data has missing required columns.")

    if not {"request_text", "actual_category"}.issubset(holdout.columns):
        raise ValueError("Fixed holdout has missing required columns.")

    train["request_text"] = train["request_text"].astype(str).str.strip()
    holdout["request_text"] = holdout["request_text"].astype(str).str.strip()

    if train["request_text"].str.lower().duplicated().any():
        raise ValueError("Duplicate training requests detected.")

    overlap = (
        set(train["request_text"].str.lower())
        & set(holdout["request_text"].str.lower())
    )
    if overlap:
        raise ValueError(f"Training/holdout leakage detected: {len(overlap)}")

    if set(train["category"]) != set(holdout["actual_category"]):
        raise ValueError("Training and holdout categories do not match.")

    X_train = train["request_text"]
    y_train = train["category"]
    X_test = holdout["request_text"]
    y_test = holdout["actual_category"]

    model = Pipeline([
        ("tfidf", TfidfVectorizer(
            lowercase=True,
            strip_accents="unicode",
            ngram_range=(1, 2),
            min_df=1,
            sublinear_tf=True
        )),
        ("classifier", LogisticRegression(
            max_iter=2000,
            class_weight="balanced",
            random_state=42
        ))
    ])

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)
    probabilities = model.predict_proba(X_test)
    confidence = probabilities.max(axis=1)

    accuracy = accuracy_score(y_test, predictions)
    macro_f1 = f1_score(y_test, predictions, average="macro")

    results = pd.DataFrame({
        "request_text": X_test,
        "actual_category": y_test,
        "predicted_category": predictions,
        "confidence": confidence
    })

    results.to_csv(PREDICTIONS_PATH, index=False, encoding="utf-8")
    joblib.dump(model, MODEL_PATH)

    metadata = {
        "model": "TF-IDF + Logistic Regression",
        "training_examples": len(X_train),
        "holdout_examples": len(X_test),
        "categories": sorted(train["category"].unique().tolist()),
        "random_state": 42,
        "dataset_type": "Manually authored synthetic examples",
        "evaluation_protocol": "Fixed original 30-example stratified holdout",
        "accuracy": float(accuracy),
        "macro_f1": float(macro_f1)
    }

    METADATA_PATH.write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8"
    )

    labels = sorted(train["category"].unique())

    print("\nFIXED-HOLDOUT MODEL EVALUATION")
    print("==============================")
    print("Training examples:", len(X_train))
    print("Holdout examples:", len(X_test))
    print("Accuracy:", round(accuracy, 4))
    print("Macro F1:", round(macro_f1, 4))

    print("\nClassification report:")
    print(classification_report(
        y_test, predictions, labels=labels, zero_division=0
    ))

    print("Confusion matrix:")
    print(pd.DataFrame(
        confusion_matrix(y_test, predictions, labels=labels),
        index=labels,
        columns=labels
    ).to_string())

    print("\nSaved model:", MODEL_PATH)
    print("Saved predictions:", PREDICTIONS_PATH)
    print("Saved metadata:", METADATA_PATH)

    print("\nLIMITATION: Synthetic data and a small fixed holdout do not establish real-world banking accuracy.")

if __name__ == "__main__":
    main()
