from pathlib import Path
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support
)

ROOT = Path(__file__).resolve().parents[1]
INPUT_PATH = ROOT / "evaluation" / "holdout_predictions.csv"
OUTPUT_DIR = ROOT / "evaluation"

def main():
    if not INPUT_PATH.exists():
        raise FileNotFoundError(
            "Run python src/train_model.py before evaluation."
        )

    df = pd.read_csv(INPUT_PATH)

    actual = df["actual_category"]
    predicted = df["predicted_category"]
    labels = sorted(actual.unique())

    accuracy = accuracy_score(actual, predicted)

    precision, recall, f1, _ = precision_recall_fscore_support(
        actual,
        predicted,
        average="macro",
        zero_division=0
    )

    print("\nHOLDOUT MODEL EVALUATION")
    print("========================")
    print("Holdout examples:", len(df))
    print(f"Accuracy:         {accuracy:.4f}")
    print(f"Macro precision:  {precision:.4f}")
    print(f"Macro recall:     {recall:.4f}")
    print(f"Macro F1-score:   {f1:.4f}")

    print("\nClassification report:")
    print(classification_report(
        actual,
        predicted,
        labels=labels,
        zero_division=0
    ))

    matrix = confusion_matrix(
        actual,
        predicted,
        labels=labels
    )

    matrix_df = pd.DataFrame(
        matrix,
        index=labels,
        columns=labels
    )

    matrix_path = OUTPUT_DIR / "confusion_matrix.csv"
    matrix_df.to_csv(matrix_path, encoding="utf-8")

    print("Confusion matrix:")
    print(matrix_df.to_string())
    print("\nSaved:", matrix_path)

    print(
        "\nLIMITATION: This evaluation uses a small, "
        "manually authored synthetic dataset. "
        "It does not establish real-world banking accuracy."
    )

if __name__ == "__main__":
    main()
