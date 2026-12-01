"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

import base64
import binascii
import hashlib
import hmac
import os
from pathlib import Path
import time

from fastapi import Cookie, Depends, FastAPI, HTTPException, Response
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")

SESSION_COOKIE = "teacher_session"
SESSION_DURATION_SECONDS = 8 * 60 * 60


class LoginRequest(BaseModel):
    username: str
    password: str


def _auth_is_configured():
    username = os.getenv("TEACHER_USERNAME")
    password = os.getenv("TEACHER_PASSWORD")
    secret = os.getenv("TEACHER_SESSION_SECRET")
    return bool(username and password and secret and len(secret.encode()) >= 32)


def _secure_cookie():
    return os.getenv("COOKIE_SECURE", "true").lower() not in ("false", "0", "no")


def _create_session_token(username: str):
    expires_at = int(time.time()) + SESSION_DURATION_SECONDS
    payload = base64.urlsafe_b64encode(
        f"{username}:{expires_at}".encode()
    ).decode().rstrip("=")
    secret = os.environ["TEACHER_SESSION_SECRET"].encode()
    signature = hmac.new(secret, payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}.{signature}"


def _is_valid_session(token: str | None):
    if not token or not _auth_is_configured():
        return False

    try:
        payload, signature = token.rsplit(".", 1)
        secret = os.environ["TEACHER_SESSION_SECRET"].encode()
        expected_signature = hmac.new(
            secret, payload.encode(), hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(signature, expected_signature):
            return False

        encoded_payload = payload + "=" * (-len(payload) % 4)
        decoded_payload = base64.urlsafe_b64decode(encoded_payload).decode()
        username, expires_at = decoded_payload.rsplit(":", 1)
        return (
            hmac.compare_digest(
                username.encode(), os.environ["TEACHER_USERNAME"].encode()
            )
            and int(expires_at) > int(time.time())
        )
    except (ValueError, UnicodeDecodeError, binascii.Error):
        return False


def require_teacher(teacher_session: str | None = Cookie(default=None)):
    if not _auth_is_configured():
        raise HTTPException(
            status_code=503,
            detail="Teacher authentication is not configured"
        )
    if not _is_valid_session(teacher_session):
        raise HTTPException(status_code=401, detail="Teacher login required")


# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")

# In-memory activity database
activities = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"]
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"]
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"]
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"]
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"]
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"]
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"]
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"]
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"]
    }
}


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def get_activities():
    return activities


@app.get("/auth/status")
def get_auth_status(teacher_session: str | None = Cookie(default=None)):
    return {"authenticated": _is_valid_session(teacher_session)}


@app.post("/auth/login")
def login(request: LoginRequest, response: Response):
    if not _auth_is_configured():
        raise HTTPException(
            status_code=503,
            detail="Teacher authentication is not configured"
        )

    username_matches = hmac.compare_digest(
        request.username.encode(), os.environ["TEACHER_USERNAME"].encode()
    )
    password_matches = hmac.compare_digest(
        request.password.encode(), os.environ["TEACHER_PASSWORD"].encode()
    )
    if not username_matches or not password_matches:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    response.set_cookie(
        key=SESSION_COOKIE,
        value=_create_session_token(request.username),
        max_age=SESSION_DURATION_SECONDS,
        httponly=True,
        secure=_secure_cookie(),
        samesite="strict",
        path="/"
    )
    return {"authenticated": True}


@app.post("/auth/logout")
def logout(response: Response):
    response.delete_cookie(
        key=SESSION_COOKIE,
        httponly=True,
        secure=_secure_cookie(),
        samesite="strict",
        path="/"
    )
    return {"authenticated": False}


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(activity_name: str, email: str,
                        _: None = Depends(require_teacher)):
    """Sign up a student for an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is not already signed up
    if email in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is already signed up"
        )

    # Add student
    activity["participants"].append(email)
    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(activity_name: str, email: str,
                              _: None = Depends(require_teacher)):
    """Unregister a student from an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is signed up
    if email not in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is not signed up for this activity"
        )

    # Remove student
    activity["participants"].remove(email)
    return {"message": f"Unregistered {email} from {activity_name}"}
