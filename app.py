"""
SpendWise — Personal Expense Tracker
A full-stack Flask web application with user authentication, expense CRUD,
spending analytics, and CSV export.

Usage:
    pip install -r requirements.txt
    python app.py

Environment variables (optional):
    SECRET_KEY  — Flask session secret (default: dev key)
    DATABASE    — SQLite database path (default: spendwise.db)
    PORT        — Server port (default: 5000)
"""

from flask import (
    Flask, render_template, request, session,
    redirect, url_for, flash, make_response
)
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3, os, csv, io, json
from datetime import datetime, date
from functools import wraps
from collections import defaultdict

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-change-this-in-production")
DB_PATH = os.environ.get("DATABASE", "spendwise.db")

CATEGORIES = [
    "Food", "Transport", "Housing", "Entertainment",
    "Healthcare", "Shopping", "Utilities", "Other"
]

CATEGORY_COLORS = [
    "#198754", "#0d6efd", "#ffc107", "#dc3545",
    "#6f42c1", "#fd7e14", "#20c997", "#6c757d"
]


# ── Database helpers ──────────────────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create tables if they don't exist."""
    with get_db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT    NOT NULL UNIQUE,
                email    TEXT    NOT NULL UNIQUE,
                password TEXT    NOT NULL,
                created  TEXT    NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS expenses (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                amount      REAL    NOT NULL CHECK(amount > 0),
                category    TEXT    NOT NULL,
                description TEXT,
                date        TEXT    NOT NULL,
                created     TEXT    NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_expenses_user ON expenses(user_id);
            CREATE INDEX IF NOT EXISTS idx_expenses_date ON expenses(date);
        """)


# ── Auth decorator ────────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


# ── Auth routes ───────────────────────────────────────────────────────────────

@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email    = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm  = request.form.get("confirm", "")

        if not all([username, email, password, confirm]):
            flash("All fields are required.", "danger")
        elif password != confirm:
            flash("Passwords do not match.", "danger")
        elif len(password) < 8:
            flash("Password must be at least 8 characters.", "danger")
        else:
            try:
                with get_db() as conn:
                    conn.execute(
                        "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                        (username, email, generate_password_hash(password))
                    )
                flash("Account created! Please log in.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("Username or email already in use.", "danger")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email    = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        with get_db() as conn:
            user = conn.execute(
                "SELECT * FROM users WHERE email = ?", (email,)
            ).fetchone()
        if user and check_password_hash(user["password"], password):
            session["user_id"]  = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ── Dashboard ─────────────────────────────────────────────────────────────────

@app.route("/dashboard")
@login_required
def dashboard():
    with get_db() as conn:
        expenses = conn.execute(
            "SELECT * FROM expenses WHERE user_id = ? ORDER BY date DESC",
            (session["user_id"],)
        ).fetchall()

    # Aggregate by category
    by_cat = defaultdict(float)
    for e in expenses:
        by_cat[e["category"]] += e["amount"]

    # Monthly totals — last 6 months
    monthly = defaultdict(float)
    for e in expenses:
        monthly[e["date"][:7]] += e["amount"]
    monthly_items = sorted(monthly.items())[-6:]

    total     = round(sum(e["amount"] for e in expenses), 2)
    count     = len(expenses)
    avg       = round(total / count, 2) if count else 0.0
    this_month = date.today().strftime("%Y-%m")
    this_month_total = round(sum(
        e["amount"] for e in expenses if e["date"][:7] == this_month
    ), 2)

    return render_template(
        "dashboard.html",
        cat_labels=json.dumps(list(by_cat.keys())),
        cat_data=json.dumps([round(v, 2) for v in by_cat.values()]),
        cat_colors=json.dumps(CATEGORY_COLORS[:len(by_cat)]),
        monthly_labels=json.dumps([m[0] for m in monthly_items]),
        monthly_data=json.dumps([round(m[1], 2) for m in monthly_items]),
        total=total,
        count=count,
        avg=avg,
        this_month_total=this_month_total,
        recent=expenses[:5],
    )


# ── Expenses ──────────────────────────────────────────────────────────────────

@app.route("/expenses")
@login_required
def expenses():
    cat_filter = request.args.get("category", "")
    date_from  = request.args.get("from", "")
    date_to    = request.args.get("to", "")

    sql    = "SELECT * FROM expenses WHERE user_id = ?"
    params = [session["user_id"]]

    if cat_filter:
        sql += " AND category = ?";   params.append(cat_filter)
    if date_from:
        sql += " AND date >= ?";      params.append(date_from)
    if date_to:
        sql += " AND date <= ?";      params.append(date_to)
    sql += " ORDER BY date DESC, id DESC"

    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()

    return render_template(
        "expenses.html",
        expenses=rows,
        categories=CATEGORIES,
        cat_filter=cat_filter,
        date_from=date_from,
        date_to=date_to,
        total=round(sum(r["amount"] for r in rows), 2),
    )


@app.route("/expenses/add", methods=["GET", "POST"])
@login_required
def add_expense():
    if request.method == "POST":
        amount      = request.form.get("amount", "").strip()
        category    = request.form.get("category", "")
        description = request.form.get("description", "").strip()
        exp_date    = request.form.get("date", date.today().isoformat())

        try:
            amount_f = float(amount)
            if amount_f <= 0:
                raise ValueError
        except (TypeError, ValueError):
            flash("Amount must be a positive number.", "danger")
            return redirect(url_for("add_expense"))

        if category not in CATEGORIES:
            flash("Invalid category.", "danger")
            return redirect(url_for("add_expense"))

        with get_db() as conn:
            conn.execute(
                "INSERT INTO expenses (user_id, amount, category, description, date) "
                "VALUES (?, ?, ?, ?, ?)",
                (session["user_id"], amount_f, category, description or None, exp_date)
            )
        flash("Expense added.", "success")
        return redirect(url_for("expenses"))

    return render_template(
        "add_expense.html",
        expense=None,
        categories=CATEGORIES,
        today=date.today().isoformat(),
    )


@app.route("/expenses/<int:expense_id>/edit", methods=["GET", "POST"])
@login_required
def edit_expense(expense_id):
    with get_db() as conn:
        expense = conn.execute(
            "SELECT * FROM expenses WHERE id = ? AND user_id = ?",
            (expense_id, session["user_id"])
        ).fetchone()

    if not expense:
        flash("Expense not found.", "danger")
        return redirect(url_for("expenses"))

    if request.method == "POST":
        amount_f    = float(request.form["amount"])
        category    = request.form["category"]
        description = request.form.get("description", "").strip()
        exp_date    = request.form["date"]
        with get_db() as conn:
            conn.execute(
                "UPDATE expenses SET amount=?, category=?, description=?, date=? "
                "WHERE id=? AND user_id=?",
                (amount_f, category, description or None, exp_date,
                 expense_id, session["user_id"])
            )
        flash("Expense updated.", "success")
        return redirect(url_for("expenses"))

    return render_template(
        "add_expense.html",
        expense=expense,
        categories=CATEGORIES,
        today=date.today().isoformat(),
    )


@app.route("/expenses/<int:expense_id>/delete", methods=["POST"])
@login_required
def delete_expense(expense_id):
    with get_db() as conn:
        conn.execute(
            "DELETE FROM expenses WHERE id = ? AND user_id = ?",
            (expense_id, session["user_id"])
        )
    flash("Expense deleted.", "success")
    return redirect(url_for("expenses"))


# ── CSV export ────────────────────────────────────────────────────────────────

@app.route("/export")
@login_required
def export_csv():
    with get_db() as conn:
        rows = conn.execute(
            "SELECT date, category, amount, description FROM expenses "
            "WHERE user_id = ? ORDER BY date DESC",
            (session["user_id"],)
        ).fetchall()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Date", "Category", "Amount", "Description"])
    for r in rows:
        writer.writerow([
            r["date"], r["category"],
            f"{r['amount']:.2f}", r["description"] or ""
        ])

    resp = make_response(buf.getvalue())
    resp.headers["Content-Type"]        = "text/csv"
    resp.headers["Content-Disposition"] = "attachment; filename=expenses.csv"
    return resp


# ── Entry point ───────────────────────────────────────────────────────────────

init_db()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=False, host="0.0.0.0", port=port)