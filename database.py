import os
import sqlite3
from contextlib import contextmanager

from flask import current_app


def _is_postgres(connection=None):
    if connection is not None:
        return connection.__class__.__module__.startswith("psycopg")
    return bool(current_app.config.get("DATABASE_URL"))


@contextmanager
def database_connection():
    database_url = current_app.config.get("DATABASE_URL")
    if database_url:
        try:
            import psycopg
            from psycopg.rows import dict_row
        except ImportError as error:
            raise RuntimeError(
                "PostgreSQL is configured but psycopg is not installed."
            ) from error
        if database_url.startswith("postgres://"):
            database_url = "postgresql://" + database_url[len("postgres://"):]
        connection = psycopg.connect(database_url, row_factory=dict_row)
    else:
        database_path = current_app.config["DATABASE_PATH"]
        os.makedirs(os.path.dirname(database_path) or ".", exist_ok=True)
        connection = sqlite3.connect(database_path, timeout=10)
        connection.row_factory = sqlite3.Row

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def execute(connection, statement, parameters=()):
    if _is_postgres(connection):
        statement = statement.replace("?", "%s")
    return connection.execute(statement, parameters)


def initialize_database():
    if _is_postgres():
        statements = [
            """CREATE TABLE IF NOT EXISTS students (
                id TEXT PRIMARY KEY,
                username TEXT NOT NULL,
                email TEXT,
                current_level TEXT NOT NULL DEFAULT 'Easy',
                xp INTEGER NOT NULL DEFAULT 0,
                streak INTEGER NOT NULL DEFAULT 0,
                last_active_date TEXT,
                created_at TEXT NOT NULL
            )""",
            """CREATE TABLE IF NOT EXISTS assessment_attempts (
                id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL REFERENCES students(id),
                status TEXT NOT NULL,
                question_index INTEGER NOT NULL,
                difficulty TEXT NOT NULL,
                question_id TEXT NOT NULL,
                question_started_at DOUBLE PRECISION NOT NULL,
                score_points INTEGER NOT NULL DEFAULT 0,
                max_points INTEGER NOT NULL DEFAULT 0,
                answers_json TEXT NOT NULL,
                topic_stats_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )""",
            """CREATE TABLE IF NOT EXISTS assessment_answer_drafts (
                attempt_id TEXT NOT NULL REFERENCES assessment_attempts(id) ON DELETE CASCADE,
                question_index INTEGER NOT NULL,
                question_id TEXT NOT NULL,
                answer_text TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (attempt_id, question_index)
            )""",
            """CREATE TABLE IF NOT EXISTS assessments (
                id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL REFERENCES students(id),
                score_points INTEGER NOT NULL,
                max_points INTEGER NOT NULL,
                percentage INTEGER NOT NULL,
                level TEXT NOT NULL,
                topic_scores_json TEXT NOT NULL,
                question_count INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )""",
            """CREATE TABLE IF NOT EXISTS challenge_completions (
                id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL REFERENCES students(id),
                question_id INTEGER NOT NULL,
                completed_at TEXT NOT NULL,
                UNIQUE(student_id, question_id)
            )""",
            """CREATE TABLE IF NOT EXISTS daily_tasks (
                id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL REFERENCES students(id),
                task_date TEXT NOT NULL,
                topic TEXT NOT NULL,
                title TEXT NOT NULL,
                completed_at TEXT,
                UNIQUE(student_id, task_date)
            )""",
            "CREATE INDEX IF NOT EXISTS assessments_student_created ON assessments(student_id, created_at)",
            "CREATE INDEX IF NOT EXISTS students_leaderboard ON students(xp DESC, username)",
        ]
    else:
        statements = [
            """CREATE TABLE IF NOT EXISTS students (
                id TEXT PRIMARY KEY,
                username TEXT NOT NULL,
                email TEXT,
                current_level TEXT NOT NULL DEFAULT 'Easy',
                xp INTEGER NOT NULL DEFAULT 0,
                streak INTEGER NOT NULL DEFAULT 0,
                last_active_date TEXT,
                created_at TEXT NOT NULL
            )""",
            """CREATE TABLE IF NOT EXISTS assessment_attempts (
                id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL REFERENCES students(id),
                status TEXT NOT NULL,
                question_index INTEGER NOT NULL,
                difficulty TEXT NOT NULL,
                question_id TEXT NOT NULL,
                question_started_at REAL NOT NULL,
                score_points INTEGER NOT NULL DEFAULT 0,
                max_points INTEGER NOT NULL DEFAULT 0,
                answers_json TEXT NOT NULL,
                topic_stats_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )""",
            """CREATE TABLE IF NOT EXISTS assessment_answer_drafts (
                attempt_id TEXT NOT NULL REFERENCES assessment_attempts(id) ON DELETE CASCADE,
                question_index INTEGER NOT NULL,
                question_id TEXT NOT NULL,
                answer_text TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (attempt_id, question_index)
            )""",
            """CREATE TABLE IF NOT EXISTS assessments (
                id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL REFERENCES students(id),
                score_points INTEGER NOT NULL,
                max_points INTEGER NOT NULL,
                percentage INTEGER NOT NULL,
                level TEXT NOT NULL,
                topic_scores_json TEXT NOT NULL,
                question_count INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )""",
            """CREATE TABLE IF NOT EXISTS challenge_completions (
                id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL REFERENCES students(id),
                question_id INTEGER NOT NULL,
                completed_at TEXT NOT NULL,
                UNIQUE(student_id, question_id)
            )""",
            """CREATE TABLE IF NOT EXISTS daily_tasks (
                id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL REFERENCES students(id),
                task_date TEXT NOT NULL,
                topic TEXT NOT NULL,
                title TEXT NOT NULL,
                completed_at TEXT,
                UNIQUE(student_id, task_date)
            )""",
            "CREATE INDEX IF NOT EXISTS assessments_student_created ON assessments(student_id, created_at)",
            "CREATE INDEX IF NOT EXISTS students_leaderboard ON students(xp DESC, username)",
        ]

    with database_connection() as connection:
        for statement in statements:
            execute(connection, statement)
