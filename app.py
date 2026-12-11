from __future__ import annotations

import io
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import streamlit as st

from src.predict import predict_request

ROOT = Path(__file__).resolve().parent
METRICS_PATH = ROOT / "models" / "model_metadata.json"
PREDICTIONS_PATH = ROOT / "evaluation" / "holdout_predictions.csv"

st.set_page_config(
    page_title="Banking Operations Assistant",
    page_icon="🏦",
    layout="wide"
)

PRIORITY_TERMS = {
    "Critical": [
        "fraud", "scam", "unauthorized",
        "compromised", "phishing", "account takeover",
        "unknown transaction", "not authorized"
    ],
    "High": [
        "lost card", "lost my card", "stolen card", "card was stolen", "blocked", "urgent", "cannot access",
        "failed payment", "missing money",
        "money missing", "account locked"
    ],
    "Medium": [
        "error", "incorrect", "delayed",
        "charged", "not received", "not arrived", "payment failed", "transfer failed", "withdrawal failed", "cash withdrawal failed", "balance was reduced"
    ],
}

RESPONSE_TEMPLATES = {
    "Fraud concern": (
        "Thank you for reporting this. For your security, "
        "please contact the bank through its official, verified "
        "channel immediately. Do not share your PIN, password, "
        "OTP or full card details. A trained employee must verify "
        "the case and follow the bank's fraud-escalation procedure."
    ),
    "Account access": (
        "Thank you for contacting us about account access. "
        "Please use the bank's official app or website to follow "
        "its account-recovery process. Never share your password "
        "or OTP. If access remains unavailable, a support employee "
        "should verify your identity through the approved process."
    ),
    "Card issue": (
        "Thank you for reporting the card issue. Please use the "
        "bank's official channel to check card status or request "
        "assistance. If your card is lost, stolen or potentially "
        "compromised, contact the bank immediately using a verified number."
    ),
    "Payment or transfer": (
        "Thank you for contacting us about your payment or transfer. "
        "Please keep the transaction reference and date available. "
        "A support employee should check the transaction through "
        "approved internal systems. Do not send full account or card "
        "credentials by email or chat."
    ),
    "Account information": (
        "Thank you for your enquiry. Please check account information "
        "through the bank's authenticated app, website or a verified "
        "branch/contact channel. A support employee can assist after "
        "completing the bank's identity-verification process."
    ),
    "Other / review": (
        "Thank you for contacting us. Your request needs review by "
        "a support employee so it can be directed to the correct team. "
        "Please do not share passwords, PINs, OTPs or full card details."
    ),
}


def determine_priority(text: str, possible_fraud: bool) -> str:
    value = str(text).lower()

    # Fraud-related requests always receive the highest priority.
    if possible_fraud:
        return "Critical"

    for level in ["Critical", "High", "Medium"]:
        if any(term in value for term in PRIORITY_TERMS[level]):
            return level

    return "Low"


def process_frame(df: pd.DataFrame) -> pd.DataFrame:
    required = {
        "request_id",
        "request_text",
        "channel",
        "received_at"
    }

    missing = required - set(df.columns)

    if missing:
        raise ValueError(
            "Missing required columns: "
            + ", ".join(sorted(missing))
        )

    out = df.copy()
    out["request_text"] = out["request_text"].fillna("").astype(str)

    predictions = []

    for text in out["request_text"]:
        if not text.strip():
            predictions.append({
                "category": "Other / review",
                "confidence": 0.0,
                "possible_fraud": False,
                "human_review_required": True,
                "classification_note": "Empty request — manual review required"
            })
            continue

        predictions.append(predict_request(text))

    prediction_df = pd.DataFrame(predictions, index=out.index)

    out["category"] = prediction_df["category"]
    out["model_confidence"] = prediction_df["confidence"]
    out["possible_fraud"] = prediction_df["possible_fraud"]

    out["priority"] = [
        determine_priority(text, fraud)
        for text, fraud in zip(
            out["request_text"],
            out["possible_fraud"]
        )
    ]

    out["classification_note"] = prediction_df["classification_note"]

    out["suggested_response"] = (
        out["category"].map(RESPONSE_TEMPLATES)
    )

    out["human_review_required"] = (
        prediction_df["human_review_required"]
        | out["priority"].isin(["Critical", "High"])
        | (out["category"] == "Other / review")
    )

    out["processed_at_utc"] = (
        datetime.now(timezone.utc).isoformat(timespec="seconds")
    )

    return out


def make_sample():
    rows = [
        ("REQ-1001", "I see an unauthorized card transaction that I did not make.", "Mobile app", "2026-12-08 09:12"),
        ("REQ-1002", "My online banking login is locked and I cannot access my account.", "Web", "2026-12-08 09:25"),
        ("REQ-1003", "My transfer to a beneficiary has not arrived.", "Call centre", "2026-12-08 10:05"),
        ("REQ-1004", "My debit card was stolen and I need help immediately.", "Branch", "2026-12-08 10:32"),
        ("REQ-1005", "Please explain the monthly account maintenance fee.", "Email", "2026-12-08 11:10"),
        ("REQ-1006", "I think this message is a phishing scam.", "Mobile app", "2026-12-08 11:45"),
        ("REQ-1007", "ATM cash withdrawal failed but my balance was reduced.", "Call centre", "2026-12-08 12:20"),
        ("REQ-1008", "Please send information about how to download my statement.", "Email", "2026-12-08 13:05"),
        ("REQ-1009", "I cannot receive my OTP to sign in.", "Web", "2026-12-08 13:40"),
        ("REQ-1010", "I have a question about the interest rate on my savings account.", "Branch", "2026-12-08 14:15"),
        ("REQ-1011", "There is an unknown transaction on my account.", "Mobile app", "2026-12-08 14:42"),
        ("REQ-1012", "My card is blocked and a payment failed.", "Call centre", "2026-12-08 15:00"),
    ]

    return pd.DataFrame(
        rows,
        columns=[
            "request_id",
            "request_text",
            "channel",
            "received_at"
        ]
    )


def excel_bytes(frame):
    buffer = io.BytesIO()

    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        frame.to_excel(
            writer,
            sheet_name="Processed Requests",
            index=False
        )

        frame.groupby(
            ["category", "priority"]
        ).size().reset_index(
            name="request_count"
        ).to_excel(
            writer,
            sheet_name="KPI Summary",
            index=False
        )

    return buffer.getvalue()


# Sidebar
st.title("🏦 Banking Operations Assistant")

st.caption(
    "An ML-assisted prototype for classifying synthetic banking "
    "service requests and preparing employee-reviewed response drafts."
)

st.warning(
    "Demonstration only. Uses a small synthetic training dataset. "
    "It is not connected to a bank, customer accounts or payment "
    "systems. Never upload real customer or confidential data."
)

with st.sidebar:
    st.header("Demo controls")

    source = st.radio(
        "Choose input",
        ["Use synthetic sample", "Upload CSV"],
        index=0
    )

    st.markdown("---")
    st.markdown("**Safety boundaries**")
    st.write("• No customer authentication or account actions")
    st.write("• No autonomous customer messaging")
    st.write("• High-risk and uncertain cases require human review")
    st.write("• Never enter passwords, PINs, OTPs or real account details")


# Input
if source == "Use synthetic sample":
    raw = make_sample()
    st.info("Loaded 12 fictional requests for demonstration.")

else:
    uploaded = st.file_uploader(
        "Upload a CSV with request_id, request_text, channel, received_at",
        type=["csv"]
    )

    if uploaded is None:
        st.stop()

    try:
        raw = pd.read_csv(uploaded)
    except Exception as exc:
        st.error(f"Could not read CSV: {exc}")
        st.stop()


# Process requests
try:
    result = process_frame(raw)
except Exception as exc:
    st.error(f"Processing failed: {exc}")
    st.stop()


# Operational overview
st.subheader("Operational overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Requests processed", len(result))

c2.metric(
    "High / critical",
    int(result["priority"].isin(["High", "Critical"]).sum())
)

c3.metric(
    "Flagged for human review",
    int(result["human_review_required"].sum())
)

c4.metric(
    "Needs categorisation review",
    int((result["category"] == "Other / review").sum())
)

left, right = st.columns(2)

with left:
    st.markdown("**Requests by category**")
    st.bar_chart(result["category"].value_counts())

with right:
    st.markdown("**Requests by priority**")
    st.bar_chart(
        result["priority"].value_counts().reindex(
            ["Critical", "High", "Medium", "Low"]
        ).fillna(0)
    )


# Model evaluation
st.subheader("ML model evaluation")

if METRICS_PATH.exists() and PREDICTIONS_PATH.exists():
    try:
        metadata = json.loads(
            METRICS_PATH.read_text(encoding="utf-8")
        )

        holdout = pd.read_csv(PREDICTIONS_PATH)

        from sklearn.metrics import f1_score

        actual = holdout["actual_category"]
        predicted = holdout["predicted_category"]

        accuracy = (actual == predicted).mean()
        macro_f1 = f1_score(
            actual,
            predicted,
            average="macro",
            zero_division=0
        )

        m1, m2, m3 = st.columns(3)

        m1.metric("Holdout accuracy", f"{accuracy:.1%}")
        m2.metric("Macro F1-score", f"{macro_f1:.3f}")
        m3.metric(
            "Holdout examples",
            int(metadata["holdout_examples"])
        )

        st.caption(
            f"Model: {metadata['model']} | "
            f"Training examples: {metadata['training_examples']} | "
            f"Categories: {len(metadata['categories'])}"
        )

        st.warning(
            "Evaluation uses only 30 holdout examples from a small, "
            "manually authored synthetic dataset. These results are "
            "not evidence of real-world banking accuracy."
        )

    except Exception as exc:
        st.error(f"Could not load evaluation metrics: {exc}")

else:
    st.info(
        "Evaluation files are missing. Run the model training "
        "and evaluation scripts first."
    )


# Request queue
st.subheader("Request queue")

priority_filter = st.multiselect(
    "Filter by priority",
    ["Critical", "High", "Medium", "Low"],
    default=["Critical", "High", "Medium", "Low"]
)

category_filter = st.multiselect(
    "Filter by category",
    sorted(result["category"].unique()),
    default=sorted(result["category"].unique())
)

view = result[
    result["priority"].isin(priority_filter)
    & result["category"].isin(category_filter)
]

st.dataframe(
    view[
        [
            "request_id",
            "received_at",
            "channel",
            "category",
            "model_confidence",
            "priority",
            "classification_note",
            "human_review_required"
        ]
    ],
    width="stretch",
    hide_index=True
)


# Employee review workspace
st.subheader("Employee review workspace")

selected_id = st.selectbox(
    "Select a request",
    result["request_id"].tolist()
)

selected = result[
    result["request_id"] == selected_id
].iloc[0]

st.write(f"**Request:** {selected['request_text']}")

st.write(
    f"**Suggested category:** {selected['category']} | "
    f"**Priority:** {selected['priority']} | "
    f"**ML confidence:** {selected['model_confidence']:.1%}"
)

if selected["possible_fraud"]:
    st.error(
        "Potential fraud-related wording detected. "
        "Immediate employee review is required."
    )

if selected["human_review_required"]:
    st.error(
        "Human review required before any response or action."
    )
else:
    st.info(
        "Employee verification is still required before sending a response."
    )

st.text_area(
    "Suggested response draft (edit and review before use)",
    selected["suggested_response"],
    height=150,
    key=f"draft_{selected_id}"
)


# Operational impact
st.subheader("Measure operational impact")

st.write(
    "Enter timings from a controlled manual-versus-assisted test. "
    "Do not invent or assume time savings."
)

m1, m2 = st.columns(2)

with m1:
    manual = st.number_input(
        "Average manual handling time (minutes/request)",
        min_value=0.0,
        value=8.0,
        step=0.5
    )

with m2:
    assisted = st.number_input(
        "Average assisted review time (minutes/request)",
        min_value=0.0,
        value=5.0,
        step=0.5
    )

if manual > 0:
    delta = manual - assisted

    st.metric(
        "Entered time difference",
        f"{delta:.1f} min/request",
        (
            f"{(delta/manual)*100:.1f}% difference"
            if delta >= 0
            else f"{abs((delta/manual)*100):.1f}% increase"
        )
    )

    st.caption(
        "These are user-entered values, not measured results "
        "from this application. Record sample size and test method "
        "before reporting operational impact."
    )


# Export
st.subheader("Export")

e1, e2 = st.columns(2)

with e1:
    st.download_button(
        "Download processed CSV",
        result.to_csv(index=False).encode("utf-8"),
        "banking_ops_processed.csv",
        "text/csv",
        width="stretch"
    )

with e2:
    st.download_button(
        "Download Excel report",
        excel_bytes(result),
        "banking_ops_report.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch"
    )


st.caption(
    "Prototype limitations: the classifier is trained on a small "
    "synthetic dataset and may misclassify context, multi-issue requests "
    "or unfamiliar wording. Human verification is mandatory. "
    "Do not use for real banking operations."
)
