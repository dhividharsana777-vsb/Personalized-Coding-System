# Personalized Coding System

A Flask coding-practice platform with adaptive assessments, per-topic learning analytics, saved progress, a dynamic roadmap, challenge rewards, and an optional AI coding tutor.

## Run locally

```powershell
python -m venv venv
venv\Scripts\pip install -r requirements.txt
venv\Scripts\python app.py
```

Open `http://127.0.0.1:5000/`. Progress is stored in `instance/learning.db` by default. Set `DATABASE_PATH` to choose another SQLite file.

## Learning engine

The 12-question assessment starts at Easy, adapts difficulty and topic selection from each answer, and avoids repeating questions within an attempt. It covers loops, arrays, functions, conditions, OOP, and problem solving; supports MCQ and Python code-structure questions; and includes a timer, progress, previous/next review, and automatically saved drafts. Results include weighted score, raw accuracy, completion time, topic-level analysis, and practice suggestions. Submitted assessment code is parsed and checked against a structural rubric; it is never executed. Dashboard recommendations, history, roadmaps, streaks, XP, and the weekly activity chart are calculated from stored student activity.

The AI tutor uses an OpenAI-compatible chat-completions endpoint only when the server is configured. Set `OPENAI_API_KEY`; optionally set `OPENAI_MODEL` and `OPENAI_API_BASE`. Students must explicitly consent before their submitted code or error text is sent to that provider. Without a configured key, the app clearly reports that the tutor is unavailable instead of returning a simulated answer.

## Durable deployment storage

SQLite is suitable for local development. Serverless filesystems are temporary, so set `DATABASE_URL` to a PostgreSQL connection string for assessment history and progress to survive production restarts. Set a private `SECRET_KEY` in the same deployment environment. `psycopg` is included for PostgreSQL support.

## Deploy on Vercel

Import the repository into Vercel and deploy the `main` branch. Configure `DATABASE_URL` and `SECRET_KEY` in the project environment variables for durable student progress. Configure `OPENAI_API_KEY` only if you want to enable the optional AI tutor.

## Tests

```powershell
python -m unittest discover -s tests
```
