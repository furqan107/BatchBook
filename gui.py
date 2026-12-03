# GenAI acknowledgement: OpenAI Codex generated this implementation.
"""Tk front end for BatchBook."""

import argparse
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from inventory import DEFAULT, run


class Window:
    """Keep display state here and delegate stock decisions to inventory.run."""

    def __init__(self, root, path=DEFAULT):
        self.path = path
        root.title("BatchBook | Stock control")
        root.geometry("920x550")
        root.minsize(740, 490)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", font=("Segoe UI", 11))
        style.configure("Treeview", rowheight=32, background="white")
        style.configure("Treeview.Heading", background="#d5e7e6")
        style.configure("TButton", padding=7)
        body = ttk.Frame(root, padding=22)
        body.pack(fill="both", expand=True)
        ttk.Label(
            body, text="BatchBook", font=("Segoe UI", 23, "bold"), foreground="#104957"
        ).pack(anchor="w")
        ttk.Label(
            body,
            text="Receive with all three fields. Issue by exact item and units. Search by part of a name.",
        ).pack(anchor="w", pady=8)
        form = ttk.Frame(body)
        form.pack(fill="x")
        self.fields = {}
        for i, (key, label) in enumerate(
            zip(("item", "units", "expiry"), ("Item", "Units", "Expiry (YYYY-MM-DD)"))
        ):
            form.columnconfigure(i, weight=1)
            ttk.Label(form, text=label).grid(row=0, column=i, sticky="w")
            entry = ttk.Entry(form, font=("Segoe UI", 12))
            entry.grid(row=1, column=i, sticky="ew", padx=(0, 10))
            self.fields[key] = entry
        bar = ttk.Frame(body)
        bar.pack(fill="x", pady=14)
        self.buttons = {}
        for key, label in [
            ("receive", "Receive"),
            ("issue", "Issue earliest first"),
            ("search", "Search"),
            ("list", "Show all / refresh"),
            ("discard", "Discard selected"),
        ]:
            button = ttk.Button(bar, text=label, command=lambda k=key: self.submit(k))
            button.pack(side="left", padx=(0, 7))
            self.buttons[key] = button
        self.status = ttk.Label(body, wraplength=680)
        self.status.pack(anchor="w", pady=(0, 10))
        table = ttk.Frame(body)
        table.pack(fill="both", expand=True)
        columns = ("ID", "Item", "Units", "Expiry", "Status")
        self.grid = ttk.Treeview(
            table, columns=columns, show="headings", selectmode="browse"
        )
        for col, width in zip(columns, (66, 330, 90, 145, 100)):
            self.grid.heading(col, text=col, anchor="w")
            self.grid.column(col, width=width)
        scroll = ttk.Scrollbar(table, command=self.grid.yview)
        scroll.pack(side="right", fill="y")
        self.grid.configure(yscrollcommand=scroll.set)
        self.grid.pack(fill="both", expand=True)
        self.grid.tag_configure("Expired", foreground="#a43220")
        self.submit("list")
        self.fields["item"].focus_set()

    def submit(self, action):
        """Refresh after success and keep the last view visible on rejection."""
        values = {k: v.get() for k, v in self.fields.items()}
        try:
            if action == "discard":
                selected = self.grid.selection()
                if not selected:
                    raise ValueError("Select a batch first.")
                values["batch"] = selected[0]
                if not messagebox.askyesno(
                    "Discard stock",
                    f"Permanently remove all units of batch #{selected[0]}?",
                ):
                    return
            message, rows = run(action, path=self.path, **values)
        except (ValueError, sqlite3.Error) as error:
            self.status.configure(
                text=f"{error}  Showing previous view.", foreground="#a43220"
            )
            return
        self.grid.delete(*self.grid.get_children())
        for row in rows:
            self.grid.insert("", "end", iid=str(row[0]), values=row, tags=(row[-1],))
        self.status.configure(
            text=f"{message}    |    Batches shown: {len(rows)}", foreground="#075d52"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default=DEFAULT)
    root = tk.Tk()
    Window(root, parser.parse_args().db)
    root.mainloop()
