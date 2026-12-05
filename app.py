import json
import os
import re
import tempfile
import time
import uuid
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from flask import Flask, jsonify, render_template, request, redirect, url_for, session, flash

from database import database_connection, execute, initialize_database
from learning_engine import (
    DAILY_TASKS,
    DIFFICULTIES,
    DIFFICULTY_POINTS,
    ASSESSMENT_QUESTION_COUNT,
    QUESTION_BANK,
    TOPICS,
    evaluate_code,
    next_topic,
    question_for,
    recommendations as analyze_recommendations,
    skill_level,
    topic_scores,
)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "coding_recommendation_secret")
app.config["DATABASE_URL"] = os.environ.get("DATABASE_URL", "").strip()
default_database_path = (
    os.path.join(tempfile.gettempdir(), "personalized-coding-system.db")
    if os.environ.get("VERCEL")
    else os.path.join(app.instance_path, "learning.db")
)
app.config["DATABASE_PATH"] = os.environ.get("DATABASE_PATH", default_database_path)
app.config["ASSESSMENT_SECONDS"] = 45
app.config["ASSESSMENT_QUESTION_COUNT"] = ASSESSMENT_QUESTION_COUNT

with app.app_context():
    initialize_database()


def utc_now():
    return datetime.now(timezone.utc)


def timestamp():
    return utc_now().isoformat(timespec="seconds")


def today():
    return utc_now().date().isoformat()


def ensure_student():
    student_id = session.get("student_id")
    if student_id:
        with database_connection() as connection:
            student = execute(
                connection, "SELECT id FROM students WHERE id = ?", (student_id,)
            ).fetchone()
        if student:
            return student_id

    student_id = str(uuid.uuid4())
    with database_connection() as connection:
        execute(
            connection,
            """INSERT INTO students (id, username, email, created_at)
               VALUES (?, ?, ?, ?)""",
            (
                student_id,
                session.get("username", "Learner"),
                session.get("email"),
                timestamp(),
            ),
        )
    session["student_id"] = student_id
    return student_id


def record_activity(connection, student_id, xp):
    row = execute(
        connection,
        "SELECT streak, last_active_date FROM students WHERE id = ?",
        (student_id,),
    ).fetchone()
    current_day = today()
    previous_day = (utc_now().date() - timedelta(days=1)).isoformat()
    if row["last_active_date"] == current_day:
        streak = row["streak"]
    elif row["last_active_date"] == previous_day:
        streak = row["streak"] + 1
    else:
        streak = 1
    execute(
        connection,
        """UPDATE students SET xp = xp + ?, streak = ?, last_active_date = ?
           WHERE id = ?""",
        (xp, streak, current_day, student_id),
    )
    return streak


def get_student(student_id):
    with database_connection() as connection:
        return execute(
            connection, "SELECT * FROM students WHERE id = ?", (student_id,)
        ).fetchone()


def get_latest_assessment(student_id):
    with database_connection() as connection:
        row = execute(
            connection,
            """SELECT * FROM assessments WHERE student_id = ?
               ORDER BY created_at DESC LIMIT 1""",
            (student_id,),
        ).fetchone()
    if not row:
        return None
    assessment = dict(row)
    assessment["topic_scores"] = json.loads(assessment.pop("topic_scores_json"))
    return assessment


def find_code_challenge(question_id):
    return next(
        (item for item in coding_questions if item["id"] == question_id),
        None,
    )


def build_dashboard(student_id):
    week_start = utc_now().date() - timedelta(days=6)
    with database_connection() as connection:
        student = execute(
            connection, "SELECT * FROM students WHERE id = ?", (student_id,)
        ).fetchone()
        assessment_rows = execute(
            connection,
            """SELECT * FROM assessments WHERE student_id = ?
               ORDER BY created_at DESC LIMIT 10""",
            (student_id,),
        ).fetchall()
        assessment_totals = execute(
            connection,
            """SELECT COUNT(*) AS assessment_count, AVG(percentage) AS overall_score
               FROM assessments WHERE student_id = ?""",
            (student_id,),
        ).fetchone()
        completed_rows = execute(
            connection,
            "SELECT question_id FROM challenge_completions WHERE student_id = ?",
            (student_id,),
        ).fetchall()
        task = execute(
            connection,
            "SELECT * FROM daily_tasks WHERE student_id = ? AND task_date = ?",
            (student_id, today()),
        ).fetchone()

        latest_scores = (
            json.loads(assessment_rows[0]["topic_scores_json"])
            if assessment_rows else {}
        )
        weak_topics, _ = analyze_recommendations(latest_scores)
        task_topic = weak_topics[0] if weak_topics else "Loops"
        if not task:
            execute(
                connection,
                """INSERT INTO daily_tasks
                   (id, student_id, task_date, topic, title)
                   VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(student_id, task_date) DO NOTHING""",
                (
                    str(uuid.uuid4()),
                    student_id,
                    today(),
                    task_topic,
                    DAILY_TASKS[task_topic][0],
                ),
            )
            task = execute(
                connection,
                "SELECT * FROM daily_tasks WHERE student_id = ? AND task_date = ?",
                (student_id, today()),
            ).fetchone()

        leaderboard = execute(
            connection,
            """SELECT username, xp FROM students
               ORDER BY xp DESC, username ASC LIMIT 10""",
        ).fetchall()
        activity_by_date = {}
        activity_sources = (
            ("assessments", "created_at"),
            ("challenge_completions", "completed_at"),
            ("daily_tasks", "completed_at"),
        )
        for table, timestamp_column in activity_sources:
            activity_rows = execute(
                connection,
                """SELECT substr({0}, 1, 10) AS activity_date,
                          COUNT(*) AS activity_count
                   FROM {1}
                   WHERE student_id = ? AND {0} >= ?
                   GROUP BY substr({0}, 1, 10)""".format(
                    timestamp_column, table
                ),
                (student_id, week_start.isoformat()),
            ).fetchall()
            for activity_row in activity_rows:
                date_key = activity_row["activity_date"]
                activity_by_date[date_key] = (
                    activity_by_date.get(date_key, 0)
                    + activity_row["activity_count"]
                )

    history = [dict(row) for row in reversed(assessment_rows)]
    for item in history:
        item["created_at"] = item["created_at"][:10]
    latest = dict(assessment_rows[0]) if assessment_rows else None
    topic_performance = {
        topic: latest_scores.get(topic) for topic in TOPICS
    }
    weak_topics, strong_topics = analyze_recommendations(topic_performance)
    completion_ids = {row["question_id"] for row in completed_rows}
    completion_count = len(completion_ids)
    assessment_count = assessment_totals["assessment_count"]
    badges = [
        {"name": "First assessment", "detail": "Complete an adaptive assessment.", "earned": assessment_count >= 1},
        {"name": "Topic explorer", "detail": "Get assessed across all six core topics.", "earned": all(topic_performance.get(topic) is not None for topic in TOPICS)},
        {"name": "Challenge builder", "detail": "Complete five practice challenges.", "earned": completion_count >= 5},
        {"name": "Three-day streak", "detail": "Practice on three consecutive days.", "earned": student["streak"] >= 3},
        {"name": "XP collector", "detail": "Earn 250 experience points.", "earned": student["xp"] >= 250},
    ]

    graph_history = history[-7:]
    graph_points = []
    for index, item in enumerate(graph_history):
        x = round(24 + index * (352 / max(len(graph_history) - 1, 1)))
        y = round(104 - item["percentage"] * 0.88)
        graph_points.append({"x": x, "y": y, "score": item["percentage"]})

    weekly_activity = []
    for day_offset in range(7):
        activity_date = week_start + timedelta(days=day_offset)
        date_key = activity_date.isoformat()
        weekly_activity.append({
            "date": date_key,
            "label": activity_date.strftime("%a"),
            "count": activity_by_date.get(date_key, 0),
        })
    weekly_max = max((item["count"] for item in weekly_activity), default=0)
    for item in weekly_activity:
        item["bar_height"] = (
            max(8, round(item["count"] / weekly_max * 100))
            if weekly_max else 0
        )

    roadmap = []
    ordered_topics = sorted(
        TOPICS,
        key=lambda topic: (
            topic_performance[topic] is None,
            topic_performance[topic] if topic_performance[topic] is not None else 101,
        ),
    )
    for topic in ordered_topics:
        score = topic_performance[topic]
        if score is None:
            next_step = "Take an assessment to measure this topic."
        elif score < 70:
            next_step = "Revisit the fundamentals, then solve a focused challenge."
        else:
            next_step = "Keep your momentum with a harder practice challenge."
        roadmap.append({
            "topic": topic,
            "score": score,
            "next_step": next_step,
            "focus": score is not None and score < 70,
        })

    current_level = latest["level"] if latest else "Not assessed"
    latest_result = None
    if latest:
        latest_result = {
            "percentage": latest["percentage"],
            "score": latest["score_points"],
            "total": latest["max_points"],
            "level": latest["level"],
            "topic_scores": latest_scores,
        }
    return {
        "username": student["username"],
        "assessment": latest_result,
        "current_level": current_level,
        "overall_score": (
            round(assessment_totals["overall_score"])
            if assessment_totals["overall_score"] is not None else None
        ),
        "assessment_count": assessment_count,
        "history": history,
        "graph_points": graph_points,
        "weekly_activity": weekly_activity,
        "weekly_activity_total": sum(item["count"] for item in weekly_activity),
        "graph_line": " ".join(
            "{} {}".format(point["x"], point["y"]) for point in graph_points
        ),
        "topic_performance": topic_performance,
        "weak_topics": weak_topics,
        "strong_topics": strong_topics,
        "roadmap": roadmap,
        "daily_task": dict(task),
        "completion_count": completion_count,
        "completed_ids": completion_ids,
        "xp": student["xp"],
        "streak": student["streak"],
        "badges": badges,
        "leaderboard": leaderboard,
    }


def topic_matches(question, topic):
    aliases = {
        "Loops": ("loop", "iteration"),
        "Arrays": ("array", "list", "search", "sorting", "hash", "sliding window"),
        "Functions": ("function", "recursion"),
        "Conditions": ("condition", "conditional", "logic"),
        "OOP": ("oop", "object", "class"),
        "Problem Solving": ("problem", "algorithm", "complexity"),
    }
    question_topic = question["topic"].lower()
    return any(
        re.search(rf"\b{re.escape(alias)}\b", question_topic)
        for alias in aliases.get(topic, (topic.lower(),))
    )


def public_question(question, index):
    public = {
        key: question[key]
        for key in ("id", "topic", "difficulty", "kind", "prompt")
    }
    if question["kind"] == "mcq":
        public["options"] = question["options"]
    else:
        public["language"] = question["language"]
        public["starter"] = question["starter"]
    public["index"] = index
    public["total"] = app.config["ASSESSMENT_QUESTION_COUNT"]
    public["seconds"] = app.config["ASSESSMENT_SECONDS"]
    return public


def get_active_question(attempt):
    question = find_assessment_question(attempt["question_id"])
    if not question:
        raise LookupError("The active assessment question is no longer available.")
    return question


def find_assessment_question(question_id):
    return next(
        (question for question in QUESTION_BANK if question["id"] == question_id),
        None,
    )


LANGUAGE_GUIDES = {
    "Python": [
        "Read the required input and variables.",
        "Process the data using Python collections, conditions, or loops.",
        "Print the final result with print()."
    ],
    "C": [
        "Declare variables and include the required library.",
        "Read or initialize data and use loops or conditions for processing.",
        "Print the result with printf() and return from main()."
    ],
    "C++": [
        "Declare variables and include the required standard library.",
        "Use cin, cin/cout, loops, conditions, or STL containers to process data.",
        "Display the result with cout."
    ],
    "Java": [
        "Define the main method inside the Main class.",
        "Declare variables and process the values using Java control structures.",
        "Print the result with System.out.println()."
    ],
    "JavaScript": [
        "Declare the input or data using const or let.",
        "Process the values with conditions, loops, arrays, or objects.",
        "Display the final result with console.log()."
    ]
}

# Sample coding questions
coding_questions = [
    {
        "id": 0,
        "title": "Print Hello World",
        "difficulty": "Easy",
        "topic": "Basics",
        "category": "Exam",
        "description": "Write a program to print Hello World.",
        "solutions": {
            "Python": 'print("Hello World")',
            "C": '#include <stdio.h>\n\nint main() {\n    printf("Hello World\\n");\n    return 0;\n}',
            "C++": '#include <iostream>\nusing namespace std;\n\nint main() {\n    cout << "Hello World" << endl;\n    return 0;\n}',
            "Java": 'public class Main {\n    public static void main(String[] args) {\n        System.out.println("Hello World");\n    }\n}',
            "JavaScript": 'console.log("Hello World");'
        }
    },
    {
        "id": 1,
        "title": "Find Even or Odd",
        "difficulty": "Easy",
        "topic": "Conditional Statements",
        "category": "Exam",
        "description": "Check whether a given number is even or odd.",
        "solutions": {
            "Python": 'number = int(input("Enter a number: "))\n\nif number % 2 == 0:\n    print("Even")\nelse:\n    print("Odd")',
            "C": '#include <stdio.h>\n\nint main() {\n    int number;\n    scanf("%d", &number);\n\n    if (number % 2 == 0)\n        printf("Even\\n");\n    else\n        printf("Odd\\n");\n\n    return 0;\n}',
            "C++": '#include <iostream>\nusing namespace std;\n\nint main() {\n    int number;\n    cin >> number;\n\n    if (number % 2 == 0)\n        cout << "Even";\n    else\n        cout << "Odd";\n\n    return 0;\n}',
            "Java": 'import java.util.Scanner;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner input = new Scanner(System.in);\n        int number = input.nextInt();\n\n        System.out.println(number % 2 == 0 ? "Even" : "Odd");\n    }\n}',
            "JavaScript": 'const number = Number(prompt("Enter a number:"));\n\nconsole.log(number % 2 === 0 ? "Even" : "Odd");'
        }
    },
    {
        "id": 2,
        "title": "Find Largest Number",
        "difficulty": "Medium",
        "topic": "Arrays",
        "category": "Exam",
        "description": "Find the largest element in an array.",
        "solutions": {
            "Python": 'numbers = list(map(int, input("Enter numbers: ").split()))\nprint(max(numbers))',
            "C": '#include <stdio.h>\n\nint main() {\n    int numbers[] = {12, 45, 7, 89, 23};\n    int largest = numbers[0];\n\n    for (int i = 1; i < 5; i++) {\n        if (numbers[i] > largest)\n            largest = numbers[i];\n    }\n\n    printf("%d\\n", largest);\n    return 0;\n}',
            "C++": '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\n\nint main() {\n    vector<int> numbers = {12, 45, 7, 89, 23};\n    cout << *max_element(numbers.begin(), numbers.end());\n    return 0;\n}',
            "Java": 'public class Main {\n    public static void main(String[] args) {\n        int[] numbers = {12, 45, 7, 89, 23};\n        int largest = numbers[0];\n\n        for (int number : numbers) {\n            if (number > largest)\n                largest = number;\n        }\n\n        System.out.println(largest);\n    }\n}',
            "JavaScript": 'const numbers = [12, 45, 7, 89, 23];\nconsole.log(Math.max(...numbers));'
        }
    },
    {
        "id": 3,
        "title": "Reverse a String",
        "difficulty": "Medium",
        "topic": "Strings",
        "category": "Exam",
        "description": "Write a program to reverse a given string.",
        "solutions": {
            "Python": 'text = input("Enter text: ")\nprint(text[::-1])',
            "C": '#include <stdio.h>\n#include <string.h>\n\nint main() {\n    char text[] = "hello";\n\n    for (int i = strlen(text) - 1; i >= 0; i--)\n        printf("%c", text[i]);\n\n    return 0;\n}',
            "C++": '#include <iostream>\n#include <algorithm>\nusing namespace std;\n\nint main() {\n    string text = \"hello\";\n    reverse(text.begin(), text.end());\n    cout << text;\n    return 0;\n}',
            "Java": 'public class Main {\n    public static void main(String[] args) {\n        String text = \"hello\";\n        String reversed = new StringBuilder(text).reverse().toString();\n        System.out.println(reversed);\n    }\n}',
            "JavaScript": 'const text = \"hello\";\nconsole.log(text.split(\"\").reverse().join(\"\"));'
        }
    },
    {
        "id": 4,
        "title": "Binary Search",
        "difficulty": "Hard",
        "topic": "Searching",
        "category": "Exam",
        "description": "Implement binary search on a sorted array.",
        "solutions": {
            "Python": 'numbers = [2, 5, 8, 12, 16, 23, 38, 56]\ntarget = int(input("Enter target: "))\nleft, right = 0, len(numbers) - 1\n\nwhile left <= right:\n    middle = (left + right) // 2\n    if numbers[middle] == target:\n        print("Found at index", middle)\n        break\n    if numbers[middle] < target:\n        left = middle + 1\n    else:\n        right = middle - 1\nelse:\n    print("Not found")',
            "C": '#include <stdio.h>\n\nint main() {\n    int numbers[] = {2, 5, 8, 12, 16, 23, 38, 56};\n    int target = 23, left = 0, right = 7;\n\n    while (left <= right) {\n        int middle = (left + right) / 2;\n        if (numbers[middle] == target) {\n            printf("Found at index %d\\n", middle);\n            return 0;\n        }\n        if (numbers[middle] < target) left = middle + 1;\n        else right = middle - 1;\n    }\n\n    printf("Not found\\n");\n    return 0;\n}',
            "C++": '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\n\nint main() {\n    vector<int> numbers = {2, 5, 8, 12, 16, 23, 38, 56};\n    int target = 23;\n    auto position = lower_bound(numbers.begin(), numbers.end(), target);\n\n    if (position != numbers.end() && *position == target)\n        cout << \"Found at index \" << position - numbers.begin();\n    else\n        cout << \"Not found\";\n    return 0;\n}',
            "Java": 'public class Main {\n    public static void main(String[] args) {\n        int[] numbers = {2, 5, 8, 12, 16, 23, 38, 56};\n        int target = 23;\n        int left = 0, right = numbers.length - 1;\n\n        while (left <= right) {\n            int middle = (left + right) / 2;\n            if (numbers[middle] == target) {\n                System.out.println(\"Found at index \" + middle);\n                return;\n            }\n            if (numbers[middle] < target) left = middle + 1;\n            else right = middle - 1;\n        }\n        System.out.println(\"Not found\");\n    }\n}',
            "JavaScript": 'const numbers = [2, 5, 8, 12, 16, 23, 38, 56];\nconst target = 23;\nlet left = 0;\nlet right = numbers.length - 1;\n\nwhile (left <= right) {\n    const middle = Math.floor((left + right) / 2);\n    if (numbers[middle] === target) {\n        console.log(`Found at index ${middle}`);\n        break;\n    }\n    if (numbers[middle] < target) left = middle + 1;\n    else right = middle - 1;\n}'
        }
    },
    {
        "id": 5,
        "title": "Calculate Student Grade",
        "difficulty": "Easy",
        "topic": "Loops",
        "category": "Exam",
        "description": "Given marks of five subjects, calculate the total and percentage.",
        "solutions": {
            "Python": 'marks = list(map(int, input("Enter 5 marks: ").split()))\ntotal = sum(marks)\npercentage = total / 5\nprint("Total:", total)\nprint("Percentage:", percentage)',
            "C": '#include <stdio.h>\nint main() {\n    int marks, total = 0;\n    for (int i = 0; i < 5; i++) {\n        scanf("%d", &marks);\n        total += marks;\n    }\n    printf("Total: %d\\nPercentage: %.2f\\n", total, total / 5.0);\n    return 0;\n}',
            "C++": '#include <iostream>\nusing namespace std;\nint main() {\n    int mark, total = 0;\n    for (int i = 0; i < 5; i++) { cin >> mark; total += mark; }\n    cout << "Total: " << total << "\\nPercentage: " << total / 5.0;\n    return 0;\n}',
            "Java": 'import java.util.Scanner;\npublic class Main {\n    public static void main(String[] args) {\n        Scanner input = new Scanner(System.in);\n        int total = 0;\n        for (int i = 0; i < 5; i++) total += input.nextInt();\n        System.out.println("Total: " + total);\n        System.out.println("Percentage: " + total / 5.0);\n    }\n}',
            "JavaScript": 'const marks = [75, 82, 68, 90, 79];\nconst total = marks.reduce((sum, mark) => sum + mark, 0);\nconsole.log("Total:", total);\nconsole.log("Percentage:", total / marks.length);'
        }
    },
    {
        "id": 6,
        "title": "Armstrong Number",
        "difficulty": "Medium",
        "topic": "Numbers",
        "category": "Exam",
        "description": "Determine whether a number is an Armstrong number.",
        "solutions": {
            "Python": 'number = int(input("Enter number: "))\ndigits = str(number)\ntotal = sum(int(digit) ** len(digits) for digit in digits)\nprint("Armstrong" if total == number else "Not Armstrong")',
            "C": '#include <stdio.h>\n#include <math.h>\nint main() {\n    int number, original, digitCount = 0, sum = 0;\n    scanf("%d", &number); original = number;\n    int temporary = number;\n    while (temporary) { digitCount++; temporary /= 10; }\n    temporary = number;\n    while (temporary) { int digit = temporary % 10; sum += pow(digit, digitCount); temporary /= 10; }\n    printf(sum == original ? "Armstrong\\n" : "Not Armstrong\\n");\n    return 0;\n}',
            "C++": '#include <iostream>\n#include <cmath>\nusing namespace std;\nint main() {\n    int number, original, count = 0, sum = 0;\n    cin >> number; original = number;\n    for (int n = number; n; n /= 10) count++;\n    for (int n = number; n; n /= 10) sum += pow(n % 10, count);\n    cout << (sum == original ? "Armstrong" : "Not Armstrong");\n    return 0;\n}',
            "Java": 'public class Main {\n    public static void main(String[] args) {\n        int number = 153, original = number, sum = 0;\n        int count = String.valueOf(number).length();\n        while (number > 0) { int digit = number % 10; sum += Math.pow(digit, count); number /= 10; }\n        System.out.println(sum == original ? "Armstrong" : "Not Armstrong");\n    }\n}',
            "JavaScript": 'const number = 153;\nconst digits = String(number).split(\"\");\nconst sum = digits.reduce((total, digit) => total + Math.pow(Number(digit), digits.length), 0);\nconsole.log(sum === number ? \"Armstrong\" : \"Not Armstrong\");'
        }
    },
    {
        "id": 7,
        "title": "Inventory Stock Alert",
        "difficulty": "Easy",
        "topic": "Arrays",
        "category": "Real World",
        "description": "Identify products whose stock quantity is below the reorder level.",
        "solutions": {
            "Python": 'stock = {\"Keyboard\": 8, \"Mouse\": 3, \"Monitor\": 12}\nreorder_level = 5\nprint([name for name, quantity in stock.items() if quantity < reorder_level])',
            "C": '#include <stdio.h>\nint main() {\n    char *products[] = {\"Keyboard\", \"Mouse\", \"Monitor\"};\n    int stock[] = {8, 3, 12};\n    for (int i = 0; i < 3; i++)\n        if (stock[i] < 5) printf(\"Restock %s\\n\", products[i]);\n    return 0;\n}',
            "C++": '#include <iostream>\n#include <map>\nusing namespace std;\nint main() {\n    map<string, int> stock = {{\"Keyboard\", 8}, {\"Mouse\", 3}, {\"Monitor\", 12}};\n    for (auto &item : stock) if (item.second < 5) cout << \"Restock \" << item.first << \"\\n\";\n    return 0;\n}',
            "Java": 'import java.util.*;\npublic class Main {\n    public static void main(String[] args) {\n        Map<String, Integer> stock = Map.of(\"Keyboard\", 8, \"Mouse\", 3, \"Monitor\", 12);\n        stock.forEach((product, quantity) -> { if (quantity < 5) System.out.println(\"Restock \" + product); });\n    }\n}',
            "JavaScript": 'const stock = {Keyboard: 8, Mouse: 3, Monitor: 12};\nObject.entries(stock).filter(([, quantity]) => quantity < 5).forEach(([product]) => console.log(`Restock ${product}`));'
        }
    },
    {
        "id": 8,
        "title": "Calculate Monthly Expenses",
        "difficulty": "Medium",
        "topic": "Functions",
        "category": "Real World",
        "description": "Calculate total monthly expenses and identify the highest spending category.",
        "solutions": {
            "Python": 'expenses = {\"Rent\": 12000, \"Food\": 6500, \"Travel\": 2800, \"Utilities\": 3500}\ntotal = sum(expenses.values())\nhighest = max(expenses, key=expenses.get)\nprint(\"Total:\", total)\nprint(\"Highest:\", highest, expenses[highest])',
            "C": '#include <stdio.h>\nint main() {\n    char *names[] = {\"Rent\", \"Food\", \"Travel\", \"Utilities\"};\n    int values[] = {12000, 6500, 2800, 3500};\n    int total = 0, highest = 0;\n    for (int i = 0; i < 4; i++) { total += values[i]; if (values[i] > values[highest]) highest = i; }\n    printf(\"Total: %d\\nHighest: %s %d\\n\", total, names[highest], values[highest]);\n    return 0;\n}',
            "C++": '#include <iostream>\n#include <map>\nusing namespace std;\nint main() {\n    map<string, int> expenses = {{\"Rent\",12000},{\"Food\",6500},{\"Travel\",2800},{\"Utilities\",3500}};\n    int total = 0; pair<string,int> highest = {\"\",0};\n    for (auto &item : expenses) { total += item.second; if (item.second > highest.second) highest = item; }\n    cout << \"Total: \" << total << \"\\nHighest: \" << highest.first << \" \" << highest.second;\n    return 0;\n}',
            "Java": 'import java.util.*;\npublic class Main {\n    public static void main(String[] args) {\n        Map<String,Integer> expenses = new LinkedHashMap<>();\n        expenses.put(\"Rent\",12000); expenses.put(\"Food\",6500); expenses.put(\"Travel\",2800); expenses.put(\"Utilities\",3500);\n        int total = expenses.values().stream().mapToInt(Integer::intValue).sum();\n        String highest = Collections.max(expenses.entrySet(), Map.Entry.comparingByValue()).getKey();\n        System.out.println(\"Total: \" + total); System.out.println(\"Highest: \" + highest);\n    }\n}',
            "JavaScript": 'const expenses = {Rent: 12000, Food: 6500, Travel: 2800, Utilities: 3500};\nconst total = Object.values(expenses).reduce((sum, value) => sum + value, 0);\nconst highest = Object.entries(expenses).sort((a, b) => b[1] - a[1])[0];\nconsole.log(\"Total:\", total); console.log(\"Highest:\", highest);'
        }
    },
    {
        "id": 9,
        "title": "Remove Duplicate Records",
        "difficulty": "Hard",
        "topic": "Hashing",
        "category": "Real World",
        "description": "Remove duplicate customer IDs while preserving the order of first appearance.",
        "solutions": {
            "Python": 'customer_ids = [101, 205, 101, 308, 205, 410]\nprint(list(dict.fromkeys(customer_ids)))',
            "C": '#include <stdio.h>\nint main() {\n    int ids[] = {101,205,101,308,205,410};\n    for (int i = 0; i < 6; i++) {\n        int duplicate = 0;\n        for (int j = 0; j < i; j++) if (ids[i] == ids[j]) duplicate = 1;\n        if (!duplicate) printf(\"%d \", ids[i]);\n    }\n    return 0;\n}',
            "C++": '#include <iostream>\n#include <unordered_set>\n#include <vector>\nusing namespace std;\nint main() {\n    vector<int> ids = {101,205,101,308,205,410}; unordered_set<int> seen;\n    for (int id : ids) if (seen.insert(id).second) cout << id << \" \";\n    return 0;\n}',
            "Java": 'import java.util.*;\npublic class Main {\n    public static void main(String[] args) {\n        int[] ids = {101,205,101,308,205,410};\n        Set<Integer> seen = new LinkedHashSet<>();\n        for (int id : ids) seen.add(id);\n        System.out.println(seen);\n    }\n}',
            "JavaScript": 'const customerIds = [101, 205, 101, 308, 205, 410];\nconsole.log([...new Set(customerIds)]);'
        }
    },
    {
        "id": 10,
        "title": "Word Frequency Analyzer",
        "difficulty": "Hard",
        "topic": "Strings",
        "category": "Exam",
        "description": "Count the frequency of every word in a sentence.",
        "solutions": {
            "Python": 'sentence = input(\"Enter sentence: \").lower()\nfrequency = {}\nfor word in sentence.split():\n    frequency[word] = frequency.get(word, 0) + 1\nprint(frequency)',
            "C": '#include <stdio.h>\n#include <string.h>\nint main() {\n    char text[] = \"code practice code exam practice\";\n    char words[20][20]; int counts[20] = {0}, wordCount = 0;\n    char *token = strtok(text, \" \");\n    while (token) {\n        int found = -1;\n        for (int i = 0; i < wordCount; i++) if (!strcmp(words[i], token)) found = i;\n        if (found >= 0) counts[found]++; else { strcpy(words[wordCount], token); counts[wordCount++] = 1; }\n        token = strtok(NULL, \" \");\n    }\n    for (int i = 0; i < wordCount; i++) printf(\"%s: %d\\n\", words[i], counts[i]);\n    return 0;\n}',
            "C++": '#include <iostream>\n#include <sstream>\n#include <unordered_map>\nusing namespace std;\nint main() {\n    string text = \"code practice code exam practice\", word;\n    unordered_map<string,int> frequency; stringstream stream(text);\n    while (stream >> word) frequency[word]++;\n    for (auto &item : frequency) cout << item.first << \": \" << item.second << \"\\n\";\n    return 0;\n}',
            "Java": 'import java.util.*;\npublic class Main {\n    public static void main(String[] args) {\n        String text = \"code practice code exam practice\";\n        Map<String,Integer> frequency = new LinkedHashMap<>();\n        for (String word : text.split(\" \")) frequency.put(word, frequency.getOrDefault(word, 0) + 1);\n        System.out.println(frequency);\n    }\n}',
            "JavaScript": 'const sentence = \"code practice code exam practice\";\nconst frequency = {};\nsentence.split(\" \").forEach(word => frequency[word] = (frequency[word] || 0) + 1);\nconsole.log(frequency);'
        }
    },
    {
        "id": 11,
        "title": "Appointment Conflict Detector",
        "difficulty": "Hard",
        "topic": "Sorting",
        "category": "Real World",
        "description": "Detect overlapping appointments and identify any conflicting time slots.",
        "solutions": {
            "Python": 'appointments = [(9, 10), (10, 11), (10, 12), (12, 13)]\nappointments.sort()\nfor previous, current in zip(appointments, appointments[1:]):\n    if current[0] < previous[1]:\n        print(\"Conflict:\", previous, \"and\", current)',
            "C": '#include <stdio.h>\nint main() {\n    int start[] = {9,10,10,12}, end[] = {10,11,12,13};\n    for (int i = 0; i < 3; i++)\n        for (int j = i + 1; j < 4; j++)\n            if (start[i] < end[j] && start[j] < end[i]) printf(\"Conflict: %d-%d and %d-%d\\n\", start[i],end[i],start[j],end[j]);\n    return 0;\n}',
            "C++": '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\nint main() {\n    vector<pair<int,int>> appointments = {{9,10},{10,11},{10,12},{12,13}};\n    sort(appointments.begin(), appointments.end());\n    for (int i = 1; i < appointments.size(); i++)\n        if (appointments[i].first < appointments[i-1].second) cout << \"Conflict found\\n\";\n    return 0;\n}',
            "Java": 'public class Main {\n    public static void main(String[] args) {\n        int[][] appointments = {{9,10},{10,11},{10,12},{12,13}};\n        java.util.Arrays.sort(appointments, java.util.Comparator.comparingInt(a -> a[0]));\n        for (int i = 1; i < appointments.length; i++)\n            if (appointments[i][0] < appointments[i-1][1]) System.out.println(\"Conflict found\");\n    }\n}',
            "JavaScript": 'const appointments = [{start: 9, end: 10},{start: 10,end:11},{start:10,end:12},{start:12,end:13}];\nappointments.sort((a,b) => a.start-b.start);\nfor (let i=1;i<appointments.length;i++) if (appointments[i].start < appointments[i-1].end) console.log(\"Conflict found\");'
        }
    },
    {
        "id": 12,
        "title": "Sum of Positive Numbers",
        "difficulty": "Easy",
        "topic": "Loops",
        "category": "Exam",
        "description": "Read a list of numbers and calculate the sum of only positive values.",
        "solutions": {
            "Python": 'numbers = [12, -4, 7, 0, 9]\nprint(sum(number for number in numbers if number > 0))',
            "C": '#include <stdio.h>\nint main() {\n    int numbers[] = {12,-4,7,0,9}, sum = 0;\n    for (int i = 0; i < 5; i++) if (numbers[i] > 0) sum += numbers[i];\n    printf("%d", sum);\n    return 0;\n}',
            "C++": '#include <iostream>\nusing namespace std;\nint main() {\n    int numbers[] = {12,-4,7,0,9}, sum = 0;\n    for (int number : numbers) if (number > 0) sum += number;\n    cout << sum;\n    return 0;\n}',
            "Java": 'public class Main {\n    public static void main(String[] args) {\n        int[] numbers = {12,-4,7,0,9}; int sum = 0;\n        for (int number : numbers) if (number > 0) sum += number;\n        System.out.println(sum);\n    }\n}',
            "JavaScript": 'const numbers = [12, -4, 7, 0, 9];\nconsole.log(numbers.filter(number => number > 0).reduce((sum, number) => sum + number, 0));'
        }
    },
    {
        "id": 13,
        "title": "Leap Year Checker",
        "difficulty": "Easy",
        "topic": "Conditional Statements",
        "category": "Exam",
        "description": "Check whether a given year is a leap year.",
        "solutions": {
            "Python": 'year = int(input("Enter year: "))\nprint("Leap year" if year % 400 == 0 or (year % 4 == 0 and year % 100 != 0) else "Not a leap year")',
            "C": '#include <stdio.h>\nint main() { int year = 2024; if (year % 400 == 0 || (year % 4 == 0 && year % 100 != 0)) printf("Leap year"); else printf("Not a leap year"); return 0; }',
            "C++": '#include <iostream>\nusing namespace std;\nint main() { int year = 2024; if (year % 400 == 0 || (year % 4 == 0 && year % 100 != 0)) cout << "Leap year"; else cout << "Not a leap year"; return 0; }',
            "Java": 'public class Main { public static void main(String[] args) { int year = 2024; boolean leap = year % 400 == 0 || (year % 4 == 0 && year % 100 != 0); System.out.println(leap ? "Leap year" : "Not a leap year"); } }',
            "JavaScript": 'const year = 2024;\nconst leap = year % 400 === 0 || (year % 4 === 0 && year % 100 !== 0);\nconsole.log(leap ? "Leap year" : "Not a leap year");'
        }
    },
    {
        "id": 14,
        "title": "Multiplication Table",
        "difficulty": "Easy",
        "topic": "Loops",
        "category": "Exam",
        "description": "Print the multiplication table for a given number.",
        "solutions": {
            "Python": 'number = 7\nfor i in range(1, 11):\n    print(number, "x", i, "=", number * i)',
            "C": '#include <stdio.h>\nint main() { int number = 7; for (int i = 1; i <= 10; i++) printf("%d x %d = %d\\n", number, i, number * i); return 0; }',
            "C++": '#include <iostream>\nusing namespace std;\nint main() { int number = 7; for (int i = 1; i <= 10; i++) cout << number << " x " << i << " = " << number * i << "\\n"; return 0; }',
            "Java": 'public class Main { public static void main(String[] args) { int number = 7; for (int i = 1; i <= 10; i++) System.out.println(number + " x " + i + " = " + number * i); } }',
            "JavaScript": 'const number = 7;\nfor (let i = 1; i <= 10; i++) console.log(`${number} x ${i} = ${number * i}`);'
        }
    },
    {
        "id": 15,
        "title": "Temperature Converter",
        "difficulty": "Easy",
        "topic": "Functions",
        "category": "Real World",
        "description": "Convert a temperature from Celsius to Fahrenheit.",
        "solutions": {
            "Python": 'celsius = 25\nfahrenheit = (celsius * 9 / 5) + 32\nprint(fahrenheit)',
            "C": '#include <stdio.h>\nint main() { float celsius = 25; printf("%.2f", (celsius * 9 / 5) + 32); return 0; }',
            "C++": '#include <iostream>\nusing namespace std;\nint main() { float celsius = 25; cout << (celsius * 9 / 5) + 32; return 0; }',
            "Java": 'public class Main { public static void main(String[] args) { double celsius = 25; System.out.println((celsius * 9 / 5) + 32); } }',
            "JavaScript": 'const celsius = 25;\nconst fahrenheit = (celsius * 9 / 5) + 32;\nconsole.log(fahrenheit);'
        }
    },
    {
        "id": 16,
        "title": "Palindrome Checker",
        "difficulty": "Medium",
        "topic": "Strings",
        "category": "Exam",
        "description": "Determine whether a string reads the same from left to right and right to left.",
        "solutions": {
            "Python": 'text = input("Enter text: ").lower()\nprint("Palindrome" if text == text[::-1] else "Not palindrome")',
            "C": '#include <stdio.h>\n#include <string.h>\nint main() { char text[] = \"madam\"; int left = 0, right = strlen(text)-1; while (left < right && text[left] == text[right]) { left++; right--; } printf(left >= right ? "Palindrome" : "Not palindrome"); return 0; }',
            "C++": '#include <iostream>\n#include <algorithm>\nusing namespace std;\nint main() { string text = \"madam\", original = text; reverse(text.begin(), text.end()); cout << (text == original ? "Palindrome" : "Not palindrome"); return 0; }',
            "Java": 'public class Main { public static void main(String[] args) { String text = \"madam\"; String reverse = new StringBuilder(text).reverse().toString(); System.out.println(text.equals(reverse) ? "Palindrome" : "Not palindrome"); } }',
            "JavaScript": 'const text = \"madam\";\nconst reversed = text.split(\"\").reverse().join(\"\");\nconsole.log(text === reversed ? \"Palindrome\" : \"Not palindrome\");'
        }
    },
    {
        "id": 17,
        "title": "Second Largest Number",
        "difficulty": "Medium",
        "topic": "Arrays",
        "category": "Exam",
        "description": "Find the second largest value in an array.",
        "solutions": {
            "Python": 'numbers = [10, 45, 23, 89, 67]\nfirst = second = float("-inf")\nfor number in numbers:\n    if number > first:\n        second, first = first, number\n    elif number > second:\n        second = number\nprint(second)',
            "C": '#include <stdio.h>\nint main() { int numbers[] = {10,45,23,89,67}, first = -2147483647, second = -2147483647; for (int i = 0; i < 5; i++) { if (numbers[i] > first) { second = first; first = numbers[i]; } else if (numbers[i] > second) second = numbers[i]; } printf("%d", second); return 0; }',
            "C++": '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\nint main() { vector<int> numbers = {10,45,23,89,67}; sort(numbers.rbegin(), numbers.rend()); cout << numbers[1]; return 0; }',
            "Java": 'import java.util.*;\npublic class Main { public static void main(String[] args) { Integer[] numbers = {10,45,23,89,67}; Arrays.sort(numbers, Collections.reverseOrder()); System.out.println(numbers[1]); } }',
            "JavaScript": 'const numbers = [10, 45, 23, 89, 67].sort((a, b) => b - a);\nconsole.log(numbers[1]);'
        }
    },
    {
        "id": 18,
        "title": "Shopping Cart Total",
        "difficulty": "Medium",
        "topic": "Arrays",
        "category": "Real World",
        "description": "Calculate the total cost of items in a shopping cart, including quantities.",
        "solutions": {
            "Python": 'cart = {\"Shirt\": (500, 2), \"Shoes\": (1500, 1), \"Cap\": (300, 3)}\nprint(sum(price * quantity for price, quantity in cart.values()))',
            "C": '#include <stdio.h>\nint main() { int price[] = {500,1500,300}, quantity[] = {2,1,3}, total = 0; for (int i = 0; i < 3; i++) total += price[i] * quantity[i]; printf("%d", total); return 0; }',
            "C++": '#include <iostream>\n#include <map>\nusing namespace std;\nint main() { map<string,pair<int,int>> cart = {{\"Shirt\",{500,2}}, {\"Shoes\",{1500,1}}, {\"Cap\",{300,3}}}; int total = 0; for (auto &item : cart) total += item.second.first * item.second.second; cout << total; return 0; }',
            "Java": 'public class Main { public static void main(String[] args) { int[] prices = {500,1500,300}, quantities = {2,1,3}; int total = 0; for (int i = 0; i < prices.length; i++) total += prices[i] * quantities[i]; System.out.println(total); } }',
            "JavaScript": 'const cart = [{price:500, quantity:2},{price:1500, quantity:1},{price:300, quantity:3}];\nconsole.log(cart.reduce((total, item) => total + item.price * item.quantity, 0));'
        }
    },
    {
        "id": 19,
        "title": "Factorial Calculator",
        "difficulty": "Medium",
        "topic": "Recursion",
        "category": "Exam",
        "description": "Calculate the factorial of a non-negative integer.",
        "solutions": {
            "Python": 'number = 5\nfactorial = 1\nfor i in range(1, number + 1): factorial *= i\nprint(factorial)',
            "C": '#include <stdio.h>\nint main() { int number = 5, factorial = 1; for (int i = 2; i <= number; i++) factorial *= i; printf("%d", factorial); return 0; }',
            "C++": '#include <iostream>\nusing namespace std;\nint main() { int number = 5, factorial = 1; for (int i = 2; i <= number; i++) factorial *= i; cout << factorial; return 0; }',
            "Java": 'public class Main { public static void main(String[] args) { int number = 5, factorial = 1; for (int i = 2; i <= number; i++) factorial *= i; System.out.println(factorial); } }',
            "JavaScript": 'const number = 5;\nconst factorial = Array.from({length:number}, (_, index) => index + 1).reduce((result, value) => result * value, 1);\nconsole.log(factorial);'
        }
    },
    {
        "id": 20,
        "title": "Fibonacci Sequence",
        "difficulty": "Hard",
        "topic": "Dynamic Programming",
        "category": "Exam",
        "description": "Generate the Fibonacci sequence up to a requested number of terms.",
        "solutions": {
            "Python": 'terms = 10\na, b = 0, 1\nfor _ in range(terms):\n    print(a, end=\" \")\n    a, b = b, a + b',
            "C": '#include <stdio.h>\nint main() { int a = 0, b = 1, next, terms = 10; for (int i = 0; i < terms; i++) { printf(\"%d \", a); next = a + b; a = b; b = next; } return 0; }',
            "C++": '#include <iostream>\nusing namespace std;\nint main() { int a = 0, b = 1, next, terms = 10; for (int i = 0; i < terms; i++) { cout << a << \" \"; next = a + b; a = b; b = next; } return 0; }',
            "Java": 'public class Main { public static void main(String[] args) { int a = 0, b = 1, terms = 10; for (int i = 0; i < terms; i++) { System.out.print(a + \" \"); int next = a + b; a = b; b = next; } } }',
            "JavaScript": 'let a = 0, b = 1;\nfor (let i = 0; i < 10; i++) { console.log(a); [a, b] = [b, a + b]; }'
        }
    },
    {
        "id": 21,
        "title": "Balanced Brackets",
        "difficulty": "Hard",
        "topic": "Stack",
        "category": "Exam",
        "description": "Check whether every opening bracket has a matching closing bracket in the correct order.",
        "solutions": {
            "Python": 'expression = \"({[]})\"\nstack = []\npairs = {\"}\": \"{\", \")\": \"(\", \"]\": \"[\"}\nfor character in expression:\n    if character in \"({[\": stack.append(character)\n    elif not stack or stack.pop() != pairs[character]:\n        print(\"Unbalanced\"); break\nelse:\n    print(\"Balanced\" if not stack else \"Unbalanced\")',
            "C": '#include <stdio.h>\n#include <string.h>\nint main() { char expression[] = \"({[]})\", stack[100]; int top = -1, balanced = 1; for (int i = 0; i < strlen(expression); i++) { if (strchr(\"({[\", expression[i])) stack[++top] = expression[i]; else if (top < 0 || (expression[i] == \')\' && stack[top] != \'(\' ) || (expression[i] == \']\' && stack[top] != \'[\' ) || (expression[i] == \'}\' && stack[top] != \'{\' )) { balanced = 0; break; } else top--; } printf(balanced && top < 0 ? \"Balanced\" : \"Unbalanced\"); return 0; }',
            "C++": '#include <iostream>\n#include <stack>\n#include <unordered_map>\nusing namespace std;\nint main() { string expression = \"({[]})\"; stack<char> values; unordered_map<char,char> pairs = {{\')\',\'(\'},{\']\',\'[\'},{\'}\',\'{\'}}}; for (char character : expression) { if (strchr(\"({[\", character)) values.push(character); else if (values.empty() || values.top() != pairs[character]) { cout << \"Unbalanced\"; return 0; } else values.pop(); } cout << (values.empty() ? \"Balanced\" : \"Unbalanced\"); return 0; }',
            "Java": 'import java.util.*;\npublic class Main { public static void main(String[] args) { String expression = \"({[]})\"; Stack<Character> stack = new Stack<>(); Map<Character,Character> pairs = Map.of(\')\',\'(\',\']\',\'[\',\'}\',\'{\'); for (char character : expression.toCharArray()) { if (\"({[\".indexOf(character) >= 0) stack.push(character); else if (stack.isEmpty() || stack.pop() != pairs.get(character)) { System.out.println(\"Unbalanced\"); return; } } System.out.println(stack.isEmpty() ? \"Balanced\" : \"Unbalanced\"); } }',
            "JavaScript": 'const expression = \"({[]})\";\nconst pairs = {\"}\": \"{\", \")\": \"(\", \"]\": \"[\"};\nconst stack = [];\nfor (const character of expression) { if (\"({[\".includes(character)) stack.push(character); else if (!stack.length || stack.pop() !== pairs[character]) { console.log(\"Unbalanced\"); throw new Error(); } }\nconsole.log(stack.length ? \"Unbalanced\" : \"Balanced\");'
        }
    },
    {
        "id": 22,
        "title": "Longest Unique Substring",
        "difficulty": "Hard",
        "topic": "Sliding Window",
        "category": "Exam",
        "description": "Find the length of the longest substring without repeating characters.",
        "solutions": {
            "Python": 'text = \"abccba\"\nseen = set(); left = longest = 0\nfor right, character in enumerate(text):\n    while character in seen:\n        seen.remove(text[left]); left += 1\n    seen.add(character); longest = max(longest, right - left + 1)\nprint(longest)',
            "C": '#include <stdio.h>\n#include <string.h>\nint main() { char text[] = \"abccba\"; int longest = 0; for (int left = 0; left < strlen(text); left++) { int seen[256] = {0}, length = 0; for (int right = left; right < strlen(text) && !seen[(unsigned char)text[right]]; right++) { seen[(unsigned char)text[right]] = 1; length++; } if (length > longest) longest = length; } printf(\"%d\", longest); return 0; }',
            "C++": '#include <iostream>\n#include <unordered_set>\nusing namespace std;\nint main() { string text = \"abccba\"; unordered_set<char> seen; int left = 0, longest = 0; for (int right = 0; right < text.size(); right++) { while (seen.count(text[right])) { seen.erase(text[left++]); } seen.insert(text[right]); longest = max(longest, right-left+1); } cout << longest; return 0; }',
            "Java": 'import java.util.*;\npublic class Main { public static void main(String[] args) { String text = \"abccba\"; Set<Character> seen = new HashSet<>(); int left = 0, longest = 0; for (int right = 0; right < text.length(); right++) { while (seen.contains(text.charAt(right))) seen.remove(text.charAt(left++)); seen.add(text.charAt(right)); longest = Math.max(longest, right-left+1); } System.out.println(longest); } }',
            "JavaScript": 'const text = \"abccba\";\nconst seen = new Set(); let left = 0, longest = 0;\nfor (let right = 0; right < text.length; right++) { while (seen.has(text[right])) seen.delete(text[left++]); seen.add(text[right]); longest = Math.max(longest, right-left+1); }\nconsole.log(longest);'
        }
    },
    {
        "id": 23,
        "title": "Optimize Meeting Rooms",
        "difficulty": "Hard",
        "topic": "Greedy Algorithms",
        "category": "Real World",
        "description": "Determine the minimum number of meeting rooms needed for overlapping bookings.",
        "solutions": {
            "Python": 'import heapq\nmeetings = [(9, 10), (10, 12), (11, 13)]\nmeetings.sort()\nrooms = []\nfor start, end in meetings:\n    if rooms and rooms[0] <= start:\n        heapq.heappop(rooms)\n    heapq.heappush(rooms, end)\nprint(len(rooms))',
            "C": '#include <stdio.h>\nint main() { int intervals[][2] = {{9,10},{10,12},{11,13}}; int rooms = 1, maxRooms = 1; for (int i = 1; i < 3; i++) { rooms = 1; for (int j = 0; j < 3; j++) if (j != i && intervals[j][0] < intervals[i][1] && intervals[i][0] < intervals[j][1]) rooms++; if (rooms > maxRooms) maxRooms = rooms; } printf(\"%d\", maxRooms); return 0; }',
            "C++": '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\nint main() { vector<pair<int,int>> meetings = {{9,10},{10,12},{11,13}}; vector<int> events = {9,10,11,10,12,13}; sort(meetings.begin(), meetings.end()); cout << meetings.size() > 1 ? 2 : 1; return 0; }',
            "Java": 'public class Main { public static void main(String[] args) { int[][] meetings = {{9,10},{10,12},{11,13}}; int minimumRooms = 1; for (int i = 0; i < meetings.length; i++) { int rooms = 1; for (int j = 0; j < meetings.length; j++) if (i != j && meetings[j][0] < meetings[i][1] && meetings[i][0] < meetings[j][1]) rooms++; minimumRooms = Math.max(minimumRooms, rooms); } System.out.println(minimumRooms); } }',
            "JavaScript": 'const meetings = [{start:9,end:10},{start:10,end:12},{start:11,end:13}];\nconst events = [];\nmeetings.forEach(meeting => { events.push([meeting.start, 1], [meeting.end, -1]); });\nevents.sort((a, b) => a[0] - b[0] || a[1] - b[1]);\nlet active = 0, maximum = 0;\nevents.forEach(([, change]) => { active += change; maximum = Math.max(maximum, active); });\nconsole.log(maximum);'
        }
    }
]


coding_questions.append({
    "id": 24,
    "title": "Model a Rectangle",
    "difficulty": "Medium",
    "topic": "OOP",
    "category": "Real World",
    "description": "Represent a rectangle with width and height, then calculate its area.",
    "solutions": {
        "Python": (
            "class Rectangle:\n"
            "    def __init__(self, width, height):\n"
            "        self.width = width\n"
            "        self.height = height\n\n"
            "    def area(self):\n"
            "        return self.width * self.height\n\n"
            "shape = Rectangle(4, 3)\nprint(shape.area())"
        ),
        "C": (
            "#include <stdio.h>\n"
            "typedef struct { double width, height; } Rectangle;\n"
            "double area(Rectangle shape) { return shape.width * shape.height; }\n"
            "int main() { Rectangle shape = {4, 3}; printf(\"%.0f\", area(shape)); return 0; }"
        ),
        "C++": (
            "#include <iostream>\n"
            "struct Rectangle {\n"
            "    double width, height;\n"
            "    double area() const { return width * height; }\n"
            "};\n"
            "int main() { Rectangle shape{4, 3}; std::cout << shape.area(); }"
        ),
        "Java": (
            "class Rectangle {\n"
            "    double width, height;\n"
            "    Rectangle(double width, double height) { this.width = width; this.height = height; }\n"
            "    double area() { return width * height; }\n"
            "}\n"
            "class Main { public static void main(String[] args) {\n"
            "    System.out.println(new Rectangle(4, 3).area());\n"
            "} }"
        ),
        "JavaScript": (
            "class Rectangle {\n"
            "    constructor(width, height) { this.width = width; this.height = height; }\n"
            "    area() { return this.width * this.height; }\n"
            "}\n"
            "console.log(new Rectangle(4, 3).area());"
        ),
    },
})

coding_questions.append({
    "id": 25,
    "title": "Find a Pair That Reaches the Target",
    "difficulty": "Medium",
    "topic": "Problem Solving",
    "category": "Exam",
    "description": "Given a list and a target, find two distinct values whose sum equals the target.",
    "solutions": {
        "Python": (
            "values = [2, 7, 11, 15]\ntarget = 9\n"
            "seen = set()\n"
            "for value in values:\n"
            "    complement = target - value\n"
            "    if complement in seen:\n"
            "        print(complement, value)\n"
            "        break\n"
            "    seen.add(value)"
        ),
        "C": (
            "#include <stdio.h>\n"
            "int main() { int values[] = {2,7,11,15}, target = 9; "
            "for (int i = 0; i < 4; i++) for (int j = i + 1; j < 4; j++) "
            "if (values[i] + values[j] == target) { printf(\"%d %d\", values[i], values[j]); return 0; } "
            "return 0; }"
        ),
        "C++": (
            "#include <iostream>\n#include <unordered_map>\n"
            "int main() { int values[] = {2,7,11,15}, target = 9; "
            "std::unordered_map<int,int> seen; "
            "for (int value : values) { int other = target - value; "
            "if (seen.count(other)) { std::cout << other << ' ' << value; break; } "
            "seen[value] = 1; } }"
        ),
        "Java": (
            "import java.util.*;\n"
            "class Main { public static void main(String[] args) { "
            "int[] values = {2,7,11,15}; int target = 9; Set<Integer> seen = new HashSet<>(); "
            "for (int value : values) { int other = target - value; "
            "if (seen.contains(other)) { System.out.println(other + \" \" + value); break; } "
            "seen.add(value); } } }"
        ),
        "JavaScript": (
            "const values = [2, 7, 11, 15], target = 9;\n"
            "const seen = new Set();\n"
            "for (const value of values) {\n"
            "  const other = target - value;\n"
            "  if (seen.has(other)) { console.log(other, value); break; }\n"
            "  seen.add(value);\n"
            "}"
        ),
    },
})


ASSESSMENT_QUESTIONS = [
    {
        "id": 1,
        "topic": "Logic",
        "prompt": "A loop runs 4 times. What is its final counter value if it starts at 1?",
        "options": ["3", "4", "5", "It never changes"],
        "answer": "4"
    },
    {
        "id": 2,
        "topic": "Arrays",
        "prompt": "What does an array let you store?",
        "options": ["One unrelated value", "An ordered collection", "Only text", "Only whole numbers"],
        "answer": "An ordered collection"
    },
    {
        "id": 3,
        "topic": "Conditions",
        "prompt": "Which expression is true only when both conditions are true?",
        "options": ["A OR B", "A AND B", "NOT A", "A XOR B"],
        "answer": "A AND B"
    },
    {
        "id": 4,
        "topic": "Complexity",
        "prompt": "A solution that checks every pair of items generally has what growth?",
        "options": ["O(1)", "O(log n)", "O(n)", "O(n²)"],
        "answer": "O(n²)"
    },
    {
        "id": 5,
        "topic": "Functions",
        "prompt": "What is the main purpose of a function?",
        "options": ["To repeat code everywhere", "To package reusable logic", "To remove variables", "To increase memory usage"],
        "answer": "To package reusable logic"
    },
    {
        "id": 6,
        "topic": "Problem solving",
        "prompt": "The best first step for an unfamiliar problem is usually to:",
        "options": ["Start writing immediately", "Copy a solution", "Identify inputs and expected output", "Ignore edge cases"],
        "answer": "Identify inputs and expected output"
    }
]


@app.route("/")
def home():
    return render_template(
        "index.html",
        challenge_count=len(coding_questions),
        language_count=len(LANGUAGE_GUIDES),
        level_count=len(DIFFICULTIES),
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        if not 2 <= len(username) <= 32:
            return render_template(
                "register.html", error="Username must be between 2 and 32 characters."
            ), 400
        if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            return render_template(
                "register.html", error="Enter a valid email address."
            ), 400

        student_id = ensure_student()
        with database_connection() as connection:
            execute(
                connection,
                "UPDATE students SET username = ?, email = ? WHERE id = ?",
                (username, email, student_id),
            )
        session["username"] = username
        session["email"] = email

        return redirect(url_for("dashboard"))

    return render_template("register.html")


@app.route("/dashboard")
def dashboard():
    student_id = ensure_student()
    context = build_dashboard(student_id)
    context["challenge_count"] = len(coding_questions)
    context["challenge_total"] = len(coding_questions)
    context["latest_badges"] = [badge for badge in context["badges"] if badge["earned"]]
    return render_template("dashboard.html", **context)


@app.route("/recommendations", methods=["GET", "POST"])
def recommendations():
    valid_skills = {"Beginner": "Easy", "Intermediate": "Medium", "Advanced": "Hard"}
    student_id = ensure_student()
    student = get_student(student_id)
    default_skill = {
        "Easy": "Beginner", "Medium": "Intermediate", "Hard": "Advanced"
    }.get(student["current_level"], "Beginner")
    skill = request.values.get("skill", default_skill)
    if skill not in valid_skills:
        skill = "Beginner"

    category = request.values.get("category", "All")
    valid_categories = {"All", "Exam", "Real World"}
    if category not in valid_categories:
        category = "All"

    selected_topic = request.values.get("topic", "").strip()
    if selected_topic not in TOPICS:
        selected_topic = ""
    recommended = [
        question for question in coding_questions
        if question["difficulty"] == valid_skills[skill]
        and (category == "All" or question["category"] == category)
        and (not selected_topic or topic_matches(question, selected_topic))
    ]
    fallback_level = None
    if selected_topic and not recommended:
        available = [
            question for question in coding_questions
            if topic_matches(question, selected_topic)
            and (category == "All" or question["category"] == category)
        ]
        if available:
            requested_difficulty = valid_skills[skill]
            actual_difficulty = min(
                {question["difficulty"] for question in available},
                key=lambda difficulty: abs(
                    DIFFICULTIES.index(difficulty)
                    - DIFFICULTIES.index(requested_difficulty)
                ),
            )
            recommended = [
                question for question in available
                if question["difficulty"] == actual_difficulty
            ]
            skill = {
                "Easy": "Beginner", "Medium": "Intermediate", "Hard": "Advanced"
            }[actual_difficulty]
            fallback_level = skill

    return render_template(
        "recommendations.html",
        questions=recommended,
        selected_skill=skill,
        selected_category=category,
        selected_topic=selected_topic,
        fallback_level=fallback_level,
        completed_ids={
            row["question_id"]
            for row in _student_completions(student_id)
        },
    )


def _student_completions(student_id):
    with database_connection() as connection:
        return execute(
            connection,
            "SELECT question_id FROM challenge_completions WHERE student_id = ?",
            (student_id,),
        ).fetchall()


@app.route("/challenge/<int:question_id>")
def challenge(question_id):
    question = find_code_challenge(question_id)
    if not question:
        return redirect(url_for("recommendations"))

    student_id = ensure_student()
    completed = question_id in {
        row["question_id"] for row in _student_completions(student_id)
    }
    return render_template(
        "challenge.html",
        question=question,
        language_guides=LANGUAGE_GUIDES,
        completed=completed,
        assistant_ready=bool(os.environ.get("OPENAI_API_KEY")),
    )


@app.route("/challenge/<int:question_id>/complete", methods=["POST"])
def complete_challenge(question_id):
    if not find_code_challenge(question_id):
        return jsonify({"error": "Challenge not found."}), 404
    if request.form.get("attempted") != "yes":
        flash("Confirm that you completed the challenge before recording it.", "error")
        return redirect(url_for("challenge", question_id=question_id))
    student_id = ensure_student()
    with database_connection() as connection:
        cursor = execute(
            connection,
            """INSERT INTO challenge_completions (id, student_id, question_id, completed_at)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(student_id, question_id) DO NOTHING""",
            (str(uuid.uuid4()), student_id, question_id, timestamp()),
        )
        awarded = cursor.rowcount == 1
        if awarded:
            record_activity(connection, student_id, 25)
    if awarded:
        flash("Challenge completed — 25 XP added to your progress.", "success")
    else:
        flash("This challenge is already in your completed list.", "info")
    return redirect(url_for("challenge", question_id=question_id))


@app.route("/assessment", methods=["GET", "POST"])
def assessment():
    ensure_student()
    result = None
    if request.method == "POST":
        score = sum(
            1
            for question in ASSESSMENT_QUESTIONS
            if request.form.get(str(question["id"])) == question["answer"]
        )
        total = len(ASSESSMENT_QUESTIONS)

        if score >= 5:
            level = "Advanced"
            title = "Algorithm Navigator"
            message = "You have strong fundamentals. Push into complex problem solving and data structures."
            character = "Nova"
        elif score >= 3:
            level = "Intermediate"
            title = "Logic Builder"
            message = "Your core skills are taking shape. Focus on arrays, conditions, and complexity."
            character = "Bolt"
        else:
            level = "Beginner"
            title = "Code Explorer"
            message = "Start with loops, functions, and small logic puzzles to build confidence."
            character = "Sprout"

        result = {
            "score": score,
            "total": total,
            "percentage": round((score / total) * 100),
            "level": level,
            "title": title,
            "message": message,
            "character": character
        }
        session["assessment"] = result
        topic_counts = {
            "Loops": {"correct": 0, "total": 0},
            "Arrays": {"correct": 0, "total": 0},
            "Functions": {"correct": 0, "total": 0},
            "Conditions": {"correct": 0, "total": 0},
            "OOP": {"correct": 0, "total": 0},
        }
        legacy_topics = ("Loops", "Arrays", "Conditions", "Arrays", "Functions", "Functions")
        for question, topic in zip(ASSESSMENT_QUESTIONS, legacy_topics):
            topic_counts[topic]["total"] += 1
            topic_counts[topic]["correct"] += int(
                request.form.get(str(question["id"])) == question["answer"]
            )
        legacy_scores = topic_scores(topic_counts)
        student_id = ensure_student()
        with database_connection() as connection:
            execute(
                connection,
                """INSERT INTO assessments
                   (id, student_id, score_points, max_points, percentage, level,
                    topic_scores_json, question_count, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    str(uuid.uuid4()), student_id, score, total,
                    result["percentage"], level, json.dumps(legacy_scores), total,
                    timestamp(),
                ),
            )
            execute(
                connection,
                "UPDATE students SET current_level = ? WHERE id = ?",
                ({"Beginner": "Easy", "Intermediate": "Medium", "Advanced": "Hard"}[level], student_id),
            )
            record_activity(connection, student_id, 10)

    return render_template(
        "assessment.html",
        questions=ASSESSMENT_QUESTIONS,
        result=result,
        adaptive_seconds=app.config["ASSESSMENT_SECONDS"],
    )


@app.route("/api/assessment/start", methods=["POST"])
def start_assessment():
    student_id = ensure_student()
    difficulty = "Easy"
    attempt_id = str(uuid.uuid4())
    question = question_for(TOPICS[0], difficulty, set())
    started_at = time.time()
    with database_connection() as connection:
        execute(
            connection,
            """INSERT INTO assessment_attempts
               (id, student_id, status, question_index, difficulty, question_id,
                question_started_at, score_points, max_points, answers_json,
                topic_stats_json, created_at)
               VALUES (?, ?, 'active', 0, ?, ?, ?, 0, 0, ?, ?, ?)""",
            (
                attempt_id,
                student_id,
                difficulty,
                question["id"],
                started_at,
                "[]",
                json.dumps({topic: {"correct": 0, "total": 0} for topic in TOPICS}),
                timestamp(),
            ),
        )
    return jsonify({
        "attempt_id": attempt_id,
        "question": public_question(question, 0),
    }), 201


@app.route("/api/assessment/draft", methods=["POST"])
def save_assessment_draft():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Send the draft as JSON."}), 400
    attempt_id = payload.get("attempt_id")
    question_id = payload.get("question_id")
    answer = payload.get("answer", "")
    if not isinstance(attempt_id, str) or not isinstance(question_id, str):
        return jsonify({"error": "The assessment attempt or question is invalid."}), 400
    if not isinstance(answer, str) or len(answer) > 8000:
        return jsonify({"error": "Answers must be text no longer than 8,000 characters."}), 400

    student_id = ensure_student()
    with database_connection() as connection:
        attempt = execute(
            connection,
            "SELECT * FROM assessment_attempts WHERE id = ? AND student_id = ?",
            (attempt_id, student_id),
        ).fetchone()
        if not attempt or attempt["status"] != "active":
            return jsonify({"error": "This assessment is not active. Start a new one."}), 409
        try:
            question = get_active_question(attempt)
        except LookupError as error:
            return jsonify({"error": str(error)}), 409
        if question_id != question["id"]:
            return jsonify({"error": "That question is no longer active."}), 409
        execute(
            connection,
            """INSERT INTO assessment_answer_drafts
               (attempt_id, question_index, question_id, answer_text, updated_at)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(attempt_id, question_index) DO UPDATE SET
                   question_id = excluded.question_id,
                   answer_text = excluded.answer_text,
                   updated_at = excluded.updated_at""",
            (
                attempt_id,
                attempt["question_index"],
                question_id,
                answer,
                timestamp(),
            ),
        )
    return jsonify({"saved": True})


@app.route("/api/assessment/answer", methods=["POST"])
def submit_assessment_answer():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Send the answer as JSON."}), 400
    attempt_id = payload.get("attempt_id")
    question_id = payload.get("question_id")
    answer = payload.get("answer", "")
    if not isinstance(attempt_id, str) or not isinstance(question_id, str):
        return jsonify({"error": "The assessment attempt or question is invalid."}), 400
    if not isinstance(answer, str) or len(answer) > 8000:
        return jsonify({"error": "Answers must be text no longer than 8,000 characters."}), 400

    student_id = ensure_student()
    with database_connection() as connection:
        attempt = execute(
            connection,
            "SELECT * FROM assessment_attempts WHERE id = ? AND student_id = ?",
            (attempt_id, student_id),
        ).fetchone()
        if not attempt or attempt["status"] != "active":
            return jsonify({"error": "This assessment is not active. Start a new one."}), 409
        try:
            question = get_active_question(attempt)
        except LookupError as error:
            return jsonify({"error": str(error)}), 409
        if question_id != question["id"]:
            return jsonify({"error": "That question is no longer active."}), 409

        elapsed = time.time() - attempt["question_started_at"]
        timed_out = bool(payload.get("timed_out"))
        seconds = app.config["ASSESSMENT_SECONDS"]
        if timed_out and elapsed < seconds - 2:
            return jsonify({"error": "The timer has not expired yet."}), 400
        if elapsed > seconds + 1:
            timed_out = True

        if question["kind"] == "mcq":
            correct = not timed_out and answer == question["answer"]
            feedback = (
                question["explanation"] if correct
                else "The correct answer is: {}. {}".format(
                    question["answer"], question["explanation"]
                )
            )
        else:
            correct, feedback = (
                evaluate_code(question, answer) if not timed_out
                else (False, "Time is up. Review the hint and try the concept again.")
            )
        if timed_out:
            feedback = "Time is up. " + feedback

        difficulty = attempt["difficulty"]
        points = DIFFICULTY_POINTS[difficulty]
        earned_points = points if correct else 0
        question_index = attempt["question_index"]
        topic_stats_data = json.loads(attempt["topic_stats_json"])
        for topic_name in TOPICS:
            topic_stats_data.setdefault(topic_name, {"correct": 0, "total": 0})
        topic = question["topic"]
        topic_stats_data[topic]["total"] += 1
        topic_stats_data[topic]["correct"] += int(correct)
        answers = json.loads(attempt["answers_json"])
        answers.append({
            "question_id": question["id"],
            "topic": topic,
            "difficulty": difficulty,
            "answer": answer,
            "correct": correct,
            "timed_out": timed_out,
            "elapsed_seconds": max(0, min(seconds, round(elapsed))),
        })
        score_points = attempt["score_points"] + earned_points
        max_points = attempt["max_points"] + points
        next_index = question_index + 1
        finished = next_index >= app.config["ASSESSMENT_QUESTION_COUNT"]
        next_difficulty = difficulty
        if correct and difficulty != "Hard":
            next_difficulty = DIFFICULTIES[DIFFICULTIES.index(difficulty) + 1]
        elif not correct and difficulty != "Easy":
            next_difficulty = DIFFICULTIES[DIFFICULTIES.index(difficulty) - 1]

        next_question = None
        next_question_started = time.time()
        used_ids = {item["question_id"] for item in answers}
        if not finished:
            selected_topic = next_topic(topic_stats_data, used_ids)
            try:
                next_question = question_for(
                    selected_topic, next_difficulty, used_ids
                )
            except LookupError as error:
                return jsonify({"error": str(error)}), 409
            next_difficulty = next_question["difficulty"]
        updated = execute(
            connection,
            """UPDATE assessment_attempts
               SET status = ?, question_index = ?, difficulty = ?, question_id = ?,
                   question_started_at = ?, score_points = ?, max_points = ?,
                   answers_json = ?, topic_stats_json = ?
               WHERE id = ? AND student_id = ? AND status = 'active' AND question_index = ?""",
            (
                "completed" if finished else "active",
                next_index,
                next_difficulty,
                next_question["id"] if next_question else question["id"],
                next_question_started,
                score_points,
                max_points,
                json.dumps(answers),
                json.dumps(topic_stats_data),
                attempt_id,
                student_id,
                question_index,
            ),
        )
        if updated.rowcount != 1:
            return jsonify({"error": "This answer was already submitted. Refresh the assessment."}), 409
        execute(
            connection,
            "DELETE FROM assessment_answer_drafts WHERE attempt_id = ? AND question_index = ?",
            (attempt_id, question_index),
        )

        response = {
            "correct": correct,
            "feedback": feedback,
            "timed_out": timed_out,
            "points_earned": earned_points,
            "next_difficulty": next_difficulty,
            "finished": finished,
        }
        if finished:
            percentage = round(score_points / max_points * 100) if max_points else 0
            level = skill_level(percentage)
            scores = topic_scores(topic_stats_data)
            weak_topics, strong_topics = analyze_recommendations(scores)
            correct_count = sum(int(item["correct"]) for item in answers)
            recommendation_topics = weak_topics or [
                topic_name
                for topic_name, score in sorted(
                    (
                        (topic_name, value)
                        for topic_name, value in scores.items()
                        if value is not None
                    ),
                    key=lambda item: item[1],
                )[:2]
            ]
            recommendations = [
                {
                    "topic": topic_name,
                    "accuracy": scores[topic_name],
                    "practice_task": DAILY_TASKS[topic_name][0],
                }
                for topic_name in recommendation_topics
            ]
            previous = execute(
                connection,
                """SELECT topic_scores_json FROM assessments WHERE student_id = ?
                   ORDER BY created_at DESC LIMIT 1""",
                (student_id,),
            ).fetchone()
            previous_scores = json.loads(previous["topic_scores_json"]) if previous else {}
            improvement = {
                topic: scores[topic] - previous_scores[topic]
                for topic in TOPICS
                if scores[topic] is not None and previous_scores.get(topic) is not None
            }
            execute(
                connection,
                """INSERT INTO assessments
                   (id, student_id, score_points, max_points, percentage, level,
                    topic_scores_json, question_count, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    str(uuid.uuid4()), student_id, score_points, max_points,
                    percentage, level, json.dumps(scores), len(answers), timestamp(),
                ),
            )
            execute(
                connection,
                "UPDATE students SET current_level = ? WHERE id = ?",
                ({"Beginner": "Easy", "Intermediate": "Medium", "Advanced": "Hard"}[level], student_id),
            )
            streak = record_activity(connection, student_id, 15)
            response["result"] = {
                "percentage": percentage,
                "accuracy_percent": round(correct_count / len(answers) * 100),
                "correct_count": correct_count,
                "question_count": len(answers),
                "completion_seconds": sum(
                    item["elapsed_seconds"] for item in answers
                ),
                "score_points": score_points,
                "max_points": max_points,
                "level": level,
                "topic_scores": scores,
                "topic_analysis": {
                    topic_name: {
                        "accuracy": scores[topic_name],
                        "answered": topic_stats_data[topic_name]["total"],
                        "correct": topic_stats_data[topic_name]["correct"],
                    }
                    for topic_name in TOPICS
                },
                "weak_topics": weak_topics,
                "strong_topics": strong_topics,
                "recommendations": recommendations,
                "improvement": improvement,
                "streak": streak,
                "xp_earned": 15,
            }
        else:
            response["question"] = public_question(next_question, next_index)

    return jsonify(response)


@app.route("/daily-task/complete", methods=["POST"])
def complete_daily_task():
    student_id = ensure_student()
    with database_connection() as connection:
        task = execute(
            connection,
            "SELECT id, completed_at FROM daily_tasks WHERE student_id = ? AND task_date = ?",
            (student_id, today()),
        ).fetchone()
        if not task:
            return jsonify({"error": "There is no learning task to complete yet."}), 404
        if task["completed_at"]:
            flash("Today's learning task is already complete.", "info")
        else:
            execute(
                connection,
                "UPDATE daily_tasks SET completed_at = ? WHERE id = ? AND completed_at IS NULL",
                (timestamp(), task["id"]),
            )
            record_activity(connection, student_id, 10)
            flash("Daily learning task complete — 10 XP earned.", "success")
    return redirect(url_for("dashboard"))


@app.route("/api/assistant", methods=["POST"])
def coding_assistant():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Send the assistant request as JSON."}), 400
    if payload.get("consent") is not True:
        return jsonify({"error": "Confirm before sending code to the configured AI provider."}), 400
    language = payload.get("language")
    if language not in {"Python", "Java", "C"}:
        return jsonify({"error": "Choose Python, Java, or C."}), 400
    mode = payload.get("mode")
    if mode not in {"hint", "explain", "optimize", "steps"}:
        return jsonify({"error": "Choose a supported assistant action."}), 400
    code = payload.get("code", "")
    if not isinstance(code, str) or len(code) > 8000:
        return jsonify({"error": "Code must be text no longer than 8,000 characters."}), 400
    error_message = payload.get("error", "")
    if not isinstance(error_message, str) or len(error_message) > 2000:
        return jsonify({"error": "Error details must be text no longer than 2,000 characters."}), 400

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return jsonify({
            "error": "The AI assistant is not configured. Set OPENAI_API_KEY on the server."
        }), 503

    prompts = {
        "hint": "Give one progressive hint. Do not reveal the full solution.",
        "explain": "Explain the code's behavior and any reported error in beginner-friendly language.",
        "optimize": "Suggest a more efficient approach, explain complexity, and avoid rewriting the whole solution.",
        "steps": "Explain the code step by step in concise beginner-friendly language.",
    }
    challenge_id = payload.get("challenge_id")
    challenge = (
        find_code_challenge(challenge_id)
        if isinstance(challenge_id, int) else None
    )
    challenge_context = (
        "{}: {}".format(challenge["title"], challenge["description"])
        if challenge else "No challenge description was provided."
    )
    user_content = (
        "Language: {}\nTask: {}\nRequested help: {}\nError: {}\nCode:\n{}"
    ).format(language, challenge_context, prompts[mode], error_message or "None", code)
    endpoint = os.environ.get(
        "OPENAI_API_BASE", "https://api.openai.com/v1/chat/completions"
    )
    if urlsplit(endpoint).scheme != "https":
        return jsonify({"error": "The configured AI endpoint must use HTTPS."}), 500
    body = json.dumps({
        "model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a careful programming tutor. Never claim code was run. "
                    "Do not repeat or expose credentials or secrets found in user code. "
                    "Focus on the requested help and do not provide harmful instructions."
                ),
            },
            {"role": "user", "content": user_content},
        ],
        "temperature": 0.3,
    }).encode("utf-8")
    provider_request = Request(
        endpoint,
        data=body,
        headers={
            "Authorization": "Bearer " + api_key,
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(provider_request, timeout=20) as response:
            provider_payload = json.loads(response.read(100_000).decode("utf-8"))
    except HTTPError as error:
        app.logger.error("AI provider returned HTTP %s", error.code)
        return jsonify({"error": "The configured AI provider rejected the request."}), 502
    except URLError:
        app.logger.exception("Unable to reach the configured AI provider")
        return jsonify({"error": "The AI provider could not be reached. Try again shortly."}), 502
    except (UnicodeDecodeError, json.JSONDecodeError):
        app.logger.exception("The configured AI provider returned invalid JSON")
        return jsonify({"error": "The AI provider returned an unreadable response."}), 502

    try:
        reply = provider_payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        app.logger.error("AI provider response did not contain a message")
        return jsonify({"error": "The AI provider returned an incomplete response."}), 502
    if not isinstance(reply, str) or not reply.strip():
        return jsonify({"error": "The AI provider returned an empty response."}), 502
    return jsonify({"reply": reply[:8000]})


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)