from __future__ import annotations

"""
Curated LeetCode-compatible problem catalogue for GOD'S ASSYLUM Code Battle.
Each problem includes public + hidden test cases, typed signatures for
Python, JavaScript, Java, and C++, and direct LeetCode reference links.
"""

TOPICS: list[str] = [
    "Arrays",
    "Strings",
    "Linked Lists",
    "Trees",
    "Graphs",
    "Dynamic Programming",
    "Greedy",
    "Sorting",
    "Searching",
    "Recursion",
    "Backtracking",
    "Stacks",
    "Queues",
    "Heaps",
    "SQL",
]

LANGUAGES: list[dict[str, str]] = [
    {"id": "python", "label": "Python 3"},
    {"id": "javascript", "label": "JavaScript (Node.js)"},
    {"id": "java", "label": "Java"},
    {"id": "cpp", "label": "C++ 17"},
]

PROBLEMS_CATALOGUE: list[dict] = [
    {
        "slug": "two-sum",
        "title": "Two Sum",
        "difficulty": "Easy",
        "topic": "Arrays",
        "leetcode_url": "https://leetcode.com/problems/two-sum/",
        "description": (
            "Given an array of integers `nums` and an integer `target`, return indices of the "
            "two numbers such that they add up to `target`.\n\n"
            "You may assume that each input would have exactly one solution, and you may not "
            "use the same element twice. Return the pair `[i, j]` with `i < j`."
        ),
        "examples": [
            {"input": "nums = [2, 7, 11, 15], target = 9", "output": "[0, 1]", "explanation": "nums[0] + nums[1] == 9."},
            {"input": "nums = [3, 2, 4], target = 6", "output": "[1, 2]", "explanation": "nums[1] + nums[2] == 6."},
        ],
        "constraints": [
            "2 <= nums.length <= 10^4",
            "-10^9 <= nums[i] <= 10^9",
            "Only one valid answer exists.",
        ],
        "function_name": "twoSum",
        "param_types": ["int[]", "int"],
        "return_type": "int[]",
        "starter_code": {
            "python": "def twoSum(nums: list[int], target: int) -> list[int]:\n    # Write your solution here\n    pass\n",
            "javascript": "function twoSum(nums, target) {\n  // Write your solution here\n}\n",
            "java": "class Solution {\n    public int[] twoSum(int[] nums, int target) {\n        // Write your solution here\n        return new int[]{};\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\n\nclass Solution {\npublic:\n    vector<int> twoSum(vector<int>& nums, int target) {\n        // Write your solution here\n        return {};\n    }\n};\n",
        },
        "test_cases": [
            {"input": [[2, 7, 11, 15], 9], "expected": [0, 1], "hidden": False},
            {"input": [[3, 2, 4], 6], "expected": [1, 2], "hidden": False},
            {"input": [[3, 3], 6], "expected": [0, 1], "hidden": True},
            {"input": [[-1, -2, -3, -4, -5], -8], "expected": [2, 4], "hidden": True},
            {"input": [[1, 5, 8, 12, 20], 25], "expected": [1, 4], "hidden": True},
        ],
    },
    {
        "slug": "valid-parentheses",
        "title": "Valid Parentheses",
        "difficulty": "Easy",
        "topic": "Stacks",
        "leetcode_url": "https://leetcode.com/problems/valid-parentheses/",
        "description": (
            "Given a string `s` containing just the characters `'('`, `')'`, `'{'`, `'}'`, `'['` and `']'`, "
            "determine if the input string is valid.\n\n"
            "An input string is valid if open brackets are closed by the same type of brackets in the correct order."
        ),
        "examples": [
            {"input": 's = "()"', "output": "true", "explanation": "Matching pair."},
            {"input": 's = "()[]{}"', "output": "true", "explanation": "All brackets properly closed."},
            {"input": 's = "(]"', "output": "false", "explanation": "Mismatched bracket types."},
        ],
        "constraints": ["1 <= s.length <= 10^4", "s consists of parentheses only '()[]{}'."],
        "function_name": "isValid",
        "param_types": ["string"],
        "return_type": "bool",
        "starter_code": {
            "python": "def isValid(s: str) -> bool:\n    pass\n",
            "javascript": "function isValid(s) {\n  // Write your solution here\n}\n",
            "java": "class Solution {\n    public boolean isValid(String s) {\n        return false;\n    }\n}\n",
            "cpp": "#include <string>\nusing namespace std;\n\nclass Solution {\npublic:\n    bool isValid(string s) {\n        return false;\n    }\n};\n",
        },
        "test_cases": [
            {"input": ["()"], "expected": True, "hidden": False},
            {"input": ["()[]{}"], "expected": True, "hidden": False},
            {"input": ["(]"], "expected": False, "hidden": False},
            {"input": ["([{}])"], "expected": True, "hidden": True},
            {"input": ["([)]"], "expected": False, "hidden": True},
            {"input": ["((("], "expected": False, "hidden": True},
        ],
    },
    {
        "slug": "valid-palindrome",
        "title": "Valid Palindrome",
        "difficulty": "Easy",
        "topic": "Strings",
        "leetcode_url": "https://leetcode.com/problems/valid-palindrome/",
        "description": (
            "A phrase is a palindrome if, after converting all uppercase letters into lowercase letters "
            "and removing all non-alphanumeric characters, it reads the same forward and backward.\n\n"
            "Given a string `s`, return `true` if it is a palindrome, or `false` otherwise."
        ),
        "examples": [
            {"input": 's = "A man, a plan, a canal: Panama"', "output": "true", "explanation": '"amanaplanacanalpanama" is a palindrome.'},
            {"input": 's = "race a car"', "output": "false", "explanation": '"raceacar" is not a palindrome.'},
        ],
        "constraints": ["1 <= s.length <= 2 * 10^5", "s consists only of printable ASCII characters."],
        "function_name": "isPalindrome",
        "param_types": ["string"],
        "return_type": "bool",
        "starter_code": {
            "python": "def isPalindrome(s: str) -> bool:\n    pass\n",
            "javascript": "function isPalindrome(s) {\n}\n",
            "java": "class Solution {\n    public boolean isPalindrome(String s) {\n        return false;\n    }\n}\n",
            "cpp": "#include <string>\nusing namespace std;\n\nclass Solution {\npublic:\n    bool isPalindrome(string s) {\n        return false;\n    }\n};\n",
        },
        "test_cases": [
            {"input": ["A man, a plan, a canal: Panama"], "expected": True, "hidden": False},
            {"input": ["race a car"], "expected": False, "hidden": False},
            {"input": [" "], "expected": True, "hidden": True},
            {"input": ["0P"], "expected": False, "hidden": True},
        ],
    },
    {
        "slug": "binary-search",
        "title": "Binary Search",
        "difficulty": "Easy",
        "topic": "Searching",
        "leetcode_url": "https://leetcode.com/problems/binary-search/",
        "description": (
            "Given an array of integers `nums` which is sorted in ascending order, and an integer `target`, "
            "write a function to search `target` in `nums`. If `target` exists, return its index. Otherwise, return `-1`."
        ),
        "examples": [
            {"input": "nums = [-1, 0, 3, 5, 9, 12], target = 9", "output": "4", "explanation": "9 exists at index 4."},
            {"input": "nums = [-1, 0, 3, 5, 9, 12], target = 2", "output": "-1", "explanation": "2 does not exist."},
        ],
        "constraints": ["1 <= nums.length <= 10^4", "All integers in nums are unique and sorted ascending."],
        "function_name": "search",
        "param_types": ["int[]", "int"],
        "return_type": "int",
        "starter_code": {
            "python": "def search(nums: list[int], target: int) -> int:\n    pass\n",
            "javascript": "function search(nums, target) {\n}\n",
            "java": "class Solution {\n    public int search(int[] nums, int target) {\n        return -1;\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\n\nclass Solution {\npublic:\n    int search(vector<int>& nums, int target) {\n        return -1;\n    }\n};\n",
        },
        "test_cases": [
            {"input": [[-1, 0, 3, 5, 9, 12], 9], "expected": 4, "hidden": False},
            {"input": [[-1, 0, 3, 5, 9, 12], 2], "expected": -1, "hidden": False},
            {"input": [[5], 5], "expected": 0, "hidden": True},
            {"input": [[1, 2, 3, 4, 5, 6], 1], "expected": 0, "hidden": True},
        ],
    },
    {
        "slug": "climbing-stairs",
        "title": "Climbing Stairs",
        "difficulty": "Easy",
        "topic": "Dynamic Programming",
        "leetcode_url": "https://leetcode.com/problems/climbing-stairs/",
        "description": (
            "You are climbing a staircase. It takes `n` steps to reach the top. "
            "Each time you can either climb 1 or 2 steps. In how many distinct ways can you climb to the top?"
        ),
        "examples": [
            {"input": "n = 2", "output": "2", "explanation": "1+1 or 2."},
            {"input": "n = 3", "output": "3", "explanation": "1+1+1, 1+2, or 2+1."},
        ],
        "constraints": ["1 <= n <= 45"],
        "function_name": "climbStairs",
        "param_types": ["int"],
        "return_type": "int",
        "starter_code": {
            "python": "def climbStairs(n: int) -> int:\n    pass\n",
            "javascript": "function climbStairs(n) {\n}\n",
            "java": "class Solution {\n    public int climbStairs(int n) {\n        return 0;\n    }\n}\n",
            "cpp": "class Solution {\npublic:\n    int climbStairs(int n) {\n        return 0;\n    }\n};\n",
        },
        "test_cases": [
            {"input": [2], "expected": 2, "hidden": False},
            {"input": [3], "expected": 3, "hidden": False},
            {"input": [1], "expected": 1, "hidden": True},
            {"input": [10], "expected": 89, "hidden": True},
            {"input": [30], "expected": 1346269, "hidden": True},
        ],
    },
    {
        "slug": "maximum-subarray",
        "title": "Maximum Subarray",
        "difficulty": "Medium",
        "topic": "Dynamic Programming",
        "leetcode_url": "https://leetcode.com/problems/maximum-subarray/",
        "description": (
            "Given an integer array `nums`, find the contiguous subarray with the largest sum, and return its sum."
        ),
        "examples": [
            {"input": "nums = [-2,1,-3,4,-1,2,1,-5,4]", "output": "6", "explanation": "The subarray [4,-1,2,1] has the largest sum 6."},
            {"input": "nums = [1]", "output": "1", "explanation": "Single element."},
        ],
        "constraints": ["1 <= nums.length <= 10^5", "-10^4 <= nums[i] <= 10^4"],
        "function_name": "maxSubArray",
        "param_types": ["int[]"],
        "return_type": "int",
        "starter_code": {
            "python": "def maxSubArray(nums: list[int]) -> int:\n    pass\n",
            "javascript": "function maxSubArray(nums) {\n}\n",
            "java": "class Solution {\n    public int maxSubArray(int[] nums) {\n        return 0;\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\n\nclass Solution {\npublic:\n    int maxSubArray(vector<int>& nums) {\n        return 0;\n    }\n};\n",
        },
        "test_cases": [
            {"input": [[-2, 1, -3, 4, -1, 2, 1, -5, 4]], "expected": 6, "hidden": False},
            {"input": [[1]], "expected": 1, "hidden": False},
            {"input": [[5, 4, -1, 7, 8]], "expected": 23, "hidden": True},
            {"input": [[-5, -2, -9]], "expected": -2, "hidden": True},
        ],
    },
    {
        "slug": "jump-game",
        "title": "Jump Game",
        "difficulty": "Medium",
        "topic": "Greedy",
        "leetcode_url": "https://leetcode.com/problems/jump-game/",
        "description": (
            "You are given an integer array `nums`. You are initially positioned at the array's first index, "
            "and each element in the array represents your maximum jump length at that position.\n\n"
            "Return `true` if you can reach the last index, or `false` otherwise."
        ),
        "examples": [
            {"input": "nums = [2,3,1,1,4]", "output": "true", "explanation": "Jump 1 step from index 0 to 1, then 3 steps to the last index."},
            {"input": "nums = [3,2,1,0,4]", "output": "false", "explanation": "You will always arrive at index 3."},
        ],
        "constraints": ["1 <= nums.length <= 10^4", "0 <= nums[i] <= 10^5"],
        "function_name": "canJump",
        "param_types": ["int[]"],
        "return_type": "bool",
        "starter_code": {
            "python": "def canJump(nums: list[int]) -> bool:\n    pass\n",
            "javascript": "function canJump(nums) {\n}\n",
            "java": "class Solution {\n    public boolean canJump(int[] nums) {\n        return false;\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\n\nclass Solution {\npublic:\n    bool canJump(vector<int>& nums) {\n        return false;\n    }\n};\n",
        },
        "test_cases": [
            {"input": [[2, 3, 1, 1, 4]], "expected": True, "hidden": False},
            {"input": [[3, 2, 1, 0, 4]], "expected": False, "hidden": False},
            {"input": [[0]], "expected": True, "hidden": True},
            {"input": [[2, 0, 0]], "expected": True, "hidden": True},
        ],
    },
    {
        "slug": "kth-largest-element-in-an-array",
        "title": "Kth Largest Element in an Array",
        "difficulty": "Medium",
        "topic": "Heaps",
        "leetcode_url": "https://leetcode.com/problems/kth-largest-element-in-an-array/",
        "description": (
            "Given an integer array `nums` and an integer `k`, return the `k`th largest element in the array.\n\n"
            "Note that it is the `k`th largest element in the sorted order, not the `k`th distinct element."
        ),
        "examples": [
            {"input": "nums = [3,2,1,5,6,4], k = 2", "output": "5", "explanation": "2nd largest is 5."},
            {"input": "nums = [3,2,3,1,2,4,5,5,6], k = 4", "output": "4", "explanation": "4th largest is 4."},
        ],
        "constraints": ["1 <= k <= nums.length <= 10^5", "-10^4 <= nums[i] <= 10^4"],
        "function_name": "findKthLargest",
        "param_types": ["int[]", "int"],
        "return_type": "int",
        "starter_code": {
            "python": "def findKthLargest(nums: list[int], k: int) -> int:\n    pass\n",
            "javascript": "function findKthLargest(nums, k) {\n}\n",
            "java": "class Solution {\n    public int findKthLargest(int[] nums, int k) {\n        return 0;\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\n\nclass Solution {\npublic:\n    int findKthLargest(vector<int>& nums, int k) {\n        return 0;\n    }\n};\n",
        },
        "test_cases": [
            {"input": [[3, 2, 1, 5, 6, 4], 2], "expected": 5, "hidden": False},
            {"input": [[3, 2, 3, 1, 2, 4, 5, 5, 6], 4], "expected": 4, "hidden": False},
            {"input": [[1], 1], "expected": 1, "hidden": True},
            {"input": [[-1, 2, 0], 2], "expected": 0, "hidden": True},
        ],
    },
    {
        "slug": "coin-change",
        "title": "Coin Change",
        "difficulty": "Medium",
        "topic": "Dynamic Programming",
        "leetcode_url": "https://leetcode.com/problems/coin-change/",
        "description": (
            "You are given an integer array `coins` representing coins of different denominations and an integer `amount` "
            "representing a total amount of money.\n\n"
            "Return the fewest number of coins that you need to make up that amount. If that amount cannot be made up, return `-1`."
        ),
        "examples": [
            {"input": "coins = [1, 2, 5], amount = 11", "output": "3", "explanation": "11 = 5 + 5 + 1."},
            {"input": "coins = [2], amount = 3", "output": "-1", "explanation": "Cannot form 3."},
        ],
        "constraints": ["1 <= coins.length <= 12", "0 <= amount <= 10^4"],
        "function_name": "coinChange",
        "param_types": ["int[]", "int"],
        "return_type": "int",
        "starter_code": {
            "python": "def coinChange(coins: list[int], amount: int) -> int:\n    pass\n",
            "javascript": "function coinChange(coins, amount) {\n}\n",
            "java": "class Solution {\n    public int coinChange(int[] coins, int amount) {\n        return -1;\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\n\nclass Solution {\npublic:\n    int coinChange(vector<int>& coins, int amount) {\n        return -1;\n    }\n};\n",
        },
        "test_cases": [
            {"input": [[1, 2, 5], 11], "expected": 3, "hidden": False},
            {"input": [[2], 3], "expected": -1, "hidden": False},
            {"input": [[1], 0], "expected": 0, "hidden": True},
            {"input": [[1, 3, 4, 5], 7], "expected": 2, "hidden": True},
        ],
    },
    {
        "slug": "trapping-rain-water",
        "title": "Trapping Rain Water",
        "difficulty": "Hard",
        "topic": "Arrays",
        "leetcode_url": "https://leetcode.com/problems/trapping-rain-water/",
        "description": (
            "Given `n` non-negative integers representing an elevation map where the width of each bar is 1, "
            "compute how much water it can trap after raining."
        ),
        "examples": [
            {"input": "height = [0,1,0,2,1,0,1,3,2,1,2,1]", "output": "6", "explanation": "6 units of rain water are trapped."},
            {"input": "height = [4,2,0,3,2,5]", "output": "9", "explanation": "9 units of rain water are trapped."},
        ],
        "constraints": ["1 <= height.length <= 2 * 10^4", "0 <= height[i] <= 10^5"],
        "function_name": "trap",
        "param_types": ["int[]"],
        "return_type": "int",
        "starter_code": {
            "python": "def trap(height: list[int]) -> int:\n    pass\n",
            "javascript": "function trap(height) {\n}\n",
            "java": "class Solution {\n    public int trap(int[] height) {\n        return 0;\n    }\n}\n",
            "cpp": "#include <vector>\nusing namespace std;\n\nclass Solution {\npublic:\n    int trap(vector<int>& height) {\n        return 0;\n    }\n};\n",
        },
        "test_cases": [
            {"input": [[0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1]], "expected": 6, "hidden": False},
            {"input": [[4, 2, 0, 3, 2, 5]], "expected": 9, "hidden": False},
            {"input": [[1, 2, 3, 4]], "expected": 0, "hidden": True},
            {"input": [[5, 0, 5]], "expected": 5, "hidden": True},
        ],
    },
    {
        "slug": "longest-valid-parentheses",
        "title": "Longest Valid Parentheses",
        "difficulty": "Hard",
        "topic": "Stacks",
        "leetcode_url": "https://leetcode.com/problems/longest-valid-parentheses/",
        "description": (
            "Given a string containing just the characters `'('` and `')'`, return the length of the "
            "longest valid (well-formed) parentheses substring."
        ),
        "examples": [
            {"input": 's = "(()"', "output": "2", "explanation": 'The longest valid parentheses substring is "()".'},
            {"input": 's = ")()())"', "output": "4", "explanation": 'The longest valid parentheses substring is "()()".'},
        ],
        "constraints": ["0 <= s.length <= 3 * 10^4", "s[i] is '(' or ')'."],
        "function_name": "longestValidParentheses",
        "param_types": ["string"],
        "return_type": "int",
        "starter_code": {
            "python": "def longestValidParentheses(s: str) -> int:\n    pass\n",
            "javascript": "function longestValidParentheses(s) {\n}\n",
            "java": "class Solution {\n    public int longestValidParentheses(String s) {\n        return 0;\n    }\n}\n",
            "cpp": "#include <string>\nusing namespace std;\n\nclass Solution {\npublic:\n    int longestValidParentheses(string s) {\n        return 0;\n    }\n};\n",
        },
        "test_cases": [
            {"input": ["(()"], "expected": 2, "hidden": False},
            {"input": [")()())"], "expected": 4, "hidden": False},
            {"input": [""], "expected": 0, "hidden": True},
            {"input": ["()(())"], "expected": 6, "hidden": True},
        ],
    },
    {
        "slug": "edit-distance",
        "title": "Edit Distance",
        "difficulty": "Hard",
        "topic": "Dynamic Programming",
        "leetcode_url": "https://leetcode.com/problems/edit-distance/",
        "description": (
            "Given two strings `word1` and `word2`, return the minimum number of operations required to convert `word1` to `word2`.\n\n"
            "You have the following three operations permitted on a word: Insert a character, Delete a character, or Replace a character."
        ),
        "examples": [
            {"input": 'word1 = "horse", word2 = "ros"', "output": "3", "explanation": "horse -> rorse -> rose -> ros."},
            {"input": 'word1 = "intention", word2 = "execution"', "output": "5", "explanation": "5 operations."},
        ],
        "constraints": ["0 <= word1.length, word2.length <= 500"],
        "function_name": "minDistance",
        "param_types": ["string", "string"],
        "return_type": "int",
        "starter_code": {
            "python": "def minDistance(word1: str, word2: str) -> int:\n    pass\n",
            "javascript": "function minDistance(word1, word2) {\n}\n",
            "java": "class Solution {\n    public int minDistance(String word1, String word2) {\n        return 0;\n    }\n}\n",
            "cpp": "#include <string>\nusing namespace std;\n\nclass Solution {\npublic:\n    int minDistance(string word1, string word2) {\n        return 0;\n    }\n};\n",
        },
        "test_cases": [
            {"input": ["horse", "ros"], "expected": 3, "hidden": False},
            {"input": ["intention", "execution"], "expected": 5, "hidden": False},
            {"input": ["", "abc"], "expected": 3, "hidden": True},
            {"input": ["same", "same"], "expected": 0, "hidden": True},
        ],
    },
]
