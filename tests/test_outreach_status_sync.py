import os
import sqlite3
import sys
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools import outreach_status_sync as oss  # noqa: E402


def _ts(days_ago):
    return (datetime.now(timezone.utc) - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


class OutreachStatusSyncTest(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute("CREATE TABLE outreach_sent (email TEXT, domain TEXT, resend_id TEXT, sent_at TEXT,"
                          " last_event TEXT, checked_at TEXT)")
        self.conn.execute("CREATE TABLE outreach_suppress (email TEXT PRIMARY KEY, domain TEXT NOT NULL DEFAULT '',"
                          " reason TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL)")
        rows = [
            ("a@x.at", "x.at", "r1", _ts(1), "sent"),
            ("b@y.at", "y.at", "r2", _ts(2), None),
            ("c@z.at", "z.at", "r3", _ts(3), "delivered"),   # final: not polled
            ("d@old.at", "old.at", "r4", _ts(90), "sent"),   # too old: not polled
            ("e@n.at", "n.at", "", _ts(1), "sent"),          # no resend id
        ]
        self.conn.executemany("INSERT INTO outreach_sent (email, domain, resend_id, sent_at, last_event)"
                              " VALUES (?,?,?,?,?)", rows)

    def test_updates_pending_and_suppresses_bounces(self):
        polled = []
        answers = {"r1": "delivered", "r2": "bounced"}

        def fake(rid, key):
            polled.append(rid)
            return answers.get(rid)

        counts = oss.sync(self.conn, "k", days=30, pause=0, fetch=fake)
        self.assertEqual(sorted(polled), ["r1", "r2"])
        self.assertEqual(counts, {"delivered": 1, "bounced": 1})
        ev = dict(self.conn.execute("SELECT resend_id, last_event FROM outreach_sent").fetchall())
        self.assertEqual(ev["r1"], "delivered")
        self.assertEqual(ev["r2"], "bounced")
        sup = self.conn.execute("SELECT email, reason FROM outreach_suppress").fetchall()
        self.assertEqual(sup, [("b@y.at", "resend_bounced")])

    def test_failed_fetch_changes_nothing(self):
        counts = oss.sync(self.conn, "k", days=30, pause=0, fetch=lambda rid, key: None)
        self.assertEqual(counts, {"unchanged": 2})
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM outreach_suppress").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
