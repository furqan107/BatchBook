# GenAI acknowledgement: OpenAI Codex generated this implementation.
"""Single-site batch inventory. Each operation opens its own transaction."""

import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

DEFAULT = Path(__file__).with_name("stock.db")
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


def run(action, item="", units="", expiry="", batch="", path=DEFAULT, today=None):
    """Return (feedback, visible rows). A failed operation rolls back all changes."""
    now = (today or date.today()).isoformat()
    target = Path(path).resolve()
    if target == SAMPLE.resolve():
        raise ValueError("Use a working copy of the sample database.")
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        # Check the schema inside the transaction so two first launches cannot
        # seed twice. An existing empty table means the user cleared the stock.
        existing = db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='lots'"
        ).fetchone()
        if not existing:
            db.execute("""CREATE TABLE lots(
                id INTEGER PRIMARY KEY AUTOINCREMENT, item TEXT NOT NULL,
                units INTEGER NOT NULL CHECK(units > 0), expiry TEXT NOT NULL)""")
            if target == DEFAULT.resolve():
                uri = SAMPLE.resolve().as_uri() + "?mode=ro"
                with closing(sqlite3.connect(uri, uri=True)) as sample:
                    db.executemany(
                        "INSERT INTO lots(id,item,units,expiry) VALUES(?,?,?,?)",
                        sample.execute("SELECT id,item,units,expiry FROM lots ORDER BY id"),
                    )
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
        elif action == "discard":
            if not batch.isdecimal() or not 0 < int(batch) < 2**63:
                raise ValueError("Enter a positive batch ID.")
            if not db.execute("DELETE FROM lots WHERE id=?", (int(batch),)).rowcount:
                raise ValueError("Batch not found.")
            message = f"Discarded entire batch #{batch}."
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
