"""QA tests for the Day 1 / Day 3 / Day 6 post-scan follow-up sequence."""
from contextlib import closing
import datetime as dt
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import analytics_db
import conversion_job
import conversion_queue
import outreach_suppress
import sales_db


class RecordingMailer:
    enabled = True

    def __init__(self, succeed=True):
        self.succeed = succeed
        self.sent = []

    def send(self, to, subject, text, html=None, attachments=None, *, message_headers=None, idempotency_key=None):
        if not self.succeed:
            return False
        self.sent.append({
            "to": to,
            "subject": subject,
            "text": text,
            "html": html,
            "attachments": attachments,
            "message_headers": message_headers,
            "idempotency_key": idempotency_key,
        })
        return True


class SummaryFollowupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.db_path = str(self.tmp / "quantum_saas.db")
        self.conn = sales_db.connect(self.db_path)
        self.base = "https://ather-quantum.com"
        self.secret = "test-salt-123"
        self.t0 = dt.datetime(2026, 12, 1, 10, 0, 0, tzinfo=dt.timezone.utc)

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.tmp)

    def _seed_scan(self, scan_id, domain, grade):
        with self.conn:
            self.conn.execute(
                "INSERT INTO scans (id, report_token, domain, grade, result_json, client_hash, created_at, is_test) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, 0)",
                (scan_id, f"tok_{scan_id}", domain, grade, json.dumps({"domain": domain, "grade": grade}),
                 "ch1", self.t0.strftime("%Y-%m-%dT%H:%M:%SZ")),
            )

    def _add_lead(self, *, email="ops@example.com", domain="example.com", scan_id="scan_b",
                  grade="B", lang="en", consent=1, hours_offset=0):
        self._seed_scan(scan_id, domain, grade)
        token = outreach_suppress.make_token(email, self.secret)
        lead_id = sales_db.save_summary_lead(
            self.conn,
            email=email,
            domain=domain,
            scan_id=scan_id,
            grade=grade,
            lang=lang,
            consent=consent,
            unsubscribe_token=token,
        )
        created = (self.t0 + dt.timedelta(hours=hours_offset)).strftime("%Y-%m-%dT%H:%M:%SZ")
        with self.conn:
            self.conn.execute("UPDATE scan_summary_leads SET created_at = ? WHERE id = ?", (created, lead_id))
        return lead_id, token

    def _run_at(self, mailer, hours, **kwargs):
        now = self.t0 + dt.timedelta(hours=hours)
        return conversion_job.process_summary_followups(
            self.conn, mailer, self.base, self.secret, now=now, **kwargs
        )

    def test_timing_and_tracks_for_b_c_f_and_a_without_pdf_attachments(self):
        b_id, b_tok = self._add_lead(email="b@b.example", domain="b.example", scan_id="sid_b", grade="B", lang="en")
        c_id, _ = self._add_lead(email="c@c.example", domain="c.example", scan_id="sid_c", grade="C", lang="en")
        f_id, _ = self._add_lead(email="f@f.example", domain="f.example", scan_id="sid_f", grade="F", lang="en")
        a_id, _ = self._add_lead(email="a@a.example", domain="a.example", scan_id="sid_a", grade="A", lang="en")

        mailer = RecordingMailer()
        # +23h: nothing due yet
        res23 = self._run_at(mailer, 23, daily_cap=20)
        self.assertEqual(res23["sent"], 0)
        self.assertEqual(len(mailer.sent), 0)

        # +24h: Day 1 for all four
        res24 = self._run_at(mailer, 24, daily_cap=20)
        self.assertEqual(res24["sent"], 4)
        self.assertEqual(len(mailer.sent), 4)
        by_to = {m["to"]: m for m in mailer.sent}
        self.assertIn("what happens if nothing changes", by_to["b@b.example"]["subject"])
        self.assertIn(f"{self.base}/scan/sid_b?lang=en#buy", by_to["b@b.example"]["html"])
        self.assertIn(f"/u/{b_tok}", by_to["b@b.example"]["text"])
        self.assertIn("what happens if nothing changes", by_to["c@c.example"]["subject"])
        self.assertIn("grade C", by_to["c@c.example"]["text"])
        self.assertIn(f"{self.base}/scan/sid_c?lang=en#buy", by_to["c@c.example"]["html"])
        self.assertIn("URGENT: f.example", by_to["f@f.example"]["subject"])
        self.assertIn("mailto:sales@ather-quantum.com", by_to["f@f.example"]["html"])
        self.assertIn("Urgent F-grade fix", by_to["f@f.example"]["text"])
        self.assertIn("sid_f", by_to["f@f.example"]["text"])
        self.assertIn("Grade A — here is your proof", by_to["a@a.example"]["subject"])
        self.assertNotIn("$49", by_to["a@a.example"]["text"])

        # Re-running at +25h sends 0 (idempotent)
        self.assertEqual(self._run_at(mailer, 25, daily_cap=20)["sent"], 0)

        # +71h: Day 3 not due yet
        self.assertEqual(self._run_at(mailer, 71, daily_cap=20)["sent"], 0)

        # +72h: Day 3 for B, C, F, A (single line for A)
        res72 = self._run_at(mailer, 72, daily_cap=20)
        self.assertEqual(res72["sent"], 4)
        day3 = {m["to"]: m for m in mailer.sent[4:]}
        self.assertIn("Inside the $49 report", day3["b@b.example"]["subject"])
        self.assertIn("Sample report structure", day3["b@b.example"]["text"])
        self.assertIn("Inside the $49 report", day3["c@c.example"]["subject"])
        self.assertIn("showing a browser warning", day3["f@f.example"]["subject"])
        self.assertIn("Still Grade A", day3["a@a.example"]["subject"])

        # +143h: Day 6 not due yet
        self.assertEqual(self._run_at(mailer, 143, daily_cap=20)["sent"], 0)

        # +144h: Day 6 ONLY for B, C, F (Grade A receives ZERO Day 6 email)
        res144 = self._run_at(mailer, 144, daily_cap=20)
        self.assertEqual(res144["sent"], 3)
        day6 = {m["to"]: m for m in mailer.sent[8:]}
        self.assertEqual(set(day6.keys()), {"b@b.example", "c@c.example", "f@f.example"})
        self.assertIn("Last call:", day6["b@b.example"]["subject"])
        self.assertIn("Last call:", day6["c@c.example"]["subject"])
        self.assertIn("Final notice:", day6["f@f.example"]["subject"])

        # Never attach PDF on Days 1 / 3 / 6
        self.assertTrue(all(m["attachments"] is None for m in mailer.sent))

        # DB flags updated properly
        row_a = self.conn.execute("SELECT day1_sent, day3_sent, day6_sent FROM scan_summary_leads WHERE id = ?", (a_id,)).fetchone()
        self.assertEqual(tuple(row_a), (1, 1, 0))
        row_b = self.conn.execute("SELECT day1_sent, day3_sent, day6_sent FROM scan_summary_leads WHERE id = ?", (b_id,)).fetchone()
        self.assertEqual(tuple(row_b), (1, 1, 1))

    def test_consent_zero_never_sends(self):
        self._add_lead(email="noconsent@b.example", domain="noconsent.example", scan_id="sid_nc", grade="B", consent=0)
        mailer = RecordingMailer()
        self.assertEqual(self._run_at(mailer, 24)["sent"], 0)
        self.assertEqual(self._run_at(mailer, 144)["sent"], 0)
        self.assertEqual(mailer.sent, [])

    def test_stop_on_completed_order_by_scan_or_domain(self):
        b1_id, _ = self._add_lead(email="buyer1@ex1.com", domain="ex1.com", scan_id="sid_pay1", grade="B")
        b2_id, _ = self._add_lead(email="buyer2@ex2.com", domain="ex2.com", scan_id="sid_pay2", grade="B")
        mailer = RecordingMailer()
        self.assertEqual(self._run_at(mailer, 24)["sent"], 2)

        # Complete order directly on sid_pay1, and on a DIFFERENT scan for domain ex2.com
        self._seed_scan("sid_other_ex2", "ex2.com", "B")
        with self.conn:
            self.conn.execute(
                "INSERT INTO orders (order_id, scan_id, status, amount, currency, is_test) "
                "VALUES ('ORD-1', 'sid_pay1', 'COMPLETED', '49.00', 'USD', 0)"
            )
            self.conn.execute(
                "INSERT INTO orders (order_id, scan_id, status, amount, currency, email, is_test) "
                "VALUES ('ORD-2', 'sid_other_ex2', 'COMPLETED', '49.00', 'USD', 'billing@ex2.com', 0)"
            )

        res = self._run_at(mailer, 72)
        self.assertEqual(res["sent"], 0)
        self.assertEqual(res["skipped"], 2)
        for lid in (b1_id, b2_id):
            row = self.conn.execute("SELECT report_purchased_at, day3_sent FROM scan_summary_leads WHERE id = ?", (lid,)).fetchone()
            self.assertIsNotNone(row["report_purchased_at"])
            self.assertEqual(row["day3_sent"], 0)

    def test_stop_on_unsubscribe_and_monitor_account(self):
        u_id, _ = self._add_lead(email="user@unsub.org", domain="unsub.org", scan_id="sid_u", grade="B")
        t_id, _ = self._add_lead(email="user@trial.org", domain="trial.org", scan_id="sid_t", grade="F")
        mailer = RecordingMailer()
        self.assertEqual(self._run_at(mailer, 24)["sent"], 2)

        outreach_suppress.suppress(self.conn, email="user@unsub.org", reason="unsubscribe")
        with self.conn:
            self.conn.execute(
                "INSERT INTO monitor_accounts (id, email, plan, status, token_hash) "
                "VALUES ('acc1', 'user@trial.org', 'starter', 'ACTIVE', 'hash1')"
            )

        res = self._run_at(mailer, 72)
        self.assertEqual(res["sent"], 0)
        self.assertEqual(res["skipped"], 2)
        self.assertIsNotNone(
            self.conn.execute("SELECT unsubscribed_at FROM scan_summary_leads WHERE id = ?", (u_id,)).fetchone()[0]
        )
        self.assertIsNotNone(
            self.conn.execute("SELECT trial_started_at FROM scan_summary_leads WHERE id = ?", (t_id,)).fetchone()[0]
        )

    def test_rescan_supersedes_previous_lead_row(self):
        old_id, _ = self._add_lead(email="repeat@co.at", domain="co.at", scan_id="sid_old", grade="B", hours_offset=0)
        new_id, _ = self._add_lead(email="repeat@co.at", domain="co.at", scan_id="sid_new", grade="B", hours_offset=10)
        old_row = self.conn.execute("SELECT superseded_at FROM scan_summary_leads WHERE id = ?", (old_id,)).fetchone()
        new_row = self.conn.execute("SELECT superseded_at FROM scan_summary_leads WHERE id = ?", (new_id,)).fetchone()
        self.assertIsNotNone(old_row["superseded_at"])
        self.assertIsNone(new_row["superseded_at"])

        mailer = RecordingMailer()
        # At +25h, old_id is >24h old but superseded; new_id is only 15h old -> 0 sent
        self.assertEqual(self._run_at(mailer, 25)["sent"], 0)
        # At +34h (24h after new_id), ONLY new_id sends
        self.assertEqual(self._run_at(mailer, 34)["sent"], 1)
        self.assertIn("sid_new", mailer.sent[0]["html"])

    def test_failed_send_keeps_flag_zero_and_retries(self):
        lid, _ = self._add_lead(email="retry@ex.de", domain="ex.de", scan_id="sid_r", grade="B", lang="de")
        failing = RecordingMailer(succeed=False)
        res_fail = self._run_at(failing, 24)
        self.assertEqual(res_fail["failed"], 1)
        self.assertEqual(self._sent_flag(lid, 1), 0)

        working = RecordingMailer(succeed=True)
        res_ok = self._run_at(working, 25)
        self.assertEqual(res_ok["sent"], 1)
        self.assertEqual(self._sent_flag(lid, 1), 1)
        # German/other non-AR lang resolves to EN copy strictly, not guessed from .de domain
        self.assertIn("Your ex.de result:", working.sent[0]["subject"])

    def test_arabic_lang_fidelity_and_pause_switch_and_cap(self):
        self._add_lead(email="ar@ex.de", domain="ex.de", scan_id="sid_ar", grade="B", lang="ar")
        pause = self.tmp / "summary_followup.paused"
        pause.write_text("paused\n")
        mailer = RecordingMailer()
        res_paused = self._run_at(mailer, 24, pause_path=pause)
        self.assertTrue(res_paused["paused"])
        self.assertEqual(mailer.sent, [])

        pause.unlink()
        res_ar = self._run_at(mailer, 24, pause_path=pause, daily_cap=10)
        self.assertEqual(res_ar["sent"], 1)
        self.assertIn('dir="rtl"', mailer.sent[0]["html"])
        self.assertIn("ماذا يحدث إذا لم يتغير شيء", mailer.sent[0]["subject"])

        # Add a second lead due now and enforce daily_cap=1
        self._add_lead(email="cap@ex.com", domain="cap.com", scan_id="sid_cap", grade="B", lang="en")
        res_capped = self._run_at(mailer, 24, pause_path=pause, daily_cap=1)
        self.assertTrue(res_capped.get("capped"))
        self.assertEqual(len(mailer.sent), 1)

    def test_urgent_f_call_click_analytics_event(self):
        ok = analytics_db.record_event(self.conn, "2026-12-07", "urgent_f_call_click", "/scan/sid_f", "en", "v1", False, is_test=False)
        self.assertTrue(ok)
        self.assertEqual(analytics_db.event_funnel(self.conn, "2026-12-01")["urgent_f_call_click"], 1)

    def _sent_flag(self, lead_id, day):
        return self.conn.execute(f"SELECT day{day}_sent FROM scan_summary_leads WHERE id = ?", (lead_id,)).fetchone()[0]


if __name__ == "__main__":
    unittest.main()
