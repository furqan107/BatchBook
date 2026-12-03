# GenAI acknowledgement: OpenAI Codex generated this implementation.
"""Command-line interface for BatchBook."""

import argparse
import sqlite3
from inventory import DEFAULT, COLUMNS, FILTERS, export_csv, run, summary, view


def main():
    parser = argparse.ArgumentParser(description="BatchBook stock control")
    parser.add_argument("--db", dest="path", default=DEFAULT)
    commands = parser.add_subparsers(dest="action", required=True)
    for action, fields in dict(
        receive=["item", "units", "expiry"],
        issue=["item", "units"],
        search=["item"],
        discard=["batch"],
        update=["batch", "item", "units", "expiry"],
        list=[],
        summary=[],
        export=["file"],
    ).items():
        command = commands.add_parser(action)
        for field in fields:
            command.add_argument(
                field,
                help={
                    "expiry": "YYYY-MM-DD",
                    "batch": "Batch ID (discard removes the whole batch)",
                }.get(field),
            )
        if action in ("list", "search", "export"):
            command.add_argument(
                "--status", choices=["all", "usable", "soon", "expired"], default="all"
            )
            command.add_argument(
                "--sort", choices=[c.lower() for c in COLUMNS], default="expiry"
            )
            command.add_argument("--desc", action="store_true")
        if action == "export":
            command.add_argument("--query", default="")
    args = vars(parser.parse_args())
    action = args["action"]
    try:
        status = FILTERS[
            ["all", "usable", "soon", "expired"].index(args.pop("status", "all"))
        ]
        sort = args.pop("sort", "expiry")
        desc = args.pop("desc", False)
        query = args.pop("query", "")
        filename = args.pop("file", None)
        if action in ("summary", "export"):
            args["action"] = "list"
        message, rows = run(**args)
        if action == "summary":
            for label, value in zip(
                ("Items", "Batches", "Usable units", "Due within 30 days"),
                summary(rows),
            ):
                print(f"{label}: {value}")
            return
        rows = view(rows, query, status, sort, desc)
        if action == "export":
            export_csv(filename, rows)
            print(f"Exported {len(rows)} batches to {filename}")
            return
    except (ValueError, sqlite3.Error, OSError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(message)
    print(f"{'ID':<6} {'Item':<40} {'Units':>7}   Expiry       Status")
    for key, item, units, expiry, status in rows:
        print(f"{key:<6} {item:<40} {units:>7}   {expiry}   {status}")
    if not rows:
        print("No matching batches.")


if __name__ == "__main__":
    main()
