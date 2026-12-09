from __future__ import annotations

"""
Curated debugging challenge repository for GOD'S ASSYLUM Bug Hunter (Phase 1).
Each challenge has verified broken code AND a verified reference solution across
Python 3, JavaScript, Java, and C++ 17, plus public/hidden test cases and hints.
"""

BH_CATEGORIES: list[str] = [
    "Syntax Errors",
    "Logical Errors",
    "Runtime Errors",
    "Algorithm Errors",
    "Edge-Case Errors",
    "Memory and Resource Errors",
]

BH_LANGUAGES: list[dict[str, str]] = [
    {"id": "python", "label": "Python 3"},
    {"id": "javascript", "label": "JavaScript"},
    {"id": "java", "label": "Java"},
    {"id": "cpp", "label": "C++ 17"},
]

BUG_HUNTER_CATALOGUE: list[dict] = [
    {
        "slug": "bh-syntax-even-sum",
        "title": "Broken Even Sum Filter",
        "difficulty": "Easy",
        "category": "Syntax Errors",
        "description": "This helper should return the sum of all even integers in `nums`, but it fails to parse/compile due to a syntax bug.",
        "expected_behavior": "Given an integer array `nums`, return the sum of every integer where `x % 2 == 0`.",
        "function_name": "sumEvens",
        "param_types": ["int[]"],
        "return_type": "int",
        "broken_code": {
            "python": "def sumEvens(nums):\n    total = 0\n    for x in nums\n        if x % 2 == 0:\n            total += x\n    return total\n",
            "javascript": "function sumEvens(nums) {\n  let total = 0;\n  for (const x of nums) {\n    if (x % 2 === 0 {\n      total += x;\n    }\n  }\n  return total;\n}\n",
            "java": "class Solution {\n    public int sumEvens(int[] nums) {\n        int total = 0;\n        for (int x : nums) {\n            if (x % 2 == 0) {\n                total += x\n            }\n        }\n        return total;\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\nclass Solution {\npublic:\n    int sumEvens(vector<int>& nums) {\n        int total = 0;\n        for (int x : nums) {\n            if (x % 2 == 0) {\n                total += x\n            }\n        }\n        return total;\n    }\n};\n",
        },
        "reference_solution": {
            "python": "def sumEvens(nums):\n    total = 0\n    for x in nums:\n        if x % 2 == 0:\n            total += x\n    return total\n",
            "javascript": "function sumEvens(nums) {\n  let total = 0;\n  for (const x of nums) {\n    if (x % 2 === 0) {\n      total += x;\n    }\n  }\n  return total;\n}\n",
            "java": "class Solution {\n    public int sumEvens(int[] nums) {\n        int total = 0;\n        for (int x : nums) {\n            if (x % 2 == 0) {\n                total += x;\n            }\n        }\n        return total;\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\nclass Solution {\npublic:\n    int sumEvens(vector<int>& nums) {\n        int total = 0;\n        for (int x : nums) {\n            if (x % 2 == 0) {\n                total += x;\n            }\n        }\n        return total;\n    }\n};\n",
        },
        "bug_explanation": "A missing syntax delimiter (colon in Python, closing parenthesis in JS, or semicolon in Java/C++) prevents the program from parsing.",
        "fix_explanation": "Restore the missing delimiter on the loop/condition/assignment line.",
        "hints": [
            "Check the loop or conditional header and statement terminator for a missing punctuation character.",
            "Look closely at line 3 in Python/JS or line 6 in Java/C++.",
        ],
        "test_cases": [
            {"input": [[1, 2, 3, 4]], "expected": 6, "hidden": False},
            {"input": [[1, 3, 5]], "expected": 0, "hidden": False},
            {"input": [[-2, 0, 7, 8]], "expected": 6, "hidden": True},
            {"input": [[]], "expected": 0, "hidden": True},
        ],
    },
    {
        "slug": "bh-logical-max-val",
        "title": "Faulty Maximum Finder",
        "difficulty": "Easy",
        "category": "Logical Errors",
        "description": "This function is supposed to return the largest element in a non-empty integer array `nums`, including arrays with all negative numbers.",
        "expected_behavior": "Return the maximum integer in `nums`.",
        "function_name": "findMax",
        "param_types": ["int[]"],
        "return_type": "int",
        "broken_code": {
            "python": "def findMax(nums):\n    best = 0\n    for x in nums:\n        if x > best:\n            best = x\n    return best\n",
            "javascript": "function findMax(nums) {\n  let best = 0;\n  for (const x of nums) {\n    if (x > best) best = x;\n  }\n  return best;\n}\n",
            "java": "class Solution {\n    public int findMax(int[] nums) {\n        int best = 0;\n        for (int x : nums) {\n            if (x > best) best = x;\n        }\n        return best;\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\nclass Solution {\npublic:\n    int findMax(vector<int>& nums) {\n        int best = 0;\n        for (int x : nums) {\n            if (x > best) best = x;\n        }\n        return best;\n    }\n};\n",
        },
        "reference_solution": {
            "python": "def findMax(nums):\n    best = nums[0]\n    for x in nums:\n        if x > best:\n            best = x\n    return best\n",
            "javascript": "function findMax(nums) {\n  let best = nums[0];\n  for (const x of nums) {\n    if (x > best) best = x;\n  }\n  return best;\n}\n",
            "java": "class Solution {\n    public int findMax(int[] nums) {\n        int best = nums[0];\n        for (int x : nums) {\n            if (x > best) best = x;\n        }\n        return best;\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\nclass Solution {\npublic:\n    int findMax(vector<int>& nums) {\n        int best = nums[0];\n        for (int x : nums) {\n            if (x > best) best = x;\n        }\n        return best;\n    }\n};\n",
        },
        "bug_explanation": "`best` is initialized to `0` instead of `nums[0]`, so arrays containing only negative numbers wrongly return `0`.",
        "fix_explanation": "Initialize `best` to `nums[0]`.",
        "hints": [
            "What happens if every number in `nums` is negative?",
            "Initialize `best` using the first element of the array instead of `0`.",
        ],
        "test_cases": [
            {"input": [[3, 9, 2, 5]], "expected": 9, "hidden": False},
            {"input": [[-10, -3, -50]], "expected": -3, "hidden": True},
            {"input": [[-1]], "expected": -1, "hidden": True},
        ],
    },
    {
        "slug": "bh-runtime-zero-div",
        "title": "Average Without Guard",
        "difficulty": "Easy",
        "category": "Runtime Errors",
        "description": "Compute the integer floor average of `nums`, returning `0` when the array is empty. Currently it crashes on empty input.",
        "expected_behavior": "Return `sum(nums) // len(nums)` (integer division toward zero or floor for non-empty), or `0` if `nums` is empty.",
        "function_name": "safeAvg",
        "param_types": ["int[]"],
        "return_type": "int",
        "broken_code": {
            "python": "def safeAvg(nums):\n    total = sum(nums)\n    return total // len(nums)\n",
            "javascript": "function safeAvg(nums) {\n  if (nums.length === 0) {\n    return nums[0].valueOf();\n  }\n  const total = nums.reduce((a, b) => a + b, 0);\n  return Math.trunc(total / nums.length);\n}\n",
            "java": "class Solution {\n    public int safeAvg(int[] nums) {\n        int total = 0;\n        for (int x : nums) total += x;\n        return total / nums.length;\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\nclass Solution {\npublic:\n    int safeAvg(vector<int>& nums) {\n        int total = 0;\n        for (int x : nums) total += x;\n        return total / (int)nums.size();\n    }\n};\n",
        },
        "reference_solution": {
            "python": "def safeAvg(nums):\n    if not nums:\n        return 0\n    return sum(nums) // len(nums)\n",
            "javascript": "function safeAvg(nums) {\n  if (nums.length === 0) return 0;\n  const total = nums.reduce((a, b) => a + b, 0);\n  return Math.trunc(total / nums.length);\n}\n",
            "java": "class Solution {\n    public int safeAvg(int[] nums) {\n        if (nums.length == 0) return 0;\n        int total = 0;\n        for (int x : nums) total += x;\n        return total / nums.length;\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\nclass Solution {\npublic:\n    int safeAvg(vector<int>& nums) {\n        if (nums.empty()) return 0;\n        int total = 0;\n        for (int x : nums) total += x;\n        return total / (int)nums.size();\n    }\n};\n",
        },
        "bug_explanation": "Dividing by `len(nums)` (or dereferencing `nums[0]`) when `nums` is empty causes a ZeroDivisionError / ArithmeticException / TypeError.",
        "fix_explanation": "Add an early return `0` when the array length is `0`.",
        "hints": [
            "What happens when `nums` has 0 elements?",
            "Guard against empty input at the start of the function and return `0`.",
        ],
        "test_cases": [
            {"input": [[4, 8, 12]], "expected": 8, "hidden": False},
            {"input": [[]], "expected": 0, "hidden": True},
            {"input": [[10, 11]], "expected": 10, "hidden": True},
        ],
    },
    {
        "slug": "bh-edge-palindrome",
        "title": "Case-Sensitive Palindrome",
        "difficulty": "Medium",
        "category": "Edge-Case Errors",
        "description": "Determine whether `s` is a palindrome ignoring letter case (e.g. `'RaceCar'` should be `true`). Currently mixed-case inputs fail.",
        "expected_behavior": "Return `true` if `s` reads the same forward and backward when compared case-insensitively.",
        "function_name": "isPalIgnoreCase",
        "param_types": ["string"],
        "return_type": "bool",
        "broken_code": {
            "python": "def isPalIgnoreCase(s):\n    return s == s[::-1]\n",
            "javascript": "function isPalIgnoreCase(s) {\n  return s === s.split('').reverse().join('');\n}\n",
            "java": "class Solution {\n    public boolean isPalIgnoreCase(String s) {\n        String rev = new StringBuilder(s).reverse().toString();\n        return s.equals(rev);\n    }\n}\n",
            "cpp": "#include <string>\n#include <algorithm>\nusing namespace std;\nclass Solution {\npublic:\n    bool isPalIgnoreCase(string s) {\n        string rev = s;\n        reverse(rev.begin(), rev.end());\n        return s == rev;\n    }\n};\n",
        },
        "reference_solution": {
            "python": "def isPalIgnoreCase(s):\n    t = s.lower()\n    return t == t[::-1]\n",
            "javascript": "function isPalIgnoreCase(s) {\n  const t = s.toLowerCase();\n  return t === t.split('').reverse().join('');\n}\n",
            "java": "class Solution {\n    public boolean isPalIgnoreCase(String s) {\n        String t = s.toLowerCase();\n        String rev = new StringBuilder(t).reverse().toString();\n        return t.equals(rev);\n    }\n}\n",
            "cpp": "#include <string>\n#include <algorithm>\n#include <cctype>\nusing namespace std;\nclass Solution {\npublic:\n    bool isPalIgnoreCase(string s) {\n        for (char& c : s) c = (char)tolower((unsigned char)c);\n        string rev = s;\n        reverse(rev.begin(), rev.end());\n        return s == rev;\n    }\n};\n",
        },
        "bug_explanation": "The string is compared without normalizing character case first.",
        "fix_explanation": "Convert `s` to lowercase before reversing and comparing.",
        "hints": [
            "Try `'RaceCar'` — `'R'` and `'r'` do not match directly.",
            "Normalize the string with `.lower()` / `.toLowerCase()` before comparing.",
        ],
        "test_cases": [
            {"input": ["racecar"], "expected": True, "hidden": False},
            {"input": ["RaceCar"], "expected": True, "hidden": False},
            {"input": ["Hello"], "expected": False, "hidden": True},
            {"input": [""], "expected": True, "hidden": True},
        ],
    },
    {
        "slug": "bh-algo-binary-search",
        "title": "Off-by-One Binary Search",
        "difficulty": "Medium",
        "category": "Algorithm Errors",
        "description": "Find `target` in a sorted ascending array `nums` using binary search, returning its index or `-1`. Currently it misses single-element or boundary targets.",
        "expected_behavior": "Return the 0-based index of `target` in `nums`, or `-1` if absent.",
        "function_name": "binSearch",
        "param_types": ["int[]", "int"],
        "return_type": "int",
        "broken_code": {
            "python": "def binSearch(nums, target):\n    lo, hi = 0, len(nums) - 1\n    while lo < hi:\n        mid = (lo + hi) // 2\n        if nums[mid] == target:\n            return mid\n        elif nums[mid] < target:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return -1\n",
            "javascript": "function binSearch(nums, target) {\n  let lo = 0, hi = nums.length - 1;\n  while (lo < hi) {\n    const mid = Math.floor((lo + hi) / 2);\n    if (nums[mid] === target) return mid;\n    if (nums[mid] < target) lo = mid + 1;\n    else hi = mid - 1;\n  }\n  return -1;\n}\n",
            "java": "class Solution {\n    public int binSearch(int[] nums, int target) {\n        int lo = 0, hi = nums.length - 1;\n        while (lo < hi) {\n            int mid = lo + (hi - lo) / 2;\n            if (nums[mid] == target) return mid;\n            if (nums[mid] < target) lo = mid + 1;\n            else hi = mid - 1;\n        }\n        return -1;\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\nclass Solution {\npublic:\n    int binSearch(vector<int>& nums, int target) {\n        int lo = 0, hi = (int)nums.size() - 1;\n        while (lo < hi) {\n            int mid = lo + (hi - lo) / 2;\n            if (nums[mid] == target) return mid;\n            if (nums[mid] < target) lo = mid + 1;\n            else hi = mid - 1;\n        }\n        return -1;\n    }\n};\n",
        },
        "reference_solution": {
            "python": "def binSearch(nums, target):\n    lo, hi = 0, len(nums) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if nums[mid] == target:\n            return mid\n        elif nums[mid] < target:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return -1\n",
            "javascript": "function binSearch(nums, target) {\n  let lo = 0, hi = nums.length - 1;\n  while (lo <= hi) {\n    const mid = Math.floor((lo + hi) / 2);\n    if (nums[mid] === target) return mid;\n    if (nums[mid] < target) lo = mid + 1;\n    else hi = mid - 1;\n  }\n  return -1;\n}\n",
            "java": "class Solution {\n    public int binSearch(int[] nums, int target) {\n        int lo = 0, hi = nums.length - 1;\n        while (lo <= hi) {\n            int mid = lo + (hi - lo) / 2;\n            if (nums[mid] == target) return mid;\n            if (nums[mid] < target) lo = mid + 1;\n            else hi = mid - 1;\n        }\n        return -1;\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\nclass Solution {\npublic:\n    int binSearch(vector<int>& nums, int target) {\n        int lo = 0, hi = (int)nums.size() - 1;\n        while (lo <= hi) {\n            int mid = lo + (hi - lo) / 2;\n            if (nums[mid] == target) return mid;\n            if (nums[mid] < target) lo = mid + 1;\n            else hi = mid - 1;\n        }\n        return -1;\n    }\n};\n",
        },
        "bug_explanation": "Using `lo < hi` exits early when `lo == hi`, skipping the final remaining element.",
        "fix_explanation": "Change the loop condition to `lo <= hi`.",
        "hints": [
            "Trace `nums = [5], target = 5` through the loop.",
            "Change `while lo < hi` to `while lo <= hi`.",
        ],
        "test_cases": [
            {"input": [[1, 3, 5, 7, 9], 7], "expected": 3, "hidden": False},
            {"input": [[5], 5], "expected": 0, "hidden": True},
            {"input": [[2, 4, 6, 8], 8], "expected": 3, "hidden": True},
            {"input": [[2, 4, 6, 8], 3], "expected": -1, "hidden": True},
        ],
    },
    {
        "slug": "bh-mem-fib-exponential",
        "title": "Exponential Recursion Bottleneck",
        "difficulty": "Hard",
        "category": "Memory and Resource Errors",
        "description": "Compute `fib(n)` for `0 <= n <= 40`. The naive recursive implementation blows up the call stack / times out on larger `n`.",
        "expected_behavior": "Return the `n`-th Fibonacci number efficiently in O(n) time and O(1) space.",
        "function_name": "fastFib",
        "param_types": ["int"],
        "return_type": "int",
        "broken_code": {
            "python": "def fastFib(n):\n    if n <= 1:\n        return n\n    return fastFib(n - 1) + fastFib(n - 2)\n",
            "javascript": "function fastFib(n) {\n  if (n <= 1) return n;\n  return fastFib(n - 1) + fastFib(n - 2);\n}\n",
            "java": "class Solution {\n    public int fastFib(int n) {\n        if (n <= 1) return n;\n        return fastFib(n - 1) + fastFib(n - 2);\n    }\n}\n",
            "cpp": "class Solution {\npublic:\n    int fastFib(int n) {\n        if (n <= 1) return n;\n        return fastFib(n - 1) + fastFib(n - 2);\n    }\n};\n",
        },
        "reference_solution": {
            "python": "def fastFib(n):\n    if n <= 1:\n        return n\n    a, b = 0, 1\n    for _ in range(2, n + 1):\n        a, b = b, a + b\n    return b\n",
            "javascript": "function fastFib(n) {\n  if (n <= 1) return n;\n  let a = 0, b = 1;\n  for (let i = 2; i <= n; i++) {\n    const next = a + b;\n    a = b;\n    b = next;\n  }\n  return b;\n}\n",
            "java": "class Solution {\n    public int fastFib(int n) {\n        if (n <= 1) return n;\n        int a = 0, b = 1;\n        for (int i = 2; i <= n; i++) {\n            int next = a + b;\n            a = b;\n            b = next;\n        }\n        return b;\n    }\n}\n",
            "cpp": "class Solution {\npublic:\n    int fastFib(int n) {\n        if (n <= 1) return n;\n        int a = 0, b = 1;\n        for (int i = 2; i <= n; i++) {\n            int next = a + b;\n            a = b;\n            b = next;\n        }\n        return b;\n    }\n};\n",
        },
        "bug_explanation": "Unmemoized double recursion takes O(2^n) calls and exceeds the execution time limit on `n = 40`.",
        "fix_explanation": "Replace exponential recursion with an iterative O(n) loop or memoized DP.",
        "hints": [
            "Calling `fastFib(n - 1) + fastFib(n - 2)` recomputes the same subproblems millions of times.",
            "Use two rolling variables `a, b = 0, 1` in a `for` loop up to `n`.",
        ],
        "test_cases": [
            {"input": [0], "expected": 0, "hidden": False},
            {"input": [10], "expected": 55, "hidden": False},
            {"input": [35], "expected": 9227465, "hidden": True},
            {"input": [40], "expected": 102334155, "hidden": True},
        ],
    },
]

# ---------------------------------------------------------------------------
# Phase 3 — Dedicated Multi-Bug Boss Hunt Challenges
# ---------------------------------------------------------------------------
BOSS_HUNT_CATALOGUE: list[dict] = [
    {
        "slug": "boss-inventory-ledger",
        "title": "Boss: Broken Inventory & Discount Engine",
        "difficulty": "Medium",
        "category": "Logical Errors",
        "description": (
            "A checkout pricing engine receives an array of item prices `prices` and a coupon percentage `discountPct` (0-100). "
            "It must: (1) ignore negative/invalid prices, (2) apply a 10% bulk bonus discount BEFORE the coupon if there are at least 5 valid items, "
            "(3) apply `discountPct` (clamped to 0..100), and (4) return the integer floor total. "
            "There are 3 distinct bugs hidden in this program — fix all of them so every test passes."
        ),
        "expected_behavior": "Filter out prices <= 0, apply 10% bulk discount when validCount >= 5, clamp discountPct to [0, 100], and return floored integer total.",
        "function_name": "calcOrderTotal",
        "param_types": ["int[]", "int"],
        "return_type": "int",
        "broken_code": {
            "python": (
                "def calcOrderTotal(prices, discountPct):\n"
                "    # Bug 1: includes negative prices\n"
                "    valid = [p for p in prices if p != 0]\n"
                "    subtotal = sum(valid)\n"
                "    # Bug 2: wrong threshold (> 5 instead of >= 5)\n"
                "    if len(valid) > 5:\n"
                "        subtotal = (subtotal * 90) // 100\n"
                "    # Bug 3: does not clamp discountPct to [0, 100]\n"
                "    return (subtotal * (100 - discountPct)) // 100\n"
            ),
            "javascript": (
                "function calcOrderTotal(prices, discountPct) {\n"
                "  const valid = prices.filter(p => p !== 0);\n"
                "  let subtotal = valid.reduce((a, b) => a + b, 0);\n"
                "  if (valid.length > 5) {\n"
                "    subtotal = Math.floor((subtotal * 90) / 100);\n"
                "  }\n"
                "  return Math.floor((subtotal * (100 - discountPct)) / 100);\n"
                "}\n"
            ),
            "java": (
                "class Solution {\n"
                "    public int calcOrderTotal(int[] prices, int discountPct) {\n"
                "        int subtotal = 0, count = 0;\n"
                "        for (int p : prices) {\n"
                "            if (p != 0) { subtotal += p; count++; }\n"
                "        }\n"
                "        if (count > 5) subtotal = (subtotal * 90) / 100;\n"
                "        return (subtotal * (100 - discountPct)) / 100;\n"
                "    }\n"
                "}\n"
            ),
            "cpp": (
                "#include <vector>\nusing namespace std;\nclass Solution {\npublic:\n"
                "    int calcOrderTotal(vector<int>& prices, int discountPct) {\n"
                "        int subtotal = 0, count = 0;\n"
                "        for (int p : prices) { if (p != 0) { subtotal += p; count++; } }\n"
                "        if (count > 5) subtotal = (subtotal * 90) / 100;\n"
                "        return (subtotal * (100 - discountPct)) / 100;\n"
                "    }\n"
                "};\n"
            ),
        },
        "reference_solution": {
            "python": (
                "def calcOrderTotal(prices, discountPct):\n"
                "    valid = [p for p in prices if p > 0]\n"
                "    subtotal = sum(valid)\n"
                "    if len(valid) >= 5:\n"
                "        subtotal = (subtotal * 90) // 100\n"
                "    pct = max(0, min(100, discountPct))\n"
                "    return (subtotal * (100 - pct)) // 100\n"
            ),
            "javascript": (
                "function calcOrderTotal(prices, discountPct) {\n"
                "  const valid = prices.filter(p => p > 0);\n"
                "  let subtotal = valid.reduce((a, b) => a + b, 0);\n"
                "  if (valid.length >= 5) {\n"
                "    subtotal = Math.floor((subtotal * 90) / 100);\n"
                "  }\n"
                "  const pct = Math.max(0, Math.min(100, discountPct));\n"
                "  return Math.floor((subtotal * (100 - pct)) / 100);\n"
                "}\n"
            ),
            "java": (
                "class Solution {\n"
                "    public int calcOrderTotal(int[] prices, int discountPct) {\n"
                "        int subtotal = 0, count = 0;\n"
                "        for (int p : prices) {\n"
                "            if (p > 0) { subtotal += p; count++; }\n"
                "        }\n"
                "        if (count >= 5) subtotal = (subtotal * 90) / 100;\n"
                "        int pct = Math.max(0, Math.min(100, discountPct));\n"
                "        return (subtotal * (100 - pct)) / 100;\n"
                "    }\n"
                "}\n"
            ),
            "cpp": (
                "#include <vector>\n#include <algorithm>\nusing namespace std;\nclass Solution {\npublic:\n"
                "    int calcOrderTotal(vector<int>& prices, int discountPct) {\n"
                "        int subtotal = 0, count = 0;\n"
                "        for (int p : prices) { if (p > 0) { subtotal += p; count++; } }\n"
                "        if (count >= 5) subtotal = (subtotal * 90) / 100;\n"
                "        int pct = max(0, min(100, discountPct));\n"
                "        return (subtotal * (100 - pct)) / 100;\n"
                "    }\n"
                "};\n"
            ),
        },
        "bug_explanation": "Bug 1: `p != 0` kept negative prices. Bug 2: `count > 5` missed the exact 5-item bulk tier. Bug 3: `discountPct` was not clamped to `[0, 100]`.",
        "fix_explanation": "Filter with `p > 0`, use `>= 5` for the bulk discount, and clamp `discountPct` to `[0, 100]`.",
        "hints": [
            "Check how negative item prices are filtered.",
            "Check the bulk-item boundary condition (5 items should qualify).",
            "What happens if `discountPct` is negative or greater than 100?",
        ],
        "test_cases": [
            {"input": [[100, 200], 10], "expected": 270, "hidden": False},
            {"input": [[20, 20, 20, 20, 20], 0], "expected": 90, "hidden": False},
            {"input": [[100, -50, 200], 10], "expected": 270, "hidden": True},
            {"input": [[100, 100], 150], "expected": 0, "hidden": True},
            {"input": [[100, 100], -20], "expected": 200, "hidden": True},
        ],
    },
    {
        "slug": "boss-rate-window-analyzer",
        "title": "Boss: Sliding Window Peak & Anomaly Guard",
        "difficulty": "Hard",
        "category": "Algorithm Errors",
        "description": (
            "Given an integer array `nums` and window size `k`, return the maximum sum of any contiguous subarray of size `k`. "
            "If `k <= 0` or `k > len(nums)`, return `0`. "
            "This program has 3 bugs: an invalid guard, an off-by-one window slide, and a negative-sum initialization bug."
        ),
        "expected_behavior": "Return `0` if `k <= 0` or `k > len(nums)`, otherwise return the maximum sum of any contiguous subarray of length `k` (works for all-negative arrays too).",
        "function_name": "maxWindowSum",
        "param_types": ["int[]", "int"],
        "return_type": "int",
        "broken_code": {
            "python": (
                "def maxWindowSum(nums, k):\n"
                "    if k < 0 or k > len(nums):\n"
                "        return 0\n"
                "    cur = sum(nums[:k])\n"
                "    best = 0\n"
                "    for i in range(k, len(nums)):\n"
                "        cur += nums[i] - nums[i - k + 1]\n"
                "        if cur > best:\n"
                "            best = cur\n"
                "    return best\n"
            ),
            "javascript": (
                "function maxWindowSum(nums, k) {\n"
                "  if (k < 0 || k > nums.length) return 0;\n"
                "  let cur = 0;\n"
                "  for (let i = 0; i < k; i++) cur += nums[i];\n"
                "  let best = 0;\n"
                "  for (let i = k; i < nums.length; i++) {\n"
                "    cur += nums[i] - nums[i - k + 1];\n"
                "    if (cur > best) best = cur;\n"
                "  }\n"
                "  return best;\n"
                "}\n"
            ),
            "java": (
                "class Solution {\n"
                "    public int maxWindowSum(int[] nums, int k) {\n"
                "        if (k < 0 || k > nums.length) return 0;\n"
                "        int cur = 0;\n"
                "        for (int i = 0; i < k; i++) cur += nums[i];\n"
                "        int best = 0;\n"
                "        for (int i = k; i < nums.length; i++) {\n"
                "            cur += nums[i] - nums[i - k + 1];\n"
                "            if (cur > best) best = cur;\n"
                "        }\n"
                "        return best;\n"
                "    }\n"
                "}\n"
            ),
            "cpp": (
                "#include <vector>\nusing namespace std;\nclass Solution {\npublic:\n"
                "    int maxWindowSum(vector<int>& nums, int k) {\n"
                "        if (k < 0 || k > (int)nums.size()) return 0;\n"
                "        int cur = 0;\n"
                "        for (int i = 0; i < k; i++) cur += nums[i];\n"
                "        int best = 0;\n"
                "        for (int i = k; i < (int)nums.size(); i++) {\n"
                "            cur += nums[i] - nums[i - k + 1];\n"
                "            if (cur > best) best = cur;\n"
                "        }\n"
                "        return best;\n"
                "    }\n"
                "};\n"
            ),
        },
        "reference_solution": {
            "python": (
                "def maxWindowSum(nums, k):\n"
                "    if k <= 0 or k > len(nums):\n"
                "        return 0\n"
                "    cur = sum(nums[:k])\n"
                "    best = cur\n"
                "    for i in range(k, len(nums)):\n"
                "        cur += nums[i] - nums[i - k]\n"
                "        if cur > best:\n"
                "            best = cur\n"
                "    return best\n"
            ),
            "javascript": (
                "function maxWindowSum(nums, k) {\n"
                "  if (k <= 0 || k > nums.length) return 0;\n"
                "  let cur = 0;\n"
                "  for (let i = 0; i < k; i++) cur += nums[i];\n"
                "  let best = cur;\n"
                "  for (let i = k; i < nums.length; i++) {\n"
                "    cur += nums[i] - nums[i - k];\n"
                "    if (cur > best) best = cur;\n"
                "  }\n"
                "  return best;\n"
                "}\n"
            ),
            "java": (
                "class Solution {\n"
                "    public int maxWindowSum(int[] nums, int k) {\n"
                "        if (k <= 0 || k > nums.length) return 0;\n"
                "        int cur = 0;\n"
                "        for (int i = 0; i < k; i++) cur += nums[i];\n"
                "        int best = cur;\n"
                "        for (int i = k; i < nums.length; i++) {\n"
                "            cur += nums[i] - nums[i - k];\n"
                "            if (cur > best) best = cur;\n"
                "        }\n"
                "        return best;\n"
                "    }\n"
                "}\n"
            ),
            "cpp": (
                "#include <vector>\nusing namespace std;\nclass Solution {\npublic:\n"
                "    int maxWindowSum(vector<int>& nums, int k) {\n"
                "        if (k <= 0 || k > (int)nums.size()) return 0;\n"
                "        int cur = 0;\n"
                "        for (int i = 0; i < k; i++) cur += nums[i];\n"
                "        int best = cur;\n"
                "        for (int i = k; i < (int)nums.size(); i++) {\n"
                "            cur += nums[i] - nums[i - k];\n"
                "            if (cur > best) best = cur;\n"
                "        }\n"
                "        return best;\n"
                "    }\n"
                "};\n"
            ),
        },
        "bug_explanation": "Bug 1: `k < 0` allowed `k == 0`. Bug 2: `best = 0` failed on all-negative arrays and skipped the initial window. Bug 3: `nums[i - k + 1]` subtracted the wrong outgoing element.",
        "fix_explanation": "Guard with `k <= 0`, initialize `best = cur`, and subtract `nums[i - k]` when sliding.",
        "hints": [
            "Check what happens when `k == 0`.",
            "Initialize `best` to the first window sum `cur` instead of `0`.",
            "Verify the index of the element leaving the window (`i - k`, not `i - k + 1`).",
        ],
        "test_cases": [
            {"input": [[2, 1, 5, 1, 3, 2], 3], "expected": 9, "hidden": False},
            {"input": [[-5, -2, -3, -4], 2], "expected": -5, "hidden": True},
            {"input": [[4, 2], 0], "expected": 0, "hidden": True},
            {"input": [[1, 2], 5], "expected": 0, "hidden": True},
        ],
    },
]

