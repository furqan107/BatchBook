# BatchBook

BatchBook tracks deliveries in a small storeroom. Each batch has an item name, quantity and expiry date. When you issue stock, BatchBook picks the earliest eligible expiry first. If the full request cannot be filled, every balance stays unchanged.

This repository brings the existing CSC-44102 Assessment 1 application into Git for Assessment 2. The import is organised by component. The repository name is Budget_Tracker, but the application manages stock.

## What you can do

| Action | Behaviour |
| --- | --- |
| Receive | Record a new delivery with its own batch ID. |
| List | View batches in expiry order, including expired stock. |
| Search | Find items by part of a name, ignoring case. |
| Issue | Allocate an exact item across eligible batches. Equal expiry dates use the lowest ID first. |
| Discard | Permanently remove a whole batch by ID. |

Both interfaces use the same Python logic and SQLite file. Changes save automatically.

## Install and run

Use Python 3 with SQLite support. The GUI and full tests need Tkinter and a graphical desktop. Tested with Python 3.14.8 on Windows. All dependencies are in the standard library. No pip installation is needed.

Clone the repository or use **Code → Download ZIP**, extract the archive and open a terminal in the folder containing the Python files. On Windows, open the folder in Explorer, type `powershell` in the address bar and press Enter.

```sh
git clone https://github.com/furqan107/Budget_Tracker.git
cd Budget_Tracker
```

Skip those two commands if you already have the files. Check Python and Tk below. Close the Tk test window before continuing. Substitute `py` on Windows or `python3` on macOS and Linux if needed.

```sh
python --version
python -m tkinter
```

If Tk is missing, install the Tcl/Tk support package for your Python interpreter. The command-line version can run without Tk.

## Start with sample stock

From the project folder, run either command. Both use the same local inventory.

```sh
python gui.py
python cli.py list
```

Running `python gui.py` opens seven example batches immediately. The CLI uses the same local demo. On first launch the dashboard shows six items, seven batches, 280 usable units and two batches due within 30 days. Flour is already expired. Try issuing 30 tea units. The earlier batch supplies 25 and the later batch supplies five, leaving 40.

Git includes the fictional records in `data/sample.db`. BatchBook copies them into `batchbook-demo.db` beside the program, adjusting dates to the day of initialisation. Edits persist between launches. If you remove every demo batch, refreshing or reopening restores the examples. For permanent inventory use a separate database.

**Existing users:** Your earlier stock.db stays intact. Open it with `python gui.py --db stock.db` or `python cli.py --db stock.db list`. A new custom filename starts empty and stays empty until you receive stock.

## Try the command line

Use a fresh practice filename. Choose future dates in the same order if the examples have expired. Put multi-word names in quotes.

```sh
python cli.py --help
python cli.py --db practice.db receive tea 8 2099-05-01
python cli.py --db practice.db receive tea 3 2099-04-01
python cli.py --db practice.db search TE
python cli.py --db practice.db issue tea 5
python cli.py --db practice.db list
```

The April delivery arrived second but expires first. Issuing five takes all three April units and two May units. Six May units remain.

## Continue in the GUI

```sh
python gui.py --db practice.db
```

1. Check that the table shows six units. Enter `tea` and `7`, then click **Issue earliest first**. A shortage of one should appear.
2. Click **Refresh**. The six units should still be there.
3. To receive another batch, fill in Item, Units and Expiry, then click **Receive** once. Each click creates a separate delivery.
4. Use **Search** with part of the item name. Select a row and choose **Discard selected** to see the confirmation. Choose **No** to keep it.

The command-line equivalent of disposal is `python cli.py --db practice.db discard 1`. It deletes immediately. Check the ID with list before using it. There is no undo.

## Inventory dashboard

The four totals cover all stock. Usable units exclude expired deliveries. Due within 30 days counts batches expiring from today through day 30 inclusive. Refresh with F5 after midnight or after making changes elsewhere.

- **Edit** by selecting a row, changing its fields and choosing **Update selected**. The batch keeps its ID. Clear resets the form. Receive always creates a separate batch.
- **Find** items by typing in the search box (Ctrl+F). Combine a partial name with a status filter. Show all clears both filters.
- **Sort** by clicking a column heading. Click again to reverse the order. Issuing always uses earliest expiry first, regardless of display order.
- **Export CSV** saves only the visible rows in display order. Choose a new filename. Existing files are protected. Keep exported inventory private.
- **Issue** uses the exact item and requested units across eligible batches. Selecting a row fills the form, but does not restrict allocation to that batch.

Equivalent terminal examples follow. Replace ID 1 with the intended batch before updating. Use the same --db option as the GUI if working on a practice file.

```sh
python cli.py summary
python cli.py list --status soon
python cli.py search tea --sort units --desc
python cli.py update 1 tea 45 2099-12-31
python cli.py export stock-report.csv --status usable --sort item
```

## Everyday use and data

Run `python cli.py list` or `python gui.py` without the practice option to use batchbook-demo.db beside inventory.py. Both create the database automatically. A relative --db path is resolved from the terminal's current folder. If balances differ, verify the file path and refresh the window.

Use 1 to 40 printable characters for an item and 1 to 999999 whole units per request. Enter dates as YYYY-MM-DD. A batch remains eligible through its expiry date according to the computer's local calendar. Check physical condition separately.

Back up the closed database before disposal. This version keeps current balances only. Git ignores local working databases. Keep personal records and assessment documents outside the public repository.

## Verify the application

```sh
python -m unittest -v
```

The 21 tests use temporary databases. They cover validation, expiry boundaries, allocation, rollback, persistence and communication between interfaces. A desktop session is required for the Tk test. Expect `OK` after the tests complete.

| File | Responsibility |
| --- | --- |
| data/sample.db | Seven fictional deliveries and their reference date |
| inventory.py | Validation, expiry ordering, allocation and SQLite transactions |
| cli.py | Command parsing and text output |
| gui.py | Tkinter form, table and feedback |
| test_inventory.py | Automated unit and integration checks |

## GenAI note

OpenAI Codex generated the original BatchBook implementation and tests, assisted with validation and fixes, and prepared the documentation and sample database integration. The initial component commits import an existing Assessment 1 project. Each Python file includes an acknowledgement.
