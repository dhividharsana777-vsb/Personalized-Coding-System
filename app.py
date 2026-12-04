from flask import Flask, render_template, request, redirect, url_for, session

app = Flask(__name__)
app.secret_key = "coding_recommendation_secret"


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
        language_count=len(LANGUAGE_GUIDES)
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        session["username"] = request.form["username"]
        session["email"] = request.form["email"]

        return redirect(url_for("dashboard"))

    return render_template("register.html")


@app.route("/dashboard")
def dashboard():
    if "username" not in session:
        return redirect(url_for("register"))

    return render_template(
        "dashboard.html",
        username=session["username"],
        assessment=session.get("assessment"),
        challenge_count=len(coding_questions)
    )


@app.route("/recommendations", methods=["GET", "POST"])
def recommendations():
    valid_skills = {"Beginner": "Easy", "Intermediate": "Medium", "Advanced": "Hard"}
    skill = request.values.get("skill", "Beginner")
    if skill not in valid_skills:
        skill = "Beginner"

    category = request.values.get("category", "All")
    valid_categories = {"All", "Exam", "Real World"}
    if category not in valid_categories:
        category = "All"

    recommended = [
        question for question in coding_questions
        if question["difficulty"] == valid_skills[skill]
        and (category == "All" or question["category"] == category)
    ]

    return render_template(
        "recommendations.html",
        questions=recommended,
        selected_skill=skill,
        selected_category=category
    )


@app.route("/challenge/<int:question_id>")
def challenge(question_id):
    if question_id < 0 or question_id >= len(coding_questions):
        return redirect(url_for("recommendations"))

    return render_template(
        "challenge.html",
        question=coding_questions[question_id],
        language_guides=LANGUAGE_GUIDES
    )


@app.route("/assessment", methods=["GET", "POST"])
def assessment():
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

    return render_template(
        "assessment.html",
        questions=ASSESSMENT_QUESTIONS,
        result=result
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)