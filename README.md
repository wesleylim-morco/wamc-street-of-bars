# WAMC

WAMC is a Python desktop application built with Tkinter/CustomTkinter and a MySQL database.

## Requirements

- Python 3.10 or newer
- MySQL Server running locally
- The Python packages listed in `requirements.txt`

## 1. Open the Project Folder

Open a terminal in this folder:

```bash
cd /path/to/pii25-wamc
```

## 2. Create and Activate a Virtual Environment

Mac/Linux:

```bash
python3 -m venv venv
source venv/bin/activate
```

Windows:

```bash
python -m venv venv
venv\Scripts\activate
```

## 3. Install Dependencies

```bash
pip install -r requirements.txt
```

## 4. Import the Database

The recommended database file is:

```text
WAMC.sql
```

It creates and fills a MySQL database called `wamc`.

Import it with one of these options:

```bash
mysql -u root -p < WAMC.sql
```

If MySQL is running on port `3307`, use:

```bash
mysql -u root -p -P 3307 < WAMC.sql
```

You can also import `WAMC.sql` using MySQL Workbench.

## 5. Configure Database Login

The app reads database settings from environment variables in `Model/db.py`.

Default values:

```text
DB_HOST=localhost
DB_PORT=3307
DB_USER=root
DB_PASSWORD=
DB_NAME=WAMC
```

If your MySQL uses these same values and has no password, no extra setup is needed.

If your MySQL settings are different, set them before running the app.

Mac/Linux example:

```bash
export DB_HOST=localhost
export DB_PORT=3307
export DB_USER=root
export DB_PASSWORD=your_mysql_password
export DB_NAME=wamc
```

Windows PowerShell example:

```powershell
$env:DB_HOST="localhost"
$env:DB_PORT="3307"
$env:DB_USER="root"
$env:DB_PASSWORD="your_mysql_password"
$env:DB_NAME="wamc"
```

Note: the SQL import file creates the database as `wamc`. MySQL is often case-insensitive on Windows/macOS, but if login fails, set `DB_NAME=wamc`.

## 6. Run the Application

```bash
python main.py
```

On Mac/Linux, if `python` does not work, use:

```bash
python3 main.py
```

## Example Login Accounts

All seeded demo accounts use password:

```text
12345
```

Examples:

| Role | Email |
| --- | --- |
| Citizen | alex@gmail.com |
| Bar owner | chris@gmail.com |
| Police officer | albert@gmail.com |
| City council | wesley@gmail.com |

## Troubleshooting

- If the app says it cannot connect to MySQL, check that MySQL is running and that `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, and `DB_NAME` match your local setup.
- If importing the database fails because it already exists, use `WAMC.sql`; it drops and recreates the `wamc` database.
- If image or UI packages are missing, run `pip install -r requirements.txt` again inside the activated virtual environment.
