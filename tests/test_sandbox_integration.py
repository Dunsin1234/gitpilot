import os
import subprocess

import pytest

from app.services.sandbox import run_in_sandbox


pytestmark = pytest.mark.skipif(
    os.getenv("RUN_SANDBOX_TESTS") != "1",
    reason="Requires a running Docker engine"
)


def run_checks(checks):
    source = """
def add(a, b):
    return a + b
"""

    tests = """
import unittest
from candidate import add

class SecurityChecks(unittest.TestCase):
""" + checks + """

unittest.main(argv=["sandbox-tests"], verbosity=2)
"""

    return run_in_sandbox(source, tests)


def test_correct_execution():
    result = run_checks("""
    def test_add(self):
        self.assertEqual(add(2, 3), 5)
""")

    assert result["passed"] is True, result["output"]
    assert result["exit_code"] == 0


def test_failed_execution():
    result = run_checks("""
    def test_add(self):
        self.assertEqual(add(2, 3), 10)
""")

    assert result["passed"] is False
    assert result["status"] == "failed"
    assert "AssertionError" in result["output"]
    assert "Ran 1 test" in result["output"]


def test_non_root_user():
    result = run_checks("""
    def test_user(self):
        import os
        self.assertNotEqual(os.getuid(), 0)
""")

    assert result["passed"] is True, result["output"]


def test_read_only_filesystem():
    result = run_checks("""
    def test_filesystem(self):
        with self.assertRaises(OSError):
            with open("/tmp/gitpilot-test.txt", "w") as f:
                f.write("test")
""")

    assert result["passed"] is True, result["output"]


def test_capabilities_dropped():
    result = run_checks("""
    def test_capabilities(self):
        with open("/proc/self/status") as f:
            status = f.read()

        for line in status.splitlines():
            if line.startswith("CapEff:"):
                self.assertEqual(
                    int(line.split()[1], 16), 0
                )
                break
        else:
            self.fail("Capability field not found")
""")

    assert result["passed"] is True, result["output"]


def test_output_limit():
    result = run_in_sandbox(
        'print("x" * 30000)',
        ""
    )

    assert result["status"] == "output_limit"
    assert len(result["output"]) <= 16384


def test_execution_timeout():
    result = run_in_sandbox(
        "import time; time.sleep(60)",
        ""
    )

    assert result["status"] == "timeout"
    assert result["passed"] is False


def test_container_cleanup():
    result = subprocess.run(
        [
            "docker", "ps", "-aq",
            "--filter",
            "label=gitpilot.managed=true"
        ],
        capture_output=True,
        text=True,
        check=True
    )

    assert not result.stdout.strip()
