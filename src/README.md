# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Teachers can sign students up for activities and unregister them
- Students can view activities and their participants without signing in

## Getting Started

1. Install the dependencies:

   ```
   pip install fastapi uvicorn
   ```

2. Run the application:

   ```
   export TEACHER_USERNAME=teacher
   export TEACHER_PASSWORD='choose-a-strong-password'
   export TEACHER_SESSION_SECRET=$(python -c 'import secrets; print(secrets.token_hex(32))')
   export COOKIE_SECURE=false
   uvicorn src.app:app --reload
   ```

   Set `TEACHER_USERNAME`, `TEACHER_PASSWORD`, and a random
   `TEACHER_SESSION_SECRET` (at least 32 characters) in the server environment.
   `COOKIE_SECURE=false` is only for local HTTP development; use `true` over
   HTTPS. If authentication is not configured, registration changes remain
   unavailable.

3. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
| GET    | `/auth/status`                                                    | Check whether the current browser has a teacher session              |
| POST   | `/auth/login`                                                      | Authenticate a teacher and set a secure session cookie               |
| POST   | `/auth/logout`                                                     | Clear the current teacher session                                    |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Sign up a student (teacher session required)                         |
| DELETE | `/activities/{activity_name}/unregister?email=student@mergington.edu` | Unregister a student (teacher session required)                   |

Teacher passwords and the session-signing secret are read from environment
variables, not stored in the repository. The session cookie is HTTP-only,
SameSite strict, and expires after eight hours.

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

All data is stored in memory, which means data will be reset when the server restarts.
