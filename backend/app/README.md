# Personal Trainer App — Researcher/Tester Backend (Python FastAPI for iOS)

## Overview
This is the backend demo for the **Personal Trainer App**, developed as part of my role as the **Researcher/Tester**.  
The goal was to create a working FastAPI server in Python, verify that all routes function correctly, and prepare the backend for future integration with the **Flutter iOS app**.

---

## Objective
- Build and test a **Python FastAPI backend** for the iOS version of the app.  
- Implement and validate routes for health check, login, and workouts.  
- Confirm the API runs smoothly on VS Code and connects properly for iOS testing.  
- Prepare the backend for connection to the Flutter iOS front-end.

---

## Technology Stack
- **Language:** Python 3.13  
- **Framework:** FastAPI  
- **Server:** Uvicorn  
- **Testing:** Pytest, HTTPX, Pytest-AsyncIO  
- **Development Environment:** VS Code (Windows 11)  
- **Target Platform:** iOS (via Flutter frontend)

---

## Setup Instructions

### 1. Create and activate a virtual environment
```bash
python -m venv .venv
.venv\Scripts\activate
```

### 2. Install Dependencies
```bash
pip install fastapi uvicorn[standard] pydantic pytest httpx pytest-asyncio
pip freeze > requirements.txt
```

### 3. Run the FastAPI server
```bash
uvicorn app.main:app --reload --port 8000
```

Then open in your browser:
- **Swagger Docs:** http://127.0.0.1:8000/docs  
- **Health Check:** http://127.0.0.1:8000/health  

---

## Folder Structure
```
PersonalTrainerAPI/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── models.py
│   ├── data.py
│   └── tests/
│       └── test_api.py
├── requirements.txt
└── README.md
```

---

## API Routes Implemented
| Method | Endpoint | Description |
|---------|-----------|-------------|
| `GET` | `/health` | Checks if the server is running |
| `POST` | `/auth/login` | Mock login that returns access token |
| `GET` | `/workouts` | Returns list of workouts |
| `POST` | `/workouts` | Adds a new workout |

---

## Testing

### Manual Testing
Tested successfully using Swagger UI:
-  `/health` returned `{ "status": "ok" }`
-  `/auth/login` returned mock token
-  `/workouts` returned seed data
-  `/workouts (POST)` added a new workout

### Automated Testing
Executed with:
```bash
pytest -q
```
All tests passed:
```
....                                                                 [100%]
4 passed in 0.5s
```

---

## Current Progress
FastAPI backend running successfully  
All endpoints tested and verified  
Automated tests passed  
Ready for iOS integration with Flutter frontend

---

**Author:** Ammara Hashmi  
**Role:** Researcher/Tester  
**Platform Focus:** iOS (Flutter Integration)  
**Date:** November 2025
