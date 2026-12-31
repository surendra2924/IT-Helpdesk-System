import unittest
from datetime import datetime, timezone
from sla import calculate_sla


class TestSLA(unittest.TestCase):

    def setUp(self):

        self.created_at = "2026-12-30 08:00:00"

    def test_ticket_on_track(self):

        now = datetime(
            2026, 12, 30, 9, 0,
            tzinfo=timezone.utc
        )

        result = calculate_sla(
            "High", "Open", self.created_at,
            now=now
        )

        self.assertEqual(result["label"], "On Track")

    def test_ticket_overdue(self):

        now = datetime(
            2026, 12, 30, 13, 0,
            tzinfo=timezone.utc
        )

        result = calculate_sla(
            "High", "Open", self.created_at,
            now=now
        )

        self.assertEqual(result["label"], "Overdue")

    def test_sla_met(self):

        result = calculate_sla(
            "High", "Resolved", self.created_at,
            resolved_at="2026-12-30 10:00:00"
        )

        self.assertEqual(result["label"], "SLA Met")

    def test_sla_breached(self):

        result = calculate_sla(
            "High", "Resolved", self.created_at,
            resolved_at="2026-12-30 14:00:00"
        )

        self.assertEqual(result["label"], "SLA Breached")

    def test_medium_priority_deadline(self):

        result = calculate_sla(
            "Medium", "Open", self.created_at
        )

        self.assertEqual(
            result["deadline"],
            "2026-12-30 16:00 UTC"
        )

    def test_low_priority_deadline(self):

        result = calculate_sla(
            "Low", "Open", self.created_at
        )

        self.assertEqual(
            result["deadline"],
            "2026-12-31 08:00 UTC"
        )

    def test_exact_deadline(self):

        result = calculate_sla(
            "High", "Resolved", self.created_at,
            resolved_at="2026-12-30 12:00:00"
        )

        self.assertEqual(result["label"], "SLA Met")

    def test_missing_timestamp(self):

        result = calculate_sla(
            "High", "Open", None
        )

        self.assertEqual(result["label"], "Not Tracked")


if __name__ == "__main__":
    unittest.main()