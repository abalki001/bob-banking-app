# Banking Web Application — Implementation Plan

---

## 1. Solution Overview

### Objective
Build a full-stack banking web application that allows customers to log in, view their account balance, and perform deposit and withdrawal transactions through a browser-based UI.

### Scope
| In Scope | Out of Scope |
|---|---|
| Customer login and session management | Multi-user admin portal |
| Dashboard showing account balance | Inter-account transfers |
| Deposit funds | Scheduled / recurring payments |
| Withdraw funds | External payment gateway integration |
| Logout | Mobile / native app |
| Automated unit and integration tests | Production deployment pipeline |

### Users
- **Bank Customers** — the only user role; each customer has a single account and interacts exclusively through the web UI.

### Functional Requirements
1. A customer can log in with a username and password.
2. A logged-in customer is shown a dashboard with their current balance.
3. A customer can deposit a positive amount; the balance is updated immediately.
4. A customer can withdraw a positive amount up to their available balance; the balance is updated immediately.
5. A customer can log out, which terminates their session.
6. Invalid credentials produce an error message; the customer is not authenticated.
7. Unauthorized access to protected pages redirects the customer to the login page.

### Non-Functional Requirements
- **Simplicity** — single-file Flask application with no external message broker or task queue.
- **Portability** — runs on any machine with Python 3.11+ and no external database server (SQLite).
- **Testability** — business logic is isolated in a service layer so it can be unit-tested without HTTP.
- **Security** — passwords are stored hashed; sessions are server-side; no sensitive data is exposed in URLs.

### Assumptions
- One customer account per username; no account registration flow is in scope.
- The SQLite database file is initialised with at least one seed customer record for testing.
- Bootstrap is loaded from a CDN; no local front-end build tool (e.g. npm) is required.
- The application runs in development mode locally (`flask run`); production hardening is out of scope.

---

## 2. High-Level Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                        Browser (Client)                       │
│  HTML pages rendered by Flask + Bootstrap CSS from CDN        │
└───────────────┬──────────────────────────────┬───────────────┘
                │  HTTP Request (GET / POST)     │  HTML Response
                ▼                               │
┌──────────────────────────────────────────────┴───────────────┐
│                   Python Flask (Backend)                      │
│                                                               │
│  ┌──────────────┐  ┌───────────────┐  ┌──────────────────┐  │
│  │   Routes /   │  │  Controllers  │  │  Service Layer   │  │
│  │  URL rules   │→ │  (request     │→ │  (business       │  │
│  │              │  │   handling)   │  │   logic)         │  │
│  └──────────────┘  └───────────────┘  └────────┬─────────┘  │
│                                                 │             │
│               Flask Session (server-side)       │             │
└─────────────────────────────────────────────────┼────────────┘
                                                  │ SQL queries
                                                  ▼
                                    ┌─────────────────────────┐
                                    │     SQLite Database      │
                                    │   (banking.db — file)    │
                                    └─────────────────────────┘
```

### Frontend → Backend → Database Interaction
- The browser renders **HTML templates** returned by Flask (server-side rendering; no separate API layer).
- Forms submit data via **HTTP POST**; Flask reads form fields, validates them, calls the service layer, and redirects or re-renders with feedback.
- Flask uses **Jinja2 templates** stored in `BACKEND/templates/` to produce HTML that references Bootstrap classes.

### Request Lifecycle
1. Browser sends a **GET** or **POST** request to a Flask route.
2. Flask checks the **session** — if the route is protected and no session exists, redirect to `/login`.
3. The route handler delegates to a **controller** function.
4. The controller calls the **service layer** for business logic (e.g. check balance, apply transaction).
5. The service layer executes **SQL** against SQLite through a thin data-access helper.
6. The result is passed back to the controller, which returns a rendered HTML template or a redirect.
7. The browser displays the response.

---

## 3. Component Design

### Frontend Responsibilities
- Render structured HTML pages using **Bootstrap** for layout and responsiveness.
- Provide a **login form** (username + password fields, submit button).
- Provide a **dashboard page** showing the account holder's name and current balance.
- Provide a **deposit form** (amount field, submit button).
- Provide a **withdraw form** (amount field, submit button).
- Display **flash messages** (success and error feedback) returned by the backend.
- Provide a **logout link** accessible from every authenticated page.

*The frontend has no independent logic — all data processing and validation is handled by the backend.*

### Backend Responsibilities
- Define URL routes for every user-facing action (`/login`, `/dashboard`, `/deposit`, `/withdraw`, `/logout`).
- Read and validate HTTP request data (presence, type, range of form fields).
- Manage the user **session** (create on login, destroy on logout, check on every protected route).
- Delegate business logic to the **service layer** (balance check, transaction application).
- Hash passwords on write; verify hashes on login — never compare plain-text passwords.
- Return rendered HTML templates or HTTP redirects as appropriate.
- Handle application errors gracefully with user-visible messages.

### Database Responsibilities
- Store the **customers** table: customer ID, username, hashed password, full name, current balance.
- Store the **transactions** table: transaction ID, customer ID, type (deposit / withdrawal), amount, timestamp.
- Enforce referential integrity between transactions and customers.
- Provide fast reads for balance lookup and transaction history (within SQLite's capability).
- Be initialised via a setup script that creates tables and inserts seed data before first run.

---

## 4. Folder Structure

```
banking-workshop/              ← workspace root
│
├── IMPLEMENTATION_PLAN.md     ← this document
│
├── FRONTEND/                  ← all HTML template files
│   └── templates/             ← Jinja2 HTML pages served by Flask
│       ├── base.html          ← shared layout (Bootstrap, nav, flash messages)
│       ├── login.html         ← login form page
│       ├── dashboard.html     ← account summary and navigation
│       ├── deposit.html       ← deposit amount form
│       └── withdraw.html      ← withdraw amount form
│
└── BACKEND/                   ← all Python source and data files
    ├── app.py                 ← Flask application entry point; registers routes
    ├── controllers/           ← request-handling functions (one per feature area)
    │   ├── auth_controller.py        ← login / logout handlers
    │   └── account_controller.py     ← dashboard, deposit, withdraw handlers
    ├── services/              ← pure business-logic functions; no HTTP dependencies
    │   ├── auth_service.py           ← credential verification, password hashing
    │   └── account_service.py        ← balance retrieval, deposit, withdrawal logic
    ├── database/              ← data-access and initialisation
    │   ├── db.py                     ← SQLite connection helper; shared across app
    │   └── init_db.py                ← creates schema and inserts seed customer(s)
    ├── banking.db             ← SQLite database file (created at runtime)
    ├── requirements.txt       ← Python dependencies (flask, werkzeug)
    └── tests/                 ← automated test files
        ├── test_auth.py              ← unit tests for authentication logic
        └── test_account.py           ← unit tests for deposit / withdrawal logic
```

---

## 5. Module Breakdown

### 5.1 Authentication Module
**Purpose:** Allow a customer to prove their identity and establish a session; destroy that session on logout.

| Component | Responsibility |
|---|---|
| `login.html` | Renders the login form; displays error messages |
| `auth_controller.py` | Reads credentials from the POST request; delegates verification; sets/clears session |
| `auth_service.py` | Queries the database for the username; verifies the submitted password against the stored hash |
| `db.py` | Executes the `SELECT` query for customer lookup |

**Key behaviours:**
- Successful login → session stores `customer_id` and `customer_name` → redirect to dashboard.
- Failed login → re-render login page with "Invalid credentials" message.
- Logout → clear session → redirect to login page.
- Any protected route accessed without a session → redirect to login.

---

### 5.2 Dashboard Module
**Purpose:** Show the authenticated customer a summary of their account.

| Component | Responsibility |
|---|---|
| `dashboard.html` | Displays customer name, current balance, and navigation links |
| `account_controller.py` | Reads `customer_id` from session; fetches account data; passes to template |
| `account_service.py` | Retrieves current balance for the given customer ID |
| `db.py` | Executes the `SELECT balance` query |

---

### 5.3 Account Management Module
**Purpose:** Provide the authenticated customer access to deposit and withdrawal forms.

| Component | Responsibility |
|---|---|
| `deposit.html` | Renders the deposit form; shows success or error flash messages |
| `withdraw.html` | Renders the withdraw form; shows success or error flash messages |
| `account_controller.py` | Receives form data; validates amount; calls service; flashes result; redirects |
| `account_service.py` | Enforces business rules before updating the balance |

---

### 5.4 Transactions Module
**Purpose:** Apply validated deposits and withdrawals to the database and record each transaction.

| Component | Responsibility |
|---|---|
| `account_service.py` | Contains `deposit(customer_id, amount)` and `withdraw(customer_id, amount)` functions |
| `db.py` | Executes `UPDATE balance` and `INSERT INTO transactions` atomically |

**Validation rules enforced by the service layer:**
- Amount must be a valid positive number.
- Withdrawal amount must not exceed the current balance.
- Both checks produce descriptive error messages returned to the controller.

---

## 6. Implementation Roadmap

### Phase 1 — Foundation
**Goal:** Working project skeleton with database initialised and Flask app running.

| Task | Depends On |
|---|---|
| Create folder structure (`FRONTEND/`, `BACKEND/`, sub-folders) | — |
| Write `requirements.txt` | — |
| Implement `db.py` connection helper | Folder structure |
| Implement `init_db.py` schema creation + seed data | `db.py` |
| Create minimal `app.py` that starts Flask and registers a health-check route | `db.py` |

---

### Phase 2 — Authentication
**Goal:** Customer can log in and log out; session is enforced on all subsequent routes.

| Task | Depends On |
|---|---|
| Implement `auth_service.py` (lookup + password verification) | Phase 1 |
| Implement `auth_controller.py` (login POST handler, logout handler) | `auth_service.py` |
| Create `login.html` template | Phase 1 |
| Create `base.html` shared layout | Phase 1 |
| Register `/login` and `/logout` routes in `app.py` | `auth_controller.py` |

---

### Phase 3 — Dashboard
**Goal:** Authenticated customer sees their name and balance.

| Task | Depends On |
|---|---|
| Implement `account_service.py` — `get_balance()` function | Phase 1 |
| Implement dashboard handler in `account_controller.py` | `account_service.py` |
| Create `dashboard.html` template | `base.html` |
| Register `/dashboard` route in `app.py` | `account_controller.py` |

---

### Phase 4 — Deposit & Withdrawal
**Goal:** Customer can deposit and withdraw funds with validation feedback.

| Task | Depends On |
|---|---|
| Implement `deposit()` and `withdraw()` functions in `account_service.py` | Phase 3 |
| Implement deposit and withdraw handlers in `account_controller.py` | `account_service.py` |
| Create `deposit.html` and `withdraw.html` templates | `base.html` |
| Register `/deposit` and `/withdraw` routes in `app.py` | `account_controller.py` |

---

### Phase 5 — Testing
**Goal:** Core business logic is covered by automated tests; manual smoke-test checklist is complete.

| Task | Depends On |
|---|---|
| Write `test_auth.py` — valid login, invalid credentials, missing fields | Phase 2 |
| Write `test_account.py` — deposit, withdrawal, insufficient funds, invalid amount | Phase 4 |
| Run `pytest tests/` and confirm all tests pass | Phase 4 |

---

### Phase 6 — Integration & Smoke Test
**Goal:** End-to-end flow works in the browser with no errors.

| Task | Depends On |
|---|---|
| Verify `init_db.py` creates the database and seed records correctly | Phase 1 |
| Start the app with `flask run` and manually exercise all user journeys | Phase 5 |
| Confirm protected routes redirect unauthenticated requests to login | Phase 2 |
| Confirm balance updates are reflected on the dashboard after transactions | Phase 4 |
