# GenAI acknowledgement: OpenAI Codex generated this implementation.
"""BatchBook desktop inventory dashboard."""

import argparse
import sqlite3
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from inventory import (
    DEFAULT,
    COLUMNS,
    FILTERS,
    due_soon,
    export_csv,
    run,
    summary,
    view,
)

NAVY = "#152841"
INK = "#192e45"
MUTED = "#52677c"
TEAL = "#007765"
BG = "#eef3f7"
WHITE = "#ffffff"
RED = "#ae3438"
FONT = "Segoe UI"


def label(parent, text, size=10, color=INK, bold=False, **kw):
    return tk.Label(
        parent,
        text=text,
        bg=parent["bg"],
        fg=color,
        font=(FONT, size, "bold" if bold else "normal"),
        anchor="w",
        **kw,
    )


def button(parent, text, command, style="plain"):
    bg, fg, hover = {
        "plain": ("#edf2f7", INK, "#dbe6ef"),
        "primary": (TEAL, WHITE, "#005f51"),
        "dark": ("#29435f", WHITE, "#365875"),
        "danger": ("#fff0ed", RED, "#ffdfdb"),
    }[style]
    return tk.Button(
        parent,
        text=text,
        command=command,
        bg=bg,
        fg=fg,
        activebackground=hover,
        activeforeground=fg,
        font=(FONT, 10, "bold"),
        relief="flat",
        bd=0,
        padx=13,
        pady=7,
        cursor="hand2",
        takefocus=True,
    )


class Window:
    """Keep the full inventory snapshot separate from the filtered table."""

    def __init__(self, root, path=DEFAULT):
        self.root = root
        self.path = Path(path).resolve()
        self.rows = []
        self.visible = []
        self.sort = "expiry"
        self.desc = False
        self.fields = {}
        self.buttons = {}
        root.title(f"BatchBook   |   {self.path.name}")
        root.configure(bg=BG)
        root.geometry("1120x720")
        root.minsize(990, 700)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(
            "TEntry",
            padding=7,
            fieldbackground=WHITE,
            bordercolor="#c7d4df",
            lightcolor=WHITE,
            darkcolor=WHITE,
        )
        style.configure("TCombobox", padding=6)
        style.map("TCombobox", fieldbackground=[("readonly", WHITE)])
        style.configure(
            "Treeview",
            font=(FONT, 11),
            rowheight=39,
            background=WHITE,
            fieldbackground=WHITE,
            borderwidth=0,
        )
        style.configure(
            "Treeview.Heading",
            font=(FONT, 10, "bold"),
            foreground=MUTED,
            background="#edf3f7",
            padding=7,
            relief="flat",
        )
        style.map(
            "Treeview",
            background=[("selected", "#c9eee6")],
            foreground=[("selected", INK)],
        )
        header = tk.Frame(root, bg=NAVY, padx=24, pady=13)
        header.pack(fill="x")
        icon = tk.Canvas(header, width=41, height=41, bg=NAVY, highlightthickness=0)
        icon.pack(side="left", padx=(0, 10))
        icon.create_polygon(20, 2, 38, 11, 20, 20, 2, 11, fill="#88efce")
        icon.create_polygon(2, 14, 19, 23, 19, 40, 2, 31, fill="#43cba7")
        icon.create_polygon(22, 23, 38, 14, 38, 31, 22, 40, fill="#159e87")
        label(header, "BatchBook", 20, WHITE, True).pack(side="left")
        label(header, "   /   Inventory", 12, "#c2d1df").pack(side="left")
        button(header, "Export CSV", self.export, "dark").pack(side="right")
        self.buttons["list"] = button(
            header, "Refresh", lambda: self.submit("list"), "dark"
        )
        self.buttons["list"].pack(side="right", padx=10)
        footer = tk.Frame(root, bg=BG, padx=24, pady=10)
        footer.pack(side="bottom", fill="x")
        label(footer, self.path.name, 10, MUTED).pack(side="right")
        self.status = label(footer, "", 10, TEAL, wraplength=810, justify="left")
        self.status.pack(side="left")
        metrics = tk.Frame(root, bg=BG)
        metrics.pack(fill="x", padx=24, pady=18)
        self.metrics = []
        for i, (title, color) in enumerate(
            zip(
                (
                    "Distinct items",
                    "Total batches",
                    "Usable units",
                    "Due within 30 days",
                ),
                ("#4669bd", "#6759ac", TEAL, "#ad6007"),
            )
        ):
            metrics.columnconfigure(i, weight=1, uniform="metric")
            card = tk.Frame(metrics, bg=WHITE)
            card.grid(row=0, column=i, sticky="ew", padx=(0, 12 if i < 3 else 0))
            tk.Frame(card, bg=color, width=4).pack(side="left", fill="y")
            label(card, title, 10, MUTED, True).pack(fill="x", padx=15, pady=(9, 0))
            value = label(card, "–", 21, color, True)
            value.pack(fill="x", padx=15, pady=(0, 8))
            self.metrics.append(value)
        body = tk.Frame(root, bg=BG)
        body.pack(fill="both", expand=True, padx=24)
        form = tk.Frame(body, bg=WHITE, padx=19, pady=16)
        form.pack(side="left", fill="y", padx=(0, 16))
        self.heading = label(form, "Stock actions", 15, INK, True)
        self.heading.pack(fill="x")
        label(form, "Select a row to edit a batch.", 10, MUTED).pack(
            fill="x", pady=(1, 7)
        )
        for key, title in (
            ("item", "Item name"),
            ("units", "Units"),
            ("expiry", "Expiry   ·   YYYY-MM-DD"),
        ):
            label(form, title, 10, INK, True).pack(fill="x", pady=(6, 3))
            e = ttk.Entry(form, font=(FONT, 11), width=29)
            e.pack(fill="x")
            self.fields[key] = e
        for key, title, style in (
            ("receive", "+  Receive new batch", "primary"),
            ("issue", "Issue earliest first", "plain"),
        ):
            b = button(form, title, lambda k=key: self.submit(k), style)
            b.pack(fill="x", pady=(14 if key == "receive" else 7, 0))
            self.buttons[key] = b
        label(form, "Issue uses item and units only.", 9, MUTED).pack(
            fill="x", pady=(4, 9)
        )
        pair = tk.Frame(form, bg=WHITE)
        pair.pack(fill="x")
        self.buttons["update"] = button(
            pair, "Update selected", lambda: self.submit("update")
        )
        self.buttons["update"].pack(side="left", fill="x", expand=True)
        button(pair, "Clear", self.clear).pack(side="right", padx=(7, 0))
        panel = tk.Frame(body, bg=WHITE, padx=18, pady=16)
        panel.pack(side="left", fill="both", expand=True)
        top = tk.Frame(panel, bg=WHITE)
        top.pack(fill="x")
        label(top, "Stock batches", 15, INK, True).pack(side="left")
        self.count = label(top, "", 10, MUTED)
        self.count.pack(side="right")
        tools = tk.Frame(panel, bg=WHITE)
        tools.pack(fill="x", pady=(13, 14))
        self.query = tk.StringVar(root)
        self.filter = tk.StringVar(root, value=FILTERS[0])
        label(tools, "Search", 10, MUTED, True).pack(side="left", padx=(0, 7))
        self.search = ttk.Entry(
            tools, textvariable=self.query, font=(FONT, 11), width=14
        )
        self.search.pack(side="left", fill="x", expand=True)
        ttk.Combobox(
            tools,
            textvariable=self.filter,
            values=FILTERS,
            state="readonly",
            width=16,
            font=(FONT, 10),
        ).pack(side="left", padx=8)
        self.buttons["search"] = button(tools, "Show all", self.reset_view)
        self.buttons["search"].pack(side="left")
        bottom = tk.Frame(panel, bg=WHITE)
        bottom.pack(side="bottom", fill="x", pady=(10, 0))
        self.buttons["discard"] = button(
            bottom, "Discard selected", lambda: self.submit("discard"), "danger"
        )
        self.buttons["discard"].pack(side="right")
        label(bottom, "Click a column heading to sort.", 9, MUTED).pack(side="left")
        self.grid = ttk.Treeview(
            panel, columns=COLUMNS, show="headings", selectmode="browse", height=6
        )
        for col, width in zip(COLUMNS, (58, 210, 80, 128, 115)):
            self.grid.column(
                col, width=width, minwidth=46, anchor="w", stretch=col == "Item"
            )
        scroll = ttk.Scrollbar(panel, command=self.grid.yview)
        scroll.pack(side="right", fill="y")
        self.grid.configure(yscrollcommand=scroll.set)
        self.grid.pack(fill="both", expand=True)
        self.grid.tag_configure("stripe", background="#f5f8fb")
        self.grid.tag_configure("expired", foreground=RED)
        self.grid.tag_configure("soon", foreground="#985400")
        self.grid.bind("<<TreeviewSelect>>", self.select)
        self.query.trace_add("write", self.filter_changed)
        self.filter.trace_add("write", self.filter_changed)
        root.bind("<Control-f>", lambda event: self.search.focus_set())
        root.bind("<F5>", lambda event: self.submit("list"))
        self.submit("list")
        self.fields["item"].focus_set()

    def clear(self):
        self.grid.selection_remove(*self.grid.selection())
        for field in self.fields.values():
            field.delete(0, "end")
        self.heading.configure(text="Stock actions")
        self.fields["item"].focus_set()

    def select(self, event=None):
        selected = self.grid.selection()
        if not selected:
            self.heading.configure(text="Stock actions")
            return
        row = self.grid.item(selected[0], "values")
        self.heading.configure(text=f"Batch #{row[0]}")
        for field, value in zip(self.fields.values(), row[1:4]):
            field.delete(0, "end")
            field.insert(0, value)

    def filter_changed(self, *args):
        self.render()

    def reset_view(self):
        self.query.set("")
        self.filter.set(FILTERS[0])
        self.submit("list")

    def order(self, col):
        self.desc = not self.desc if self.sort == col else False
        self.sort = col
        self.render()

    def render(self):
        for widget, value in zip(self.metrics, summary(self.rows)):
            widget.configure(text=f"{value:,}")
        self.visible = view(
            self.rows, self.query.get(), self.filter.get(), self.sort, self.desc
        )
        for col in COLUMNS:
            suffix = (" ▼" if self.desc else " ▲") if col.lower() == self.sort else ""
            self.grid.heading(
                col,
                text=col + suffix,
                anchor="w",
                command=lambda c=col: self.order(c.lower()),
            )
        self.grid.delete(*self.grid.get_children())
        self.heading.configure(text="Stock actions")
        for i, row in enumerate(self.visible):
            tags = ["stripe"] if i % 2 else []
            if row[4] == "Expired":
                tags.append("expired")
            elif due_soon(row):
                tags.append("soon")
            display = (*row[:4], "Due soon") if "soon" in tags else row
            self.grid.insert("", "end", iid=str(row[0]), values=display, tags=tags)
        self.count.configure(text=f"{len(self.visible)} of {len(self.rows)} batches")

    def notify(self, text, error=False):
        self.status.configure(text=text, fg=RED if error else TEAL)

    def submit(self, action):
        values = {k: v.get() for k, v in self.fields.items()}
        try:
            if action in ("update", "discard"):
                selected = self.grid.selection()
                if not selected:
                    raise ValueError("Select a batch in the table first.")
                key = selected[0]
                values["batch"] = key
                old = next(row for row in self.rows if str(row[0]) == key)
                values["expected"] = old[1:4]
                if action == "discard" and not messagebox.askyesno(
                    "Discard stock",
                    f"Permanently remove all {old[2]} units of {old[1]} in batch #{key}?",
                    parent=self.root,
                ):
                    return
            message, self.rows = run(action, path=self.path, **values)
        except (ValueError, sqlite3.Error, OSError) as error:
            self.notify(str(error), True)
            return
        if action != "list":
            self.query.set("")
            self.filter.set(FILTERS[0])
        self.render()
        if action in ("discard", "update"):
            self.clear()
        self.notify(
            (
                "Demo stock. Changes save locally. Refresh an empty demo to reload examples."
                if self.path == DEFAULT.resolve()
                else "Inventory loaded. Changes save automatically."
            )
            if action == "list"
            else message
        )

    def export(self):
        path = filedialog.asksaveasfilename(
            parent=self.root,
            title="Export visible batches to a new file",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            confirmoverwrite=False,
        )
        if not path:
            return
        try:
            export_csv(path, self.visible)
        except FileExistsError:
            self.notify("That file already exists. Choose a new filename.", True)
        except OSError as error:
            self.notify(str(error), True)
        else:
            self.notify(f"Exported {len(self.visible)} batches to {Path(path).name}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default=DEFAULT)
    root = tk.Tk()
    Window(root, parser.parse_args().db)
    root.mainloop()
