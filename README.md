# SecureBank — Banking Web Application

A full-stack banking web application built with **Python Flask**, **SQLite**, and **Bootstrap 5**.

---

## Features

- Customer login with password hashing (Werkzeug)
- Account dashboard showing live balance
- Deposit funds with server-side validation
- Withdraw funds with balance and input validation
- Logout with session teardown
- Protected routes — unauthenticated access redirects to login

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | HTML + Bootstrap 5 (CDN) + Jinja2 templates |
| Backend | Python 3.11+ / Flask 3 |
| Database | SQLite (file-based, embedded) |
| Auth | Werkzeug `generate_password_hash` / `check_password_hash` |
| Tests | pytest |

---

## Project Structure

```
banking-workshop/
├── IMPLEMENTATION_PLAN.md
├── STEP_BY_IMPLEMENTATION_GUIDE.md
│
├── FRONTEND/
│   └── templates/
│       ├── base.html          ← shared layout, nav, flash messages
│       ├── login.html
│       ├── dashboard.html
│       ├── deposit.html
│       └── withdraw.html
│
└── BACKEND/
    ├── app.py                 ← Flask entry point
    ├── .flaskenv              ← FLASK_APP / FLASK_ENV variables
    ├── requirements.txt
    ├── banking.db             ← created at first run
    ├── controllers/
    │   ├── auth_controller.py
    │   └── account_controller.py
    ├── services/
    │   ├── auth_service.py
    │   └── account_service.py
    ├── database/
    │   ├── db.py
    │   └── init_db.py
    └── tests/
        ├── test_auth.py
        └── test_account.py
```

---

## Quick Start

### 1 — Create and activate a virtual environment

```bash
cd BACKEND
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
```

### 2 — Install dependencies

```bash
pip install -r requirements.txt
```

### 3 — Initialise the database (first run only)

```bash
python database/init_db.py
```

This creates `BACKEND/banking.db` with two seed customers:

| Username | Password | Starting Balance |
|---|---|---|
| `alice` | `password123` | $2,500.00 |
| `bob` | `securepass` | $1,000.00 |

### 4 — Start the development server

```bash
flask run
```

Open **http://127.0.0.1:5000** in your browser.

---

## Running Tests

From the `BACKEND/` directory with the virtual environment active:

```bash
python -m pytest tests/ -v
```

Expected: **21 passed**.

---

## Seed Credentials

| Username | Password |
|---|---|
| `alice` | `password123` |
| `bob` | `securepass` |

---

## Security Notes

- Passwords are **never stored in plain text** — Werkzeug `pbkdf2:sha256` hashing is used.
- Session data is **signed** with `SECRET_KEY` — tamper-evident on the client side.
- Only `customer_id` and `customer_name` are stored in the session — balance is always fetched live.
- All SQL queries use **parameterised placeholders** (`?`) — no string interpolation.
- The `SECRET_KEY` in `app.py` is a development default. In production, load it from an environment variable.
