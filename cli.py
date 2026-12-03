# GenAI acknowledgement: OpenAI Codex generated this implementation.
"""Command-line interface for BatchBook."""

import argparse
import sqlite3
from inventory import DEFAULT, run


def main():
    parser = argparse.ArgumentParser(description="BatchBook stock control")
    parser.add_argument("--db", dest="path", default=DEFAULT)
    commands = parser.add_subparsers(dest="action", required=True)
    for action, fields in dict(
        receive=["item", "units", "expiry"],
        issue=["item", "units"],
        search=["item"],
        discard=["batch"],
        list=[],
    ).items():
        command = commands.add_parser(action)
        for field in fields:
            command.add_argument(
                field,
                help={
                    "expiry": "YYYY-MM-DD",
                    "batch": "ID of entire batch to permanently remove",
                }.get(field),
            )
    try:
        message, rows = run(**vars(parser.parse_args()))
    except (ValueError, sqlite3.Error) as error:
        parser.exit(1, f"Error: {error}\n")
    print(message)
    print(f"{'ID':<6} {'Item':<40} {'Units':>7}   Expiry       Status")
    for key, item, units, expiry, status in rows:
        print(f"{key:<6} {item:<40} {units:>7}   {expiry}   {status}")
    if not rows:
        print("No matching batches.")


if __name__ == "__main__":
    main()
