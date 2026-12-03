# GenAI acknowledgement: OpenAI Codex generated these tests.
"""Run with python -m unittest -v from the application directory."""

import subprocess
import sys
import tempfile
import tkinter as tk
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
from gui import Window
from inventory import SAMPLE, run, view, summary, export_csv


class Checks(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "test.db"

    def call(self, action, item="", units="", expiry="", **extra):
        return run(
            action,
            item,
            units,
            expiry,
            path=self.path,
            today=extra.pop("today", date(2030, 1, 1)),
            **extra
        )[1]

    def test_default_demo_preserves_edits_and_refills_when_empty(self):
        with patch("inventory.DEFAULT", self.path):
            rows = self.call("list")
            self.assertEqual(summary(rows, date(2030, 1, 1)), (6, 7, 280, 2))
            self.assertEqual(self.call("list"), rows)
            self.assertIn(
                "25 from #5, 5 from #3",
                run("issue", "tea", "30", path=self.path, today=date(2030, 1, 1))[0],
            )
            self.assertEqual(self.call("search", "tea")[0][2], 40)
            for row in self.call("list"):
                self.call("discard", batch=str(row[0]))
            self.assertEqual(len(self.call("list")), 7)

    def test_demo_dates_follow_first_launch_only(self):
        with patch("inventory.DEFAULT", self.path):
            start = date(2045, 5, 1)
            rows = self.call("list", today=start)
            self.assertEqual(summary(rows, start), (6, 7, 280, 2))
            later = self.call("list", today=date(2045, 6, 1))
            self.assertEqual([r[3] for r in rows], [r[3] for r in later])
            self.assertEqual(sum(r[4] == "Expired" for r in later), 3)

    def test_existing_default_is_preserved(self):
        original = self.call("receive", "rice", "7", "2031-01-01")
        with patch("inventory.DEFAULT", self.path):
            self.assertEqual(self.call("list"), original)

    def test_template_cannot_be_modified_through_app(self):
        with self.assertRaisesRegex(ValueError, "working copy"):
            run("discard", batch="1", path=SAMPLE)

    def test_empty(self):
        self.assertEqual(self.call("list"), [])

    def test_search(self):
        self.call("receive", "  Red  Tea ", "2", "2030-01-01")
        self.assertEqual(
            self.call("search", "ED T"), [(1, "red tea", 2, "2030-01-01", "Usable")]
        )
        self.assertEqual(self.call("search", "milk"), [])

    def test_split(self):
        self.call("receive", "tea", "8", "2031-01-01")
        self.call("receive", "tea", "3", "2030-01-01")
        self.assertEqual(
            self.call("issue", "TEA", "5"), [(1, "tea", 6, "2031-01-01", "Usable")]
        )

    def test_tie(self):
        for _ in range(2):
            self.call("receive", "tea", "1", "2030-01-01")
        self.assertEqual(self.call("issue", "tea", "1")[0][0], 2)
        self.assertEqual(self.call("issue", "tea", "1"), [])

    def test_expired(self):
        self.call("receive", "tea", "2", "2030-01-01")
        later = date(2030, 1, 2)
        with self.assertRaises(ValueError):
            self.call("issue", "tea", "1", today=later)
        self.assertEqual(self.call("list", today=later)[0][-1], "Expired")

    def test_rollback(self):
        self.call("receive", "tea", "2", "2030-01-01")
        before = self.call("receive", "tea", "3", "2030-02-01")
        with self.assertRaisesRegex(ValueError, "Short by 1"):
            self.call("issue", "tea", "6")
        self.assertEqual(self.call("list"), before)

    def test_validation(self):
        for item, n, d in [
            (" ", "2", "2030-01-01"),
            ("x" * 41, "1", "2030-01-01"),
            ("x", "1", "2030-02-30"),
            ("x", "1", "2029-12-31"),
            ("x", "1", "20300101"),
        ] + [("x", v, "2030-01-01") for v in ("0", "-1", "1.5", "1000000")]:
            with self.subTest(item=item, n=n, d=d), self.assertRaises(ValueError):
                self.call("receive", item, n, d)
        self.assertEqual(self.call("list"), [])

    def test_maximum(self):
        self.assertEqual(
            self.call("receive", "x" * 40, "999999", "2030-01-01")[0][2], 999999
        )

    def test_discard(self):
        self.call("receive", "tea", "1", "2030-01-01")
        self.assertEqual(self.call("discard", batch="1"), [])
        with self.assertRaises(ValueError):
            self.call("discard", batch="1")

    def test_filter_boundaries_and_totals(self):
        rows = [
            (1, "tea", 2, "2029-12-31", "Expired"),
            (2, "tea", 5, "2030-01-01", "Usable"),
            (3, "milk", 12, "2030-01-31", "Usable"),
            (4, "rice", 7, "2030-02-01", "Usable"),
        ]
        today = date(2030, 1, 1)
        self.assertEqual(summary(rows, today), (3, 4, 24, 2))
        self.assertEqual(view(rows, status="Due in 30 days", today=today), rows[1:3])
        self.assertEqual(view(rows, "TE", status="Expired"), rows[:1])
        self.assertEqual(
            [r[2] for r in view(rows, sort="units", descending=True)], [12, 7, 5, 2]
        )

    def test_update_and_stale_selection(self):
        self.call("receive", "tea", "3", "2031-01-01")
        updated = self.call("update", "coffee", "5", "2032-01-01", batch="1")
        self.assertEqual(updated[0][:4], (1, "coffee", 5, "2032-01-01"))
        for action in ("update", "discard"):
            with self.assertRaisesRegex(ValueError, "changed"):
                run(
                    action, batch="1", path=self.path, expected=("tea", 3, "2031-01-01")
                )
        with self.assertRaises(ValueError):
            self.call("update", "coffee", "0", "2032-01-01", batch="1")
        self.assertEqual(self.call("list"), updated)

    def test_export_protects_existing_files(self):
        target = self.path.with_suffix(".csv")
        rows = self.call("receive", "=1+1", "3", "2031-01-01")
        export_csv(target, rows)
        with self.assertRaises(FileExistsError):
            export_csv(target, [])
        self.assertIn("'=1+1", target.read_text(encoding="utf-8-sig"))

    def test_cli_dashboard_actions(self):
        self.cli("receive", "tea", "4", "2099-01-01")
        self.assertEqual(
            self.cli("update", "1", "coffee", "7", "2099-02-01").returncode, 0
        )
        self.assertIn("Usable units: 7", self.cli("summary").stdout)
        self.assertIn(
            "coffee",
            self.cli("list", "--status", "usable", "--sort", "units", "--desc").stdout,
        )
        target = self.path.with_suffix(".csv")
        self.assertEqual(
            self.cli("export", str(target), "--query", "COF").returncode, 0
        )
        self.assertIn("coffee", target.read_text(encoding="utf-8-sig"))

    def test_gui_edit_filter_and_export(self):
        self.cli("receive", "tea", "4", "2099-01-01")
        root = tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        app = Window(root, self.path)
        app.grid.selection_set("1")
        root.update()
        self.assertEqual(app.fields["item"].get(), "tea")
        app.fields["units"].delete(0, "end")
        app.fields["units"].insert(0, "9")
        app.buttons["update"].invoke()
        self.assertEqual(app.metrics[2]["text"], "9")
        app.query.set("milk")
        self.assertEqual(app.visible, [])
        app.query.set("TE")
        self.assertEqual(len(app.visible), 1)
        target = self.path.with_suffix(".csv")
        with patch("gui.filedialog.asksaveasfilename", return_value=str(target)):
            app.export()
        self.assertIn("tea,9", target.read_text(encoding="utf-8-sig"))

    def test_bad_file(self):
        import sqlite3

        self.path.write_bytes(b"invalid database contents" * 10)
        with self.assertRaises(sqlite3.DatabaseError):
            self.call("list")

    def cli(self, *args):
        return subprocess.run(
            [
                sys.executable,
                str(Path(__file__).with_name("cli.py")),
                "--db",
                str(self.path),
                *args,
            ],
            capture_output=True,
            text=True,
        )

    def test_cli(self):
        self.assertEqual(self.cli("receive", "tea", "5", "2099-01-01").returncode, 0)
        self.assertIn("tea", self.cli("search", "TE").stdout)
        self.assertEqual(self.cli("issue", "tea", "6").returncode, 1)
        self.assertIn("Issued 2", self.cli("issue", "tea", "2").stdout)
        self.assertIn("No matching", self.cli("discard", "1").stdout)

    def test_gui_and_cli(self):
        root = tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        app = Window(root, self.path)
        for key, value in zip(("item", "units", "expiry"), ("tea", "3", "2099-01-01")):
            app.fields[key].insert(0, value)
        app.buttons["receive"].invoke()
        self.assertIn("tea", self.cli("list").stdout)
        self.cli("issue", "tea", "1")
        app.buttons["search"].invoke()
        self.assertEqual(app.grid.item("1", "values")[2], "2")
        app.buttons["issue"].invoke()
        self.assertIn("Short by 1", app.status["text"])
        app.fields["units"].delete(0, "end")
        app.fields["units"].insert(0, "1")
        app.buttons["issue"].invoke()
        self.assertEqual(app.grid.item("1", "values")[2], "1")
        app.grid.selection_set("1")
        with patch("gui.messagebox.askyesno", side_effect=[False, True]):
            app.buttons["discard"].invoke()
            self.assertTrue(app.grid.exists("1"))
            app.buttons["discard"].invoke()
        app.buttons["list"].invoke()
        self.assertEqual(app.grid.get_children(), ())
