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
    {
        "slug": "bh-syntax-vowel-count",
        "title": "Broken Vowel Counter",
        "difficulty": "Easy",
        "category": "Syntax Errors",
        "description": "Count the number of lowercase vowels (`a, e, i, o, u`) in string `s`. A syntax error currently prevents it from running.",
        "expected_behavior": "Return the count of characters in `s` that are one of `a`, `e`, `i`, `o`, `u` (case-insensitive).",
        "function_name": "countVowels",
        "param_types": ["string"],
        "return_type": "int",
        "broken_code": {
            "python": "def countVowels(s):\n    count = 0\n    for ch in s.lower():\n        if ch in 'aeiou'\n            count += 1\n    return count\n",
            "javascript": "function countVowels(s) {\n  let count = 0;\n  for (const ch of s.toLowerCase()) {\n    if ('aeiou'.includes(ch) {\n      count++;\n    }\n  }\n  return count;\n}\n",
            "java": "class Solution {\n    public int countVowels(String s) {\n        int count = 0;\n        String lower = s.toLowerCase();\n        for (int i = 0; i < lower.length(); i++) {\n            char ch = lower.charAt(i);\n            if (\"aeiou\".indexOf(ch) >= 0) {\n                count++\n            }\n        }\n        return count;\n    }\n}\n",
            "cpp": "#include <string>\n#include <cctype>\nusing namespace std;\nclass Solution {\npublic:\n    int countVowels(string s) {\n        int count = 0;\n        for (char c : s) {\n            char ch = (char)tolower((unsigned char)c);\n            if (ch=='a'||ch=='e'||ch=='i'||ch=='o'||ch=='u') {\n                count++\n            }\n        }\n        return count;\n    }\n};\n",
        },
        "reference_solution": {
            "python": "def countVowels(s):\n    count = 0\n    for ch in s.lower():\n        if ch in 'aeiou':\n            count += 1\n    return count\n",
            "javascript": "function countVowels(s) {\n  let count = 0;\n  for (const ch of s.toLowerCase()) {\n    if ('aeiou'.includes(ch)) {\n      count++;\n    }\n  }\n  return count;\n}\n",
            "java": "class Solution {\n    public int countVowels(String s) {\n        int count = 0;\n        String lower = s.toLowerCase();\n        for (int i = 0; i < lower.length(); i++) {\n            char ch = lower.charAt(i);\n            if (\"aeiou\".indexOf(ch) >= 0) {\n                count++;\n            }\n        }\n        return count;\n    }\n}\n",
            "cpp": "#include <string>\n#include <cctype>\nusing namespace std;\nclass Solution {\npublic:\n    int countVowels(string s) {\n        int count = 0;\n        for (char c : s) {\n            char ch = (char)tolower((unsigned char)c);\n            if (ch=='a'||ch=='e'||ch=='i'||ch=='o'||ch=='u') {\n                count++;\n            }\n        }\n        return count;\n    }\n};\n",
        },
        "bug_explanation": "A missing colon, closing parenthesis, or semicolon breaks parsing/compilation.",
        "fix_explanation": "Add the missing syntax delimiter on the conditional/increment line.",
        "hints": [
            "Check the `if` statement and the `count++` line for missing punctuation.",
            "Look at line 4 in Python/JS or line 8/11 in Java/C++.",
        ],
        "test_cases": [
            {"input": ["Hello World"], "expected": 3, "hidden": False},
            {"input": ["rhythm"], "expected": 0, "hidden": False},
            {"input": ["AEIOU"], "expected": 5, "hidden": True},
            {"input": [""], "expected": 0, "hidden": True},
        ],
    },
    {
        "slug": "bh-syntax-reverse-array",
        "title": "Broken In-Place Reversal",
        "difficulty": "Medium",
        "category": "Syntax Errors",
        "description": "Reverse the integer array `nums` in-place and return it. A syntax mistake in the swap loop stops execution.",
        "expected_behavior": "Return `nums` with its elements in reverse order.",
        "function_name": "reverseArray",
        "param_types": ["int[]"],
        "return_type": "int[]",
        "broken_code": {
            "python": "def reverseArray(nums):\n    l, r = 0, len(nums) - 1\n    while l < r\n        nums[l], nums[r] = nums[r], nums[l]\n        l += 1\n        r -= 1\n    return nums\n",
            "javascript": "function reverseArray(nums) {\n  let l = 0, r = nums.length - 1;\n  while (l < r {\n    const tmp = nums[l];\n    nums[l] = nums[r];\n    nums[r] = tmp;\n    l++; r--;\n  }\n  return nums;\n}\n",
            "java": "class Solution {\n    public int[] reverseArray(int[] nums) {\n        int l = 0, r = nums.length - 1;\n        while (l < r) {\n            int tmp = nums[l];\n            nums[l] = nums[r]\n            nums[r] = tmp;\n            l++; r--;\n        }\n        return nums;\n    }\n}\n",
            "cpp": "#include <vector>\n#include <algorithm>\nusing namespace std;\nclass Solution {\npublic:\n    vector<int> reverseArray(vector<int>& nums) {\n        int l = 0, r = (int)nums.size() - 1;\n        while (l < r) {\n            swap(nums[l], nums[r])\n            l++; r--;\n        }\n        return nums;\n    }\n};\n",
        },
        "reference_solution": {
            "python": "def reverseArray(nums):\n    l, r = 0, len(nums) - 1\n    while l < r:\n        nums[l], nums[r] = nums[r], nums[l]\n        l += 1\n        r -= 1\n    return nums\n",
            "javascript": "function reverseArray(nums) {\n  let l = 0, r = nums.length - 1;\n  while (l < r) {\n    const tmp = nums[l];\n    nums[l] = nums[r];\n    nums[r] = tmp;\n    l++; r--;\n  }\n  return nums;\n}\n",
            "java": "class Solution {\n    public int[] reverseArray(int[] nums) {\n        int l = 0, r = nums.length - 1;\n        while (l < r) {\n            int tmp = nums[l];\n            nums[l] = nums[r];\n            nums[r] = tmp;\n            l++; r--;\n        }\n        return nums;\n    }\n}\n",
            "cpp": "#include <vector>\n#include <algorithm>\nusing namespace std;\nclass Solution {\npublic:\n    vector<int> reverseArray(vector<int>& nums) {\n        int l = 0, r = (int)nums.size() - 1;\n        while (l < r) {\n            swap(nums[l], nums[r]);\n            l++; r--;\n        }\n        return nums;\n    }\n};\n",
        },
        "bug_explanation": "A missing delimiter in the `while` header or swap statement causes a syntax error.",
        "fix_explanation": "Insert the missing `:`, `)`, or `;`.",
        "hints": [
            "Inspect the `while` condition and the swap lines inside the loop.",
        ],
        "test_cases": [
            {"input": [[1, 2, 3, 4]], "expected": [4, 3, 2, 1], "hidden": False},
            {"input": [[5]], "expected": [5], "hidden": True},
            {"input": [[]], "expected": [], "hidden": True},
        ],
    },
    {
        "slug": "bh-logical-count-positives",
        "title": "Zero Included as Positive",
        "difficulty": "Easy",
        "category": "Logical Errors",
        "description": "Return how many strictly positive integers (`> 0`) appear in `nums`. Currently `0` is miscounted.",
        "expected_behavior": "Count elements strictly greater than `0`.",
        "function_name": "countPositives",
        "param_types": ["int[]"],
        "return_type": "int",
        "broken_code": {
            "python": "def countPositives(nums):\n    count = 0\n    for x in nums:\n        if x >= 0:\n            count += 1\n    return count\n",
            "javascript": "function countPositives(nums) {\n  let count = 0;\n  for (const x of nums) {\n    if (x >= 0) count++;\n  }\n  return count;\n}\n",
            "java": "class Solution {\n    public int countPositives(int[] nums) {\n        int count = 0;\n        for (int x : nums) {\n            if (x >= 0) count++;\n        }\n        return count;\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\nclass Solution {\npublic:\n    int countPositives(vector<int>& nums) {\n        int count = 0;\n        for (int x : nums) {\n            if (x >= 0) count++;\n        }\n        return count;\n    }\n};\n",
        },
        "reference_solution": {
            "python": "def countPositives(nums):\n    count = 0\n    for x in nums:\n        if x > 0:\n            count += 1\n    return count\n",
            "javascript": "function countPositives(nums) {\n  let count = 0;\n  for (const x of nums) {\n    if (x > 0) count++;\n  }\n  return count;\n}\n",
            "java": "class Solution {\n    public int countPositives(int[] nums) {\n        int count = 0;\n        for (int x : nums) {\n            if (x > 0) count++;\n        }\n        return count;\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\nclass Solution {\npublic:\n    int countPositives(vector<int>& nums) {\n        int count = 0;\n        for (int x : nums) {\n            if (x > 0) count++;\n        }\n        return count;\n    }\n};\n",
        },
        "bug_explanation": "The comparison `x >= 0` treats `0` as positive instead of using `x > 0`.",
        "fix_explanation": "Change `x >= 0` to `x > 0`.",
        "hints": [
            "Is `0` strictly positive?",
            "Check the comparison operator in the loop.",
        ],
        "test_cases": [
            {"input": [[-2, 0, 3, 5]], "expected": 2, "hidden": False},
            {"input": [[0, 0, -1]], "expected": 0, "hidden": True},
            {"input": [[]], "expected": 0, "hidden": True},
        ],
    },
    {
        "slug": "bh-logical-second-largest",
        "title": "Duplicate-Blind Runner-Up",
        "difficulty": "Medium",
        "category": "Logical Errors",
        "description": "Return the second largest *distinct* integer in `nums`, or `-1` if fewer than 2 distinct values exist.",
        "expected_behavior": "Return the second greatest distinct value in `nums`, or `-1` if all elements are equal or `len(nums) < 2`.",
        "function_name": "secondLargest",
        "param_types": ["int[]"],
        "return_type": "int",
        "broken_code": {
            "python": "def secondLargest(nums):\n    if len(nums) < 2:\n        return -1\n    first = second = float('-inf')\n    for x in nums:\n        if x >= first:\n            second = first\n            first = x\n        elif x > second:\n            second = x\n    return -1 if second == float('-inf') else second\n",
            "javascript": "function secondLargest(nums) {\n  if (nums.length < 2) return -1;\n  let first = -Infinity, second = -Infinity;\n  for (const x of nums) {\n    if (x >= first) {\n      second = first;\n      first = x;\n    } else if (x > second) {\n      second = x;\n    }\n  }\n  return second === -Infinity ? -1 : second;\n}\n",
            "java": "class Solution {\n    public int secondLargest(int[] nums) {\n        if (nums.length < 2) return -1;\n        long first = Long.MIN_VALUE, second = Long.MIN_VALUE;\n        for (int x : nums) {\n            if (x >= first) {\n                second = first;\n                first = x;\n            } else if (x > second) {\n                second = x;\n            }\n        }\n        return second == Long.MIN_VALUE ? -1 : (int) second;\n    }\n}\n",
            "cpp": "#include <vector>\n#include <climits>\nusing namespace std;\nclass Solution {\npublic:\n    int secondLargest(vector<int>& nums) {\n        if (nums.size() < 2) return -1;\n        long long first = LLONG_MIN, second = LLONG_MIN;\n        for (int x : nums) {\n            if (x >= first) {\n                second = first;\n                first = x;\n            } else if (x > second) {\n                second = x;\n            }\n        }\n        return second == LLONG_MIN ? -1 : (int)second;\n    }\n};\n",
        },
        "reference_solution": {
            "python": "def secondLargest(nums):\n    if len(nums) < 2:\n        return -1\n    first = second = float('-inf')\n    for x in nums:\n        if x > first:\n            second = first\n            first = x\n        elif first > x > second:\n            second = x\n    return -1 if second == float('-inf') else second\n",
            "javascript": "function secondLargest(nums) {\n  if (nums.length < 2) return -1;\n  let first = -Infinity, second = -Infinity;\n  for (const x of nums) {\n    if (x > first) {\n      second = first;\n      first = x;\n    } else if (x < first && x > second) {\n      second = x;\n    }\n  }\n  return second === -Infinity ? -1 : second;\n}\n",
            "java": "class Solution {\n    public int secondLargest(int[] nums) {\n        if (nums.length < 2) return -1;\n        long first = Long.MIN_VALUE, second = Long.MIN_VALUE;\n        for (int x : nums) {\n            if (x > first) {\n                second = first;\n                first = x;\n            } else if (x < first && x > second) {\n                second = x;\n            }\n        }\n        return second == Long.MIN_VALUE ? -1 : (int) second;\n    }\n}\n",
            "cpp": "#include <vector>\n#include <climits>\nusing namespace std;\nclass Solution {\npublic:\n    int secondLargest(vector<int>& nums) {\n        if (nums.size() < 2) return -1;\n        long long first = LLONG_MIN, second = LLONG_MIN;\n        for (int x : nums) {\n            if (x > first) {\n                second = first;\n                first = x;\n            } else if (x < first && x > second) {\n                second = x;\n            }\n        }\n        return second == LLONG_MIN ? -1 : (int)second;\n    }\n};\n",
        },
        "bug_explanation": "Using `x >= first` shifts `first` into `second` when encountering duplicate maximums, returning the maximum itself instead of the second distinct value.",
        "fix_explanation": "Use strict inequality `x > first` and ensure `x < first && x > second` in the `elif` branch.",
        "hints": [
            "Trace `[5, 5, 3]` through `if x >= first`.",
            "Only promote `first` to `second` when `x` is strictly greater than `first`.",
        ],
        "test_cases": [
            {"input": [[12, 35, 1, 10, 34]], "expected": 34, "hidden": False},
            {"input": [[5, 5, 3]], "expected": 3, "hidden": True},
            {"input": [[7, 7, 7]], "expected": -1, "hidden": True},
        ],
    },
    {
        "slug": "bh-runtime-char-at",
        "title": "Unguarded First Char Code",
        "difficulty": "Easy",
        "category": "Runtime Errors",
        "description": "Return the ASCII/Unicode code point of the first character in `s`, or `-1` if `s` is empty.",
        "expected_behavior": "Return `ord(s[0])` for non-empty `s`, and `-1` when `s == \"\"`.",
        "function_name": "firstCharCode",
        "param_types": ["string"],
        "return_type": "int",
        "broken_code": {
            "python": "def firstCharCode(s):\n    return ord(s[0])\n",
            "javascript": "function firstCharCode(s) {\n  if (s.length === 0) return s[0].charCodeAt(0);\n  return s.charCodeAt(0);\n}\n",
            "java": "class Solution {\n    public int firstCharCode(String s) {\n        return (int) s.charAt(0);\n    }\n}\n",
            "cpp": "#include <string>\nusing namespace std;\nclass Solution {\npublic:\n    int firstCharCode(string s) {\n        return (int)(unsigned char)s.at(0);\n    }\n};\n",
        },
        "reference_solution": {
            "python": "def firstCharCode(s):\n    if not s:\n        return -1\n    return ord(s[0])\n",
            "javascript": "function firstCharCode(s) {\n  if (s.length === 0) return -1;\n  return s.charCodeAt(0);\n}\n",
            "java": "class Solution {\n    public int firstCharCode(String s) {\n        if (s.isEmpty()) return -1;\n        return (int) s.charAt(0);\n    }\n}\n",
            "cpp": "#include <string>\nusing namespace std;\nclass Solution {\npublic:\n    int firstCharCode(string s) {\n        if (s.empty()) return -1;\n        return (int)(unsigned char)s.at(0);\n    }\n};\n",
        },
        "bug_explanation": "Indexing character `0` on an empty string throws IndexError / TypeError / StringIndexOutOfBoundsException / std::out_of_range.",
        "fix_explanation": "Check for an empty string first and return `-1`.",
        "hints": [
            "What happens when `s` is `\"\"`?",
        ],
        "test_cases": [
            {"input": ["Alpha"], "expected": 65, "hidden": False},
            {"input": [""], "expected": -1, "hidden": True},
            {"input": ["z"], "expected": 122, "hidden": True},
        ],
    },
    {
        "slug": "bh-runtime-list-pop",
        "title": "Out-of-Bounds Kth Element",
        "difficulty": "Medium",
        "category": "Runtime Errors",
        "description": "Return `nums[k]` if `0 <= k < len(nums)`, otherwise return `-1`. Currently out-of-range indices crash.",
        "expected_behavior": "Safely return `nums[k]` when `k` is in bounds, or `-1` if `k < 0` or `k >= len(nums)`.",
        "function_name": "safeGet",
        "param_types": ["int[]", "int"],
        "return_type": "int",
        "broken_code": {
            "python": "def safeGet(nums, k):\n    if k < len(nums):\n        return nums[k]\n    return -1\n",
            "javascript": "function safeGet(nums, k) {\n  if (k < 0 || k >= nums.length) {\n    return nums[k].toFixed(0);\n  }\n  return nums[k];\n}\n",
            "java": "class Solution {\n    public int safeGet(int[] nums, int k) {\n        if (k < nums.length) return nums[k];\n        return -1;\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\nclass Solution {\npublic:\n    int safeGet(vector<int>& nums, int k) {\n        if (k < (int)nums.size()) return nums.at(k);\n        return -1;\n    }\n};\n",
        },
        "reference_solution": {
            "python": "def safeGet(nums, k):\n    if 0 <= k < len(nums):\n        return nums[k]\n    return -1\n",
            "javascript": "function safeGet(nums, k) {\n  if (k < 0 || k >= nums.length) return -1;\n  return nums[k];\n}\n",
            "java": "class Solution {\n    public int safeGet(int[] nums, int k) {\n        if (k < 0 || k >= nums.length) return -1;\n        return nums[k];\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\nclass Solution {\npublic:\n    int safeGet(vector<int>& nums, int k) {\n        if (k < 0 || k >= (int)nums.size()) return -1;\n        return nums[k];\n    }\n};\n",
        },
        "bug_explanation": "Negative `k` (or accessing `nums[k]` in the error branch) causes an out-of-bounds / wrong-element failure.",
        "fix_explanation": "Check both `k >= 0` and `k < len(nums)`, returning `-1` otherwise.",
        "hints": [
            "What happens when `k` is negative, like `-1` or `-10`?",
        ],
        "test_cases": [
            {"input": [[10, 20, 30], 1], "expected": 20, "hidden": False},
            {"input": [[10, 20, 30], -1], "expected": -1, "hidden": True},
            {"input": [[10, 20, 30], 5], "expected": -1, "hidden": True},
        ],
    },
    {
        "slug": "bh-edge-anagram",
        "title": "Set-Only Anagram Trap",
        "difficulty": "Easy",
        "category": "Edge-Case Errors",
        "description": "Check whether strings `a` and `b` are exact anagrams of each other. Comparing only unique characters fails on repeated letters.",
        "expected_behavior": "Return `true` iff `a` and `b` have the exact same character frequencies.",
        "function_name": "isAnagram",
        "param_types": ["string", "string"],
        "return_type": "bool",
        "broken_code": {
            "python": "def isAnagram(a, b):\n    return set(a) == set(b)\n",
            "javascript": "function isAnagram(a, b) {\n  const sa = [...new Set(a)].sort().join('');\n  const sb = [...new Set(b)].sort().join('');\n  return sa === sb;\n}\n",
            "java": "import java.util.*;\nclass Solution {\n    public boolean isAnagram(String a, String b) {\n        Set<Character> sa = new HashSet<>();\n        Set<Character> sb = new HashSet<>();\n        for (char c : a.toCharArray()) sa.add(c);\n        for (char c : b.toCharArray()) sb.add(c);\n        return sa.equals(sb);\n    }\n}\n",
            "cpp": "#include <string>\n#include <set>\nusing namespace std;\nclass Solution {\npublic:\n    bool isAnagram(string a, string b) {\n        set<char> sa(a.begin(), a.end());\n        set<char> sb(b.begin(), b.end());\n        return sa == sb;\n    }\n};\n",
        },
        "reference_solution": {
            "python": "def isAnagram(a, b):\n    return sorted(a) == sorted(b)\n",
            "javascript": "function isAnagram(a, b) {\n  if (a.length !== b.length) return false;\n  return a.split('').sort().join('') === b.split('').sort().join('');\n}\n",
            "java": "import java.util.*;\nclass Solution {\n    public boolean isAnagram(String a, String b) {\n        if (a.length() != b.length()) return false;\n        char[] ca = a.toCharArray();\n        char[] cb = b.toCharArray();\n        Arrays.sort(ca);\n        Arrays.sort(cb);\n        return Arrays.equals(ca, cb);\n    }\n}\n",
            "cpp": "#include <string>\n#include <algorithm>\nusing namespace std;\nclass Solution {\npublic:\n    bool isAnagram(string a, string b) {\n        if (a.size() != b.size()) return false;\n        sort(a.begin(), a.end());\n        sort(b.begin(), b.end());\n        return a == b;\n    }\n};\n",
        },
        "bug_explanation": "Using a `Set` discards character counts, so `\"aab\"` and `\"abb\"` falsely compare equal.",
        "fix_explanation": "Sort both strings (or count frequencies) and verify their lengths and sorted characters match.",
        "hints": [
            "Try inputs `\"aab\"` and `\"abb\"`.",
            "Compare sorted characters or frequency maps instead of sets.",
        ],
        "test_cases": [
            {"input": ["listen", "silent"], "expected": True, "hidden": False},
            {"input": ["aab", "abb"], "expected": False, "hidden": False},
            {"input": ["", ""], "expected": True, "hidden": True},
            {"input": ["a", "ab"], "expected": False, "hidden": True},
        ],
    },
    {
        "slug": "bh-edge-unique-sorted-count",
        "title": "Empty-Array Unique Counter",
        "difficulty": "Hard",
        "category": "Edge-Case Errors",
        "description": "Given a sorted integer array `nums`, return the number of unique values. It fails on empty arrays.",
        "expected_behavior": "Return the count of distinct integers in sorted `nums` (`0` if empty).",
        "function_name": "countUnique",
        "param_types": ["int[]"],
        "return_type": "int",
        "broken_code": {
            "python": "def countUnique(nums):\n    count = 1\n    for i in range(1, len(nums)):\n        if nums[i] != nums[i - 1]:\n            count += 1\n    return count\n",
            "javascript": "function countUnique(nums) {\n  let count = 1;\n  for (let i = 1; i < nums.length; i++) {\n    if (nums[i] !== nums[i - 1]) count++;\n  }\n  return count;\n}\n",
            "java": "class Solution {\n    public int countUnique(int[] nums) {\n        int count = 1;\n        for (int i = 1; i < nums.length; i++) {\n            if (nums[i] != nums[i - 1]) count++;\n        }\n        return count;\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\nclass Solution {\npublic:\n    int countUnique(vector<int>& nums) {\n        int count = 1;\n        for (int i = 1; i < (int)nums.size(); i++) {\n            if (nums[i] != nums[i - 1]) count++;\n        }\n        return count;\n    }\n};\n",
        },
        "reference_solution": {
            "python": "def countUnique(nums):\n    if not nums:\n        return 0\n    count = 1\n    for i in range(1, len(nums)):\n        if nums[i] != nums[i - 1]:\n            count += 1\n    return count\n",
            "javascript": "function countUnique(nums) {\n  if (nums.length === 0) return 0;\n  let count = 1;\n  for (let i = 1; i < nums.length; i++) {\n    if (nums[i] !== nums[i - 1]) count++;\n  }\n  return count;\n}\n",
            "java": "class Solution {\n    public int countUnique(int[] nums) {\n        if (nums.length == 0) return 0;\n        int count = 1;\n        for (int i = 1; i < nums.length; i++) {\n            if (nums[i] != nums[i - 1]) count++;\n        }\n        return count;\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\nclass Solution {\npublic:\n    int countUnique(vector<int>& nums) {\n        if (nums.empty()) return 0;\n        int count = 1;\n        for (int i = 1; i < (int)nums.size(); i++) {\n            if (nums[i] != nums[i - 1]) count++;\n        }\n        return count;\n    }\n};\n",
        },
        "bug_explanation": "`count` is initialized to `1`, so an empty array `[]` returns `1` instead of `0`.",
        "fix_explanation": "Return `0` immediately when `nums` is empty.",
        "hints": [
            "What does `countUnique([])` return right now?",
        ],
        "test_cases": [
            {"input": [[1, 1, 2, 3, 3]], "expected": 3, "hidden": False},
            {"input": [[]], "expected": 0, "hidden": True},
            {"input": [[9, 9, 9]], "expected": 1, "hidden": True},
        ],
    },
    {
        "slug": "bh-algo-two-sum-sorted",
        "title": "Self-Pairing Two-Pointer",
        "difficulty": "Medium",
        "category": "Algorithm Errors",
        "description": "Given a sorted array `nums` and `target`, return `true` if two *distinct* indices `i != j` have `nums[i] + nums[j] == target`.",
        "expected_behavior": "Return `true` iff two different elements in sorted `nums` sum to `target`.",
        "function_name": "hasPairSum",
        "param_types": ["int[]", "int"],
        "return_type": "bool",
        "broken_code": {
            "python": "def hasPairSum(nums, target):\n    l, r = 0, len(nums) - 1\n    while l <= r:\n        s = nums[l] + nums[r]\n        if s == target:\n            return True\n        elif s < target:\n            l += 1\n        else:\n            r -= 1\n    return False\n",
            "javascript": "function hasPairSum(nums, target) {\n  let l = 0, r = nums.length - 1;\n  while (l <= r) {\n    const s = nums[l] + nums[r];\n    if (s === target) return true;\n    if (s < target) l++;\n    else r--;\n  }\n  return false;\n}\n",
            "java": "class Solution {\n    public boolean hasPairSum(int[] nums, int target) {\n        int l = 0, r = nums.length - 1;\n        while (l <= r) {\n            int s = nums[l] + nums[r];\n            if (s == target) return true;\n            if (s < target) l++;\n            else r--;\n        }\n        return false;\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\nclass Solution {\npublic:\n    bool hasPairSum(vector<int>& nums, int target) {\n        int l = 0, r = (int)nums.size() - 1;\n        while (l <= r) {\n            int s = nums[l] + nums[r];\n            if (s == target) return true;\n            if (s < target) l++;\n            else r--;\n        }\n        return false;\n    }\n};\n",
        },
        "reference_solution": {
            "python": "def hasPairSum(nums, target):\n    l, r = 0, len(nums) - 1\n    while l < r:\n        s = nums[l] + nums[r]\n        if s == target:\n            return True\n        elif s < target:\n            l += 1\n        else:\n            r -= 1\n    return False\n",
            "javascript": "function hasPairSum(nums, target) {\n  let l = 0, r = nums.length - 1;\n  while (l < r) {\n    const s = nums[l] + nums[r];\n    if (s === target) return true;\n    if (s < target) l++;\n    else r--;\n  }\n  return false;\n}\n",
            "java": "class Solution {\n    public boolean hasPairSum(int[] nums, int target) {\n        int l = 0, r = nums.length - 1;\n        while (l < r) {\n            int s = nums[l] + nums[r];\n            if (s == target) return true;\n            if (s < target) l++;\n            else r--;\n        }\n        return false;\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\nclass Solution {\npublic:\n    bool hasPairSum(vector<int>& nums, int target) {\n        int l = 0, r = (int)nums.size() - 1;\n        while (l < r) {\n            int s = nums[l] + nums[r];\n            if (s == target) return true;\n            if (s < target) l++;\n            else r--;\n        }\n        return false;\n    }\n};\n",
        },
        "bug_explanation": "`while l <= r` allows `l == r`, pairing a single element with itself (e.g. `[5]` with target `10`).",
        "fix_explanation": "Change the loop condition to `l < r`.",
        "hints": [
            "What happens when `nums = [5]` and `target = 10`?",
        ],
        "test_cases": [
            {"input": [[1, 2, 4, 7], 6], "expected": True, "hidden": False},
            {"input": [[5], 10], "expected": False, "hidden": False},
            {"input": [[2, 3, 6], 12], "expected": False, "hidden": True},
        ],
    },
    {
        "slug": "bh-algo-kadane-max",
        "title": "Negative-Broken Kadane",
        "difficulty": "Hard",
        "category": "Algorithm Errors",
        "description": "Return the maximum sum of any non-empty contiguous subarray in `nums`. Currently all-negative arrays return `0`.",
        "expected_behavior": "Return the maximum contiguous subarray sum (at least 1 element).",
        "function_name": "maxSubarray",
        "param_types": ["int[]"],
        "return_type": "int",
        "broken_code": {
            "python": "def maxSubarray(nums):\n    best = 0\n    cur = 0\n    for x in nums:\n        cur = max(0, cur + x)\n        best = max(best, cur)\n    return best\n",
            "javascript": "function maxSubarray(nums) {\n  let best = 0, cur = 0;\n  for (const x of nums) {\n    cur = Math.max(0, cur + x);\n    best = Math.max(best, cur);\n  }\n  return best;\n}\n",
            "java": "class Solution {\n    public int maxSubarray(int[] nums) {\n        int best = 0, cur = 0;\n        for (int x : nums) {\n            cur = Math.max(0, cur + x);\n            best = Math.max(best, cur);\n        }\n        return best;\n    }\n}\n",
            "cpp": "#include <vector>\n#include <algorithm>\nusing namespace std;\nclass Solution {\npublic:\n    int maxSubarray(vector<int>& nums) {\n        int best = 0, cur = 0;\n        for (int x : nums) {\n            cur = max(0, cur + x);\n            best = max(best, cur);\n        }\n        return best;\n    }\n};\n",
        },
        "reference_solution": {
            "python": "def maxSubarray(nums):\n    best = cur = nums[0]\n    for x in nums[1:]:\n        cur = max(x, cur + x)\n        best = max(best, cur)\n    return best\n",
            "javascript": "function maxSubarray(nums) {\n  let best = nums[0], cur = nums[0];\n  for (let i = 1; i < nums.length; i++) {\n    cur = Math.max(nums[i], cur + nums[i]);\n    best = Math.max(best, cur);\n  }\n  return best;\n}\n",
            "java": "class Solution {\n    public int maxSubarray(int[] nums) {\n        int best = nums[0], cur = nums[0];\n        for (int i = 1; i < nums.length; i++) {\n            cur = Math.max(nums[i], cur + nums[i]);\n            best = Math.max(best, cur);\n        }\n        return best;\n    }\n}\n",
            "cpp": "#include <vector>\n#include <algorithm>\nusing namespace std;\nclass Solution {\npublic:\n    int maxSubarray(vector<int>& nums) {\n        int best = nums[0], cur = nums[0];\n        for (int i = 1; i < (int)nums.size(); i++) {\n            cur = max(nums[i], cur + nums[i]);\n            best = max(best, cur);\n        }\n        return best;\n    }\n};\n",
        },
        "bug_explanation": "Clamping `cur` and `best` at `0` allows an empty subarray, which wrongly returns `0` when every element is negative.",
        "fix_explanation": "Initialize `best = cur = nums[0]` and transition with `cur = max(x, cur + x)`.",
        "hints": [
            "What should `maxSubarray([-5, -2, -8])` return?",
        ],
        "test_cases": [
            {"input": [[-2, 1, -3, 4, -1, 2, 1, -5, 4]], "expected": 6, "hidden": False},
            {"input": [[-5, -2, -8]], "expected": -2, "hidden": True},
            {"input": [[-1]], "expected": -1, "hidden": True},
        ],
    },
    {
        "slug": "bh-mem-climb-stairs",
        "title": "Exponential Staircase Recursion",
        "difficulty": "Medium",
        "category": "Memory and Resource Errors",
        "description": "Count the number of distinct ways to climb `n` stairs taking 1 or 2 steps at a time. Naive recursion times out for `n = 40`.",
        "expected_behavior": "Return the number of distinct 1/2-step combinations summing to `n` in O(n) time.",
        "function_name": "climbStairs",
        "param_types": ["int"],
        "return_type": "int",
        "broken_code": {
            "python": "def climbStairs(n):\n    if n <= 2:\n        return max(1, n)\n    return climbStairs(n - 1) + climbStairs(n - 2)\n",
            "javascript": "function climbStairs(n) {\n  if (n <= 2) return Math.max(1, n);\n  return climbStairs(n - 1) + climbStairs(n - 2);\n}\n",
            "java": "class Solution {\n    public int climbStairs(int n) {\n        if (n <= 2) return Math.max(1, n);\n        return climbStairs(n - 1) + climbStairs(n - 2);\n    }\n}\n",
            "cpp": "class Solution {\npublic:\n    int climbStairs(int n) {\n        if (n <= 2) return n < 1 ? 1 : n;\n        return climbStairs(n - 1) + climbStairs(n - 2);\n    }\n};\n",
        },
        "reference_solution": {
            "python": "def climbStairs(n):\n    if n <= 1:\n        return 1\n    a, b = 1, 1\n    for _ in range(2, n + 1):\n        a, b = b, a + b\n    return b\n",
            "javascript": "function climbStairs(n) {\n  if (n <= 1) return 1;\n  let a = 1, b = 1;\n  for (let i = 2; i <= n; i++) {\n    const next = a + b;\n    a = b;\n    b = next;\n  }\n  return b;\n}\n",
            "java": "class Solution {\n    public int climbStairs(int n) {\n        if (n <= 1) return 1;\n        int a = 1, b = 1;\n        for (int i = 2; i <= n; i++) {\n            int next = a + b;\n            a = b;\n            b = next;\n        }\n        return b;\n    }\n}\n",
            "cpp": "class Solution {\npublic:\n    int climbStairs(int n) {\n        if (n <= 1) return 1;\n        int a = 1, b = 1;\n        for (int i = 2; i <= n; i++) {\n            int next = a + b;\n            a = b;\n            b = next;\n        }\n        return b;\n    }\n};\n",
        },
        "bug_explanation": "Unmemoized recursion takes O(2^n) time and exhausts the execution budget on `n = 40`.",
        "fix_explanation": "Replace recursion with an iterative O(n) rolling loop.",
        "hints": [
            "Each step only depends on the previous two totals.",
        ],
        "test_cases": [
            {"input": [5], "expected": 8, "hidden": False},
            {"input": [1], "expected": 1, "hidden": True},
            {"input": [44], "expected": 1134903170, "hidden": True},
        ],
    },
    {
        "slug": "bh-mem-tribonacci-steps",
        "title": "Exponential 3-Step Hop",
        "difficulty": "Hard",
        "category": "Memory and Resource Errors",
        "description": "Count the ways to reach step `n` taking 1, 2, or 3 steps at a time (`ways(0)=1, ways(1)=1, ways(2)=2`). Naive O(3^n) recursion times out on `n = 33`.",
        "expected_behavior": "Compute `ways(n)` in O(n) time and O(1) space.",
        "function_name": "countWays",
        "param_types": ["int"],
        "return_type": "int",
        "broken_code": {
            "python": "def countWays(n):\n    if n == 0 or n == 1:\n        return 1\n    if n == 2:\n        return 2\n    return countWays(n - 1) + countWays(n - 2) + countWays(n - 3)\n",
            "javascript": "function countWays(n) {\n  if (n <= 1) return 1;\n  if (n === 2) return 2;\n  return countWays(n - 1) + countWays(n - 2) + countWays(n - 3);\n}\n",
            "java": "class Solution {\n    public int countWays(int n) {\n        if (n <= 1) return 1;\n        if (n == 2) return 2;\n        return countWays(n - 1) + countWays(n - 2) + countWays(n - 3);\n    }\n}\n",
            "cpp": "class Solution {\npublic:\n    int countWays(int n) {\n        if (n <= 1) return 1;\n        if (n == 2) return 2;\n        return countWays(n - 1) + countWays(n - 2) + countWays(n - 3);\n    }\n};\n",
        },
        "reference_solution": {
            "python": "def countWays(n):\n    if n <= 1:\n        return 1\n    if n == 2:\n        return 2\n    a, b, c = 1, 1, 2\n    for _ in range(3, n + 1):\n        a, b, c = b, c, a + b + c\n    return c\n",
            "javascript": "function countWays(n) {\n  if (n <= 1) return 1;\n  if (n === 2) return 2;\n  let a = 1, b = 1, c = 2;\n  for (let i = 3; i <= n; i++) {\n    const next = a + b + c;\n    a = b; b = c; c = next;\n  }\n  return c;\n}\n",
            "java": "class Solution {\n    public int countWays(int n) {\n        if (n <= 1) return 1;\n        if (n == 2) return 2;\n        int a = 1, b = 1, c = 2;\n        for (int i = 3; i <= n; i++) {\n            int next = a + b + c;\n            a = b; b = c; c = next;\n        }\n        return c;\n    }\n}\n",
            "cpp": "class Solution {\npublic:\n    int countWays(int n) {\n        if (n <= 1) return 1;\n        if (n == 2) return 2;\n        int a = 1, b = 1, c = 2;\n        for (int i = 3; i <= n; i++) {\n            int next = a + b + c;\n            a = b; b = c; c = next;\n        }\n        return c;\n    }\n};\n",
        },
        "bug_explanation": "Unmemoized 3-way recursion takes O(3^n) time and times out on `n = 33`.",
        "fix_explanation": "Use three rolling variables `a, b, c` in a single loop.",
        "hints": [
            "Maintain the last 3 values iteratively instead of branching recursively.",
        ],
        "test_cases": [
            {"input": [4], "expected": 7, "hidden": False},
            {"input": [0], "expected": 1, "hidden": True},
            {"input": [35], "expected": 1132436852, "hidden": True},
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
    {
        "slug": "boss-bracket-depth-scorer",
        "title": "Boss: Broken Bracket Depth Scorer",
        "difficulty": "Medium",
        "category": "Edge-Case Errors",
        "description": (
            "Compute the nesting score of a parentheses string `s`: each matched pair `()` contributes `depth` points (where top-level `()` has depth `1`), "
            "and invalid/unbalanced strings must return `-1`. Empty string `\"\"` scores `0`. "
            "There are 3 bugs: wrong empty handling, ignoring negative depth underflow, and forgetting to check leftover unclosed `(`."
        ),
        "expected_behavior": "Return `0` for `\"\"`, `-1` if `s` is unbalanced, otherwise sum the nesting depth at each `)`.",
        "function_name": "bracketScore",
        "param_types": ["string"],
        "return_type": "int",
        "broken_code": {
            "python": (
                "def bracketScore(s):\n"
                "    # Bug 1: returns -1 for empty string\n"
                "    if not s:\n"
                "        return -1\n"
                "    depth = 0\n"
                "    score = 0\n"
                "    for ch in s:\n"
                "        if ch == '(':\n"
                "            depth += 1\n"
                "        elif ch == ')':\n"
                "            # Bug 2: does not reject depth == 0 before decrementing\n"
                "            score += depth\n"
                "            depth -= 1\n"
                "    # Bug 3: forgets to verify depth == 0 at end\n"
                "    return score\n"
            ),
            "javascript": (
                "function bracketScore(s) {\n"
                "  if (!s) return -1;\n"
                "  let depth = 0, score = 0;\n"
                "  for (const ch of s) {\n"
                "    if (ch === '(') depth++;\n"
                "    else if (ch === ')') {\n"
                "      score += depth;\n"
                "      depth--;\n"
                "    }\n"
                "  }\n"
                "  return score;\n"
                "}\n"
            ),
            "java": (
                "class Solution {\n"
                "    public int bracketScore(String s) {\n"
                "        if (s.isEmpty()) return -1;\n"
                "        int depth = 0, score = 0;\n"
                "        for (int i = 0; i < s.length(); i++) {\n"
                "            char ch = s.charAt(i);\n"
                "            if (ch == '(') depth++;\n"
                "            else if (ch == ')') { score += depth; depth--; }\n"
                "        }\n"
                "        return score;\n"
                "    }\n"
                "}\n"
            ),
            "cpp": (
                "#include <string>\nusing namespace std;\nclass Solution {\npublic:\n"
                "    int bracketScore(string s) {\n"
                "        if (s.empty()) return -1;\n"
                "        int depth = 0, score = 0;\n"
                "        for (char ch : s) {\n"
                "            if (ch == '(') depth++;\n"
                "            else if (ch == ')') { score += depth; depth--; }\n"
                "        }\n"
                "        return score;\n"
                "    }\n"
                "};\n"
            ),
        },
        "reference_solution": {
            "python": (
                "def bracketScore(s):\n"
                "    if not s:\n"
                "        return 0\n"
                "    depth = 0\n"
                "    score = 0\n"
                "    for ch in s:\n"
                "        if ch == '(':\n"
                "            depth += 1\n"
                "        elif ch == ')':\n"
                "            if depth == 0:\n"
                "                return -1\n"
                "            score += depth\n"
                "            depth -= 1\n"
                "    return score if depth == 0 else -1\n"
            ),
            "javascript": (
                "function bracketScore(s) {\n"
                "  if (!s) return 0;\n"
                "  let depth = 0, score = 0;\n"
                "  for (const ch of s) {\n"
                "    if (ch === '(') depth++;\n"
                "    else if (ch === ')') {\n"
                "      if (depth === 0) return -1;\n"
                "      score += depth;\n"
                "      depth--;\n"
                "    }\n"
                "  }\n"
                "  return depth === 0 ? score : -1;\n"
                "}\n"
            ),
            "java": (
                "class Solution {\n"
                "    public int bracketScore(String s) {\n"
                "        if (s.isEmpty()) return 0;\n"
                "        int depth = 0, score = 0;\n"
                "        for (int i = 0; i < s.length(); i++) {\n"
                "            char ch = s.charAt(i);\n"
                "            if (ch == '(') depth++;\n"
                "            else if (ch == ')') {\n"
                "                if (depth == 0) return -1;\n"
                "                score += depth;\n"
                "                depth--;\n"
                "            }\n"
                "        }\n"
                "        return depth == 0 ? score : -1;\n"
                "    }\n"
                "}\n"
            ),
            "cpp": (
                "#include <string>\nusing namespace std;\nclass Solution {\npublic:\n"
                "    int bracketScore(string s) {\n"
                "        if (s.empty()) return 0;\n"
                "        int depth = 0, score = 0;\n"
                "        for (char ch : s) {\n"
                "            if (ch == '(') depth++;\n"
                "            else if (ch == ')') {\n"
                "                if (depth == 0) return -1;\n"
                "                score += depth;\n"
                "                depth--;\n"
                "            }\n"
                "        }\n"
                "        return depth == 0 ? score : -1;\n"
                "    }\n"
                "};\n"
            ),
        },
        "bug_explanation": "Bug 1: Empty string returned `-1` instead of `0`. Bug 2: Unmatched `)` when `depth == 0` wasn't rejected. Bug 3: Unclosed `(` (`depth > 0` at end) wasn't rejected.",
        "fix_explanation": "Return `0` on empty string, return `-1` immediately if `depth == 0` on `)`, and return `-1` if `depth != 0` at the end.",
        "hints": [
            "Check empty string return value.",
            "Reject `)` when `depth == 0`.",
            "Ensure `depth == 0` after scanning all characters.",
        ],
        "test_cases": [
            {"input": ["(())()"], "expected": 4, "hidden": False},
            {"input": [""], "expected": 0, "hidden": True},
            {"input": [")("], "expected": -1, "hidden": True},
            {"input": ["((()"], "expected": -1, "hidden": True},
        ],
    },
    {
        "slug": "boss-stock-fee-trader",
        "title": "Boss: Transaction-Fee Stock Engine",
        "difficulty": "Hard",
        "category": "Algorithm Errors",
        "description": (
            "Given daily stock `prices` and a per-sale `fee` (clamp negative `fee` to `0`), return the maximum profit from any number of non-overlapping buy/sell trades. "
            "There are 3 bugs: empty array crash, negative fee not clamped, and a broken DP state update that uses mutated `cash` when updating `hold`."
        ),
        "expected_behavior": "Clamp `fee = max(0, fee)`, return `0` for `< 2` prices, and compute optimal profit via DP.",
        "function_name": "maxProfitFee",
        "param_types": ["int[]", "int"],
        "return_type": "int",
        "broken_code": {
            "python": (
                "def maxProfitFee(prices, fee):\n"
                "    # Bug 1: crashes on empty prices\n"
                "    cash = 0\n"
                "    hold = -prices[0]\n"
                "    for p in prices[1:]:\n"
                "        # Bug 2: mutates cash before updating hold\n"
                "        cash = max(cash, hold + p - fee)\n"
                "        hold = max(hold, cash - p)\n"
                "    return cash\n"
            ),
            "javascript": (
                "function maxProfitFee(prices, fee) {\n"
                "  let cash = 0, hold = -prices[0];\n"
                "  for (let i = 1; i < prices.length; i++) {\n"
                "    cash = Math.max(cash, hold + prices[i] - fee);\n"
                "    hold = Math.max(hold, cash - prices[i]);\n"
                "  }\n"
                "  return cash;\n"
                "}\n"
            ),
            "java": (
                "class Solution {\n"
                "    public int maxProfitFee(int[] prices, int fee) {\n"
                "        int cash = 0, hold = -prices[0];\n"
                "        for (int i = 1; i < prices.length; i++) {\n"
                "            cash = Math.max(cash, hold + prices[i] - fee);\n"
                "            hold = Math.max(hold, cash - prices[i]);\n"
                "        }\n"
                "        return cash;\n"
                "    }\n"
                "}\n"
            ),
            "cpp": (
                "#include <vector>\n#include <algorithm>\nusing namespace std;\nclass Solution {\npublic:\n"
                "    int maxProfitFee(vector<int>& prices, int fee) {\n"
                "        int cash = 0, hold = -prices[0];\n"
                "        for (int i = 1; i < (int)prices.size(); i++) {\n"
                "            cash = max(cash, hold + prices[i] - fee);\n"
                "            hold = max(hold, cash - prices[i]);\n"
                "        }\n"
                "        return cash;\n"
                "    }\n"
                "};\n"
            ),
        },
        "reference_solution": {
            "python": (
                "def maxProfitFee(prices, fee):\n"
                "    if len(prices) < 2:\n"
                "        return 0\n"
                "    fee = max(0, fee)\n"
                "    cash = 0\n"
                "    hold = -prices[0]\n"
                "    for p in prices[1:]:\n"
                "        prev_cash = cash\n"
                "        cash = max(cash, hold + p - fee)\n"
                "        hold = max(hold, prev_cash - p)\n"
                "    return cash\n"
            ),
            "javascript": (
                "function maxProfitFee(prices, fee) {\n"
                "  if (prices.length < 2) return 0;\n"
                "  fee = Math.max(0, fee);\n"
                "  let cash = 0, hold = -prices[0];\n"
                "  for (let i = 1; i < prices.length; i++) {\n"
                "    const prevCash = cash;\n"
                "    cash = Math.max(cash, hold + prices[i] - fee);\n"
                "    hold = Math.max(hold, prevCash - prices[i]);\n"
                "  }\n"
                "  return cash;\n"
                "}\n"
            ),
            "java": (
                "class Solution {\n"
                "    public int maxProfitFee(int[] prices, int fee) {\n"
                "        if (prices.length < 2) return 0;\n"
                "        fee = Math.max(0, fee);\n"
                "        int cash = 0, hold = -prices[0];\n"
                "        for (int i = 1; i < prices.length; i++) {\n"
                "            int prevCash = cash;\n"
                "            cash = Math.max(cash, hold + prices[i] - fee);\n"
                "            hold = Math.max(hold, prevCash - prices[i]);\n"
                "        }\n"
                "        return cash;\n"
                "    }\n"
                "}\n"
            ),
            "cpp": (
                "#include <vector>\n#include <algorithm>\nusing namespace std;\nclass Solution {\npublic:\n"
                "    int maxProfitFee(vector<int>& prices, int fee) {\n"
                "        if (prices.size() < 2) return 0;\n"
                "        fee = max(0, fee);\n"
                "        int cash = 0, hold = -prices[0];\n"
                "        for (int i = 1; i < (int)prices.size(); i++) {\n"
                "            int prevCash = cash;\n"
                "            cash = max(cash, hold + prices[i] - fee);\n"
                "            hold = max(hold, prevCash - prices[i]);\n"
                "        }\n"
                "        return cash;\n"
                "    }\n"
                "};\n"
            ),
        },
        "bug_explanation": "Bug 1: Empty `prices` crashes at `prices[0]`. Bug 2: Negative `fee` inflates profit. Bug 3: Updating `cash` before `hold` lets you sell and re-buy on the same day using already-updated `cash`.",
        "fix_explanation": "Return `0` if `len(prices) < 2`, clamp `fee = max(0, fee)`, and save `prev_cash` before updating `cash` and `hold`.",
        "hints": [
            "Guard `len(prices) < 2`.",
            "Clamp `fee` to `>= 0`.",
            "Use `prev_cash` when updating `hold`.",
        ],
        "test_cases": [
            {"input": [[1, 3, 2, 8, 4, 9], 2], "expected": 8, "hidden": False},
            {"input": [[], 2], "expected": 0, "hidden": True},
            {"input": [[1, 5], -3], "expected": 4, "hidden": True},
            {"input": [[1, 3, 7, 5, 10, 3], 3], "expected": 6, "hidden": True},
        ],
    },
]

