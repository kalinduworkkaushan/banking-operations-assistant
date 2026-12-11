
from pathlib import Path
import sqlite3
import uuid
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from src.predict import predict_request


# --------------------------------------------------
# Configuration
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "requests.db"

app = FastAPI(
    title="Banking Operations Assistant API",
    description="ML-assisted synthetic banking request classification API",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# Database
# --------------------------------------------------

def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialise_database():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id TEXT UNIQUE NOT NULL,
                request_text TEXT NOT NULL,
                category TEXT NOT NULL,
                confidence REAL NOT NULL,
                priority TEXT NOT NULL,
                possible_fraud INTEGER NOT NULL,
                security_flags TEXT NOT NULL,
                human_review_required INTEGER NOT NULL,
                review_status TEXT NOT NULL DEFAULT 'pending',
                classification_note TEXT,
                created_at TEXT NOT NULL,
                reviewed_at TEXT
            )
        """)
        conn.commit()


initialise_database()


# --------------------------------------------------
# Request Models
# --------------------------------------------------

class RequestCreate(BaseModel):
    request_text: str = Field(min_length=5, max_length=2000)


class ReviewUpdate(BaseModel):
    review_status: str = Field(
        pattern="^(pending|approved|resolved|escalated)$"
    )


# --------------------------------------------------
# Classification and Priority
# --------------------------------------------------

def determine_priority(text: str, possible_fraud: bool) -> str:
    text = text.lower()

    if possible_fraud:
        return "Critical"

    high_terms = [
        "lost card",
        "lost my card",
        "stolen card",
        "card was stolen",
        "blocked",
        "urgent",
        "account locked",
        "cannot access"
    ]

    medium_terms = [
        "error",
        "incorrect",
        "delayed",
        "charged",
        "not received",
        "not arrived",
        "payment failed",
        "transfer failed",
        "withdrawal failed",
        "balance was reduced"
    ]

    if any(term in text for term in high_terms):
        return "High"

    if any(term in text for term in medium_terms):
        return "Medium"

    return "Low"


# --------------------------------------------------
# Response Serialisation
# --------------------------------------------------

def serialise_request(row):
    result = dict(row)

    result["possible_fraud"] = bool(
        result["possible_fraud"]
    )

    result["human_review_required"] = bool(
        result["human_review_required"]
    )

    result["security_flags"] = [
        flag
        for flag in result["security_flags"].split("|")
        if flag
    ]

    return result


# --------------------------------------------------
# API Routes
# --------------------------------------------------

@app.get("/")
def root():
    return {
        "message": "Banking Operations Assistant API",
        "documentation": "/docs",
        "status": "running"
    }


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "database": "SQLite",
        "ml_model": "TF-IDF + Logistic Regression"
    }


# --------------------------------------------------
# Create and Classify Request
# --------------------------------------------------

@app.post("/api/requests", status_code=201)
def create_request(payload: RequestCreate):

    text = payload.request_text.strip()

    if len(text) < 5:
        raise HTTPException(
            status_code=400,
            detail="Request text is too short."
        )

    prediction = predict_request(text)

    possible_fraud = prediction["possible_fraud"]

    priority = determine_priority(
        text,
        possible_fraud
    )

    request_id = (
        "REQ-" + uuid.uuid4().hex[:8].upper()
    )

    created_at = datetime.now(
        timezone.utc
    ).isoformat()

    flags = "|".join(
        prediction.get("security_flags", [])
    )

    with get_connection() as conn:

        conn.execute("""
            INSERT INTO requests (
                request_id,
                request_text,
                category,
                confidence,
                priority,
                possible_fraud,
                security_flags,
                human_review_required,
                classification_note,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            request_id,
            text,
            prediction["category"],
            prediction["confidence"],
            priority,
            int(possible_fraud),
            flags,
            int(prediction["human_review_required"]),
            prediction["classification_note"],
            created_at
        ))

        conn.commit()

        row = conn.execute(
            """
            SELECT *
            FROM requests
            WHERE request_id = ?
            """,
            (request_id,)
        ).fetchone()

    return serialise_request(row)


# --------------------------------------------------
# Get Requests
# --------------------------------------------------

@app.get("/api/requests")
def get_requests(
    priority: str | None = None,
    category: str | None = None,
    limit: int = Query(default=100, ge=1, le=500)
):

    query = """
        SELECT *
        FROM requests
        WHERE 1=1
    """

    parameters = []

    if priority:
        query += " AND priority = ?"
        parameters.append(priority)

    if category:
        query += " AND category = ?"
        parameters.append(category)

    query += " ORDER BY id DESC LIMIT ?"

    parameters.append(limit)

    with get_connection() as conn:
        rows = conn.execute(
            query,
            parameters
        ).fetchall()

    return [
        serialise_request(row)
        for row in rows
    ]


# --------------------------------------------------
# Dashboard Analytics
# --------------------------------------------------

@app.get("/api/analytics")
def analytics():

    with get_connection() as conn:

        total = conn.execute(
            "SELECT COUNT(*) FROM requests"
        ).fetchone()[0]

        pending = conn.execute("""
            SELECT COUNT(*)
            FROM requests
            WHERE human_review_required = 1
            AND review_status = 'pending'
        """).fetchone()[0]

        priorities = conn.execute("""
            SELECT priority, COUNT(*) AS count
            FROM requests
            GROUP BY priority
        """).fetchall()

        categories = conn.execute("""
            SELECT category, COUNT(*) AS count
            FROM requests
            GROUP BY category
        """).fetchall()

        fraud_count = conn.execute("""
            SELECT COUNT(*)
            FROM requests
            WHERE possible_fraud = 1
        """).fetchone()[0]

    return {
        "total_requests": total,
        "pending_reviews": pending,
        "potential_fraud_requests": fraud_count,
        "priorities": {
            row["priority"]: row["count"]
            for row in priorities
        },
        "categories": {
            row["category"]: row["count"]
            for row in categories
        }
    }


# --------------------------------------------------
# Employee Review
# --------------------------------------------------

@app.patch("/api/requests/{request_id}/review")
def update_review(
    request_id: str,
    payload: ReviewUpdate
):

    reviewed_at = datetime.now(
        timezone.utc
    ).isoformat()

    with get_connection() as conn:

        cursor = conn.execute("""
            UPDATE requests
            SET review_status = ?,
                reviewed_at = ?
            WHERE request_id = ?
        """, (
            payload.review_status,
            reviewed_at,
            request_id
        ))

        conn.commit()

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Request not found."
            )

        row = conn.execute(
            """
            SELECT *
            FROM requests
            WHERE request_id = ?
            """,
            (request_id,)
        ).fetchone()

    return serialise_request(row)
