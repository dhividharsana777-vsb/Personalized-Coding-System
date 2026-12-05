import os
import tempfile
import unittest
from unittest.mock import patch

from app import app, build_dashboard, coding_questions
from database import database_connection, execute, initialize_database
from learning_engine import QUESTION_BANK, TOPICS, evaluate_code


CODE_ANSWERS = {
    "loops-medium-code": (
        "def count_evens(numbers):\n"
        "    count = 0\n"
        "    for number in numbers:\n"
        "        if number % 2 == 0:\n"
        "            count += 1\n"
        "    return count\n"
    ),
    "arrays-medium-code": "def largest(numbers):\n    return max(numbers)\n",
    "functions-medium-code": (
        "def clamp(value, lower, upper):\n"
        "    if value < lower:\n"
        "        return lower\n"
        "    if value > upper:\n"
        "        return upper\n"
        "    return value\n"
    ),
    "conditions-medium-code": (
        "def is_leap_year(year):\n"
        "    return year % 400 == 0 or (year % 4 == 0 and year % 100 != 0)\n"
    ),
    "oop-medium-code": (
        "class Rectangle:\n"
        "    def area(self):\n"
        "        return self.width * self.height\n"
    ),
}


class LearningPlatformTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        app.config.update(
            TESTING=True,
            DATABASE_URL="",
            DATABASE_PATH=os.path.join(self.temp_dir.name, "learning.db"),
            ASSESSMENT_SECONDS=45,
            ASSESSMENT_QUESTION_COUNT=12,
        )
        with app.app_context():
            initialize_database()
        self.client = app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def answer_question(self, attempt_id, question, answer_correct=True):
        question_data = next(item for item in QUESTION_BANK if item["id"] == question["id"])
        answer = (
            question_data["answer"]
            if question_data["kind"] == "mcq"
            else CODE_ANSWERS[question_data["id"]]
        )
        if not answer_correct:
            answer = "__incorrect__"
        return self.client.post(
            "/api/assessment/answer",
            json={
                "attempt_id": attempt_id,
                "question_id": question["id"],
                "answer": answer,
            },
        )

    def test_existing_pages_and_public_dashboard_still_render(self):
        for path in ("/", "/register", "/assessment", "/dashboard", "/recommendations", "/challenge/0"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_oop_topic_filter_does_not_match_loops(self):
        response = self.client.get("/recommendations?topic=OOP&skill=Beginner")
        page = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("Model a Rectangle", page)
        self.assertIn("Showing the available Intermediate challenge", page)
        self.assertNotIn("Calculate Student Grade", page)

    def test_problem_solving_has_assessment_and_practice_questions(self):
        self.assertIn("Problem Solving", TOPICS)
        response = self.client.get("/recommendations?topic=Problem%20Solving&skill=Beginner")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Find a Pair That Reaches the Target", response.get_data(as_text=True))

    def test_assessment_answer_drafts_are_persisted_and_removed_after_submission(self):
        started = self.client.post("/api/assessment/start", json={})
        question = started.json["question"]
        draft = self.client.post(
            "/api/assessment/draft",
            json={
                "attempt_id": started.json["attempt_id"],
                "question_id": question["id"],
                "answer": "0, 1, 2",
            },
        )
        self.assertEqual(draft.status_code, 200)
        with app.app_context(), database_connection() as connection:
            saved = execute(
                connection,
                "SELECT answer_text FROM assessment_answer_drafts WHERE attempt_id = ?",
                (started.json["attempt_id"],),
            ).fetchone()
        self.assertEqual(saved["answer_text"], "0, 1, 2")

        submitted = self.client.post(
            "/api/assessment/answer",
            json={
                "attempt_id": started.json["attempt_id"],
                "question_id": question["id"],
                "answer": question["options"][0],
            },
        )
        self.assertEqual(submitted.status_code, 200)
        with app.app_context(), database_connection() as connection:
            remaining = execute(
                connection,
                "SELECT COUNT(*) AS draft_count FROM assessment_answer_drafts WHERE attempt_id = ?",
                (started.json["attempt_id"],),
            ).fetchone()
        self.assertEqual(remaining["draft_count"], 0)

    def test_assessment_adapts_saves_topic_scores_and_updates_dashboard(self):
        self.client.post("/api/assessment/start", json={})
        with app.app_context(), database_connection() as connection:
            execute(connection, "UPDATE students SET current_level = 'Hard'")
        started = self.client.post("/api/assessment/start", json={})
        self.assertEqual(started.status_code, 201)
        attempt_id = started.json["attempt_id"]
        question = started.json["question"]
        self.assertEqual(question["difficulty"], "Easy")

        first_answer = self.client.post(
            "/api/assessment/answer",
            json={"attempt_id": attempt_id, "question_id": question["id"], "answer": "incorrect"},
        )
        self.assertEqual(first_answer.status_code, 200)
        self.assertFalse(first_answer.json["correct"])
        self.assertEqual(first_answer.json["question"]["difficulty"], "Easy")

        question = first_answer.json["question"]
        seen_ids = {started.json["question"]["id"], question["id"]}
        seen_topics = {started.json["question"]["topic"], question["topic"]}
        second_answer = self.answer_question(
            attempt_id, question, answer_correct=question["topic"] != "Loops"
        )
        self.assertEqual(second_answer.status_code, 200)
        self.assertEqual(second_answer.json["question"]["difficulty"], "Medium")
        question = second_answer.json["question"]
        self.assertNotIn(question["id"], seen_ids)
        seen_ids.add(question["id"])
        seen_topics.add(question["topic"])
        completed = None
        while question:
            response = self.answer_question(
                attempt_id, question, answer_correct=question["topic"] != "Loops"
            )
            self.assertEqual(response.status_code, 200, response.get_data(as_text=True))
            if response.json["finished"]:
                completed = response.json["result"]
                break
            question = response.json["question"]
            if question:
                self.assertNotIn(question["id"], seen_ids)
                seen_ids.add(question["id"])
                seen_topics.add(question["topic"])

        self.assertIsNotNone(completed)
        self.assertEqual(seen_topics, set(TOPICS))
        self.assertEqual(completed["question_count"], 12)
        self.assertEqual(completed["weak_topics"], ["Loops"])
        self.assertEqual(completed["topic_scores"]["Loops"], 0)
        self.assertEqual(
            completed["accuracy_percent"],
            round(completed["correct_count"] / completed["question_count"] * 100),
        )
        self.assertGreaterEqual(completed["completion_seconds"], 0)
        self.assertIn("Problem Solving", completed["topic_analysis"])
        self.assertEqual(completed["xp_earned"], 15)
        dashboard = self.client.get("/dashboard").get_data(as_text=True)
        self.assertIn("Assessment history", dashboard)
        self.assertIn("Loops", dashboard)
        self.assertIn("15 XP", dashboard)

    def test_code_assessment_checks_python_structure_without_execution(self):
        question = next(
            item for item in QUESTION_BANK if item["id"] == "loops-medium-code"
        )
        passed, feedback = evaluate_code(question, CODE_ANSWERS[question["id"]])
        self.assertTrue(passed)
        self.assertIn("not executed", feedback)
        passed, feedback = evaluate_code(question, "def count_evens(:")
        self.assertFalse(passed)
        self.assertIn("syntax issue", feedback)

    def test_assessment_timer_marks_expired_answers_incorrect(self):
        with patch("app.time.time", return_value=1000):
            started = self.client.post("/api/assessment/start", json={})
        question = started.json["question"]
        with patch("app.time.time", return_value=1046):
            response = self.client.post(
                "/api/assessment/answer",
                json={
                    "attempt_id": started.json["attempt_id"],
                    "question_id": question["id"],
                    "answer": "0, 1, 2",
                    "timed_out": True,
                },
            )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json["timed_out"])
        self.assertFalse(response.json["correct"])

    def test_challenge_completion_is_self_reported_and_awarded_once(self):
        question_id = coding_questions[0]["id"]
        rejected = self.client.post(f"/challenge/{question_id}/complete", data={})
        self.assertEqual(rejected.status_code, 302)
        accepted = self.client.post(
            f"/challenge/{question_id}/complete",
            data={"attempted": "yes"},
        )
        self.assertEqual(accepted.status_code, 302)
        repeated = self.client.post(
            f"/challenge/{question_id}/complete",
            data={"attempted": "yes"},
        )
        self.assertEqual(repeated.status_code, 302)
        dashboard = self.client.get("/dashboard").get_data(as_text=True)
        self.assertIn("25 XP", dashboard)
        self.assertIn("1 challenge", dashboard)

    def test_dashboard_weekly_activity_counts_saved_learning_actions(self):
        self.client.get("/dashboard")
        with self.client.session_transaction() as browser_session:
            student_id = browser_session["student_id"]

        self.client.post("/daily-task/complete")
        self.client.post(
            "/challenge/{}/complete".format(coding_questions[0]["id"]),
            data={"attempted": "yes"},
        )

        with app.app_context():
            dashboard = build_dashboard(student_id)
        self.assertEqual(len(dashboard["weekly_activity"]), 7)
        self.assertEqual(dashboard["weekly_activity"][-1]["count"], 2)
        self.assertEqual(dashboard["weekly_activity_total"], 2)

    def test_assistant_does_not_fake_a_response_when_provider_is_unconfigured(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}):
            response = self.client.post(
                "/api/assistant",
                json={
                    "consent": True,
                    "language": "Python",
                    "mode": "hint",
                    "code": "print(1)",
                },
            )
        self.assertEqual(response.status_code, 503)
        self.assertIn("not configured", response.json["error"])


if __name__ == "__main__":
    unittest.main()
