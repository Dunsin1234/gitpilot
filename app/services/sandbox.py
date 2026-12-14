import os
import time
import uuid
import selectors
import subprocess


IMAGE = "python@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"
TIMEOUT = 30
MAX_OUTPUT = 16384
MAX_SOURCE_BYTES = 32000


def run_in_sandbox(source: str, test_code: str) -> dict:

    if (
        len(source.encode("utf-8"))
        + len(test_code.encode("utf-8"))
        > MAX_SOURCE_BYTES
    ):
        raise ValueError("Source code exceeds size limit")

    name = f"devpilot-{uuid.uuid4().hex[:12]}"

    runner = """
import sys
import types

module = types.ModuleType("candidate")

exec(
    compile(sys.argv[1], "candidate.py", "exec"),
    module.__dict__
)

sys.modules["candidate"] = module

test_module = types.ModuleType("__main__")

sys.modules["__main__"] = test_module

exec(
    compile(sys.argv[2], "test_candidate.py", "exec"),
    test_module.__dict__
)
"""

    command = [
        "docker", "create",
        "--name", name,
        "--label", "gitpilot.managed=true",
        "--label", "gitpilot.component=sandbox",
        "--init",
        "--ulimit", "nofile=256:256",
        "--ulimit", "core=0:0",
        "--pull", "never",
        "--network", "none",
        "--memory", "256m",
        "--memory-swap", "256m",
        "--cpus", "1",
        "--pids-limit", "64",
        "--read-only",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges:true",
        "--user", "65534:65534",
        "--log-driver", "none",
        IMAGE,
        "python", "-B", "-u", "-c",
        runner,
        source,
        test_code
    ]

    start = time.monotonic()
    output = bytearray()
    process = None
    created = False
    status = "failed"
    exit_code = None

    print(
        f"[Sandbox] Creating container: {name}",
        flush=True
    )

    try:

        subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True,
            timeout=20
        )

        created = True

        process = subprocess.Popen(
            ["docker", "start", "-a", name],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT
        )

        deadline = time.monotonic() + TIMEOUT

        with selectors.DefaultSelector() as selector:

            selector.register(
                process.stdout,
                selectors.EVENT_READ
            )

            while True:

                remaining = deadline - time.monotonic()

                if remaining <= 0:
                    status = "timeout"
                    break

                events = selector.select(remaining)

                if not events:
                    status = "timeout"
                    break

                chunk = os.read(
                    process.stdout.fileno(),
                    4096
                )

                if not chunk:

                    exit_code = process.wait(
                        timeout=max(
                            0.1,
                            deadline - time.monotonic()
                        )
                    )

                    status = (
                        "passed"
                        if exit_code == 0
                        else "failed"
                    )

                    break

                available = MAX_OUTPUT - len(output)

                output.extend(chunk[:available])

                if len(chunk) > available:
                    status = "output_limit"
                    break

    except subprocess.TimeoutExpired:
        status = "timeout"

    finally:

        if process is not None:

            if process.poll() is None:
                process.kill()
                process.wait()

            process.stdout.close()

        try:
            cleanup = subprocess.run(
                ["docker", "rm", "-f", name],
                capture_output=True,
                timeout=10
            )

            if created and cleanup.returncode != 0:
                raise RuntimeError(
                    f"Container cleanup failed: {name}"
                )

        except subprocess.TimeoutExpired as e:
            raise RuntimeError(
                f"Container cleanup timed out: {name}"
            ) from e

    return {
        "status": status,
        "passed": status == "passed",
        "exit_code": exit_code,
        "output": output.decode(
            "utf-8",
            errors="replace"
        ),
        "execution_time": round(
            time.monotonic() - start, 3
        )
    }
