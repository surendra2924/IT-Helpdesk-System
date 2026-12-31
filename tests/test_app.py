import os
import unittest
import tempfile

from pathlib import Path
from contextlib import closing
from unittest.mock import patch

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

os.environ.setdefault(
    "SECRET_KEY",
    "local-automated-test-key"
)

import app as app_module
import ticket_history
import sla


class TestHelpdeskApplication(unittest.TestCase):

    def setUp(self):

        temp_dir = tempfile.TemporaryDirectory()

        self.addCleanup(temp_dir.cleanup)

        database = Path(temp_dir.name) / "test_helpdesk.db"

        for module in [app_module, ticket_history, sla]:

            patcher = patch.object(
                module, "DATABASE", database
            )

            patcher.start()

            self.addCleanup(patcher.stop)

        config_patch = patch.dict(
            app_module.app.config,
            {
                "TESTING": True,
                "SECRET_KEY": "test-only-secret-key"
            }
        )

        config_patch.start()

        self.addCleanup(config_patch.stop)

        app_module.init_db()

        with closing(app_module.connect_db()) as conn:

            for username, role in [
                ("admin", "admin"),
                ("alice", "employee"),
                ("bob", "employee")
            ]:

                conn.execute("""
                    INSERT INTO users
                    (username, password_hash, role)
                    VALUES (?, ?, ?)
                """, (
                    username,
                    generate_password_hash("TestingOnly123!"),
                    role
                ))

            conn.commit()


    def csrf_token(self, client):

        with client.session_transaction() as session:

            return session["csrf_token"]


    def login(self, username):

        client = app_module.app.test_client()

        client.get("/login")

        response = client.post("/login", data={
            "username": username,
            "password": "TestingOnly123!",
            "csrf_token": self.csrf_token(client)
        })

        self.assertEqual(response.status_code, 302)

        client.get("/")

        return client


    def create_ticket(self, client, title):

        response = client.post("/", data={
            "title": title,
            "description": "Automated test support issue.",
            "category": "Network",
            "priority": "High",
            "csrf_token": self.csrf_token(client)
        })

        self.assertEqual(response.status_code, 302)

        with closing(app_module.connect_db()) as conn:

            ticket = conn.execute(
                "SELECT id FROM tickets WHERE title = ?",
                (title,)
            ).fetchone()

        self.assertIsNotNone(ticket)

        return ticket["id"]


    def test_login_required(self):

        client = app_module.app.test_client()

        for route in ["/", "/knowledge", "/ticket/1"]:

            response = client.get(route)

            self.assertEqual(response.status_code, 302)

            self.assertIn("/login", response.location)


    def test_registration_password_hash(self):

        client = app_module.app.test_client()

        client.get("/register")

        response = client.post("/register", data={
            "username": "new_employee",
            "password": "NewEmployee123!",
            "confirm_password": "NewEmployee123!",
            "csrf_token": self.csrf_token(client)
        })

        self.assertEqual(response.status_code, 302)

        with closing(app_module.connect_db()) as conn:

            user = conn.execute(
                "SELECT * FROM users WHERE username = ?",
                ("new_employee",)
            ).fetchone()

        self.assertIsNotNone(user)

        self.assertEqual(user["role"], "employee")

        self.assertNotEqual(
            user["password_hash"],
            "NewEmployee123!"
        )

        self.assertTrue(
            check_password_hash(
                user["password_hash"],
                "NewEmployee123!"
            )
        )


    def test_login_and_logout(self):

        client = app_module.app.test_client()

        client.get("/login")

        response = client.post("/login", data={
            "username": "alice",
            "password": "WrongPassword",
            "csrf_token": self.csrf_token(client)
        })

        self.assertIn(
            b"Invalid username or password",
            response.data
        )

        client = self.login("alice")

        response = client.post("/logout", data={
            "csrf_token": self.csrf_token(client)
        })

        self.assertEqual(response.status_code, 302)

        response = client.get("/")

        self.assertIn("/login", response.location)


    def test_csrf_and_input_validation(self):

        client = self.login("alice")

        response = client.post("/", data={
            "title": "Invalid ticket"
        })

        self.assertEqual(response.status_code, 400)

        response = client.post("/", data={
            "title": "",
            "description": "Example",
            "category": "Network",
            "priority": "High",
            "csrf_token": self.csrf_token(client)
        })

        self.assertIn(
            b"Please enter valid ticket details",
            response.data
        )

        with closing(app_module.connect_db()) as conn:

            count = conn.execute(
                "SELECT COUNT(*) FROM tickets"
            ).fetchone()[0]

        self.assertEqual(count, 0)


    def test_employee_permissions(self):

        alice = self.login("alice")

        bob = self.login("bob")

        admin = self.login("admin")

        ticket_id = self.create_ticket(
            alice, "Alice private ticket"
        )

        self.create_ticket(
            bob, "Bob private ticket"
        )

        response = alice.get("/")

        self.assertIn(
            b"Alice private ticket", response.data
        )

        self.assertNotIn(
            b"Bob private ticket", response.data
        )

        response = bob.get(f"/ticket/{ticket_id}")

        self.assertEqual(response.status_code, 403)

        response = alice.post(
            f"/ticket/{ticket_id}/update",
            data={
                "status": "Resolved",
                "note": "Unauthorized update",
                "csrf_token": self.csrf_token(alice)
            }
        )

        self.assertEqual(response.status_code, 403)

        response = admin.get("/")

        self.assertIn(
            b"Alice private ticket", response.data
        )

        self.assertIn(
            b"Bob private ticket", response.data
        )


    def test_ticket_lifecycle(self):

        employee = self.login("alice")

        admin = self.login("admin")

        ticket_id = self.create_ticket(
            employee, "VPN test issue"
        )

        update_url = f"/ticket/{ticket_id}/update"

        response = admin.post(update_url, data={
            "status": "In Progress",
            "note": "Troubleshooting started.",
            "csrf_token": self.csrf_token(admin)
        })

        self.assertEqual(response.status_code, 302)

        response = admin.post(update_url, data={
            "status": "Resolved",
            "note": "",
            "csrf_token": self.csrf_token(admin)
        })

        with closing(app_module.connect_db()) as conn:

            ticket = conn.execute(
                "SELECT status FROM tickets WHERE id = ?",
                (ticket_id,)
            ).fetchone()

        self.assertEqual(
            ticket["status"], "In Progress"
        )

        response = admin.post(update_url, data={
            "status": "Resolved",
            "note": "Test issue resolved successfully.",
            "csrf_token": self.csrf_token(admin)
        })

        self.assertEqual(response.status_code, 302)

        response = employee.get(f"/ticket/{ticket_id}")

        self.assertIn(
            b"Test issue resolved successfully",
            response.data
        )

        self.assertIn(b"SLA Met", response.data)

        self.assertNotIn(b"Save Update", response.data)

        with closing(app_module.connect_db()) as conn:

            events = conn.execute("""
                SELECT new_status
                FROM ticket_history
                WHERE ticket_id = ?
                ORDER BY id
            """, (ticket_id,)).fetchall()

        self.assertEqual(
            [event["new_status"] for event in events],
            ["Open", "In Progress", "Resolved"]
        )


    def test_overdue_dashboard(self):

        admin = self.login("admin")

        with closing(app_module.connect_db()) as conn:

            user = conn.execute(
                "SELECT id FROM users WHERE username = ?",
                ("alice",)
            ).fetchone()

            conn.execute("""
                INSERT INTO tickets
                (
                    title, description, category,
                    priority, status, user_id, created_at
                )
                VALUES (
                    'Overdue demo ticket',
                    'Automated test record',
                    'Network',
                    'High',
                    'Open',
                    ?,
                    datetime('now', '-5 hours')
                )
            """, (user["id"],))

            conn.commit()

        response = admin.get("/")

        self.assertIn(
            b"Overdue demo ticket", response.data
        )

        self.assertIn(b"sla-label sla-red", response.data)

        self.assertRegex(
            response.get_data(as_text=True),
            r"Overdue Tickets\s*</span>\s*<strong>\s*1\s*</strong>"
        )


    def test_knowledge_and_search(self):

        client = self.login("alice")

        response = client.get("/knowledge?search=VPN")

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            b"VPN Connection Failed", response.data
        )

        self.assertNotIn(
            b"Printer Not Working", response.data
        )

        response = client.get(
            "/knowledge?category=Hardware"
        )

        self.assertIn(
            b"Printer Not Working", response.data
        )

        self.assertNotIn(
            b"VPN Connection Failed", response.data
        )


    def test_database_persistence(self):

        employee = self.login("alice")

        ticket_id = self.create_ticket(
            employee, "Persistent test ticket"
        )

        new_session = self.login("alice")

        response = new_session.get(
            f"/ticket/{ticket_id}"
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            b"Persistent test ticket", response.data
        )


if __name__ == "__main__":

    unittest.main()