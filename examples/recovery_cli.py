import argparse
import json

from app.services.monitoring import find_stalled_tasks

from app.services.recovery import (
    redispatch_task,
    abandon_task
)


def main():

    parser = argparse.ArgumentParser()

    commands = parser.add_subparsers(
        dest="command",
        required=True
    )

    stalled = commands.add_parser("stalled")
    stalled.add_argument(
        "--minutes",
        type=int,
        default=5
    )

    redispatch = commands.add_parser("redispatch")
    redispatch.add_argument("task_id")

    abandon = commands.add_parser("abandon")
    abandon.add_argument("task_id")
    abandon.add_argument(
        "--confirm",
        action="store_true"
    )

    args = parser.parse_args()

    if args.command == "stalled":

        if args.minutes < 1:
            parser.error("Minutes must be positive")

        print(json.dumps(
            find_stalled_tasks(args.minutes),
            indent=2
        ))

    elif args.command == "redispatch":

        task_id = redispatch_task(args.task_id)
        print("Task redispatched:", task_id)

    elif args.command == "abandon":

        updated = abandon_task(
            args.task_id,
            confirmed=args.confirm
        )

        print("Task marked as failed:", updated)


if __name__ == "__main__":
    main()
