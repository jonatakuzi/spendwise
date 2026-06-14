# SpendWise 💰

![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0-000000?logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-7952B3?logo=bootstrap&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

A full-stack personal expense tracker built with Flask, SQLite, and Chart.js. Features user authentication, CRUD expense management, an analytics dashboard with interactive charts, and CSV export.

---

## Features

- **Authentication** — Register/login with bcrypt-hashed passwords and session management
- **Expense CRUD** — Add, edit, and delete transactions with category tagging
- **Analytics Dashboard** — Doughnut chart (spending by category) and bar chart (monthly trends)
- **Filtering** — Filter expenses by category and date range
- **CSV Export** — Download all expense data as a spreadsheet-ready CSV
- **Responsive UI** — Bootstrap 5 layout that works on mobile and desktop

## Tech Stack

| Layer      | Technology                         |
|------------|------------------------------------|
| Backend    | Python 3, Flask 3, Werkzeug        |
| Database   | SQLite 3 (via `sqlite3` stdlib)    |
| Frontend   | Jinja2 templates, Bootstrap 5, Chart.js 4 |
| Auth       | `werkzeug.security` (PBKDF2-SHA256 hashing) |
| Testing    | pytest                             |

## Project Structure

```
spendwise/
├── app.py                  # Flask application — routes, auth, database layer
├── requirements.txt
├── test_app.py             # pytest test suite (auth, CRUD, export)
└── templates/
    ├── base.html           # Shared Bootstrap layout + navbar
    ├── login.html
    ├── register.html
    ├── dashboard.html      # Chart.js visualizations
    ├── expenses.html       # Filterable transaction table
    └── add_expense.html    # Add / edit form
```

## Getting Started

**1. Clone and install dependencies**
```bash
git clone https://github.com/jonatakuzi/spendwise.git
cd spendwise
pip install -r requirements.txt
```

**2. Run the app**
```bash
python app.py
```
Open `http://localhost:5000` — the SQLite database is created automatically on first run.

**3. (Optional) Configure via environment variables**
```bash
export SECRET_KEY="your-strong-secret-key"
export DATABASE="/path/to/expenses.db"
export PORT=8080
python app.py
```

## Running Tests

```bash
pip install pytest
pytest test_app.py -v
```

The test suite covers registration, login validation, authentication guards, expense CRUD, and CSV export.

## Database Schema

```sql
users (
    id       INTEGER PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    email    TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,           -- PBKDF2-SHA256 hash
    created  TEXT DEFAULT datetime('now')
)

expenses (
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER REFERENCES users(id) ON DELETE CASCADE,
    amount      REAL NOT NULL CHECK(amount > 0),
    category    TEXT NOT NULL,
    description TEXT,
    date        TEXT NOT NULL,
    created     TEXT DEFAULT datetime('now')
)
```

## Supported Expense Categories

Food · Transport · Housing · Entertainment · Healthcare · Shopping · Utilities · Other

## License

MIT — see [LICENSE](LICENSE) for details.
