from __future__ import annotations

from evaluation.metrics import estimate_tokens
from llm.client import BaseLLMClient


CODE_TEMPLATES = {
    "two_sum": "def two_sum(nums, target):\n    seen = {}\n    for i, num in enumerate(nums):\n        need = target - num\n        if need in seen:\n            return [seen[need], i]\n        seen[num] = i\n    return []\n",
    "is_palindrome": "def is_palindrome(s):\n    cleaned = ''.join(ch.lower() for ch in s if ch.isalnum())\n    return cleaned == cleaned[::-1]\n",
    "factorial": "def factorial(n):\n    if n < 0:\n        raise ValueError('n must be non-negative')\n    result = 1\n    for value in range(2, n + 1):\n        result *= value\n    return result\n",
    "fibonacci": "def fibonacci(n):\n    if n < 0:\n        raise ValueError('n must be non-negative')\n    a, b = 0, 1\n    for _ in range(n):\n        a, b = b, a + b\n    return a\n",
    "reverse_string": "def reverse_string(s):\n    return s[::-1]\n",
    "count_vowels": "def count_vowels(s):\n    return sum(1 for ch in s.lower() if ch in set('aeiou'))\n",
    "remove_duplicates": "def remove_duplicates(nums):\n    seen = set()\n    result = []\n    for num in nums:\n        if num not in seen:\n            seen.add(num)\n            result.append(num)\n    return result\n",
    "binary_search": "def binary_search(nums, target):\n    left, right = 0, len(nums) - 1\n    while left <= right:\n        mid = (left + right) // 2\n        if nums[mid] == target:\n            return mid\n        if nums[mid] < target:\n            left = mid + 1\n        else:\n            right = mid - 1\n    return -1\n",
    "merge_sorted_lists": "def merge_sorted_lists(a, b):\n    i = j = 0\n    merged = []\n    while i < len(a) and j < len(b):\n        if a[i] <= b[j]:\n            merged.append(a[i])\n            i += 1\n        else:\n            merged.append(b[j])\n            j += 1\n    merged.extend(a[i:])\n    merged.extend(b[j:])\n    return merged\n",
    "max_subarray_sum": "def max_subarray_sum(nums):\n    if not nums:\n        return 0\n    best = current = nums[0]\n    for num in nums[1:]:\n        current = max(num, current + num)\n        best = max(best, current)\n    return best\n",
}


class MockClient(BaseLLMClient):
    model_name = "mock-rule-based"

    def _code_for_task(self, task: dict) -> str:
        return CODE_TEMPLATES.get(task.get("entry_point"), task.get("signature", "def solution():") + "\n    pass\n")

    def generate(self, role: str, prompt: str, task: dict, blackboard: dict) -> dict:
        code = self._code_for_task(task)
        if role in {"Coder", "Fixer"}:
            content = f"```python\n{code}```"
        elif role == "Tester":
            content = "Generated tests:\n```python\n" + "\n".join(task.get("tests", [])) + "\n```"
        elif role == "Reviewer":
            content = "Issues: none. Suggestions: keep the implementation concise."
        else:
            content = ""
        return {
            "content": content,
            "usage": {
                "prompt_tokens": estimate_tokens(prompt),
                "completion_tokens": estimate_tokens(content),
                "total_tokens": estimate_tokens(prompt) + estimate_tokens(content),
            },
            "model": self.model_name,
            "error": "",
        }
