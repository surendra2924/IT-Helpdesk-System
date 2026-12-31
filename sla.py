from datetime import datetime, timedelta, timezone
from contextlib import closing
from pathlib import Path
from flask import g
import sqlite3

DATABASE = Path(__file__).with_name("helpdesk.db")

SLA_HOURS = {
    "High": 4,
    "Medium": 8,
    "Low": 24
}


def format_duration(seconds):

    seconds = max(0, int(seconds))

    days, seconds = divmod(seconds, 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)

    if days:
        return f"{days}d {hours}h {minutes}m"

    if hours:
        return f"{hours}h {minutes}m"

    return f"{minutes}m {seconds}s"


def parse_timestamp(value):

    if not value:
        return None

    try:
        timestamp = datetime.fromisoformat(value)

        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)

        return timestamp.astimezone(timezone.utc)

    except (ValueError, TypeError):
        return None


def calculate_sla(
    priority,
    status,
    created_at,
    resolved_at=None,
    now=None
):

    hours = SLA_HOURS.get(priority)
    created = parse_timestamp(created_at)

    if created is None or hours is None:
        return {
            "label": "Not Tracked",
            "color": "neutral",
            "deadline": None,
            "duration": None
        }

    deadline = created + timedelta(hours=hours)
    current_time = now or datetime.now(timezone.utc)

    if status == "Resolved":

        resolved = parse_timestamp(resolved_at)

        if resolved is None or resolved < created:
            return {
                "label": "Not Tracked",
                "color": "neutral",
                "deadline": deadline.strftime("%Y-%m-%d %H:%M UTC"),
                "duration": None
            }

        elapsed = (resolved - created).total_seconds()

        label = "SLA Met" if resolved <= deadline else "SLA Breached"

        color = "green" if resolved <= deadline else "red"

    else:

        elapsed = (current_time - created).total_seconds()

        label = "On Track" if current_time <= deadline else "Overdue"

        color = "green" if current_time <= deadline else "red"

    return {
        "label": label,
        "color": color,
        "deadline": deadline.strftime("%Y-%m-%d %H:%M UTC"),
        "duration": format_duration(elapsed)
    }


def get_sla_context():

    user = g.get("user")

    if user is None:
        return {
            "sla_by_ticket": {},
            "overdue_count": 0
        }

    query = """
        SELECT
            t.id,
            t.priority,
            t.status,
            t.created_at,
            (
                SELECT h.created_at
                FROM ticket_history AS h
                WHERE h.ticket_id = t.id
                AND h.new_status = 'Resolved'
                AND (
                    h.old_status IS NULL
                    OR h.old_status != 'Resolved'
                )
                ORDER BY h.id DESC
                LIMIT 1
            ) AS resolved_at
        FROM tickets AS t
    """

    params = []

    if user["role"] != "admin":
        query += " WHERE t.user_id = ?"
        params.append(user["id"])

    with closing(sqlite3.connect(DATABASE)) as conn:

        conn.row_factory = sqlite3.Row

        tickets = conn.execute(query, params).fetchall()

    sla_by_ticket = {}
    overdue_count = 0

    current_time = datetime.now(timezone.utc)

    for ticket in tickets:

        result = calculate_sla(
            priority=ticket["priority"],
            status=ticket["status"],
            created_at=ticket["created_at"],
            resolved_at=ticket["resolved_at"],
            now=current_time
        )

        sla_by_ticket[ticket["id"]] = result

        if result["label"] == "Overdue":
            overdue_count += 1

    return {
        "sla_by_ticket": sla_by_ticket,
        "overdue_count": overdue_count
    }