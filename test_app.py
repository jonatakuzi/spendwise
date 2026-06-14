"""
test_app.py — SpendWise unit tests
Run:  pytest test_app.py -v
"""
import pytest
from app import app, init_db


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_file = str(tmp_path / "test.db")
    monkeypatch.setenv("DATABASE", db_file)
    import app as app_module
    app_module.DB_PATH = db_file
    app.config["TESTING"] = True
    app.config["SECRET_KEY"] = "testing-secret"
    with app.test_client() as client:
        init_db()
        yield client


# ── Registration ──────────────────────────────────────────────────────────────

def test_register_success(client):
    rv = client.post("/register", data={
        "username": "alice", "email": "alice@test.com",
        "password": "SecurePass1", "confirm": "SecurePass1"
    }, follow_redirects=True)
    assert rv.status_code == 200
    assert b"Account created" in rv.data


def test_register_duplicate_email(client):
    data = {"username": "alice", "email": "alice@test.com",
            "password": "SecurePass1", "confirm": "SecurePass1"}
    client.post("/register", data=data)
    rv = client.post("/register", data={**data, "username": "bob"}, follow_redirects=True)
    assert b"already in use" in rv.data


def test_register_password_mismatch(client):
    rv = client.post("/register", data={
        "username": "bob", "email": "bob@test.com",
        "password": "SecurePass1", "confirm": "DifferentPass"
    }, follow_redirects=True)
    assert b"do not match" in rv.data


# ── Login ─────────────────────────────────────────────────────────────────────

def test_login_valid(client):
    client.post("/register", data={
        "username": "alice", "email": "alice@test.com",
        "password": "SecurePass1", "confirm": "SecurePass1"
    })
    rv = client.post("/login", data={
        "email": "alice@test.com", "password": "SecurePass1"
    }, follow_redirects=True)
    assert rv.status_code == 200


def test_login_invalid_password(client):
    rv = client.post("/login", data={
        "email": "nobody@test.com", "password": "wrongpass"
    }, follow_redirects=True)
    assert b"Invalid email or password" in rv.data


# ── Auth protection ───────────────────────────────────────────────────────────

def test_dashboard_requires_login(client):
    rv = client.get("/dashboard", follow_redirects=True)
    assert b"log in" in rv.data.lower()


def test_expenses_requires_login(client):
    rv = client.get("/expenses", follow_redirects=True)
    assert b"log in" in rv.data.lower()


# ── Expense CRUD ──────────────────────────────────────────────────────────────

def _register_and_login(client):
    client.post("/register", data={
        "username": "alice", "email": "alice@test.com",
        "password": "SecurePass1", "confirm": "SecurePass1"
    })
    client.post("/login", data={
        "email": "alice@test.com", "password": "SecurePass1"
    })


def test_add_expense(client):
    _register_and_login(client)
    rv = client.post("/expenses/add", data={
        "amount": "42.50", "category": "Food",
        "description": "Lunch", "date": "2024-01-15"
    }, follow_redirects=True)
    assert rv.status_code == 200
    assert b"Expense added" in rv.data


def test_add_expense_invalid_amount(client):
    _register_and_login(client)
    rv = client.post("/expenses/add", data={
        "amount": "-10", "category": "Food", "date": "2024-01-15"
    }, follow_redirects=True)
    assert b"positive number" in rv.data


def test_export_csv(client):
    _register_and_login(client)
    client.post("/expenses/add", data={
        "amount": "15.00", "category": "Transport", "date": "2024-01-10"
    })
    rv = client.get("/export")
    assert rv.status_code == 200
    assert b"text/csv" in rv.content_type.encode()
    assert b"Transport" in rv.data