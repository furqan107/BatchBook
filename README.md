# BatchBook

BatchBook tracks the quantity and expiry date of each delivery. If two deliveries of the same item expire on different dates, you can see how much is left in each batch. When you issue stock, the earliest expiry comes first.

## Run the application

Open a terminal in the folder containing `gui.py` and run the following command.

```sh
python gui.py
```

The first time you open BatchBook, the dashboard shows **7 sample batches across 6 items**. You can try every feature without entering any data first. Changes save automatically.

To view the same stock in the terminal, use this command.

```sh
python cli.py list
```

## Installation

You need Python 3 with SQLite support. The desktop window and the full test suite also need Tkinter. The project was tested on Windows with Python 3.14.8. There are no third-party Python packages to install.

### Download as a ZIP

1. On GitHub, select **Code → Download ZIP**.
2. Extract the ZIP into a folder where you can save files. On Windows, right-click the ZIP and select **Extract All**.
3. Open the extracted folder containing `gui.py`, `cli.py` and the `data` folder. Keep these files together.
4. On Windows, type `powershell` in the File Explorer address bar and press Enter.
5. Run `python gui.py`.

### Clone with Git

```sh
git clone https://github.com/furqan107/Budget_Tracker.git
cd Budget_Tracker
python gui.py
```

If your computer uses `py` on Windows or `python3` on macOS or Linux, substitute that command for `python` throughout this guide.

## Try the sample inventory

On a fresh installation, the dashboard shows 280 usable units and two batches due within 30 days. The flour has already expired, so it stays visible but cannot be issued.

1. Type `tea` in **Search**. The two tea deliveries contain 25 and 45 units.
2. Enter `tea` in **Item name** and `30` in **Units**. Leave the expiry field blank.
3. Click **Issue earliest first**. BatchBook takes all 25 units from the earlier delivery and 5 from the later one. The remaining tea balance is 40.
4. Try issuing 41 units of tea. The application reports a shortage of one and leaves the balance at 40.
5. Close the window and run `python cli.py search tea` to check the saved balance.

## Using the dashboard

| Task | What to do |
| --- | --- |
| Receive a delivery | Enter the item, units and expiry date. Click **Receive new batch** once. Every delivery gets its own ID. |
| Correct a batch | Select its row, change the fields and click **Update selected**. The ID stays the same. |
| Clear the form | Click **Clear** to empty the fields and deselect the row. |
| Find stock | Press **Ctrl+F** and type part of an item name. Use the dropdown to filter by expiry status. **Show all** clears the filters. |
| Sort the table | Click a column heading. Click it again to reverse the order. |
| Issue stock | Enter the exact item name and quantity. BatchBook can draw from several batches, even if you selected one row. |
| Discard a batch | Select the row, click **Discard selected** and confirm. This permanently removes the whole batch. |
| Export a report | Click **Export CSV** and choose a new filename. The export includes the visible rows in their current order. |
| Refresh the display | Press **F5** after making changes in the terminal or leaving the window open overnight. |

The dashboard totals cover the entire inventory, even when the table is filtered. Sorting the table does not change which batch is issued first. If two batches expire on the same day, the lower ID comes first.

Use whole quantities from 1 to 999999 and dates in `YYYY-MM-DD` format. A batch is eligible through its expiry date. The 30-day filter includes today and the following 30 days.

## Where the data is saved

| File | Purpose |
| --- | --- |
| `data/sample.db` | The seven example batches included in the repository. Keep this file in place. |
| `batchbook-demo.db` | The working demo database, created beside the Python files. Both interfaces use it by default. |
| `stock.db` | The inventory used by earlier versions, if you have one. Open it explicitly with the commands below. |

The demo sets the example dates relative to the day it loads them. Your edits persist between sessions. If you remove **every** demo batch, refreshing or reopening the demo restores the examples.

For your own stock, use a separate database. An existing file keeps its records. A new filename starts with an empty inventory and stays empty until you receive a delivery.

```sh
python gui.py --db stock.db
python cli.py --db stock.db list
```

Use the same file path in both commands. Relative paths start in the terminal's current folder. Close the application before copying a database for backup. Local working databases and CSV exports are ignored by Git.

## Command-line example

Use a new filename for this exercise so the first batch gets ID 1. Put `--db` before the action and use quotes around names containing spaces.

```sh
python cli.py --db trial.db receive "green tea" 8 2099-05-01
python cli.py --db trial.db receive "green tea" 3 2099-04-01
python cli.py --db trial.db search tea
python cli.py --db trial.db issue "green tea" 5
python cli.py --db trial.db summary
```

Six units should remain in the May batch. Open `python gui.py --db trial.db` to see the same result in the desktop window.

The following examples update the remaining batch, sort and filter the table, and export usable stock.

```sh
python cli.py --db trial.db update 1 "green tea" 7 2099-05-01
python cli.py --db trial.db list --sort units --desc
python cli.py --db trial.db list --status soon
python cli.py --db trial.db export trial-stock.csv --status usable --sort item
python cli.py --help
```

The terminal command `python cli.py --db trial.db discard 1` deletes batch 1 immediately. Check the ID before running it. There is no undo.

## Run the tests

Run the test suite from the project folder.

```sh
python -m unittest -v
```

The 21 tests use temporary databases. They cover input validation, expiry dates, allocation, rollback, editing, filtering, CSV export and data shared between the two interfaces. A successful run ends with `OK`.

## Troubleshooting

| Problem | What to check |
| --- | --- |
| Python cannot open gui.py | Extract the ZIP and open a terminal in the folder that contains the Python files. |
| The window does not open | Run `python --version` and `python -m tkinter`. The second command should open a test window. If it fails, install Tk support for your Python interpreter. |
| The table is empty | Click **Show all**. Check the database filename in the window title. Run `python gui.py` without extra arguments to open the demo. |
| The sample database cannot be opened | Check that `data/sample.db` is present and that the project folder is writable. |
| The two interfaces show different balances | Check that both are using the same database path, then press **F5** in the desktop window. |

## Source files

- `inventory.py` handles stock rules, validation, SQLite storage and CSV export.
- `gui.py` provides the Tkinter dashboard.
- `cli.py` handles terminal commands.
- `test_inventory.py` contains the automated tests.

## GenAI note

I used GenAI to validate my code and to help fix errors in a few places while developing the application. I checked everything myself and I am responsible for the submission. Each code file also has a short GenAI note at the top.