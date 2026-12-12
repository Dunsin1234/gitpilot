from pathlib import Path

from app.services.sandbox import run_in_sandbox


def display_result(title, result):

    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)

    print(result["output"])

    print("Status:", result["status"])
    print("Exit code:", result["exit_code"])
    print("Execution time:", result["execution_time"])


def main():

    original = Path(
        "examples/buggy_cart.py"
    ).read_text(encoding="utf-8")

    tests = Path(
        "examples/cart_checks.py"
    ).read_text(encoding="utf-8")

    baseline = run_in_sandbox(
        original,
        tests
    )

    display_result(
        "ORIGINAL BUGGY CODE",
        baseline
    )

    corrected = original.replace(
        "return total + 10",
        "return total"
    )

    repaired = run_in_sandbox(
        corrected,
        tests
    )

    display_result(
        "CORRECTED CODE",
        repaired
    )


if __name__ == "__main__":
    main()
