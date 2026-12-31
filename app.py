from flask import (
    Flask, render_template, request, redirect,
    session, url_for, g, abort, flash
)
from werkzeug.security import (
    generate_password_hash, check_password_hash
)
from contextlib import closing
from pathlib import Path
from ticket_history import history, init_history
from sla import get_sla_context
from knowledge_base import knowledge
import sqlite3
import secrets
import hmac
import os
import re
import click


app = Flask(__name__)

app.register_blueprint(history)
app.register_blueprint(knowledge)
app.context_processor(get_sla_context)


app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY"),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    MAX_CONTENT_LENGTH=65536
)


if not app.secret_key:
    raise RuntimeError("Please set SECRET_KEY first.")


DATABASE = Path(__file__).with_name("helpdesk.db")

CATEGORIES = ["Network", "Hardware", "Software", "Account"]
PRIORITIES = ["Low", "Medium", "High"]
STATUSES = ["Open", "In Progress", "Resolved"]


def connect_db():

    conn = sqlite3.connect(DATABASE)

    conn.row_factory = sqlite3.Row

    conn.execute("PRAGMA foreign_keys = ON")

    return conn


def init_db():

    with closing(connect_db()) as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'employee'
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                category TEXT NOT NULL,
                priority TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Open',
                user_id INTEGER REFERENCES users(id)
            )
        """)

        columns = [
            row["name"]
            for row in conn.execute("PRAGMA table_info(tickets)")
        ]

        if "user_id" not in columns:

            conn.execute("""
                ALTER TABLE tickets
                ADD COLUMN user_id INTEGER REFERENCES users(id)
            """)

        conn.commit()

    init_history()


def valid_credentials(username, password):

    return (
        re.fullmatch(r"[a-z0-9_]{3,30}", username)
        and 10 <= len(password) <= 128
    )


@app.before_request
def load_user():

    g.user = None

    if request.method == "POST":

        expected = session.get("csrf_token", "")
        received = request.form.get("csrf_token", "")

        if not expected or not hmac.compare_digest(
            expected.encode(), received.encode()
        ):

            abort(400, "Invalid form token.")

    else:

        if "csrf_token" not in session:

            session["csrf_token"] = secrets.token_hex(32)

    user_id = session.get("user_id")

    if user_id:

        with closing(connect_db()) as conn:

            g.user = conn.execute(
                "SELECT * FROM users WHERE id = ?",
                (user_id,)
            ).fetchone()


@app.route("/register", methods=["GET", "POST"])
def register():

    error = None

    if g.user:

        return redirect(url_for("home"))

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip().lower()

        password = request.form.get("password", "")

        confirm = request.form.get(
            "confirm_password", ""
        )

        if not valid_credentials(username, password):

            error = (
                "Use 3-30 letters, numbers or underscores "
                "and a password of 10-128 characters."
            )

        elif password != confirm:

            error = "Passwords do not match."

        else:

            try:

                with closing(connect_db()) as conn:

                    conn.execute("""
                        INSERT INTO users
                        (username, password_hash, role)
                        VALUES (?, ?, 'employee')
                    """, (
                        username,
                        generate_password_hash(password)
                    ))

                    conn.commit()

                flash("Registration successful. Please log in.")

                return redirect(url_for("login"))

            except sqlite3.IntegrityError:

                error = "Username already exists."

    return render_template(
        "auth.html",
        mode="register",
        error=error
    )


@app.route("/login", methods=["GET", "POST"])
def login():

    error = None

    if g.user:

        return redirect(url_for("home"))

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip().lower()

        password = request.form.get("password", "")

        with closing(connect_db()) as conn:

            user = conn.execute(
                "SELECT * FROM users WHERE username = ?",
                (username,)
            ).fetchone()

        if (
            user
            and len(password) <= 128
            and check_password_hash(
                user["password_hash"], password
            )
        ):

            session.clear()

            session["user_id"] = user["id"]

            return redirect(url_for("home"))

        error = "Invalid username or password."

    return render_template(
        "auth.html",
        mode="login",
        error=error
    )


@app.route("/logout", methods=["POST"])
def logout():

    session.clear()

    return redirect(url_for("login"))


@app.route("/", methods=["GET", "POST"])
def home():

    if not g.user:

        return redirect(url_for("login"))

    error = None

    is_admin = g.user["role"] == "admin"

    with closing(connect_db()) as conn:

        if request.method == "POST":

            title = request.form.get(
                "title", ""
            ).strip()

            description = request.form.get(
                "description", ""
            ).strip()

            category = request.form.get("category", "")

            priority = request.form.get("priority", "")

            if (
                not title
                or len(title) > 100
                or not description
                or len(description) > 1000
                or category not in CATEGORIES
                or priority not in PRIORITIES
            ):

                error = "Please enter valid ticket details."

            else:

                result = conn.execute("""
                    INSERT INTO tickets
                    (
                        title,
                        description,
                        category,
                        priority,
                        user_id,
                        created_at
                    )
                    VALUES (
                        ?, ?, ?, ?, ?,
                        CURRENT_TIMESTAMP
                    )
                """, (
                    title,
                    description,
                    category,
                    priority,
                    g.user["id"]
                ))

                ticket_id = result.lastrowid

                conn.execute("""
                    INSERT INTO ticket_history
                    (
                        ticket_id,
                        actor_id,
                        old_status,
                        new_status,
                        note
                    )
                    VALUES (
                        ?, ?, NULL,
                        'Open', 'Ticket created.'
                    )
                """, (
                    ticket_id,
                    g.user["id"]
                ))

                conn.commit()

                return redirect(url_for("home"))

        scope = "WHERE 1=1"

        scope_params = []

        if not is_admin:

            scope += " AND tickets.user_id = ?"

            scope_params.append(g.user["id"])

        search = request.args.get(
            "search", ""
        ).strip()

        status_filter = request.args.get(
            "status", ""
        )

        priority_filter = request.args.get(
            "priority", ""
        )

        query = """
            SELECT tickets.*, users.username AS requester
            FROM tickets
            LEFT JOIN users
            ON tickets.user_id = users.id
        """ + scope

        params = scope_params.copy()

        if search:

            query += """
                AND (
                    title LIKE ?
                    OR description LIKE ?
                )
            """

            params.extend([
                f"%{search}%",
                f"%{search}%"
            ])

        if status_filter in STATUSES:

            query += " AND status = ?"

            params.append(status_filter)

        if priority_filter in PRIORITIES:

            query += " AND priority = ?"

            params.append(priority_filter)

        query += " ORDER BY tickets.id DESC"

        tickets = conn.execute(
            query, params
        ).fetchall()

        rows = conn.execute(
            "SELECT status, COUNT(*) AS count "
            "FROM tickets " + scope + " GROUP BY status",
            scope_params
        ).fetchall()

        stats = {
            status: 0
            for status in STATUSES
        }

        for row in rows:

            stats[row["status"]] = row["count"]

    return render_template(
        "index.html",
        tickets=tickets,
        error=error,
        stats=stats,
        total=sum(stats.values()),
        search=search,
        status_filter=status_filter,
        priority_filter=priority_filter,
        is_admin=is_admin
    )


@app.cli.command("create-admin")
@click.option("--username", prompt=True)
@click.password_option()
def create_admin(username, password):

    init_db()

    username = username.strip().lower()

    if not valid_credentials(username, password):

        raise click.ClickException(
            "Invalid username or password."
        )

    try:

        with closing(connect_db()) as conn:

            conn.execute("""
                INSERT INTO users
                (username, password_hash, role)
                VALUES (?, ?, 'admin')
            """, (
                username,
                generate_password_hash(password)
            ))

            conn.commit()

    except sqlite3.IntegrityError:

        raise click.ClickException(
            "Username already exists."
        )

    click.echo("Admin account created successfully.")


if __name__ == "__main__":

    init_db()

    app.run(port=5001)