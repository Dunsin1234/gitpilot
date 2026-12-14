import os

import redis

from fastapi import Depends, HTTPException

from app.security.auth import require_owner


WINDOW_SECONDS = 600

RATE_LIMIT_SCRIPT = """
local key = KEYS[1]
local limit = tonumber(ARGV[1])
local window = tonumber(ARGV[2])

local current = tonumber(
    redis.call('GET', key) or '0'
)

if current == 0 then
    redis.call('SET', key, 1, 'EX', window)
    return {1, window}
end

local ttl = redis.call('TTL', key)

if ttl < 0 then
    redis.call('EXPIRE', key, window)
    ttl = window
end

if current >= limit then
    return {0, math.max(ttl, 1)}
end

redis.call('INCR', key)

return {1, math.max(ttl, 1)}
"""


def reserve_budget(client, key, limit, window):
    allowed, retry_after = client.eval(
        RATE_LIMIT_SCRIPT,
        1,
        key,
        limit,
        window
    )

    return bool(allowed), int(retry_after)


def consume_budget(action, limit):
    redis_url = os.getenv(
        "CELERY_BROKER_URL",
        "redis://127.0.0.1:6380/0"
    )

    key = f"gitpilot:api:owner:{action}"

    client = None

    try:
        client = redis.Redis.from_url(
            redis_url,
            socket_connect_timeout=2,
            socket_timeout=2
        )

        allowed, retry_after = reserve_budget(
            client,
            key,
            limit,
            WINDOW_SECONDS
        )

    except redis.exceptions.RedisError:
        raise HTTPException(
            status_code=503,
            detail="Request admission service unavailable"
        ) from None

    finally:
        if client is not None:
            client.close()

    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Application request limit exceeded",
            headers={
                "Retry-After": str(retry_after)
            }
        )


def configured_limit(name, default):
    try:
        value = int(os.getenv(name, str(default)))

        if value <= 0:
            raise ValueError

        return value

    except ValueError:
        raise HTTPException(
            status_code=503,
            detail="Invalid request limit configuration"
        ) from None


def require_repair_budget(
    identity=Depends(require_owner)
):
    consume_budget(
        "repairs",
        configured_limit(
            "GITPILOT_REPAIR_LIMIT", 10
        )
    )


def require_analysis_budget(
    identity=Depends(require_owner)
):
    consume_budget(
        "analysis",
        configured_limit(
            "GITPILOT_ANALYSIS_LIMIT", 3
        )
    )
