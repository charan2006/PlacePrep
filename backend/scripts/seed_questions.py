"""Seed the PlacePrep question bank.

Usage:
    cd backend && python scripts/seed_questions.py            # upsert missing questions
    cd backend && python scripts/seed_questions.py --sql      # also write SQL migration

The script is idempotent: questions are matched by title and only inserted when
missing. It uses the Supabase service-role client from the backend settings.
"""
import argparse
import json
import os
import sys
from typing import Any, Dict, List

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.supabase import get_supabase_admin  # noqa: E402

PYTHON_STARTER = '''import json
import sys


def solve(data):
    # Write your solution here. `data` is the parsed input.
    return data


if __name__ == "__main__":
    data = json.loads(sys.stdin.read())
    print(json.dumps(solve(data)))
'''

PYTHON_RUNNER = '''import json
import sys


if __name__ == "__main__":
    data = json.loads(sys.stdin.read())
    print(json.dumps(solve(data)))'''

JS_STARTER = '''function solve(data) {
  // Write your solution here. `data` is the parsed input.
  return data;
}

const fs = require('fs');
const data = JSON.parse(fs.readFileSync(0, 'utf8'));
console.log(JSON.stringify(solve(data)));
'''

JAVA_STARTER = '''import java.io.*;
import java.util.*;

public class Solution {
    public static void main(String[] args) throws IOException {
        BufferedReader br = new BufferedReader(new InputStreamReader(System.in));
        StringBuilder input = new StringBuilder();
        String line;
        while ((line = br.readLine()) != null) {
            input.append(line).append("\\n");
        }
        // TODO: parse the JSON input and print the JSON result.
        System.out.println(input.toString().trim());
    }
}
'''

CPP_STARTER = '''#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    string input, line;
    while (getline(cin, line)) {
        input += line + "\\n";
    }
    // TODO: parse the JSON input and print the JSON result.
    cout << input;
    return 0;
}
'''

STARTER_CODE = {
    "python": PYTHON_STARTER,
    "javascript": JS_STARTER,
    "java": JAVA_STARTER,
    "cpp": CPP_STARTER,
}

SHARED_CONSTRAINTS = "Input is read from stdin as JSON. Print the answer as JSON."


def question(
    title: str,
    topic: str,
    difficulty: str,
    description: str,
    examples: List[Dict[str, Any]],
    solution: str,
    explanation: str,
    tags: List[str],
    constraints: str = SHARED_CONSTRAINTS,
    time_limit_minutes: int = 30,
) -> Dict[str, Any]:
    return {
        "title": title,
        "topic": topic,
        "difficulty": difficulty,
        "type": "coding",
        "description": description,
        "constraints": constraints,
        "examples": examples,
        "starter_code": STARTER_CODE,
        "solution": f"{solution.rstrip()}\n\n\n{PYTHON_RUNNER}\n",
        "explanation": explanation,
        "time_limit_minutes": time_limit_minutes,
        "tags": tags,
        "source": "seeded",
        "verified": True,
    }


QUESTIONS: List[Dict[str, Any]] = [
    question(
        "Two Sum",
        "arrays",
        "easy",
        "Given an array of integers and a target, return the indices of the two "
        "numbers that add up to the target.",
        [
            {"input": {"nums": [2, 7, 11, 15], "target": 9}, "output": [0, 1],
             "explanation": "nums[0] + nums[1] = 9."},
            {"input": {"nums": [3, 2, 4], "target": 6}, "output": [1, 2]},
        ],
        """def solve(data):
    seen = {}
    for i, num in enumerate(data["nums"]):
        complement = data["target"] - num
        if complement in seen:
            return [seen[complement], i]
        seen[num] = i
    return []""",
        "Store each value's index in a hash map and look for the complement.",
        ["hash-map", "array"],
    ),
    question(
        "Reverse String",
        "strings",
        "easy",
        "Return the reverse of the given string.",
        [
            {"input": "hello", "output": "olleh"},
            {"input": "PlacePrep", "output": "perPecalP"},
        ],
        """def solve(data):
    return data[::-1]""",
        "Python slicing reverses a string in O(n) time.",
        ["string"],
    ),
    question(
        "Valid Parentheses",
        "strings",
        "medium",
        "Given a string containing just the characters ()[]{}, determine if the "
        "brackets are valid.",
        [
            {"input": "()[]{}", "output": True},
            {"input": "(]", "output": False},
            {"input": "([{}])", "output": True},
        ],
        """def solve(data):
    pairs = {')': '(', ']': '[', '}': '{'}
    stack = []
    for char in data:
        if char in pairs:
            if not stack or stack.pop() != pairs[char]:
                return False
        else:
            stack.append(char)
    return not stack""",
        "Use a stack; push opening brackets and pop on closing brackets.",
        ["stack", "string"],
    ),
    question(
        "Contains Duplicate",
        "hash-tables",
        "easy",
        "Return true if any value appears at least twice in the array.",
        [
            {"input": [1, 2, 3, 1], "output": True},
            {"input": [1, 2, 3, 4], "output": False},
        ],
        """def solve(data):
    return len(data) != len(set(data))""",
        "A set stores unique values; compare its size with the list.",
        ["hash-set", "array"],
    ),
    question(
        "First Unique Character",
        "hash-tables",
        "medium",
        "Given a string, return the first non-repeating character. Return an empty "
        "string if every character repeats.",
        [
            {"input": "leetcode", "output": "l"},
            {"input": "loveleetcode", "output": "v"},
            {"input": "aabb", "output": ""},
        ],
        """from collections import Counter


def solve(data):
    counts = Counter(data)
    for char in data:
        if counts[char] == 1:
            return char
    return \"\"""",
        "Count frequencies, then scan left to right for the first count of 1.",
        ["hash-map", "string"],
    ),
    question(
        "Maximum Subarray",
        "dynamic-programming",
        "medium",
        "Find the contiguous subarray with the largest sum and return that sum.",
        [
            {"input": [-2, 1, -3, 4, -1, 2, 1, -5, 4], "output": 6},
            {"input": [1], "output": 1},
            {"input": [-2, -1], "output": -1},
        ],
        """def solve(data):
    best = current = data[0]
    for num in data[1:]:
        current = max(num, current + num)
        best = max(best, current)
    return best""",
        "Kadane's algorithm: extend the current subarray or start fresh.",
        ["kadane", "array"],
    ),
    question(
        "Climbing Stairs",
        "dynamic-programming",
        "easy",
        "You can climb 1 or 2 steps at a time. How many distinct ways can you "
        "reach the top of n stairs?",
        [
            {"input": 2, "output": 2},
            {"input": 5, "output": 8},
            {"input": 10, "output": 89},
        ],
        """def solve(data):
    a, b = 1, 1
    for _ in range(data):
        a, b = b, a + b
    return a""",
        "The number of ways follows the Fibonacci sequence.",
        ["fibonacci", "dp"],
    ),
    question(
        "Merge Intervals",
        "sorting",
        "medium",
        "Merge all overlapping intervals and return the non-overlapping result.",
        [
            {"input": [[1, 3], [2, 6], [8, 10], [15, 18]],
             "output": [[1, 6], [8, 10], [15, 18]]},
            {"input": [[1, 4], [4, 5]], "output": [[1, 5]]},
        ],
        """def solve(data):
    data.sort(key=lambda interval: interval[0])
    merged = []
    for start, end in data:
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged""",
        "Sort by start time, then merge when the next interval overlaps.",
        ["sorting", "intervals"],
    ),
    question(
        "Valid Palindrome",
        "strings",
        "easy",
        "Determine whether a string is a palindrome considering only "
        "alphanumeric characters and ignoring case.",
        [
            {"input": "A man, a plan, a canal: Panama", "output": True},
            {"input": "race a car", "output": False},
        ],
        """def solve(data):
    cleaned = [c.lower() for c in data if c.isalnum()]
    return cleaned == cleaned[::-1]""",
        "Filter alphanumeric characters, lowercase them, and compare with reverse.",
        ["two-pointers", "string"],
    ),
    question(
        "Move Zeroes",
        "arrays",
        "easy",
        "Move all zeroes to the end of the array while keeping the relative order "
        "of non-zero elements.",
        [
            {"input": [0, 1, 0, 3, 12], "output": [1, 3, 12, 0, 0]},
            {"input": [0], "output": [0]},
        ],
        """def solve(data):
    result = [value for value in data if value != 0]
    return result + [0] * (len(data) - len(result))""",
        "Keep non-zero values in order and append the required number of zeroes.",
        ["two-pointers", "array"],
    ),
    question(
        "Best Time to Buy and Sell Stock",
        "arrays",
        "easy",
        "Given daily prices, return the maximum profit from one buy and a later sell. "
        "Return 0 when no profit is possible.",
        [
            {"input": [7, 1, 5, 3, 6, 4], "output": 5},
            {"input": [7, 6, 4, 3, 1], "output": 0},
        ],
        """def solve(data):
    min_price = float('inf')
    best = 0
    for price in data:
        min_price = min(min_price, price)
        best = max(best, price - min_price)
    return best""",
        "Track the minimum price seen so far and the best profit.",
        ["greedy", "array"],
    ),
    question(
        "Longest Substring Without Repeating Characters",
        "strings",
        "medium",
        "Return the length of the longest substring without repeating characters.",
        [
            {"input": "abcabcbb", "output": 3},
            {"input": "bbbbb", "output": 1},
            {"input": "pwwkew", "output": 3},
        ],
        """def solve(data):
    seen = {}
    start = best = 0
    for index, char in enumerate(data):
        if char in seen and seen[char] >= start:
            start = seen[char] + 1
        seen[char] = index
        best = max(best, index - start + 1)
    return best""",
        "Sliding window with a map from character to last index.",
        ["sliding-window", "string"],
    ),
    question(
        "Number of Islands",
        "graphs",
        "medium",
        "Given a grid of '1' (land) and '0' (water), return the number of islands. "
        "Islands are connected horizontally or vertically.",
        [
            {"input": [["1", "1", "0"], ["0", "1", "0"], ["0", "0", "1"]], "output": 2},
            {"input": [["1", "1"], ["1", "1"]], "output": 1},
        ],
        """def solve(data):
    if not data:
        return 0
    rows, cols = len(data), len(data[0])
    count = 0

    def flood(r, c):
        if r < 0 or r >= rows or c < 0 or c >= cols or data[r][c] != "1":
            return
        data[r][c] = "0"
        flood(r + 1, c)
        flood(r - 1, c)
        flood(r, c + 1)
        flood(r, c - 1)

    for r in range(rows):
        for c in range(cols):
            if data[r][c] == "1":
                count += 1
                flood(r, c)
    return count""",
        "DFS/BFS from each unvisited land cell, marking visited cells.",
        ["dfs", "grid", "graph"],
    ),
    question(
        "Invert Binary Tree",
        "trees",
        "easy",
        "Given a binary tree in level order, return its mirror image in level order.",
        [
            {"input": [4, 2, 7, 1, 3, 6, 9], "output": [4, 7, 2, 9, 6, 3, 1]},
            {"input": [2, 1, 3], "output": [2, 3, 1]},
        ],
        """from collections import deque


def solve(data):
    if not data:
        return []

    class Node:
        def __init__(self, value):
            self.value = value
            self.left = None
            self.right = None

    nodes = [None if v is None else Node(v) for v in data]
    for i, node in enumerate(nodes):
        if node is None:
            continue
        left, right = 2 * i + 1, 2 * i + 2
        if left < len(nodes):
            node.left = nodes[left]
        if right < len(nodes):
            node.right = nodes[right]

    def invert(node):
        if node:
            node.left, node.right = node.right, node.left
            invert(node.left)
            invert(node.right)

    invert(nodes[0])

    result, queue = [], deque([nodes[0]])
    while queue:
        node = queue.popleft()
        if node is None:
            continue
        result.append(node.value)
        queue.append(node.left)
        queue.append(node.right)
    return result""",
        "Swap left and right children recursively, then BFS for the output order.",
        ["tree", "recursion"],
    ),
    question(
        "Maximum Depth of Binary Tree",
        "trees",
        "easy",
        "Given a binary tree in level order, return its maximum depth.",
        [
            {"input": [3, 9, 20, None, None, 15, 7], "output": 3},
            {"input": [1, None, 2], "output": 2},
        ],
        """def solve(data):
    if not data or data[0] is None:
        return 0

    def depth(index):
        if index >= len(data) or data[index] is None:
            return 0
        return 1 + max(depth(2 * index + 1), depth(2 * index + 2))

    return depth(0)""",
        "Depth is 1 + the larger depth of the two children.",
        ["tree", "dfs"],
    ),
    question(
        "Linked List Cycle",
        "linked-lists",
        "medium",
        "Given a linked list represented as an array and the index where the tail "
        "connects back (or -1), return whether the list has a cycle.",
        [
            {"input": {"values": [3, 2, 0, -4], "pos": 1}, "output": True},
            {"input": {"values": [1, 2], "pos": -1}, "output": False},
        ],
        """def solve(data):
    values, pos = data["values"], data["pos"]
    visited = set()
    index = 0
    while index != -1 and index < len(values):
        if index in visited:
            return True
        visited.add(index)
        index = pos if index == len(values) - 1 else index + 1
        if pos == -1 and index == len(values) - 1:
            return False
    return False""",
        "Simulate the pointers or use Floyd's fast/slow pointer approach.",
        ["linked-list", "two-pointers"],
    ),
    question(
        "Kth Largest Element",
        "sorting",
        "medium",
        "Return the k-th largest element in an unsorted array.",
        [
            {"input": {"nums": [3, 2, 1, 5, 6, 4], "k": 2}, "output": 5},
            {"input": {"nums": [3, 2, 3, 1, 2, 4, 5, 5, 6], "k": 4}, "output": 4},
        ],
        """def solve(data):
    return sorted(data["nums"], reverse=True)[data["k"] - 1]""",
        "Sort descending and pick index k-1 (a heap is faster at scale).",
        ["sorting", "heap"],
    ),
    question(
        "Binary Search",
        "sorting",
        "easy",
        "Given a sorted array and a target, return the target index or -1.",
        [
            {"input": {"nums": [-1, 0, 3, 5, 9, 12], "target": 9}, "output": 4},
            {"input": {"nums": [-1, 0, 3, 5, 9, 12], "target": 2}, "output": -1},
        ],
        """def solve(data):
    nums, target = data["nums"], data["target"]
    low, high = 0, len(nums) - 1
    while low <= high:
        mid = (low + high) // 2
        if nums[mid] == target:
            return mid
        if nums[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1""",
        "Classic binary search on a sorted array.",
        ["binary-search", "array"],
    ),
    question(
        "Reverse Linked List",
        "linked-lists",
        "easy",
        "Given the values of a singly linked list, return the list reversed.",
        [
            {"input": [1, 2, 3, 4, 5], "output": [5, 4, 3, 2, 1]},
            {"input": [], "output": []},
        ],
        """def solve(data):
    return data[::-1]""",
        "Iteratively reverse the next pointers (or slice in this simplified model).",
        ["linked-list"],
    ),
    question(
        "Course Schedule",
        "graphs",
        "medium",
        "Given the number of courses and prerequisite pairs, determine if all "
        "courses can be finished (the graph must be acyclic).",
        [
            {"input": {"numCourses": 2, "prerequisites": [[1, 0]]}, "output": True},
            {"input": {"numCourses": 2, "prerequisites": [[1, 0], [0, 1]]}, "output": False},
        ],
        """def solve(data):
    num_courses = data["numCourses"]
    graph = {i: [] for i in range(num_courses)}
    for course, prereq in data["prerequisites"]:
        graph[course].append(prereq)

    state = [0] * num_courses  # 0=unvisited, 1=visiting, 2=done

    def dfs(node):
        if state[node] == 1:
            return False
        if state[node] == 2:
            return True
        state[node] = 1
        for neighbor in graph[node]:
            if not dfs(neighbor):
                return False
        state[node] = 2
        return True

    return all(dfs(course) for course in range(num_courses))""",
        "Detect a cycle in a directed graph using DFS coloring.",
        ["graph", "topological-sort"],
    ),
    question(
        "Search Insert Position",
        "arrays",
        "easy",
        "Return the index where the target is found, or where it would be inserted "
        "in the sorted array.",
        [
            {"input": {"nums": [1, 3, 5, 6], "target": 5}, "output": 2},
            {"input": {"nums": [1, 3, 5, 6], "target": 2}, "output": 1},
            {"input": {"nums": [1, 3, 5, 6], "target": 7}, "output": 4},
        ],
        """def solve(data):
    nums, target = data["nums"], data["target"]
    low, high = 0, len(nums)
    while low < high:
        mid = (low + high) // 2
        if nums[mid] < target:
            low = mid + 1
        else:
            high = mid
    return low""",
        "Binary search for the leftmost position where nums[i] >= target.",
        ["binary-search", "array"],
    ),
]


def seed() -> int:
    admin = get_supabase_admin()
    existing = admin.table("questions").select("title").execute()
    existing_titles = {row["title"] for row in existing.data}

    inserted = 0
    updated = 0
    for item in QUESTIONS:
        payload = {
            **item,
            "company_id": None,
            "role_id": None,
        }
        if item["title"] in existing_titles:
            admin.table("questions").update(payload).eq("title", item["title"]).execute()
            updated += 1
            continue
        admin.table("questions").insert(payload).execute()
        inserted += 1

    print(
        f"Seeded {inserted} new questions, updated {updated} existing "
        f"(total definitions: {len(QUESTIONS)})."
    )
    return inserted


def _sql_literal(value: Any) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, (dict, list)):
        return "'" + json.dumps(value).replace("'", "''") + "'::jsonb"
    return "'" + str(value).replace("'", "''") + "'"


def write_sql(path: str) -> None:
    lines = [
        "-- Seed data: question bank",
        "-- Generated by backend/scripts/seed_questions.py",
        "",
    ]
    for item in QUESTIONS:
        values = []
        for column in [
            "title",
            "topic",
            "difficulty",
            "type",
            "description",
            "constraints",
            "examples",
            "starter_code",
            "solution",
            "explanation",
            "time_limit_minutes",
            "tags",
            "source",
            "verified",
        ]:
            value = item[column]
            if column == "tags":
                values.append("ARRAY[" + ", ".join(_sql_literal(tag) for tag in value) + "]")
            else:
                values.append(_sql_literal(value))
        columns = (
            "title, topic, difficulty, type, description, constraints, examples, "
            "starter_code, solution, explanation, time_limit_minutes, tags, source, verified"
        )
        lines.append(
            f"INSERT INTO questions ({columns})\n"
            f"SELECT {', '.join(values)}\n"
            f"WHERE NOT EXISTS (SELECT 1 FROM questions WHERE title = {_sql_literal(item['title'])});\n"
        )

    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))
    print(f"Wrote SQL seed to {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sql", action="store_true", help="also write SQL migration file")
    args = parser.parse_args()

    seed()

    if args.sql:
        write_sql(
            os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                "supabase",
                "migrations",
                "002_seed_questions.sql",
            )
        )
