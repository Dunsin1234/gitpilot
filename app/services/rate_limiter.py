import os
import math
import time
import random

import redis


class RateLimiterUnavailable(RuntimeError):
    pass


class RateLimitTimeout(RuntimeError):
    pass


def acquire_slot(client, rpm, max_wait=75):
    if rpm <= 0:
        raise ValueError("RPM must be positive")

    interval_ms = math.ceil(60000 / rpm) + 100

    key = "devpilot:gemini:request-slot"

    deadline = time.monotonic() + max_wait

    while True:
        acquired = client.set(
            key,
            "reserved",
            nx=True,
            px=interval_ms
        )

        if acquired:
            return

        remaining = deadline - time.monotonic()

        if remaining <= 0:
            raise RateLimitTimeout(
                "Timed out waiting for Gemini request slot"
            )

        ttl = client.pttl(key)

        delay = max(0.05, ttl / 1000)
        delay += random.uniform(0.01, 0.1)

        time.sleep(min(delay, remaining))


def wait_for_permit():
    rpm = int(os.getenv("GEMINI_RPM_LIMIT", "0"))

    if rpm == 0:
        return

    if rpm < 0:
        raise ValueError("Invalid Gemini RPM limit")

    redis_url = os.getenv(
        "GEMINI_RATE_LIMIT_REDIS_URL",
        os.getenv(
            "CELERY_BROKER_URL",
            "redis://127.0.0.1:6380/0"
        )
    )

    client = redis.Redis.from_url(
        redis_url,
        socket_connect_timeout=2,
        socket_timeout=2
    )

    try:
        start = time.monotonic()

        acquire_slot(client, rpm)

        elapsed = time.monotonic() - start

        print(
            f"[RateLimiter] Permit acquired "
            f"after {elapsed:.2f}s",
            flush=True
        )

    except redis.exceptions.RedisError:
        raise RateLimiterUnavailable(
            "Shared Gemini rate limiter unavailable"
        ) from None

    finally:
        client.close()
