import sqlite3
from pathlib import Path
from contextlib import closing

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, g, abort, flash
)

history = Blueprint("history", __name__)

DATABASE = Path(__file__).with_name("helpdesk.db")

STATUSES = ["Open", "In Progress", "Resolved"]


def connect_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_history():
    with closing(connect_db()) as conn:

        columns = [
            row["name"]
            for row in conn.execute("PRAGMA table_info(tickets)")
        ]

        if "created_at" not in columns:
            conn.execute("""
                ALTER TABLE tickets
                ADD COLUMN created_at TEXT
            """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS ticket_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id INTEGER NOT NULL,
                actor_id INTEGER NOT NULL,
                old_status TEXT,
                new_status TEXT NOT NULL,
                note TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(ticket_id) REFERENCES tickets(id),
                FOREIGN KEY(actor_id) REFERENCES users(id)
            )
        """)

        conn.commit()


@history.route("/ticket/<int:ticket_id>")
def ticket_details(ticket_id):

    if not g.user:
        return redirect(url_for("login"))

    with closing(connect_db()) as conn:

        ticket = conn.execute("""
            SELECT tickets.*, users.username AS requester
            FROM tickets
            LEFT JOIN users ON tickets.user_id = users.id
            WHERE tickets.id = ?
        """, (ticket_id,)).fetchone()

        if ticket is None:
            abort(404)

        if (
            g.user["role"] != "admin"
            and ticket["user_id"] != g.user["id"]
        ):
            abort(403)

        events = conn.execute("""
            SELECT ticket_history.*, users.username AS actor
            FROM ticket_history
            JOIN users ON ticket_history.actor_id = users.id
            WHERE ticket_id = ?
            ORDER BY ticket_history.id DESC
        """, (ticket_id,)).fetchall()

    return render_template(
        "ticket.html",
        ticket=ticket,
        events=events,
        is_admin=g.user["role"] == "admin"
    )


@history.route("/ticket/<int:ticket_id>/update", methods=["POST"])
def update_ticket(ticket_id):

    if not g.user:
        return redirect(url_for("login"))

    if g.user["role"] != "admin":
        abort(403)

    new_status = request.form.get("status", "")
    note = request.form.get("note", "").strip()

    if new_status not in STATUSES:
        abort(400)

    if len(note) > 1000:
        flash("Note must be under 1000 characters.")
        return redirect(url_for(
            "history.ticket_details", ticket_id=ticket_id
        ))

    with closing(connect_db()) as conn:
        conn.execute("BEGIN IMMEDIATE")

        ticket = conn.execute(
            "SELECT * FROM tickets WHERE id = ?",
            (ticket_id,)
        ).fetchone()

        if ticket is None:
            abort(404)

        old_status = ticket["status"]

        if new_status == "Resolved" and not note:
            flash("Please enter a resolution note.")

            return redirect(url_for(
                "history.ticket_details", ticket_id=ticket_id
            ))

        if old_status == new_status and not note:
            flash("Enter a note or change the status.")

            return redirect(url_for(
                "history.ticket_details", ticket_id=ticket_id
            ))

        conn.execute("""
            UPDATE tickets
            SET status = ?
            WHERE id = ?
        """, (new_status, ticket_id))

        conn.execute("""
            INSERT INTO ticket_history
            (ticket_id, actor_id, old_status, new_status, note)
            VALUES (?, ?, ?, ?, ?)
        """, (
            ticket_id,
            g.user["id"],
            old_status,
            new_status,
            note or "Status updated."
        ))

        conn.commit()

    flash("Ticket updated successfully.")

    return redirect(url_for(
        "history.ticket_details", ticket_id=ticket_id
    ))