# Banking Web Application — Step-by-Step Implementation Guide

> **Reference:** [`IMPLEMENTATION_PLAN.md`](IMPLEMENTATION_PLAN.md)
> This guide translates the planning document into plain-English instructions for building the application layer by layer. No complete code is included — only logic, structure, and sequence.

---

## 1. Environment Setup

### 1.1 Prerequisites
Confirm that Python 3.11 or later is installed on the machine. Open a terminal and check the version. If Python is not available, download it from python.org before continuing. No other runtime (Node, Java, etc.) is required.

### 1.2 Create a Virtual Environment
Inside the `BACKEND/` folder, create a Python virtual environment. A virtual environment isolates the project's dependencies from the system Python installation, so package versions are consistent and repeatable. Name the environment `venv` — this name is already excluded from the GitHub push in the lab instructions.

Activate the virtual environment before running any further commands. On macOS/Linux the activation script is in `venv/bin/`; on Windows it is in `venv\Scripts\`. All subsequent `pip install` and `flask run` commands must be run inside this activated environment.

### 1.3 Install Dependencies
Create a `requirements.txt` file in `BACKEND/` listing the two direct dependencies:
- **Flask** — the web framework that handles routing, request/response, sessions, and template rendering.
- **Werkzeug** — ships with Flask and provides the password hashing utilities (`generate_password_hash` and `check_password_hash`).

Install both by running `pip install -r requirements.txt` from within the activated virtual environment. Werkzeug is a Flask dependency and will install automatically, but listing it explicitly documents the hashing dependency clearly.

For the test phase, also install **pytest**. It does not need to be in `requirements.txt` unless CI is required.

### 1.4 Flask Application Entry Point
Flask needs to know which file is the application. Set the environment variable `FLASK_APP` to point to `app.py` inside `BACKEND/`. Optionally set `FLASK_ENV=development` so Flask auto-reloads on file changes and shows detailed error pages. These variables can be set in the terminal session or in a `.flaskenv` file in the `BACKEND/` folder.

---

## 2. Backend Implementation

### 2.1 Database Connection Helper — `db.py`
Before writing any route, create a single function that opens a connection to the SQLite database file (`banking.db`) and returns it. This function will be called by every service that needs to query the database. Using a single helper ensures all queries go through the same connection settings (e.g. row factory set to return dictionary-like rows, so columns can be accessed by name rather than index). Close the connection after each request or function call — SQLite is not designed for long-lived connections.

### 2.2 Database Initialisation — `init_db.py`
Write a standalone script (not a Flask route) that:
1. Opens a connection using `db.py`.
2. Creates the `customers` table if it does not already exist. Columns: ID, username, hashed password, full name, account balance.
3. Creates the `transactions` table if it does not already exist. Columns: ID, customer ID (foreign key), transaction type, amount, timestamp.
4. Inserts one or two seed customer rows with pre-hashed passwords so the app can be tested immediately after setup.
5. Commits and closes.

Run this script once before starting the Flask server for the first time. It is safe to run again — the `IF NOT EXISTS` guard prevents duplicate table creation, though the seed insert may fail on a unique constraint if the customer already exists (handle this by checking first or using `INSERT OR IGNORE`).

### 2.3 Flask Application — `app.py`
The `app.py` file is the entry point. Its responsibilities are:
- Create the Flask application instance.
- Set a `SECRET_KEY` on the app — Flask requires this for session signing. In development, a hard-coded string is fine; in production this must be a long random secret loaded from an environment variable.
- Import and register all route handlers (from controllers).
- Optionally define a root route `/` that redirects to `/login`.

Do not put business logic directly in `app.py`. It should be a thin wiring layer only.

### 2.4 Routes
Define one URL route per user action. Each route specifies the HTTP methods it accepts:

| URL | Methods | Purpose |
|---|---|---|
| `/` | GET | Redirect to `/login` |
| `/login` | GET, POST | Show the login form (GET); process credentials (POST) |
| `/dashboard` | GET | Show account summary for the logged-in customer |
| `/deposit` | GET, POST | Show the deposit form (GET); process a deposit (POST) |
| `/withdraw` | GET, POST | Show the withdraw form (GET); process a withdrawal (POST) |
| `/logout` | GET | Clear the session and redirect to `/login` |

Every route except `/login` and `/logout` must check that the session contains a valid `customer_id` before doing anything. If not, redirect immediately to `/login`.

### 2.5 Controllers

**Auth Controller (`auth_controller.py`)**

*Login handler:*
- On GET: simply render the login template.
- On POST: read `username` and `password` from the submitted form. Pass both to the auth service. If the service returns a valid customer record, store the customer's ID and name in the Flask session and redirect to `/dashboard`. If the service returns nothing (no match or wrong password), re-render the login page and pass an error message to display.

*Logout handler:*
- Call Flask's `session.clear()` to remove all session data.
- Redirect to `/login`.

**Account Controller (`account_controller.py`)**

*Dashboard handler:*
- Read `customer_id` from the session.
- Call the account service to retrieve the customer's current balance and name.
- Render the dashboard template, passing the name and balance as template variables.

*Deposit handler:*
- On GET: render the deposit form.
- On POST: read the `amount` field from the form. Pass `customer_id` and `amount` to the account service's deposit function. If the service returns success, flash a success message and redirect back to the dashboard. If it returns an error (e.g. invalid amount), flash the error and re-render the deposit form.

*Withdraw handler:*
- On GET: render the withdraw form.
- On POST: read the `amount` field. Pass `customer_id` and `amount` to the account service's withdraw function. Handle success and error the same way as deposit.

### 2.6 Services

**Auth Service (`auth_service.py`)**

*`verify_credentials(username, password)`:*
- Query the database for a customer row where the username matches.
- If no row is found, return `None` immediately (do not distinguish "no such user" from "wrong password" to avoid username enumeration).
- If a row is found, use Werkzeug's `check_password_hash` to compare the submitted password against the stored hash.
- If the hash matches, return the customer row (or a dict with `id` and `name`). Otherwise return `None`.

**Account Service (`account_service.py`)**

*`get_account(customer_id)`:*
- Query the `customers` table for the row with the given ID.
- Return the customer's name and current balance.

*`deposit(customer_id, amount)`:*
- Validate the amount (see Section 5).
- If valid, add the amount to the customer's current balance with an `UPDATE` query.
- Insert a row into the `transactions` table recording type = "deposit", amount, and the current timestamp.
- Return a success indicator and the new balance.

*`withdraw(customer_id, amount)`:*
- Validate the amount.
- Fetch the current balance.
- Check that the balance is sufficient (balance ≥ amount).
- If sufficient, subtract the amount with an `UPDATE` query.
- Insert a row into `transactions` recording type = "withdrawal".
- Return a success indicator and the new balance.
- If the balance is insufficient, return an error message without touching the database.

### 2.7 Session Management
Flask sessions store data in a signed cookie on the client side. The signing key is the `SECRET_KEY` set on the app. Session data is readable but not forgeable without the key.

Store only lightweight, non-sensitive identifiers in the session:
- `session['customer_id']` — the integer primary key of the authenticated customer.
- `session['customer_name']` — the display name for use in templates.

Never store passwords, full account data, or balances in the session — always fetch live from the database to ensure consistency.

To protect routes, write a helper function (or use a decorator) that checks for the presence of `customer_id` in the session. If absent, use Flask's `redirect` to send the user to `/login`. Apply this guard at the top of every protected route handler.

### 2.8 Error Handling
Use Flask's `flash()` function to pass one-time messages from controllers to templates. Flash messages are stored in the session for exactly one request and then discarded.

Categorise messages by type — pass `"success"` or `"error"` as the category argument so the template can style them differently (green vs red alert in Bootstrap).

For unexpected server errors, Flask's default behaviour in development mode shows a traceback — this is acceptable for the lab. For cleaner handling, register a `@app.errorhandler(500)` that renders a generic error page.

---

## 3. Frontend Implementation

### 3.1 Template Location
Flask looks for templates in a folder named `templates/` relative to `app.py` by default. Since templates are in `FRONTEND/templates/`, configure the Flask app instance to use a custom `template_folder` argument pointing to that path when creating the app. Alternatively, symlink or copy the templates into `BACKEND/templates/` — whichever approach keeps the folder separation cleanest.

### 3.2 Base Layout — `base.html`
Create a parent template that all other pages extend using Jinja2's `{% extends %}` and `{% block %}` system. The base layout includes:
- The HTML document skeleton (`<html>`, `<head>`, `<body>`).
- A Bootstrap CDN `<link>` in the `<head>` — use the latest Bootstrap 5 CDN URL.
- A `<nav>` bar with the application name and a logout link (visible only when the user is logged in — check for `session.customer_id` in the template).
- A flash message block immediately below the nav bar that loops over `get_flashed_messages(with_categories=True)` and renders each message as a Bootstrap `alert` div using the category to choose the colour class (`alert-success` vs `alert-danger`).
- A `{% block content %}{% endblock %}` placeholder where child templates inject their page-specific HTML.

### 3.3 Login Page — `login.html`
Extends `base.html`. The content block contains:
- A centred card or container (Bootstrap `card` or `container` with `row`/`col` classes).
- A heading: "Customer Login".
- A form with `method="POST"` and `action="/login"`.
- Two input fields: `username` (type text) and `password` (type password), each wrapped in a Bootstrap `mb-3` form group with a label.
- A submit button styled with `btn btn-primary`.

No JavaScript validation is needed — all validation is handled server-side and errors arrive as flash messages.

### 3.4 Dashboard Page — `dashboard.html`
Extends `base.html`. The content block contains:
- A welcome heading that displays the customer's name using a Jinja2 template variable (e.g. `{{ customer_name }}`).
- A prominently styled balance display (e.g. a Bootstrap `card` with a large number showing `{{ balance }}`).
- Two Bootstrap buttons or links: one pointing to `/deposit`, one pointing to `/withdraw`.

The dashboard is read-only — no forms, no inputs.

### 3.5 Deposit Form — `deposit.html`
Extends `base.html`. The content block contains:
- A heading: "Deposit Funds".
- A form with `method="POST"` and `action="/deposit"`.
- One input field: `amount` (type number, with `min="0.01"` and `step="0.01"` as HTML hints — server-side validation is the real guard).
- A submit button: "Deposit".
- A "Back to Dashboard" link pointing to `/dashboard`.

### 3.6 Withdraw Form — `withdraw.html`
Mirrors the deposit form exactly, but:
- Heading: "Withdraw Funds".
- Form action: `/withdraw`.
- Submit button: "Withdraw".

### 3.7 Bootstrap Layout Principles
- Use Bootstrap's grid system (`container`, `row`, `col-md-*`) to keep forms centred and readable on any screen width.
- Use `mt-4` / `mb-3` spacing utilities to give elements room to breathe.
- Use `table table-striped` if a transaction history table is added later.
- All Bootstrap classes are applied directly in the HTML — no custom CSS file is required.

---

## 4. Integration Steps

### 4.1 Connect Flask to SQLite
The connection between Flask and SQLite is managed entirely through `db.py`. The flow is:
1. A service function calls the `get_db_connection()` helper to open `banking.db`.
2. It executes a parameterised SQL query (using `?` placeholders — never string concatenation, to prevent SQL injection).
3. It fetches the result row(s), closes the connection, and returns the data to the controller.

Make sure `banking.db` is created by running `init_db.py` **before** starting the Flask server. The database file will appear inside `BACKEND/` alongside `app.py`.

Set the `row_factory` on the SQLite connection to `sqlite3.Row` so that query results can be accessed by column name (e.g. `row['balance']`) rather than by index (e.g. `row[3]`). This makes service code readable and less fragile.

### 4.2 Connect Frontend to Backend
There is no separate API — Flask renders the HTML directly. The integration points are:
- **Template variables:** Controllers pass Python dicts to `render_template()`. Jinja2 injects these values into the HTML at render time. For example, `render_template('dashboard.html', balance=1200.00, customer_name='Jane')`.
- **Form submission:** HTML forms post data to Flask routes using `action="/route"` and `method="POST"`. Flask reads submitted values using `request.form['field_name']`.
- **Redirects:** After a successful POST (deposit, withdrawal, login), the controller calls Flask's `redirect(url_for('route_name'))` to send the browser to a new page. This prevents the browser from re-submitting the form if the user hits refresh (the Post/Redirect/Get pattern).
- **Flash messages:** The controller calls `flash('message', 'category')` before redirecting. The base template reads and displays these messages on the next page load.

### 4.3 Template Folder Wiring
If the `FRONTEND/templates/` folder is outside the default Flask template search path, pass `template_folder='../FRONTEND/templates'` (relative to `app.py`) when creating the Flask app instance. Verify this is working by rendering any template — a `TemplateNotFound` error means the path is wrong.

---

## 5. Validation Rules

All validation is performed in the **service layer**, not in the controller and not in the browser. This ensures the rules apply regardless of how the request arrives.

### 5.1 Login Validation
- **Username field must not be empty.** If it is, return an error without querying the database.
- **Password field must not be empty.** Same approach.
- **Credentials must match.** The auth service looks up the username and checks the password hash. If either check fails, return a single generic error: "Invalid username or password." Do not specify which field was wrong (this prevents an attacker from discovering valid usernames).

### 5.2 Balance Validation
- The balance is always fetched live from the database before any withdrawal calculation. Never rely on a cached or session-stored balance value.
- The balance must always be a non-negative number after any operation. The withdrawal check (balance ≥ amount) ensures this.

### 5.3 Deposit Checks
1. **Amount must be present.** If the form field is empty or missing, return: "Amount is required."
2. **Amount must be a valid number.** Attempt to convert the raw string value to a float. If conversion fails (e.g. the user typed letters), return: "Amount must be a number."
3. **Amount must be greater than zero.** If the converted value is ≤ 0, return: "Amount must be greater than zero."

### 5.4 Withdrawal Checks
Apply the same three checks as deposit, then add a fourth:
4. **Amount must not exceed the current balance.** Fetch the customer's current balance from the database. If `amount > balance`, return: "Insufficient funds." Do not update the database.

---

## 6. Testing

### 6.1 Unit Tests — `test_auth.py`
Unit tests test the service layer in isolation — no Flask app, no HTTP, no running server needed. Use pytest's fixture mechanism to set up an in-memory SQLite database (`:memory:`) with the same schema as production, populated with a known seed customer.

Test cases to cover:
- Correct username and correct password → returns a customer record.
- Correct username and wrong password → returns `None`.
- Non-existent username → returns `None`.
- Empty username → returns `None` (or raises a clear error, depending on implementation).
- Empty password → returns `None`.

### 6.2 Unit Tests — `test_account.py`
Use the same in-memory database fixture.

Test cases to cover:
- `deposit(customer_id, 100)` → balance increases by 100, a transaction row is inserted.
- `deposit(customer_id, 0)` → returns an error, balance unchanged.
- `deposit(customer_id, -50)` → returns an error, balance unchanged.
- `withdraw(customer_id, amount_less_than_balance)` → balance decreases correctly.
- `withdraw(customer_id, exact_balance)` → balance reduces to zero, succeeds.
- `withdraw(customer_id, amount_greater_than_balance)` → returns "Insufficient funds", balance unchanged.
- `withdraw(customer_id, 0)` → returns an error.

### 6.3 Integration Tests
Integration tests exercise the full Flask request/response cycle. Use Flask's built-in test client (`app.test_client()`) which simulates HTTP requests without starting a real server.

Test cases to cover:
- GET `/login` → returns 200 and the login form HTML.
- POST `/login` with valid credentials → redirects to `/dashboard` (status 302), session contains `customer_id`.
- POST `/login` with invalid credentials → returns 200 and displays an error message.
- GET `/dashboard` without a session → redirects to `/login`.
- GET `/dashboard` with a valid session → returns 200 and displays the balance.
- POST `/deposit` with a valid amount → redirects to dashboard, balance is updated.
- POST `/withdraw` with insufficient funds → re-renders the form with an error.

### 6.4 Manual Testing Checklist
After all automated tests pass, perform a browser walkthrough:

- [ ] Navigate to `http://127.0.0.1:5000` → redirects to the login page.
- [ ] Submit the login form with blank fields → error message appears.
- [ ] Submit with wrong password → error message appears, no session is created.
- [ ] Submit with correct credentials → lands on the dashboard showing the correct name and balance.
- [ ] Click "Deposit" → deposit form loads.
- [ ] Submit a deposit with a valid amount → success message, balance on dashboard increases.
- [ ] Submit a deposit of zero or negative → error message, balance unchanged.
- [ ] Click "Withdraw" → withdraw form loads.
- [ ] Submit a withdrawal for less than the balance → success message, balance decreases.
- [ ] Submit a withdrawal exceeding the balance → "Insufficient funds" error, balance unchanged.
- [ ] Click "Logout" → session is cleared, redirected to login.
- [ ] Manually navigate to `/dashboard` after logout → redirected back to login.

---

## 7. Deployment

### 7.1 Run Locally
To start the application on a development machine:

1. Open a terminal and navigate to the `BACKEND/` folder.
2. Activate the virtual environment.
3. If the database has not been initialised yet, run `python database/init_db.py` first.
4. Run `flask run`.
5. Flask will print the local URL — typically `http://127.0.0.1:5000`.
6. Open that URL in a browser.

The development server auto-reloads when Python files change, so no restart is needed during development.

### 7.2 Environment Variables for Local Development
Create a `.flaskenv` file in `BACKEND/` with the following variables so they are set automatically each time the virtual environment is activated (requires the `python-dotenv` package, which Flask loads automatically if present):

- `FLASK_APP=app.py`
- `FLASK_ENV=development`
- `FLASK_DEBUG=1`

Do not commit `.flaskenv` if it contains secrets. For the demo, a hard-coded `SECRET_KEY` in `app.py` is acceptable.

### 7.3 Production Considerations
The Flask development server is **not suitable for production**. For a real deployment, the following changes would be required:

| Concern | Development approach | Production approach |
|---|---|---|
| Web server | Flask built-in (`flask run`) | Gunicorn or uWSGI behind Nginx or a cloud load balancer |
| Database | SQLite file on local disk | PostgreSQL or MySQL on a managed service (SQLite has write concurrency limits) |
| Secret key | Hard-coded string in `app.py` | Long random key loaded from an environment variable or secrets manager |
| Debug mode | `FLASK_DEBUG=1` | Debug mode **off** — never expose stack traces in production |
| HTTPS | Not configured | TLS certificate required; terminate at the load balancer or with Certbot |
| Static files | Served by Flask | Served by Nginx or a CDN for performance |

For the purposes of this lab, only local development is required. No production deployment is in scope.
