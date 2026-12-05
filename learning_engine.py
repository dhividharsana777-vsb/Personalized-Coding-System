import ast


TOPICS = ("Loops", "Arrays", "Functions", "Conditions", "OOP", "Problem Solving")
DIFFICULTIES = ("Easy", "Medium", "Hard")
ASSESSMENT_QUESTION_COUNT = 12
DIFFICULTY_POINTS = {"Easy": 1, "Medium": 2, "Hard": 3}


def _mcq(question_id, topic, difficulty, prompt, options, answer, explanation):
    return {
        "id": question_id,
        "topic": topic,
        "difficulty": difficulty,
        "kind": "mcq",
        "prompt": prompt,
        "options": options,
        "answer": answer,
        "explanation": explanation,
    }


def _code(question_id, topic, prompt, starter, criteria, guidance):
    return {
        "id": question_id,
        "topic": topic,
        "difficulty": "Medium",
        "kind": "code",
        "language": "Python",
        "prompt": prompt,
        "starter": starter,
        "criteria": criteria,
        "guidance": guidance,
    }


QUESTION_BANK = [
    _mcq("loops-easy-1", "Loops", "Easy",
         "What values does range(3) produce in Python?",
         ["0, 1, 2", "1, 2, 3", "0, 1, 2, 3", "Only 3"], "0, 1, 2",
         "range(3) starts at zero and stops before three."),
    _mcq("loops-easy-2", "Loops", "Easy",
         "Which keyword skips to the next loop iteration?",
         ["break", "continue", "return", "pass"], "continue",
         "continue skips the remaining body and starts the next iteration."),
    _mcq("loops-medium-1", "Loops", "Medium",
         "How many times does this loop run: for i in range(2, 8, 2)?",
         ["2", "3", "4", "6"], "3",
         "The values are 2, 4, and 6; the stop value 8 is excluded."),
    _code("loops-medium-code", "Loops",
          "Write count_evens(numbers), returning how many values are even.",
          "def count_evens(numbers):\n    # Count and return even values\n    pass",
          "Define count_evens, iterate over the input, test parity, and return a count.",
          "Consider a counter that increases when number % 2 equals zero."),
    _mcq("loops-hard-1", "Loops", "Hard",
         "A loop over n items contains another loop over n items. What is its typical time complexity?",
         ["O(1)", "O(log n)", "O(n)", "O(n²)"], "O(n²)",
         "The inner n-step loop runs for each of the outer n iterations."),
    _mcq("loops-hard-2", "Loops", "Hard",
         "Which change makes a loop terminate when the search target is found?",
         ["Add a break after the match", "Replace the loop with pass", "Increment the target", "Remove the condition"], "Add a break after the match",
         "A break exits the nearest loop as soon as the target is found."),
    _mcq("arrays-easy-1", "Arrays", "Easy",
         "In Python, what is the index of the first list item?",
         ["0", "1", "-1", "The list length"], "0",
         "Python sequences use zero-based indexing."),
    _mcq("arrays-easy-2", "Arrays", "Easy",
         "Which expression gives the number of items in a Python list named values?",
         ["values.count", "size(values)", "len(values)", "values[0]"], "len(values)",
         "len(values) returns the number of items in the list."),
    _mcq("arrays-medium-1", "Arrays", "Medium",
         "What is the result of [4, 8, 12][1]?",
         ["4", "8", "12", "An error"], "8",
         "Index 1 refers to the second item."),
    _code("arrays-medium-code", "Arrays",
          "Write largest(numbers), returning the greatest value in a non-empty list.",
          "def largest(numbers):\n    # Find and return the largest value\n    pass",
          "Define largest and return the maximum using max(numbers) or a comparison loop.",
          "You can use max(), or keep the largest value seen as you loop."),
    _mcq("arrays-hard-1", "Arrays", "Hard",
         "Two sorted arrays can be merged in linear time by:",
         ["Comparing their current items with two pointers", "Sorting after every insertion", "Checking every pair", "Reversing both arrays"], "Comparing their current items with two pointers",
         "Two pointers advance through each sorted input once."),
    _mcq("arrays-hard-2", "Arrays", "Hard",
         "Why should code check a list's length before accessing list[0]?",
         ["The list may be empty", "Index zero is always slow", "Python lists cannot be read", "It converts the list"], "The list may be empty",
         "An empty list has no index zero, so access would raise IndexError."),
    _mcq("functions-easy-1", "Functions", "Easy",
         "What does a Python function use to send a value back to its caller?",
         ["yield only", "return", "print only", "input"], "return",
         "return provides the function result to the calling code."),
    _mcq("functions-easy-2", "Functions", "Easy",
         "What is a parameter?",
         ["A named input a function can receive", "A printed message", "A loop condition", "A module"], "A named input a function can receive",
         "Parameters let a function work with values supplied by its caller."),
    _mcq("functions-medium-1", "Functions", "Medium",
         "What is a useful purpose of a default parameter value?",
         ["Allowing a caller to omit that argument", "Making a function recursive", "Preventing all return values", "Creating a class"], "Allowing a caller to omit that argument",
         "A default is used when the caller does not provide that argument."),
    _code("functions-medium-code", "Functions",
          "Write clamp(value, lower, upper), returning value limited to the inclusive bounds.",
          "def clamp(value, lower, upper):\n    # Return a value within the bounds\n    pass",
          "Define clamp and return a value selected using comparisons against both bounds.",
          "Check the lower bound first, then the upper bound, otherwise return the original value."),
    _mcq("functions-hard-1", "Functions", "Hard",
         "What must a recursive function have to avoid continuing forever?",
         ["A base case", "A global variable", "Two return statements", "A print call"], "A base case",
         "The base case stops recursive calls when the problem is small enough."),
    _mcq("functions-hard-2", "Functions", "Hard",
         "What does a pure function guarantee for the same inputs?",
         ["The same output without changing external state", "A faster runtime every time", "A database connection", "A new global variable"], "The same output without changing external state",
         "Pure functions do not depend on or mutate external state."),
    _mcq("conditions-easy-1", "Conditions", "Easy",
         "Which operator checks whether two values are equal in Python?",
         ["=", "==", "!=", ":="], "==",
         "== compares values; a single = assigns a value."),
    _mcq("conditions-easy-2", "Conditions", "Easy",
         "Which keyword starts an alternative branch after if?",
         ["else", "elif only", "then", "case"], "else",
         "else runs when the preceding if condition is false."),
    _mcq("conditions-medium-1", "Conditions", "Medium",
         "When is A and B true?",
         ["When both A and B are true", "When either one is true", "Only when both are false", "Always"], "When both A and B are true",
         "and requires both operands to be truthy."),
    _code("conditions-medium-code", "Conditions",
          "Write is_leap_year(year), returning True for leap years and False otherwise.",
          "def is_leap_year(year):\n    # Return whether this is a leap year\n    pass",
          "Define is_leap_year and handle divisibility by 400, 100, and 4.",
          "A year divisible by 400 is a leap year; century years otherwise are not."),
    _mcq("conditions-hard-1", "Conditions", "Hard",
         "Which expression is equivalent to not (A and B)?",
         ["not A and not B", "not A or not B", "A or B", "A and not B"], "not A or not B",
         "De Morgan's law changes and to or while negating both operands."),
    _mcq("conditions-hard-2", "Conditions", "Hard",
         "In a chain of if/elif branches, how many matching branch bodies run?",
         ["At most one", "Every matching branch", "Exactly two", "None can run"], "At most one",
         "Python executes the first true branch in an if/elif chain."),
    _mcq("oop-easy-1", "OOP", "Easy",
         "What is an instance in object-oriented programming?",
         ["An object created from a class", "A function parameter", "A loop counter", "A database query"], "An object created from a class",
         "A class describes a type; an instance is a specific object of that type."),
    _mcq("oop-easy-2", "OOP", "Easy",
         "In a Python instance method, what does self refer to?",
         ["The current object", "The parent module", "The class file", "A global variable"], "The current object",
         "self is the conventional reference to the current instance."),
    _mcq("oop-medium-1", "OOP", "Medium",
         "What is encapsulation?",
         ["Keeping data and related behavior together behind an interface", "Repeating a loop", "Sorting a list", "A type of recursion"], "Keeping data and related behavior together behind an interface",
         "Encapsulation groups state with behavior and controls how it is accessed."),
    _code("oop-medium-code", "OOP",
          "Define a Rectangle class with width and height attributes and an area() method.",
          "class Rectangle:\n    def __init__(self, width, height):\n        self.width = width\n        self.height = height\n\n    def area(self):\n        # Return the rectangle's area\n        pass",
          "Define Rectangle, an area method, and return the product of width and height.",
          "The method should multiply the current object's width and height."),
    _mcq("oop-hard-1", "OOP", "Hard",
         "What does overriding a method in a subclass allow?",
         ["Specializing inherited behavior", "Deleting the parent class", "Changing a list index", "Skipping object creation"], "Specializing inherited behavior",
         "A subclass can provide its own implementation of an inherited method."),
    _mcq("oop-hard-2", "OOP", "Hard",
         "Which relationship best describes composition?",
         ["An object contains and uses another object", "A loop contains a condition", "A function returns itself", "A class is sorted"], "An object contains and uses another object",
         "Composition builds larger objects from collaborating objects."),
    _mcq("problem-solving-easy-1", "Problem Solving", "Easy",
         "What should you identify before choosing an algorithm?",
         ["The inputs, expected output, and constraints", "The color of the code editor", "The number of comments to write", "The fastest language in every case"],
         "The inputs, expected output, and constraints",
         "Clear inputs, outputs, and constraints help define a correct solution."),
    _mcq("problem-solving-easy-2", "Problem Solving", "Easy",
         "What is a useful first step when a task feels too large?",
         ["Break it into smaller steps", "Write unrelated code", "Ignore edge cases", "Repeat the task description"],
         "Break it into smaller steps",
         "Smaller steps make a problem easier to reason about and test."),
    _mcq("problem-solving-medium-1", "Problem Solving", "Medium",
         "A list is scanned once from beginning to end. What is the typical time complexity?",
         ["O(1)", "O(log n)", "O(n)", "O(n²)"], "O(n)",
         "A single pass visits each of the n items once."),
    _mcq("problem-solving-medium-2", "Problem Solving", "Medium",
         "Which structure is useful for repeated average-time membership checks?",
         ["A set", "A plain string", "A fixed message", "A nested list of every possible pair"],
         "A set",
         "A set supports efficient membership checks for many common workloads."),
    _mcq("problem-solving-hard-1", "Problem Solving", "Hard",
         "A solution checks every pair in a list of n items. What is its typical time complexity?",
         ["O(1)", "O(log n)", "O(n)", "O(n²)"], "O(n²)",
         "There are roughly n times n pairs to inspect."),
    _mcq("problem-solving-hard-2", "Problem Solving", "Hard",
         "What is the best first check when optimizing a correct solution?",
         ["Measure its bottleneck and compare algorithmic complexity", "Rename every variable", "Add more nested loops", "Remove input validation"],
         "Measure its bottleneck and compare algorithmic complexity",
         "Optimization should target measured costs and a suitable algorithm."),
]


DAILY_TASKS = {
    "Loops": ("Trace a loop by hand and write down its value after each iteration.",),
    "Arrays": ("Solve one list traversal challenge and check the empty-list case.",),
    "Functions": ("Write a small function with clear inputs, a return value, and one edge case.",),
    "Conditions": ("Write and test a branching rule with true, false, and boundary inputs.",),
    "OOP": ("Model one real-world object with a class, two attributes, and one behavior.",),
    "Problem Solving": ("Write down the inputs, outputs, constraints, and one edge case before coding.",),
}


def question_for(topic, difficulty, used_ids):
    available = [
        item for item in QUESTION_BANK
        if item["topic"] == topic and item["id"] not in used_ids
    ]
    if not available:
        raise LookupError("No unused assessment questions remain for this topic.")
    candidates = [item for item in available if item["difficulty"] == difficulty]
    if not candidates:
        available_difficulties = {item["difficulty"] for item in available}
        difficulty = min(
            available_difficulties,
            key=lambda level: abs(DIFFICULTIES.index(level) - DIFFICULTIES.index(difficulty)),
        )
        candidates = [item for item in available if item["difficulty"] == difficulty]
    if difficulty == "Medium":
        candidates.sort(key=lambda item: item["kind"] != "code")
    return candidates[0]


def next_topic(topic_stats, used_ids):
    available_topics = [
        topic for topic in TOPICS
        if any(
            item["topic"] == topic and item["id"] not in used_ids
            for item in QUESTION_BANK
        )
    ]
    if not available_topics:
        raise LookupError("No unused assessment questions remain.")

    unassessed = [
        topic for topic in available_topics
        if topic_stats.get(topic, {}).get("total", 0) == 0
    ]
    if unassessed:
        return unassessed[0]

    return min(
        available_topics,
        key=lambda topic: (
            topic_stats.get(topic, {}).get("correct", 0)
            / max(topic_stats.get(topic, {}).get("total", 0), 1),
            topic_stats.get(topic, {}).get("total", 0),
            TOPICS.index(topic),
        ),
    )


def evaluate_code(question, source):
    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        return False, "There is a Python syntax issue: {} (line {}).".format(
            error.msg, error.lineno or 1
        )

    functions = {
        node.name: node for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    nodes = list(ast.walk(tree))
    question_id = question["id"]

    if question_id == "loops-medium-code":
        function = functions.get("count_evens")
        passed = (
            function is not None
            and any(isinstance(node, (ast.For, ast.While)) for node in ast.walk(function))
            and any(isinstance(node, ast.If) for node in ast.walk(function))
            and any(isinstance(node, ast.Return) for node in ast.walk(function))
            and any(isinstance(node, ast.Mod) for node in ast.walk(function))
        )
    elif question_id == "arrays-medium-code":
        function = functions.get("largest")
        uses_max = any(
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "max"
            for node in ast.walk(function)
        ) if function else False
        uses_scan = function is not None and any(
            isinstance(node, (ast.For, ast.While)) for node in ast.walk(function)
        ) and any(isinstance(node, ast.Compare) for node in ast.walk(function))
        passed = (
            function is not None
            and any(isinstance(node, ast.Return) for node in ast.walk(function))
            and (uses_max or uses_scan)
        )
    elif question_id == "functions-medium-code":
        function = functions.get("clamp")
        passed = (
            function is not None
            and any(isinstance(node, ast.Return) for node in ast.walk(function))
            and any(isinstance(node, ast.Compare) for node in ast.walk(function))
        )
    elif question_id == "conditions-medium-code":
        function = functions.get("is_leap_year")
        passed = (
            function is not None
            and any(isinstance(node, ast.Return) for node in ast.walk(function))
            and any(isinstance(node, ast.Compare) for node in ast.walk(function))
            and any(isinstance(node, ast.BoolOp) for node in ast.walk(function))
            and any(isinstance(node, ast.Mod) for node in ast.walk(function))
        )
    elif question_id == "oop-medium-code":
        rectangle = next(
            (node for node in nodes if isinstance(node, ast.ClassDef) and node.name == "Rectangle"),
            None,
        )
        area = next(
            (
                node for node in rectangle.body
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                and node.name == "area"
            ),
            None,
        ) if rectangle else None
        passed = (
            area is not None
            and any(isinstance(node, ast.Return) for node in ast.walk(area))
            and any(isinstance(node, ast.Mult) for node in ast.walk(area))
        )
    else:
        return False, "This coding question does not have a grading rule."

    if passed:
        return True, "Your code passed the question's structural learning checks. It was not executed."
    return False, question["guidance"]


def topic_scores(topic_stats):
    scores = {}
    for topic in TOPICS:
        total = topic_stats.get(topic, {}).get("total", 0)
        correct = topic_stats.get(topic, {}).get("correct", 0)
        scores[topic] = round(correct / total * 100) if total else None
    return scores


def skill_level(percentage):
    if percentage >= 80:
        return "Advanced"
    if percentage >= 55:
        return "Intermediate"
    return "Beginner"


def recommendations(topic_scores_by_topic):
    analyzed = [
        (topic, score) for topic, score in topic_scores_by_topic.items()
        if score is not None
    ]
    weak_topics = [
        topic for topic, score in sorted(analyzed, key=lambda item: item[1])
        if score < 70
    ]
    strong_topics = [
        topic for topic, score in sorted(analyzed, key=lambda item: item[1], reverse=True)
        if score >= 70
    ]
    return weak_topics, strong_topics
