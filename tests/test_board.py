import unittest
from datetime import date, timedelta
from job_engine.board import classify, connect, record, render


class BoardTests(unittest.TestCase):
    def setUp(self):
        self.db = connect(":memory:")
        self.addCleanup(self.db.close)
        self.day = date(2026, 11, 28)
        self.url = "https://example.org/jobs/123"

    def observe(self, age, **overrides):
        fields = dict(url=self.url, company="A & B", title="Analyst",
                      posted=self.day - timedelta(days=age) if age is not None else None,
                      checked=self.day, live="open", today=self.day)
        record(self.db, **(fields | overrides))
        return self.db.execute("SELECT * FROM jobs").fetchone()

    def test_windows(self):
        for age, expected in [(None,None),(0,"Fresh"),(3,"Fresh"),(4,"Eligible"),(7,"Eligible"),(8,None)]:
            self.db.execute("DELETE FROM jobs")
            self.assertEqual(classify(self.observe(age), self.day, 3, 7), expected)
        self.assertEqual(classify(self.observe(8), self.day, 1, 10), "Eligible")

    def test_repost_and_older_check_preserve_history(self):
        self.observe(12)
        self.db.execute("UPDATE jobs SET decision='Applied'")
        row = self.observe(0)
        self.assertIsNone(classify(row, self.day, 3, 7))
        self.assertEqual(row["decision"], "Applied")
        row = self.observe(12, checked=self.day-timedelta(days=1), live="closed")
        self.assertEqual(row["live"], "open")
        self.assertIn("A &amp; B", render(self.db, self.day, 3, 7))

    def test_unverified_or_closed(self):
        self.assertIsNone(classify(self.observe(2, checked=self.day-timedelta(days=1)), self.day, 3, 7))
        self.assertIsNone(classify(self.observe(2, live="closed"), self.day, 3, 7))
