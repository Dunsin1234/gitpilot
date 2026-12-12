from pathlib import Path


def make_tests(function_name, checks):

    lines = [
        "import unittest",
        "import candidate",
        "",
        "class RegressionTests(unittest.TestCase):"
    ]

    for index, (args, expected) in enumerate(checks):

        lines.extend([
            f"    def test_case_{index}(self):",
            f"        result = candidate.{function_name}(*{args!r})",
            f"        self.assertEqual(result, {expected!r})",
            ""
        ])

    lines.extend([
        'if __name__ == "__main__":',
        '    unittest.main(argv=["checks"], verbosity=2)'
    ])

    return "\n".join(lines)


CASES = [
    {
        "name": "Shopping Cart",
        "path": "buggy_cart.py",

        "issue": (
            "Shopping cart totals include an unexpected "
            "$10 charge. Return the sum of item prices "
            "without an additional charge."
        ),

        "source": Path(
            "examples/buggy_cart.py"
        ).read_text(encoding="utf-8"),

        "tests": Path(
            "examples/cart_checks.py"
        ).read_text(encoding="utf-8"),

        "test_count": 6
    },

    {
        "name": "Binary Search",
        "path": "binary_search.py",

        "issue": (
            "Binary search sometimes fails to find an "
            "existing target, especially at the boundaries. "
            "Return its index in a sorted array of distinct "
            "integers, or -1 if it is absent."
        ),

        "source": """def binary_search(nums, target):
    left = 0
    right = len(nums) - 1

    while left < right:
        mid = (left + right) // 2

        if nums[mid] == target:
            return mid
        elif nums[mid] < target:
            left = mid + 1
        else:
            right = mid - 1

    return -1
""",

        "tests": make_tests("binary_search", [
            (([1, 3, 5, 7], 7), 3),
            (([1, 3, 5, 7], 1), 0),
            (([10], 10), 0),
            (([], 5), -1),
            (([1, 3, 5], 4), -1),
            (([1, 3, 5], 3), 1)
        ]),

        "test_count": 6
    },

    {
        "name": "Duplicate Removal",
        "path": "deduplicate.py",

        "issue": (
            "Removing duplicate values changes the order "
            "of elements. Preserve the first occurrence "
            "of each integer in the original input order."
        ),

        "source": """def remove_duplicates(nums):
    return sorted(set(nums))
""",

        "tests": make_tests("remove_duplicates", [
            (([3, 1, 3, 2, 1],), [3, 1, 2]),
            (([1, 1, 1],), [1]),
            (([],), []),
            (([5, 4, 3],), [5, 4, 3]),
            (([-1, 0, -1, 2],), [-1, 0, 2]),
            (([3],), [3])
        ]),

        "test_count": 6
    },

    {
        "name": "Merge Intervals",
        "path": "intervals.py",

        "issue": (
            "Overlapping closed intervals are not merged "
            "correctly when one interval contains another "
            "or when endpoints are equal. Return all merged "
            "intervals sorted by starting position."
        ),

        "source": """def merge_intervals(intervals):
    if not intervals:
        return []

    intervals = sorted(intervals)
    merged = [intervals[0][:]]

    for start, end in intervals[1:]:
        if start < merged[-1][1]:
            merged[-1][1] = end
        else:
            merged.append([start, end])

    return merged
""",

        "tests": make_tests("merge_intervals", [
            (([[1, 4], [4, 5]],), [[1, 5]]),
            (([[1, 10], [2, 3]],), [[1, 10]]),
            (([[1, 3], [2, 6]],), [[1, 6]]),
            (([[5, 7], [1, 2]],), [[1, 2], [5, 7]]),
            (([],), []),
            (([[1, 2], [3, 4]],), [[1, 2], [3, 4]])
        ]),

        "test_count": 6
    },

    {
        "name": "Average Calculation",
        "path": "statistics_utils.py",

        "issue": (
            "Calculating the average of an empty list "
            "raises an exception. Return 0 for empty "
            "input and the arithmetic mean otherwise."
        ),

        "source": """def average(nums):
    return sum(nums) / len(nums)
""",

        "tests": make_tests("average", [
            (([],), 0),
            (([1, 2, 3],), 2),
            (([5],), 5),
            (([-5, 5],), 0),
            (([1, 2],), 1.5),
            (([0, 0, 0],), 0)
        ]),

        "test_count": 6
    }
]
