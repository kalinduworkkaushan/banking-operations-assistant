# Banking Operations Assistant

An ML-assisted banking operations triage prototype built with Python, FastAPI, SQLite, React and TypeScript.

## Overview

The application classifies incoming banking service requests, assigns preliminary priorities, identifies potential fraud indicators and flags uncertain or high-risk requests for human review.

## Features

- ML-assisted classification of banking requests.
- Banking request categorisation.
- Preliminary priority assignment.
- Potential fraud and security flag detection.
- Human-review recommendations.
- FastAPI REST API.
- SQLite request storage.
- React and TypeScript dashboard.
- Request submission and monitoring.
- Model evaluation.

## Technology Stack

- **Frontend:** React, TypeScript, Vite, CSS.
- **Backend:** Python, FastAPI, SQLite.
- **Machine Learning:** scikit-learn, TF-IDF, Logistic Regression.
- **Data:** Pandas, CSV.

## Model Evaluation

The classifier was evaluated using a fixed synthetic holdout dataset.

| Metric | Result |
|---|---:|
| Training samples | 270 |
| Holdout samples | 30 |
| Holdout accuracy | 93.3% |
| Macro F1-score | 0.933 |

These results apply only to a small synthetic test dataset. They do not establish accuracy on real banking requests.

## Run Locally

### Backend

Create and activate a Python virtual environment:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Start the API:

```powershell
uvicorn backend.main:app --reload --port 8000
```

API documentation: http://127.0.0.1:8000/docs

### Frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open: http://localhost:5173

The frontend expects the backend at http://127.0.0.1:8000.

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | / | API information |
| GET | /api/health | Health check |
| POST | /api/requests | Submit a banking request |

Example request:

```json
{
  "request_text": "I noticed an unauthorized transaction on my account."
}
```

## Safety and Limitations

This is an educational portfolio prototype using synthetic data.

- It does not connect to real banking systems.
- It does not access customer accounts or execute transactions.
- It does not send customer communications.
- It does not make autonomous fraud decisions.
- Human review is required for flagged or uncertain requests.
- The model has not been validated using real banking data.
- Authentication, authorisation and production-grade security are not implemented.

Never submit real customer information, account numbers, PINs, passwords or OTPs.

## Future Improvements

- Evaluate using a larger, independently labelled dataset.
- Add authentication and role-based access control.
- Implement a request review and resolution workflow.
- Add automated tests and API validation.
- Deploy the frontend and backend.
- Improve monitoring and audit logging.

## Project Status

Portfolio MVP with a functional frontend, backend API and ML-assisted request classification. Not intended for production banking use.
