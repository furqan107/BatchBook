# GenAI acknowledgement: OpenAI Codex generated this implementation.
"""Single-site batch inventory. Each operation opens its own transaction."""

import csv
import sqlite3
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

DEFAULT = Path(__file__).with_name("batchbook-demo.db")
SAMPLE = DEFAULT.parent / "data" / "sample.db"


def name(value):
    """Normalise labels consistently for exact matches and substring queries."""
    label = " ".join(value.split()).casefold()
    if not 1 <= len(label) <= 40 or not label.isprintable():
        raise ValueError("Enter a printable label of 1 to 40 characters.")
    return label


def quantity(value):
    if not value.isdecimal() or not 1 <= int(value) <= 999999:
        raise ValueError("Units must be a whole number from 1 to 999999.")
    return int(value)


def day(value):
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("Use YYYY-MM-DD.")
    return value


COLUMNS = ("ID", "Item", "Units", "Expiry", "Status")
FILTERS = ("All batches", "Usable", "Due in 30 days", "Expired")


def due_soon(row, today=None):
    now = today or date.today()
    return now <= date.fromisoformat(row[3]) <= now + timedelta(days=30)


def summary(rows, today=None):
    """Count distinct items, batches, eligible units and batches due soon."""
    return (
        len({r[1] for r in rows}),
        len(rows),
        sum(r[2] for r in rows if r[4] == "Usable"),
        sum(due_soon(r, today) for r in rows),
    )


def view(
    rows, query="", status=FILTERS[0], sort="expiry", descending=False, today=None
):
    """Filter and sort a snapshot without changing stock allocation order."""
    term = " ".join(query.split()).casefold()
    index = [c.lower() for c in COLUMNS].index(sort)
    matches = [
        r
        for r in rows
        if term in r[1]
        and (
            status == FILTERS[0]
            or r[4] == status
            or (status == FILTERS[2] and due_soon(r, today))
        )
    ]
    return sorted(matches, key=lambda r: r[index], reverse=descending)


def export_csv(path, rows):
    """Create a new spreadsheet-readable file without overwriting existing data."""
    with open(path, "x", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(COLUMNS)
        for key, item, units, expiry, status in rows:
            if item.startswith(("=", "+", "-", "@")):
                item = "'" + item
            writer.writerow((key, item, units, expiry, status))


def load_examples(db, today):
    """Anchor example expiry dates to the first day of the demonstration."""
    with closing(
        sqlite3.connect(SAMPLE.resolve().as_uri() + "?mode=ro", uri=True)
    ) as sample:
        reference = sample.execute("SELECT reference_date FROM sample_info").fetchone()[
            0
        ]
        shift = today - date.fromisoformat(reference)
        rows = sample.execute("SELECT item, units, expiry FROM lots ORDER BY id")
        db.executemany(
            "INSERT INTO lots(item, units, expiry) VALUES(?,?,?)",
            (
                (item, units, (date.fromisoformat(expiry) + shift).isoformat())
                for item, units, expiry in rows
            ),
        )


def run(
    action,
    item="",
    units="",
    expiry="",
    batch="",
    path=DEFAULT,
    today=None,
    expected=None,
):
    """Return (feedback, visible rows). A failed operation rolls back all changes."""
    now = (today or date.today()).isoformat()
    target = Path(path).resolve()
    if target == SAMPLE.resolve():
        raise ValueError("Use a working copy of the sample database.")
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS lots(
            id INTEGER PRIMARY KEY AUTOINCREMENT, item TEXT NOT NULL,
            units INTEGER NOT NULL CHECK(units > 0), expiry TEXT NOT NULL)""")
        # Only the dedicated demo refills. Never mix examples into a working file.
        if (
            target == DEFAULT.resolve()
            and not db.execute("SELECT 1 FROM lots LIMIT 1").fetchone()
        ):
            load_examples(db, date.fromisoformat(now))
        message = "All batches"
        query = ""
        if action == "receive":
            if day(expiry) < now:
                raise ValueError("Cannot receive expired stock.")
            cur = db.execute(
                "INSERT INTO lots(item,units,expiry) VALUES(?,?,?)",
                (name(item), quantity(units), expiry),
            )
            message = f"Received batch {cur.lastrowid}."
        elif action == "issue":
            remaining = quantity(units)
            lots = db.execute(
                """SELECT id,units FROM lots WHERE item=? AND expiry>=?
                                 ORDER BY expiry,id""",
                (name(item), now),
            ).fetchall()
            taken = []
            for key, available in lots:
                amount = min(remaining, available)
                if amount == available:
                    db.execute("DELETE FROM lots WHERE id=?", (key,))
                else:
                    db.execute(
                        "UPDATE lots SET units=units-? WHERE id=?", (amount, key)
                    )
                taken.append(f"{amount} from #{key}")
                remaining -= amount
                if not remaining:
                    break
            if remaining:
                raise ValueError(f"Short by {remaining} usable units. Nothing issued.")
            message = "Issued " + ", ".join(taken)
        elif action in ("discard", "update"):
            if not batch.isdecimal() or not 0 < int(batch) < 2**63:
                raise ValueError("Enter a positive batch ID.")
            current = db.execute(
                "SELECT item,units,expiry FROM lots WHERE id=?", (int(batch),)
            ).fetchone()
            if current is None:
                raise ValueError("Batch not found.")
            if expected is not None and current != expected:
                raise ValueError("This batch changed. Refresh and select it again.")
            if action == "discard":
                db.execute("DELETE FROM lots WHERE id=?", (int(batch),))
                message = f"Discarded entire batch #{batch}."
            else:
                if day(expiry) < now and expiry != current[2]:
                    raise ValueError("A new expiry cannot be in the past.")
                db.execute(
                    "UPDATE lots SET item=?,units=?,expiry=? WHERE id=?",
                    (name(item), quantity(units), expiry, int(batch)),
                )
                message = f"Updated batch #{batch}."
        elif action == "search":
            query = name(item)
            message = f"Matches for {query}"
        elif action != "list":
            raise ValueError("Unknown action.")
        rows = db.execute(
            """SELECT id,item,units,expiry FROM lots
                             WHERE instr(item,?)>0 ORDER BY expiry,id""",
            (query,),
        )
        result = [(*row, "Expired" if row[3] < now else "Usable") for row in rows]
        return message, result
